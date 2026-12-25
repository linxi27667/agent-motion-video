"""Offline tests for pluggable local TTS / Voicebox adapter (`tts_provider.py`)."""

from __future__ import annotations

import http.server
import json
import socketserver
import threading
import wave
from pathlib import Path

import numpy as np
import pytest

from agent_motion_video.authoring import scaffold_studio
from agent_motion_video.cli import main as cli_main
from agent_motion_video.narration import AtomicClauseSpec, build_atomic_scene_timeline
from agent_motion_video.tts_provider import (
    estimate_word_marks,
    list_voicebox_voices,
    probe_voicebox,
    resolve_tts_backend,
    synthesize_voicebox_audio,
    synthesize_with_provider,
)
from agent_motion_video.tutorial import soundtrack


def _make_wav_bytes(duration_sec: float = 1.4, sample_rate: int = 24000) -> bytes:
    t = np.arange(int(duration_sec * sample_rate)) / sample_rate
    pcm = (np.sin(2.0 * np.pi * 440.0 * t) * 10000).astype("<i2")
    import io

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())
    return buf.getvalue()


class _MockVoiceboxState:
    def __init__(self, wav_bytes: bytes) -> None:
        self.wav_bytes = wav_bytes
        self.speech_requests: list[dict] = []
        self.profiles_only = False


