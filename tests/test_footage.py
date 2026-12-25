"""Offline unit and integration tests for real-footage editing primitives (`footage.py`)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
import pytest

from agent_motion_video.cli import main as cli_main
from agent_motion_video.footage import (
    align_audio_to_video,
    apply_grade,
    auto_grade_for_clip,
    build_atempo_chain,
    composite_overlays,
    concat_clips,
    get_grade_preset,
    parse_fps,
    probe_clip_info,
    render_edl,
    trim_clip,
)
from agent_motion_video.narration import write_test_voice_tone_wav


def _make_clip(
    path: Path,
    *,
    color: str = "steelblue",
    width: int = 320,
    height: int = 180,
    duration: float = 2.0,
    fps: int = 30,
    with_audio: bool = True,
) -> Path:
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        exe,
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c={color}:s={width}x{height}:r={fps}:d={duration}",
    ]
    if with_audio:
        cmd.extend(["-f", "lavfi", "-i", f"sine=frequency=440:duration={duration}"])
    cmd.extend(["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"])
    if with_audio:
        cmd.extend(["-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest"])
    cmd.append(str(path))
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return path


def test_parse_fps_and_atempo_and_presets() -> None:
    assert parse_fps("30") == "30/1"
    assert parse_fps("30000/1001") == "30000/1001"
    assert parse_fps("29.97") == "2997/100"
    with pytest.raises(ValueError):
        parse_fps("0")
    with pytest.raises(ValueError):
        parse_fps("-24")
    with pytest.raises(ValueError):
        parse_fps("abc")

    assert build_atempo_chain(1.0) == "anull"
    assert build_atempo_chain(1.5) == "atempo=1.500000"
    assert build_atempo_chain(3.0).count("atempo=") == 2
    assert build_atempo_chain(0.3).count("atempo=") == 2
    with pytest.raises(ValueError):
        build_atempo_chain(5.0)

    assert "eq=" in get_grade_preset("subtle")
    assert get_grade_preset("none") == ""
    with pytest.raises(KeyError):
        get_grade_preset("nonexistent_preset")


def test_trim_speed_grade_concat_align_and_compose(tmp_path: Path) -> None:
    clip_a = _make_clip(tmp_path / "a.mp4", color="0x204060", width=320, height=180, duration=2.0, with_audio=True)
    clip_b = _make_clip(tmp_path / "b.mp4", color="0x604020", width=240, height=240, duration=1.5, with_audio=False)

    info_a = probe_clip_info(clip_a)
    assert info_a.width == 320 and info_a.height == 180 and info_a.has_audio is True
    assert abs(info_a.duration_sec - 2.0) < 0.2

    info_b = probe_clip_info(clip_b)
    assert info_b.width == 240 and info_b.height == 240 and info_b.has_audio is False

    # Auto-grade analysis
    flt, stats = auto_grade_for_clip(clip_a)
    assert "y_mean" in stats and "sat_mean" in stats
    assert flt == "" or flt.startswith("eq=")

    graded = tmp_path / "graded.mp4"
    g_res = apply_grade(clip_a, graded, grade="neutral_punch")
    assert graded.exists() and "curves=" in g_res["filter"]

    # Trim + 2.0x speed ramp
    trimmed_a = tmp_path / "trim_a.mp4"
    t_res = trim_clip(clip_a, trimmed_a, start_sec=0.2, end_sec=1.8, speed=2.0, width=320, height=180, fps=30)
    assert trimmed_a.exists()
    assert abs(t_res["out_duration_sec"] - 0.8) < 0.01
    assert abs(probe_clip_info(trimmed_a).duration_sec - 0.8) < 0.15

    # Trim silent clip injects silent stereo audio so concat keeps audio
    trimmed_b = tmp_path / "trim_b.mp4"
    trim_clip(clip_b, trimmed_b, start_sec=0.0, duration_sec=1.0, width=320, height=180, fps=30)
    assert probe_clip_info(trimmed_b).has_audio is True

    # Uniform concat -> stream_copy
    joined_fast = tmp_path / "joined_fast.mp4"
    c_fast = concat_clips([trimmed_a, trimmed_b], joined_fast)
    assert c_fast["mode"] == "stream_copy"
    assert abs(probe_clip_info(joined_fast).duration_sec - 1.8) < 0.25

    # Mixed resolution concat -> normalized_concat
    joined_norm = tmp_path / "joined_norm.mp4"
    c_norm = concat_clips([clip_a, clip_b], joined_norm, width=320, height=180, fps=30)
    assert c_norm["mode"] == "normalized_concat"
    assert probe_clip_info(joined_norm).width == 320

    # Align external audio (mix mode with offset)
    ext_wav = write_test_voice_tone_wav(tmp_path / "vo.wav", duration_sec=1.2)
    aligned = tmp_path / "aligned.mp4"
    a_res = align_audio_to_video(joined_fast, ext_wav, aligned, mode="mix", offset_sec=0.3, loudnorm=False)
    assert aligned.exists() and a_res["mode"] == "mix"

    # Composite motion overlay (PTS-shifted) onto base footage
    ov_clip = _make_clip(tmp_path / "ov.mp4", color="0xffcc33", width=80, height=60, duration=0.6, with_audio=False)
    composed = tmp_path / "composed.mp4"
    comp_res = composite_overlays(
        aligned,
        [{"file": str(ov_clip), "start_in_output": 0.4, "duration": 0.6, "x": "20", "y": "20", "opacity": 0.85}],
        composed,
        loudnorm=False,
    )
    assert composed.exists() and comp_res["overlay_count"] == 1


def test_render_edl_and_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src1 = _make_clip(tmp_path / "s1.mp4", color="0x113355", width=320, height=180, duration=1.5)
    src2 = _make_clip(tmp_path / "s2.mp4", color="0x552211", width=320, height=180, duration=1.5)
    ov = _make_clip(tmp_path / "motion.mp4", color="0x33aa77", width=96, height=54, duration=0.5, with_audio=False)
    ext_wav = write_test_voice_tone_wav(tmp_path / "narration.wav", duration_sec=1.0)

    edl = {
        "sources": {"live_a": src1.name, "live_b": src2.name},
        "grade": "subtle",
        "fps": 30,
        "width": 320,
        "height": 180,
        "ranges": [
            {"source": "live_a", "start": 0.0, "end": 1.0, "speed": 1.0},
            {"source": "live_b", "start": 0.2, "end": 1.2, "speed": 1.25, "grade": "auto"},
        ],
        "audio_align": {"file": ext_wav.name, "mode": "mix", "offset_sec": 0.2},
        "overlays": [{"file": ov.name, "start_in_output": 0.3, "duration": 0.5, "x": 16, "y": 16}],
    }
    edl_path = tmp_path / "edl.json"
    edl_path.write_text(json.dumps(edl), encoding="utf-8")

    out_mp4 = tmp_path / "final_edl.mp4"
    rep = render_edl(edl_path, out_mp4, loudnorm=True)
    assert out_mp4.exists()
    assert rep["segment_count"] == 2 and rep["overlay_count"] == 1
    assert abs(probe_clip_info(out_mp4).duration_sec - 1.8) < 0.25

    assert cli_main(["footage", "probe", "--input", str(out_mp4)]) == 0
    probe_json = json.loads(capsys.readouterr().out)
    assert probe_json["width"] == 320 and probe_json["height"] == 180

    cli_trim = tmp_path / "cli_trim.mp4"
    assert (
        cli_main(
            [
                "footage",
                "trim",
                "--input",
                str(src1),
                "--out",
                str(cli_trim),
                "--start",
                "0.1",
                "--end",
                "0.9",
                "--speed",
                "1.5",
                "--grade",
                "none",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert cli_trim.exists()


def test_concat_normalizes_mismatched_audio_rate_and_audit_diagnostics(tmp_path: Path) -> None:
    from agent_motion_video.audit import audit_video_file

    exe = imageio_ffmpeg.get_ffmpeg_exe()
    clip_48k = _make_clip(tmp_path / "c48.mp4", color="0x204060", width=320, height=180, duration=1.0)
    clip_44k = tmp_path / "c44.mp4"
    subprocess.run(
        [
            exe,
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=0x604020:s=320x180:r=30:d=1.0",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=520:sample_rate=44100:duration=1.0",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-shortest",
            str(clip_44k),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    info48 = probe_clip_info(clip_48k)
    info44 = probe_clip_info(clip_44k)
    assert info48.audio_sample_rate == 48000 and info44.audio_sample_rate == 44100

    joined = tmp_path / "joined_mixed_sr.mp4"
    res = concat_clips([clip_48k, clip_44k], joined)
    assert res["mode"] == "normalized_concat"
    assert probe_clip_info(joined).audio_sample_rate == 48000

    audit = audit_video_file(joined, sample_count=2, expected_width=320, expected_height=180)
    assert "audio_max_volume_db" in audit and audit["audio_max_volume_db"] is not None
    assert "audio_mean_volume_db" in audit and audit["audio_mean_volume_db"] is not None
    assert "black_intervals" in audit and isinstance(audit["black_intervals"], list)
