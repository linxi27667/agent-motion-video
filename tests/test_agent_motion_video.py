"""Comprehensive test suite for agent-motion-video v0.2.0."""

from __future__ import annotations

import array
import json
import math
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
    AtomicClauseSpec,
    build_atomic_scene_timeline,
    concat_wav_clips,
    estimate_speaking_duration,
    format_paced_tts_text,
    group_subtitles,
    normalize_scene_clauses,
    pad_audio_clip_to_wav,
    probe_media_duration,
    split_breath_clauses,
    tighten_pcm_pauses_s16le,
    write_silent_wav,
    write_test_voice_tone_wav,
)
from agent_motion_video.renderer import detect_browser_executable
from agent_motion_video.templates import scaffold_project

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_version_exposed() -> None:
    assert __version__ == "0.2.0"


def test_narration_breath_clause_splitting_and_pacing() -> None:
    dense_text = (
        "传统屏幕录制经常遇到鼠标抖动加载转圈与音画不同步问题，"
        "通过无头浏览器逐帧驱动HTML5画布可以用纯代码稳定直出1080p与30fps高清产品演示视频。"
    )
    clauses = split_breath_clauses(dense_text, min_chars=10, max_chars=16)
    assert len(clauses) >= 3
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
    assert 10.0 <= est_sec <= 26.0


def _make_synthetic_burst_gap_pcm(
    sr: int, lead_sil: float, burst1: float, gap: float, burst2: float, tail_sil: float
) -> bytes:
    """Create stereo s16le PCM with two 440Hz speech bursts separated by an internal silence gap."""
    segments = [
        (lead_sil, 0),
        (burst1, 12000),
        (gap, 0),
        (burst2, 12000),
        (tail_sil, 0),
    ]
    buf = array.array("h")
    phase = 0.0
    step = 2.0 * math.pi * 440.0 / sr
    for dur_s, amp in segments:
        n = int(round(dur_s * sr))
        for _ in range(n):
            val = int(amp * math.sin(phase)) if amp else 0
            buf.append(val)
            buf.append(val)
            phase += step
    return buf.tobytes()