def _start_mock_server(state: _MockVoiceboxState):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/health":
                body = json.dumps({"status": "ok", "version": "0.7.0"}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/v1/audio/voices" and not state.profiles_only:
                body = json.dumps({"object": "list", "data": [{"id": "morgan", "name": "Morgan"}]}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/profiles":
                body = json.dumps([{"id": "p1", "name": "CloneOne"}]).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self) -> None:  # noqa: N802
            if self.path == "/v1/audio/speech":
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                state.speech_requests.append(payload)
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.end_headers()
                self.wfile.write(state.wav_bytes)
                return
            self.send_response(404)
            self.end_headers()

    httpd = socketserver.TCPServer(("127.0.0.1", 0), Handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, f"http://127.0.0.1:{port}"


def test_probe_voices_and_synthesis_with_mock_voicebox(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wav_bytes = _make_wav_bytes(duration_sec=1.5)
    state = _MockVoiceboxState(wav_bytes)
    httpd, url = _start_mock_server(state)
    try:
        probe = probe_voicebox(url)
        assert probe.available is True
        assert probe.version == "0.7.0"
        assert probe.voices == ("morgan",)

        # Fallback to /profiles when /v1/audio/voices returns 404
        state.profiles_only = True
        assert list_voicebox_voices(url) == ["p1"]
        state.profiles_only = False

        out_wav = synthesize_voicebox_audio(
            "你好，欢迎使用本地配音。",
            tmp_path / "vb.wav",
            base_url=url,
            voice="morgan",
            speed=1.08,
        )
        assert out_wav.exists() and out_wav.read_bytes() == wav_bytes
        assert state.speech_requests[-1]["voice"] == "morgan"
        assert state.speech_requests[-1]["response_format"] == "wav"

        # CLI probe & voices
        assert cli_main(["tts", "probe", "--url", url]) == 0
        pj = json.loads(capsys.readouterr().out)
        assert pj["available"] is True
        assert cli_main(["tts", "voices", "--url", url]) == 0
        vj = json.loads(capsys.readouterr().out)
        assert vj["voices"] == ["morgan"]

        # Atomic clause timeline via voicebox backend
        vo_master, plans, total_dur = build_atomic_scene_timeline(
            scenes_clauses=[("intro", [AtomicClauseSpec("测试语音", "测试语音")], None)],
            work_dir=tmp_path / "atomic_vb",
            fps=30,
            tts_mode="voicebox",
            voicebox_url=url,
            voicebox_voice="morgan",
            polish_voice=False,
        )
        assert vo_master.exists() and total_dur > 1.0 and len(plans) == 1

        # Paragraph / tutorial soundtrack via voicebox backend
        tut_dir = tmp_path / "tut_vb"
        scaffold_studio(tut_dir, "本地配音教程", "16:9", profile="tutorial")
        manifest_path = tut_dir / "manifest.json"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        data["tts"]["voicebox"] = {"url": url, "voice": "morgan"}
        data["scenes"] = [
            {
                "key": "intro",
                "clauses": [
                    {"tts": "两个接口，", "sub": "*两个*接口"},
                    {"tts": "用途不同。", "sub": "用途*不同*"},
                ],
            }
        ]
        manifest_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        st_res = soundtrack(
            manifest_path,
            tmp_path / "listen_vb",
            tts_mode="voicebox",
            no_bgm=True,
            voicebox_url=url,
        )
        assert st_res["captions"] == 2
        assert (tmp_path / "listen_vb" / "captions.srt").exists()
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_offline_graceful_fallback_and_word_marks(tmp_path: Path) -> None:
    dead_url = "http://127.0.0.1:1"
    probe = probe_voicebox(dead_url, timeout_sec=0.3)
    assert probe.available is False

    # auto gracefully degrades to edge (or silent when requested)
    backend, _ = resolve_tts_backend("auto", voicebox_url=dead_url, fallback="silent", timeout_sec=0.3)
    assert backend == "silent"

    backend_edge, _ = resolve_tts_backend("voicebox", voicebox_url=dead_url, fallback="edge", timeout_sec=0.3)
    assert backend_edge == "edge"

    with pytest.raises(RuntimeError, match="unreachable"):
        resolve_tts_backend("voicebox", voicebox_url=dead_url, fallback="none", timeout_sec=0.3)

    # synthesize_with_provider degrades offline to silent wav cleanly
    wav_path, actual = synthesize_with_provider(
        "离线回退测试",
        tmp_path / "fallback.mp3",
        tts_mode="auto",
        voicebox_url=dead_url,
        fallback="silent",
    )
    assert actual == "silent" and wav_path.exists()

    marks = estimate_word_marks("两个接口，用途不同。", 2.0)
    assert len(marks) >= 4
    assert marks[0][1] == 0.0
    assert all(marks[i][1] <= marks[i + 1][1] for i in range(len(marks) - 1))


def test_voicebox_single_probe_speed_and_instructions_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ensure multi-scene tutorials probe Voicebox once per run and honor rate + instructions cache keys."""
    from agent_motion_video import tts_provider

    # 1) Offline: 3 scenes must trigger only 1 probe call, not 3.
    probe_calls: list[str] = []
    real_probe = tts_provider.probe_voicebox

    def counting_probe(url=None, **kwargs):
        probe_calls.append(str(url))
        return real_probe(url, timeout_sec=0.1, include_voices=False)

    monkeypatch.setattr(tts_provider, "probe_voicebox", counting_probe)
    proj_off = tmp_path / "multi_off"
    scaffold_studio(proj_off, "离线单次探测", "16:9", profile="tutorial")
    m_off = proj_off / "manifest.json"
    d_off = json.loads(m_off.read_text(encoding="utf-8"))
    d_off["tts"]["voicebox"] = {"url": "http://127.0.0.1:1"}
    d_off["scenes"] = [
        {"key": f"s{i}", "clauses": [{"tts": f"第{i}幕", "sub": f"第{i}幕"}]} for i in (1, 2, 3)
    ]
    m_off.write_text(json.dumps(d_off, ensure_ascii=False), encoding="utf-8")
    soundtrack(m_off, tmp_path / "out_off", tts_mode="voicebox", tts_fallback="silent", no_bgm=True)
    assert len(probe_calls) == 1, f"Expected 1 Voicebox probe across 3 scenes, got {len(probe_calls)}"

    # 2) Online: speed parsed from tts.rate (+10% -> 1.1) and instructions invalidate cache.
    monkeypatch.setattr(tts_provider, "probe_voicebox", real_probe)
    state = _MockVoiceboxState(_make_wav_bytes(duration_sec=1.3))
    httpd, url = _start_mock_server(state)
    try:
        proj_on = tmp_path / "multi_on"
        scaffold_studio(proj_on, "参数转发与缓存", "16:9", profile="tutorial")
        m_on = proj_on / "manifest.json"
        d_on = json.loads(m_on.read_text(encoding="utf-8"))
        d_on["tts"] = {"voice": "zh-CN-YunxiNeural", "rate": "+10%", "voicebox": {"url": url, "instructions": "calm"}}
        d_on["scenes"] = [{"key": "s1", "clauses": [{"tts": "第一句", "sub": "第一句"}]}]
        m_on.write_text(json.dumps(d_on, ensure_ascii=False), encoding="utf-8")
        soundtrack(m_on, tmp_path / "out_on1", tts_mode="voicebox", no_bgm=True)
        assert len(state.speech_requests) == 1
        assert state.speech_requests[0]["speed"] == pytest.approx(1.1)
        assert state.speech_requests[0]["instructions"] == "calm"

        # Changing instructions must miss cache and synthesize a fresh take.
        d_on["tts"]["voicebox"]["instructions"] = "excited"
        m_on.write_text(json.dumps(d_on, ensure_ascii=False), encoding="utf-8")
        soundtrack(m_on, tmp_path / "out_on2", tts_mode="voicebox", no_bgm=True)
        assert len(state.speech_requests) == 2
        assert state.speech_requests[1]["instructions"] == "excited"
    finally:
        httpd.shutdown()
        httpd.server_close()
