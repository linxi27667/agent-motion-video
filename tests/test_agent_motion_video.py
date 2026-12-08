"""Comprehensive test suite for agent-motion-video."""

from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import pytest

from agent_motion_video import __version__
from agent_motion_video.audit import audit_html_anti_slop, audit_video_file
from agent_motion_video.beat_bgm import (
    DEFAULT_BEAT_OFFSET_SEC,
    DEFAULT_BEAT_SEC,
    build_beat_grid,
    mix_narration_and_bgm,
    snap_duration_to_beat,
    snap_scene_timeline,
    synthesize_vibe_bgm_wav,
)
from agent_motion_video.cli import main as cli_main
from agent_motion_video.narration import (
    concat_wav_clips,
    estimate_speaking_duration,
    format_paced_tts_text,
    group_subtitles,
    pad_audio_clip_to_wav,
    probe_media_duration,
    split_breath_clauses,
    write_silent_wav,
    write_test_voice_tone_wav,
)
from agent_motion_video.renderer import detect_browser_executable
from agent_motion_video.templates import scaffold_project

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_version_exposed() -> None:
    assert __version__ == "0.1.0"


def test_narration_breath_clause_splitting_and_pacing() -> None:
    dense_text = (
        "传统屏幕录制经常遇到鼠标抖动加载转圈与音画不同步问题，"
        "通过无头浏览器逐帧驱动HTML5画布可以用纯代码稳定直出1080p与30fps高清产品演示视频。"
    )
    clauses = split_breath_clauses(dense_text, min_chars=10, max_chars=16)
    assert len(clauses) >= 3
    # Verify technical tokens are never chopped mid-token
    joined = " ".join(clauses)
    assert "HTML5" in joined
    assert "1080p" in joined
    assert "30fps" in joined

    paced = format_paced_tts_text(dense_text)
    assert paced.endswith("。")
    assert "，" in paced

    subs = group_subtitles(clauses, max_line_chars=28)
    assert 2 <= len(subs) <= len(clauses)

    est_sec = estimate_speaking_duration(dense_text, chars_per_sec=4.0)
    assert 12.0 <= est_sec <= 26.0


def test_audio_padding_and_concat(tmp_path: Path) -> None:
    raw1 = write_silent_wav(tmp_path / "s1.wav", duration_sec=1.20)
    raw2 = write_silent_wav(tmp_path / "s2.wav", duration_sec=1.50)

    p1, d1 = pad_audio_clip_to_wav(raw1, tmp_path / "p1.wav", lead_in_sec=0.15, tail_pad_sec=0.35)
    p2, d2 = pad_audio_clip_to_wav(
        raw2, tmp_path / "p2.wav", target_duration_sec=2.50, lead_in_sec=0.10, tail_pad_sec=0.20
    )

    assert abs(d1 - 1.70) < 0.05
    assert abs(d2 - 2.50) < 0.05

    master = concat_wav_clips([p1, p2], tmp_path / "master.wav")
    probed = probe_media_duration(master)
    assert abs(probed - (d1 + d2)) < 0.12


def test_vibe_beat_grid_and_timeline_snapping() -> None:
    grid = build_beat_grid(duration_sec=10.0, beat_sec=DEFAULT_BEAT_SEC, offset_sec=DEFAULT_BEAT_OFFSET_SEC)
    assert grid["beat_sec"] == pytest.approx(1.0628)
    assert grid["bar_sec"] == pytest.approx(1.0628 * 4)
    assert grid["beats"][0]["time_sec"] == pytest.approx(0.092)
    assert grid["beats"][0]["is_downbeat"] is True
    assert grid["beats"][4]["is_downbeat"] is True
    assert len(grid["bars"]) >= 2

    bpm_grid = build_beat_grid(duration_sec=10.0, bpm=120.0, offset_sec=0.0)
    assert bpm_grid["beat_sec"] == pytest.approx(0.5)
    assert bpm_grid["beat_count"] == 21

    snapped = snap_duration_to_beat(2.0, beat_sec=1.0628, min_tail_sec=0.20)
    assert snapped == pytest.approx(3 * 1.0628, abs=1e-3)

    timeline = snap_scene_timeline([2.8, 3.9, 4.1], beat_sec=1.0628, offset_sec=0.092, min_tail_sec=0.20)
    assert len(timeline) == 3
    # Every scene end timestamp lands strictly on offset + k * beat_sec
    for item in timeline:
        beats_from_offset = (item["end_sec"] - 0.092) / 1.0628
        assert abs(beats_from_offset - round(beats_from_offset)) < 1e-3


