"""Tests for full-bleed `--profile launch` mode, 4 cinema operators, and cross-scene transitions."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from agent_motion_video.audit import (
    audit_html_anti_slop,
    audit_html_layout_headless,
    audit_video_file,
    render_styleframes,
)
from agent_motion_video.authoring import scaffold_studio, validate_studio
from agent_motion_video.cli import main as cli_main
from agent_motion_video.renderer import detect_browser_executable, render_project

EXAMPLE_LAUNCH_DIR = Path(__file__).parents[1] / "examples" / "launch"


def test_launch_scaffold_and_validation(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    proj = tmp_path / "my_launch"
    assert cli_main(["author", "--profile", "launch", "--dir", str(proj), "--title", "Launch Demo"]) == 0
    capsys.readouterr()

    manifest = json.loads((proj / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["profile"] == "launch"
    assert manifest["sync_mode"] == "paragraph"
    assert (manifest["width"], manifest["height"]) == (1920, 1080)
    assert (proj / "launch.js").is_file()
    assert "launch.js" in (proj / "studio.html").read_text(encoding="utf-8")
    assert audit_html_anti_slop(proj / "studio.html")["passed"] is True

    # Invalid layout rejected in launch profile
    manifest["scenes"] = [
        {"key": "bad", "layout": "split_24_66_old", "clauses": [{"tts": "hi", "sub": "hi"}]}
    ]
    with pytest.raises(ValueError, match="unsupported launch layout"):
        validate_studio(manifest)


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_example_launch_styleframes_and_layout_motion_audit(tmp_path: Path) -> None:
    proj = tmp_path / "ex_launch"
    scaffold_studio(proj, "Example Launch", "16:9", profile="launch")
    for name in ("manifest.json", "board_before.svg", "board_after.svg", "shots.js"):
        shutil.copy2(EXAMPLE_LAUNCH_DIR / name, proj / name)

    manifest_path = proj / "manifest.json"
    validate_studio(json.loads(manifest_path.read_text(encoding="utf-8")))

    audit = audit_html_layout_headless(
        proj / "studio.html", manifest_path, check_motion=True, min_motion_ratio=0.015
    )
    assert audit["passed"] is True, audit
    assert audit["js_errors"] == []
    assert audit["layout_issue_count"] == 0
    assert len(audit["scene_motion"]) == 4

    sf = render_styleframes(manifest_path, tmp_path / "launch_sf.jpg", samples_per_scene=2)
    assert sf["passed"] is True and sf["frame_count"] == 8
    assert Path(sf["styleframes"]).stat().st_size > 20_000


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_cross_scene_transitions_preserve_exact_duration(tmp_path: Path) -> None:
    proj = tmp_path / "tr_proj"
    scaffold_studio(proj, "Transition Test", "16:9", profile="launch")
    manifest_path = proj / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.update(width=480, height=270, fps=15)
    manifest["bgm"]["enabled"] = False
    manifest["scenes"] = [
        {
            "key": "s_kpi",
            "layout": "hero_kpi",
            "theme": "obsidian_gold",
            "kpi": "0 DRC",
            "duration_sec": 1.2,
            "clauses": [{"tts": "一", "sub": "黑金 *开场*"}],
        },
        {
            "key": "s_wipe",
            "layout": "split_wipe",
            "transition": {"type": "crossfade", "duration_sec": 0.3},
            "duration_sec": 1.2,
            "clauses": [{"tts": "二", "sub": "对比 *滑窗*"}],
        },
        {
            "key": "s_pan",
            "layout": "full_bleed",
            "transition": {"type": "wipe", "direction": "left", "duration_sec": 0.3},
            "duration_sec": 1.2,
            "clauses": [{"tts": "三", "sub": "满屏 *擦除*"}],
        },
        {
            "key": "s_white",
            "layout": "hero_kpi",
            "theme": "apple_white",
            "kpi": "60 FPS",
            "transition": {"type": "zoom_through", "duration_sec": 0.3},
            "duration_sec": 1.2,
            "clauses": [{"tts": "四", "sub": "纯白 *收官*"}],
        },
    ]
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    out_mp4 = tmp_path / "transitions.mp4"
    res = render_project(manifest_path, out_mp4, tts_mode="silent", capture="png")
    audit = audit_video_file(out_mp4, sample_count=4, expected_width=480, expected_height=270)
    assert audit["passed"] is True, audit
    assert abs(audit["duration_sec"] - res["duration_sec"]) <= 0.12
    if audit["av_sync_diff_sec"] is not None:
        assert audit["av_sync_diff_sec"] <= 0.12