def test_bilingual_cjk_english_pause_tightener() -> None:
    sr = 48000
    # Case 1: Unpunctuated bilingual model-switch glitch ("很多AI画板演示") with 300ms dead zero gap
    raw_glitch = _make_synthetic_burst_gap_pcm(sr, 0.12, 0.35, 0.30, 0.65, 0.18)
    tight_glitch = tighten_pcm_pauses_s16le(raw_glitch, tts_text="很多AI画板演示", sample_rate=sr)
    dur_glitch = (len(tight_glitch) // 4) / sr
    # Expected: ~0.35 + ~0.04 + ~0.65 = ~1.04s (down from 1.60s!)
    assert 0.98 <= dur_glitch <= 1.13

    # Case 2: Real internal comma pause ("第一阶段，模块化自动布局") with sluggish 550ms TTS gap -> tightened to ~140ms
    raw_comma = _make_synthetic_burst_gap_pcm(sr, 0.10, 0.40, 0.55, 0.70, 0.15)
    tight_comma = tighten_pcm_pauses_s16le(raw_comma, tts_text="第一阶段，模块化自动布局。", sample_rate=sr)
    dur_comma = (len(tight_comma) // 4) / sr
    # Expected: ~0.40 + ~0.14 + ~0.70 = ~1.24s (longer than 40ms glitch keep, much shorter than 550ms!)
    assert 1.18 <= dur_comma <= 1.34
    assert dur_comma > dur_glitch + 0.12


def test_atomic_scene_timeline_frame_quantization_and_midpoint_cues(tmp_path: Path) -> None:
    clauses = normalize_scene_clauses(
        narration="",
        clauses=[
            {
                "tts": "很多AI画板演示，只敢跑十几个元件的小灯板。",
                "sub": '很多 AI 画板演示，只敢跑十几个元件的 <span class="hl">小灯板</span>',
            },
            {
                "tts": "这支视频我们直接拿一块四百五十四颗器件工业板复现。",
                "sub": '这支视频我们直接拿一块 <span class="hl-green">454 颗器件</span> 工业板复现',
            },
        ],
    )
    assert len(clauses) == 2
    assert isinstance(clauses[0], AtomicClauseSpec)
    assert "<span" not in clauses[0].tts_text
    assert '<span class="hl">' in clauses[0].sub_html

    vo_wav, plans, total_dur = build_atomic_scene_timeline(
        scenes_clauses=[("s1_intro", clauses, None)],
        work_dir=tmp_path / "atomic",
        fps=30,
        tts_mode="silent",
    )
    assert vo_wav.exists()
    assert len(plans) == 1
    p0 = plans[0]
    # Exact integer frame quantization -> 0.000s cumulative A/V drift
    assert abs(p0["stage_sec"] * 30 - p0["n_frames"]) < 1e-6
    assert abs(total_dur - p0["stage_sec"]) < 1e-6
    # Contiguous cue windows switching cleanly at exact breath midpoint
    cues = p0["cues"]
    assert len(cues) == 2
    assert cues[0][0] == 0.0
    assert cues[0][1] == pytest.approx(cues[1][0], abs=1e-6)
    assert cues[1][1] > p0["stage_sec"]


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
    assert any(b != 0 for b in raw_bytes[20000:60000])


def test_sidechain_ducking_mix_audio_and_mp4(tmp_path: Path) -> None:
    voice_wav = write_test_voice_tone_wav(tmp_path / "voice.wav", duration_sec=3.0)
    bgm_wav = synthesize_vibe_bgm_wav(tmp_path / "bgm.wav", duration_sec=3.5)

    mixed_wav = tmp_path / "mixed.wav"
    res_audio = mix_narration_and_bgm(voice_wav, bgm_wav, mixed_wav)
    assert mixed_wav.exists()
    assert res_audio["vocal_pocket_eq"] is True
    assert res_audio["sample_rate"] == 48000
    assert abs(res_audio["duration_sec"] - 3.0) < 0.15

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
    assert audit_res["audio_sample_rate"] == 48000


def test_scaffold_init_cinema_and_split_themes_and_anti_slop_audit(tmp_path: Path) -> None:
    for theme in ("cinema", "split"):
        proj_dir = tmp_path / f"demo_{theme}"
        rc = cli_main(["init", "--dir", str(proj_dir), "--title", "Open Motion Studio", "--theme", theme])
        assert rc == 0
        html_file = proj_dir / "studio.html"
        assert (proj_dir / "manifest.json").exists()
        assert html_file.exists()

        clean_audit = audit_html_anti_slop(html_file)
        assert clean_audit["passed"] is True, clean_audit["violations"]

        html_txt = html_file.read_text(encoding="utf-8")
        # Both themes must enforce zero-box floating outlined subtitles (paint-order: stroke fill)
        assert "paint-order: stroke fill" in html_txt
        assert "background: transparent" in html_txt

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


def test_cli_subcommands_and_headless_cinema_png_render(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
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

    if detect_browser_executable() is None:
        pytest.skip("No local Edge/Chrome executable detected for headless canvas smoke render")

    proj = tmp_path / "e2e_cinema_proj"
    scaffold_project(proj, title="E2E Cinema Test", theme="cinema")
    manifest_file = proj / "manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    manifest["fps"] = 10
    manifest["scenes"] = [manifest["scenes"][0]]
    manifest["scenes"][0]["clauses"] = [manifest["scenes"][0]["clauses"][0]]
    manifest_file.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")

    rendered_mp4 = tmp_path / "e2e_cinema.mp4"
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
                "--capture",
                "png",
                "--supersample",
                "1.25",
                "--speed",
                "1.05",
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
