"""Unit & integration tests for native real-video tracks (`video_track.py`)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import pytest

from agent_motion_video.audit import audit_video_file
from agent_motion_video.authoring import scaffold_studio
from agent_motion_video.footage import probe_clip_info
from agent_motion_video.renderer import detect_browser_executable, render_project
from agent_motion_video.video_track import (
    extract_video_preview_frames,
    parse_transition_spec,
    parse_video_spec,
    prepare_video_base_chunk,
    resolve_video_path,
    xfade_filter_name,
)


def _make_color_clip(
    path: Path,
    *,
    color: str = "0x18c47a",
    width: int = 320,
    height: int = 180,
    fps: int = 30,
    duration: float = 1.5,
    with_audio: bool = True,
) -> Path:
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        exe,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"color=c={color}:s={width}x{height}:r={fps}:d={duration}",
    ]
    if with_audio:
        cmd.extend(["-f", "lavfi", "-i", f"sine=frequency=520:sample_rate=48000:duration={duration},volume=2.0"])
    cmd.extend(["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"])
    if with_audio:
        cmd.extend(["-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest"])
    cmd.append(str(path))
    subprocess.run(cmd, check=True)
    return path


def _sample_rgb(video: Path, ts: float, x: int, y: int) -> tuple[int, int, int]:
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run(
        [
            exe,
            "-v",
            "error",
            "-ss",
            f"{ts:.3f}",
            "-i",
            str(video),
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    info = probe_clip_info(video)
    arr = np.frombuffer(proc.stdout, dtype=np.uint8).reshape((info.height, info.width, 3))
    r, g, b = arr[y, x]
    return int(r), int(g), int(b)


def test_parse_video_and_transition_specs(tmp_path: Path) -> None:
    s = parse_video_spec("clips/demo.mp4", "intro")
    assert s.file == "clips/demo.mp4" and s.speed == 1.0 and s.fit == "cover" and s.audio_gain == 0.0

    d = parse_video_spec(
        {
            "file": "clips/run.mp4",
            "trim": [1.5, 9.0],
            "speed": 2.5,
            "fit": "contain",
            "crop": [10, 20, 640, 360],
            "loop": True,
            "audio_gain": 0.4,
        },
        "demo",
    )
    assert d.trim_start == 1.5 and d.trim_end == 9.0
    assert d.speed == 2.5 and d.fit == "contain" and d.crop == (10, 20, 640, 360)
    assert d.loop is True and d.audio_gain == 0.4

    with pytest.raises(ValueError, match="trim"):
        parse_video_spec({"file": "a.mp4", "trim": [5.0, 2.0]})
    with pytest.raises(ValueError, match="speed"):
        parse_video_spec({"file": "a.mp4", "speed": 12.0})
    with pytest.raises(ValueError, match="fit"):
        parse_video_spec({"file": "a.mp4", "fit": "stretch"})
    with pytest.raises(ValueError, match="crop"):
        parse_video_spec({"file": "a.mp4", "crop": [0, 0, -10, 50]})
    with pytest.raises(ValueError, match="audio_gain"):
        parse_video_spec({"file": "a.mp4", "audio_gain": -0.5})
    with pytest.raises(ValueError, match="loop"):
        parse_video_spec({"file": "a.mp4", "loop": "yes"})

    # Path traversal and absolute path rejection
    clip = tmp_path / "ok.mp4"
    clip.write_bytes(b"placeholder")
    assert resolve_video_path(tmp_path, "ok.mp4") == clip.resolve()
    with pytest.raises(ValueError, match="relative"):
        resolve_video_path(tmp_path, str(clip.resolve()))
    with pytest.raises(ValueError, match="escapes"):
        resolve_video_path(tmp_path, "../outside.mp4")

    # Transitions
    assert parse_transition_spec(None).kind == "cut"
    assert xfade_filter_name(parse_transition_spec("crossfade")) == "fade"
    assert xfade_filter_name(parse_transition_spec("zoom_through")) == "zoomin"
    assert xfade_filter_name(parse_transition_spec({"type": "wipe", "direction": "right", "duration_sec": 0.4})) == "wiperight"
    with pytest.raises(ValueError, match="duration_sec"):
        parse_transition_spec({"type": "crossfade", "duration_sec": 3.0})
    with pytest.raises(ValueError, match="direction"):
        parse_transition_spec({"type": "wipe", "direction": "diagonal"})


def test_prepare_video_base_chunk_trim_speed_crop_fit_and_loop(tmp_path: Path) -> None:
    _make_color_clip(tmp_path / "src.mp4", color="0x2277cc", width=320, height=180, duration=2.0)

    # 2.0x speed + trim + crop + cover -> exact 30 frames (1.0s at 30fps)
    out_cover = tmp_path / "cover.mp4"
    spec_cover = parse_video_spec(
        {"file": "src.mp4", "trim": [0.2, 1.8], "speed": 2.0, "fit": "cover", "crop": [16, 10, 240, 160]}
    )
    prepare_video_base_chunk(tmp_path, spec_cover, out_cover, width=320, height=180, fps=30, n_frames=30)
    info = probe_clip_info(out_cover)
    assert info.width == 320 and info.height == 180 and info.has_audio is False
    assert abs(info.duration_sec - 1.0) < 0.08

    # contain letterbox + loop with trim
    out_contain = tmp_path / "contain.mp4"
    spec_loop = parse_video_spec(
        {"file": "src.mp4", "trim": [0.1, 0.7], "speed": 1.0, "fit": "contain", "loop": True}
    )
    prepare_video_base_chunk(tmp_path, spec_loop, out_contain, width=320, height=320, fps=30, n_frames=45)
    info_l = probe_clip_info(out_contain)
    assert info_l.width == 320 and info_l.height == 320
    assert abs(info_l.duration_sec - 1.5) < 0.10
    # Top letterbox bar should be near black, center blue
    top_rgb = _sample_rgb(out_contain, 0.5, 160, 10)
    mid_rgb = _sample_rgb(out_contain, 0.5, 160, 160)
    assert max(top_rgb) < 20
    assert mid_rgb[2] > 140

    # Preview frames extracted as JPEG data URIs
    uris = extract_video_preview_frames(tmp_path, spec_cover, count=3, max_width=240)
    assert len(uris) == 3 and all(u.startswith("data:image/jpeg;base64,") for u in uris)


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_render_project_native_video_alpha_overlay_and_audio_gain(tmp_path: Path) -> None:
    proj = tmp_path / "vid_proj"
    scaffold_studio(proj, "Video Overlay Test", "16:9", profile="launch")
    _make_color_clip(proj / "bg_green.mp4", color="0x00b060", width=640, height=360, duration=2.0, with_audio=True)

    manifest_path = proj / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.update(width=640, height=360, fps=15)
    manifest["bgm"]["enabled"] = False
    manifest["scenes"] = [
        {
            "key": "hero_vid",
            "layout": "full_bleed",
            "vignette": 0.0,
            "video": {"file": "bg_green.mp4", "fit": "cover", "speed": 1.0, "audio_gain": 0.45},
            "badge": "LIVE 60FPS",
            "callouts": [
                {"x": 0.52, "y": 0.36, "text": "HOTSPOT", "target": [0.30, 0.50], "color": "#FF4D4F"}
            ],
            "clauses": [{"tts": "演示", "sub": "实机 *叠加* 测试"}],
        }
    ]
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    out_mp4 = tmp_path / "mixed.mp4"
    dry_mp4 = tmp_path / "dry.mp4"
    res = render_project(manifest_path, out_mp4, tts_mode="silent", voice_only_out=dry_mp4, capture="png")
    assert res["width"] == 640 and res["height"] == 360

    # Background green pixel must shine cleanly through the transparent Chromium overlay!
    r, g, b = _sample_rgb(out_mp4, 0.5, 40, 200)
    assert g > 130 and r < 50, f"Expected green video background through alpha overlay, got RGB={(r, g, b)}"

    # Full mix includes clip audio (audible), while dry voice stem remains silent.
    mix_audit = audit_video_file(out_mp4, sample_count=2, expected_width=640, expected_height=360)
    dry_audit = audit_video_file(dry_mp4, sample_count=2, expected_width=640, expected_height=360)
    assert mix_audit["audio_max_volume_db"] is not None and mix_audit["audio_max_volume_db"] > -30.0
    assert dry_audit["audio_max_volume_db"] is not None and dry_audit["audio_max_volume_db"] < -60.0
