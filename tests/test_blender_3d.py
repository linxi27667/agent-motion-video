"""Tests for optional Blender 3D studio render bridge (`blender_3d.py`)."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from agent_motion_video.blender_3d import (
    SUPPORTED_CAMERA_PRESETS,
    SUPPORTED_MATERIAL_PRESETS,
    SUPPORTED_RENDER_ENGINES,
    detect_blender,
    generate_studio_bpy_script,
    render_3d_studio,
)
from agent_motion_video.cli import main as cli_main
from agent_motion_video.footage import probe_clip_info
from agent_motion_video.renderer import detect_browser_executable

_CUBE_OBJ = """\
v -1 -1 -1
v  1 -1 -1
v  1  1 -1
v -1  1 -1
v -1 -1  1
v  1 -1  1
v  1  1  1
v -1  1  1
f 1 2 3 4
f 5 6 7 8
f 1 2 6 5
f 2 3 7 6
f 3 4 8 7
f 4 1 5 8
"""


def test_generate_studio_bpy_script_ast_valid_all_presets(tmp_path: Path) -> None:
    model = tmp_path / "board.glb"
    frames = tmp_path / "frames"
    for cam in SUPPORTED_CAMERA_PRESETS:
        for mat in SUPPORTED_MATERIAL_PRESETS:
            for eng in SUPPORTED_RENDER_ENGINES:
                script = generate_studio_bpy_script(
                    model, frames, camera=cam, material=mat, engine=eng, duration_sec=2.0, fps=30
                )
                ast.parse(script)
                assert cam in script
                assert eng in script
                assert "N_FRAMES = 60" in script

    with pytest.raises(ValueError, match="camera"):
        generate_studio_bpy_script(model, frames, camera="drone_invalid")
    with pytest.raises(ValueError, match="material"):
        generate_studio_bpy_script(model, frames, material="plastic_invalid")


def test_cli_render_3d_dry_run_and_missing_blender(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from agent_motion_video import blender_3d

    model = tmp_path / "cube.obj"
    model.write_text(_CUBE_OBJ, encoding="utf-8")
    out_mp4 = tmp_path / "orbit.mp4"
    script_out = tmp_path / "studio.py"

    assert (
        cli_main(
            [
                "render-3d",
                "--model",
                str(model),
                "--out",
                str(out_mp4),
                "--camera",
                "macro_sweep",
                "--material",
                "pcb_dark_gold",
                "--duration",
                "3",
                "--fps",
                "30",
                "--script-out",
                str(script_out),
                "--dry-run",
            ]
        )
        == 0
    )
    dry = json.loads(capsys.readouterr().out)
    assert dry["status"] == "dry_run"
    assert dry["frames"] == 90
    assert dry["manifest_snippet"]["video"]["file"] == "orbit.mp4"
    assert script_out.is_file()
    ast.parse(script_out.read_text(encoding="utf-8"))

    # Simulate missing Blender and verify clean exit code 2 + install hint
    missing = blender_3d.BlenderProbeResult(available=False, install_hint="install blender")
    monkeypatch.setattr(blender_3d, "detect_blender", lambda explicit_exe=None: missing)
    rc = cli_main(["render-3d", "--model", str(model), "--out", str(out_mp4)])
    assert rc == 2
    miss = json.loads(capsys.readouterr().out)
    assert miss["status"] == "blender_missing"
    assert "install_hint" in miss and "fallback_hint" in miss

    # Non-existent explicit exe still returns clean unavailable result
    assert detect_blender(str(tmp_path / "no_such_blender.exe")).available is False or detect_blender().available


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_render_3d_webgl_fallback_emits_mp4(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from agent_motion_video import blender_3d

    model = tmp_path / "cube.obj"
    model.write_text(_CUBE_OBJ, encoding="utf-8")
    out_mp4 = tmp_path / "fallback_orbit.mp4"
    missing = blender_3d.BlenderProbeResult(available=False, install_hint="install blender")
    monkeypatch.setattr(blender_3d, "detect_blender", lambda explicit_exe=None: missing)

    res = render_3d_studio(
        model,
        out_mp4,
        camera="turntable",
        width=480,
        height=270,
        fps=10,
        duration_sec=1.0,
        fallback_webgl=True,
    )
    assert res["status"] == "webgl_fallback"
    assert out_mp4.is_file() and out_mp4.stat().st_size > 1000
    info = probe_clip_info(out_mp4)
    assert info.width == 480 and info.height == 270
