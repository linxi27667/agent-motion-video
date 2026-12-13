"""Offline tutorial regression tests. No machine-specific media, browser or speech service required."""

import json
import wave
from pathlib import Path

import numpy as np
import pytest

from agent_motion_video import paragraph
from agent_motion_video.authoring import scaffold_studio, validate_studio
from agent_motion_video.cli import main
from agent_motion_video.tutorial import soundtrack


def project(root, fps=30):
    scaffold_studio(root, "测试", "16:9", profile="tutorial")
    path = root / "manifest.json"
    data = json.loads(path.read_text("utf-8"))
    data["fps"] = fps
    data["scenes"] = [
        {
            "key": "usb",
            "accent": "step",
            "clauses": [
                {"tts": "两个接口，", "sub": "*两个* Type-C"},
                {"tts": "用途不同。", "sub": "接法*不同*", "accent": "confirm"},
            ],
        },
    ]
    return path, data


def tone(path):
    t = np.arange(72000) / 48000
    samples = (np.sin(t * 440 * 2 * np.pi) * 12000 * ((t < 0.32) | (t > 0.98))).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        f.writeframes(samples.tobytes())


def test_tutorial_options_and_alignment(tmp_path):
    _, data = project(tmp_path)
    validate_studio(data)
    assert "tutorial.js" in (tmp_path / "studio.html").read_text("utf8")
    assert data["tts"]["rate"] == "+5%" and data["render"]["speed"] == 1.055
    s = data["scenes"][0]
    marks = [["两个", 0], ["接口", 0.2], ["用途", 0.5], ["不同", 0.8]]
    assert paragraph.word_indices(s, marks) == [0, 2]
    s["clauses"][0]["tts"] = "两个 C 口"
    with pytest.raises(ValueError, match="word_index"):
        paragraph.word_indices(s, marks)
    s["clauses"][1]["word_index"] = 2
    assert paragraph.word_indices(s, marks) == [0, 2]
    with pytest.raises(ValueError, match="mark"):
        paragraph.word_indices(s, [["a", 0.2], ["b", 0.1]])
    s["music_gain"] = -1
    with pytest.raises(ValueError, match="music_gain"):
        validate_studio(data)
    s.pop("music_gain")
    s["accent"] = "bad"
    with pytest.raises(ValueError, match="accent"):
        validate_studio(data)


@pytest.mark.parametrize("fps", [30, 60])
def test_recording_remaps_pause_then_mixes_on_same_clock(tmp_path, fps):
    path, data = project(tmp_path, fps)
    sc = data["scenes"][0]
    sc["recording"] = {"file": "speech.wav", "marks": "speech.json"}
    tone(tmp_path / "speech.wav")
    (tmp_path / "speech.json").write_text(json.dumps([["两个接口", 0, 0.31], ["用途不同", 0.98, 0.45]]))
    sc["music_gain"] = 0.31
    data["bgm"]["file"] = "speech.wav"  # also exercises looping a short bed
    path.write_text(json.dumps(data))
    out = tmp_path / "audio"
    result = soundtrack(path, out)
    timeline = json.loads((out / "timeline.json").read_text("utf-8"))
    first = timeline["stages"][0]
    assert result["captions"] == 2
    assert first["cuts"][0] == 0 and 0.35 < first["cuts"][1] / fps < 0.78
    assert first["caption_end"] == first["n_frames"] - round(0.6 * fps)
    for file, channels in [("voice.wav", 1), ("mix.wav", 2)]:
        with wave.open(str(out / file), "rb") as w:
            assert w.getnchannels() == channels
            assert w.getframerate() == 48000
            assert w.getnframes() == timeline["frames"] * 48000 // fps
            pcm = np.frombuffer(w.readframes(w.getnframes()), "<i2")
            assert 1000 < np.abs(pcm).max() < 31000
    srt = (out / "captions.srt").read_text("utf-8-sig")
    assert "*" not in srt and "两个 Type-C" in srt and "接法不同" in srt
    assert srt.splitlines()[1].split(" --> ")[1] == srt.splitlines()[5].split(" --> ")[0]


def test_cache_keys_cover_voice_rate_and_spoken_text(tmp_path, monkeypatch):
    _, data = project(tmp_path)
    calls = []

    async def stub(text, voice, rate, dest):
        calls.append((text, voice, rate))
        dest.write_bytes(b"audio")
        return [["两个接口", 0, 0.2], ["用途不同", 0.25, 0.2]]

    monkeypatch.setattr(paragraph, "_speak", stub)
    sc = data["scenes"][0]
    audio, _ = paragraph._take(sc, tmp_path, "alice", "+5%")
    sc["clauses"][0]["sub"] = "subtitle only"
    assert paragraph._take(sc, tmp_path, "alice", "+5%")[0] == audio
    paragraph._take(sc, tmp_path, "bob", "+5%")
    paragraph._take(sc, tmp_path, "alice", "+0%")
    audio.unlink()
    paragraph._take(sc, tmp_path, "alice", "+5%")
    sc["clauses"][0]["tts"] = "新的旁白，"
    paragraph._take(sc, tmp_path, "alice", "+5%")
    assert len(calls) == 5 and calls[0][0] == "两个接口，用途不同。"


def test_silent_preview_and_input_protection(tmp_path):
    path, data = project(tmp_path)
    path.write_text(json.dumps(data))
    out = tmp_path / "audio"
    assert (
        main(
            [
                "soundtrack",
                "--manifest",
                str(path),
                "--out-dir",
                str(out),
                "--tts-mode",
                "silent",
                "--no-bgm",
            ]
        )
        == 0
    )
    assert not (out / "mix.wav").exists()
    assert not (tmp_path / ".amv_cache").exists()
    data["scenes"][0]["recording"] = {"file": "audio/voice.wav", "marks": "test.json"}
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="separate"):
        soundtrack(path, out, tts_mode="silent", no_bgm=True)


def test_frame_locked_render(tmp_path: Path):
    from agent_motion_video.renderer import detect_browser_executable, render_project

    if not detect_browser_executable():
        pytest.skip("local render browser unavailable")
    path, data = project(tmp_path)
    data.update(width=480, height=270)
    sc = data["scenes"][0]
    sc.update(figure="test.svg", heading="图纸", tail_sec=0.1)
    sc["clauses"] = [dict(tts="图", sub="*图*", focus=[20, 20, 100, 100], mark=[40, 40, 10, 10])]
    (tmp_path / "test.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="140"><rect width="200" height="140" fill="blue"/></svg>'
    )
    path.write_text(json.dumps(data))
    ref = soundtrack(path, tmp_path / "preview", tts_mode="silent")
    r = render_project(path, tmp_path / "smoke.mp4", tts_mode="silent", voice_only_out=tmp_path / "dry.mp4")
    assert (tmp_path / "dry.mp4").stat().st_size > 0
    assert Path(r["srt"]).read_bytes() == (tmp_path / "preview/captions.srt").read_bytes()
    assert r["frames"] == ref["frames"] and r["duration_sec"] == ref["duration_sec"]