def test_procedural_vibe_bgm_wav_synthesis(tmp_path: Path) -> None:
    bgm_wav = synthesize_vibe_bgm_wav(tmp_path / "vibe.wav", duration_sec=6.0)
    assert bgm_wav.exists()
    with wave.open(str(bgm_wav), "rb") as wf:
        assert wf.getnchannels() == 2
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 44100
        assert abs(wf.getnframes() - 6 * 44100) <= 2
        raw_bytes = wf.readframes(wf.getnframes())
    # Confirm non-silent procedural synthesis
    assert any(b != 0 for b in raw_bytes[20000:60000])


def test_sidechain_ducking_mix_audio_and_mp4(tmp_path: Path) -> None:
    voice_wav = write_test_voice_tone_wav(tmp_path / "voice.wav", duration_sec=3.0)
    bgm_wav = synthesize_vibe_bgm_wav(tmp_path / "bgm.wav", duration_sec=3.5)

    # 1. Audio-only mix
    mixed_wav = tmp_path / "mixed.wav"
    res_audio = mix_narration_and_bgm(voice_wav, bgm_wav, mixed_wav)
    assert mixed_wav.exists()
    assert abs(res_audio["duration_sec"] - 3.0) < 0.15

    # 2. Synthetic MP4 video + voiceover -> mix-bgm -> MP4 + voice-only stem
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    raw_mp4 = tmp_path / "in.mp4"
    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=640x360:rate=30:duration=2.5",
            "-i",
            str(voice_wav),
            "-shortest",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(raw_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    out_mp4 = tmp_path / "out_mixed.mp4"
    vo_mp4 = tmp_path / "out_voice_only.mp4"
    rc = cli_main(
        [
            "mix-bgm",
            "--video",
            str(raw_mp4),
            "--bgm",
            str(bgm_wav),
            "--out",
            str(out_mp4),
            "--voice-only-out",
            str(vo_mp4),
        ]
    )
    assert rc == 0
    assert out_mp4.exists() and out_mp4.stat().st_size > 2048
    assert vo_mp4.exists() and vo_mp4.stat().st_size > 2048

    audit_res = audit_video_file(out_mp4, sample_count=2, expected_width=640, expected_height=360)
    assert audit_res["passed"] is True
    assert audit_res["video_codec"] == "h264"
    assert audit_res["audio_codec"] == "aac"


def test_scaffold_init_and_anti_slop_html_audit(tmp_path: Path) -> None:
    proj_dir = tmp_path / "demo_proj"
    rc = cli_main(["init", "--dir", str(proj_dir), "--title", "Open Motion Studio"])
    assert rc == 0
    assert (proj_dir / "manifest.json").exists()
    assert (proj_dir / "studio.html").exists()

    # Clean template must pass 100% anti-AI-slop rules
    clean_audit = audit_html_anti_slop(proj_dir / "studio.html")
    assert clean_audit["passed"] is True, clean_audit["violations"]

    # Sloppy AI HTML template must be flagged across anti-slop rules
    sloppy_html = tmp_path / "slop.html"
    sloppy_html.write_text(
        """<!DOCTYPE html><html><head><style>
        body { background-color: #0F172A; }
        .card {
          border-left: 4px solid #6366F1;
          background: linear-gradient(135deg, #8B5CF6, #EC4899);
          box-shadow: 0 0 24px #8B5CF6;
        }
        </style></head><body><h1>🚀 AI Magic</h1></body></html>""",
        encoding="utf-8",
    )
    bad_audit = audit_html_anti_slop(sloppy_html)
    assert bad_audit["passed"] is False
    flagged_rules = {v["rule"] for v in bad_audit["violations"]}
    assert "no_tailwind_slate_neon_bg" in flagged_rules
    assert "no_thick_border_left_crescent" in flagged_rules
    assert "no_ai_purple_gradient" in flagged_rules
    assert "no_neon_glow_shadow" in flagged_rules
    assert "no_decorative_emojis" in flagged_rules
    assert "require_tabular_nums" in flagged_rules
    assert "require_render_hook" in flagged_rules


def test_cli_subcommands_and_headless_render(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli_main(["detect"]) == 0
    detect_json = json.loads(capsys.readouterr().out)
    assert detect_json["ffmpeg_available"] is True

    assert cli_main(["beat-grid", "--duration", "12", "--beat-sec", "1.0628"]) == 0
    grid_json = json.loads(capsys.readouterr().out)
    assert grid_json["beat_count"] >= 11

    bgm_out = tmp_path / "cli_bgm.wav"
    assert cli_main(["synth-bgm", "--out", str(bgm_out), "--duration", "4"]) == 0
    capsys.readouterr()
    assert bgm_out.exists()

    # End-to-end headless browser render test (fast 1-scene 10fps silent TTS + procedural BGM)
    if detect_browser_executable() is None:
        pytest.skip("No local Edge/Chrome executable detected for headless canvas smoke render")

    proj = tmp_path / "e2e_proj"
    scaffold_project(proj, title="E2E Headless Test")
    manifest_file = proj / "manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    manifest["fps"] = 10
    manifest["scenes"] = [manifest["scenes"][0]]
    manifest["scenes"][0]["duration_sec"] = 1.1
    manifest_file.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")

    rendered_mp4 = tmp_path / "e2e_demo.mp4"
    assert (
        cli_main(
            [
                "render",
                "--manifest",
                str(manifest_file),
                "--out",
                str(rendered_mp4),
                "--tts-mode",
                "silent",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert rendered_mp4.exists()

    assert (
        cli_main(
            [
                "audit",
                "--video",
                str(rendered_mp4),
                "--html",
                str(proj / "studio.html"),
                "--samples",
                "2",
            ]
        )
        == 0
    )
    audit_report = json.loads(capsys.readouterr().out)
    assert audit_report["passed"] is True


def test_clean_room_zero_secret_and_employer_leak_hygiene() -> None:
    """Enforce zero personal usernames, hostnames, internal IPs, tokens, or employer strings."""
    # Encoded via Unicode codepoints so not even this test file contains literal forbidden strings
    forbidden_codepoints = [
        [106, 117, 110, 99, 104, 101, 110, 103, 46, 108, 105, 117],  # local username
        [71, 90, 68, 90, 48, 48, 57, 56],  # workstation hostname
        [49, 48, 46, 49, 46, 51, 46],  # internal subnet prefix
        [39640, 26124],  # employer CJK
        [103, 97, 111, 99, 104, 97, 110, 103],  # employer pinyin
        [103, 99, 99, 97, 114, 108, 105, 102, 116, 115],  # internal repo 1
        [103, 99, 109, 101, 115],  # internal repo 2
        [103, 99, 45, 52, 103],  # internal board tag
        [103, 104, 112, 95],  # GitHub PAT prefix 1
        [103, 105, 116, 104, 117, 98, 95, 112, 97, 116, 95],  # GitHub PAT prefix 2
    ]
    forbidden_tokens = ["".join(chr(c) for c in seq).lower() for seq in forbidden_codepoints]

    skip_dirs = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache", "dist", "build"}
    text_suffixes = {".py", ".toml", ".md", ".yml", ".yaml", ".json", ".html", ".txt", ""}

    leaks: list[str] = []
    scanned = 0
    for path in REPO_ROOT.rglob("*"):
        if any(part in skip_dirs for part in path.parts):
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() not in text_suffixes and path.name not in {".gitignore", "LICENSE"}:
            continue

        content = path.read_text(encoding="utf-8", errors="ignore").lower()
        scanned += 1
        rel = path.relative_to(REPO_ROOT).as_posix()
        for token in forbidden_tokens:
            if token in content:
                leaks.append(f"Forbidden token leak detected in {rel}")

    assert scanned >= 8
    assert leaks == [], f"Clean-room hygiene violation: {leaks}"
