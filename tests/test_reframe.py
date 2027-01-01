"""Tests for multi-aspect auto-reframe & platform export profiles (`reframe.py` / `amv reframe`)."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from agent_motion_video.audit import audit_video_file
from agent_motion_video.cli import main as cli_main
from agent_motion_video.reframe import (
    PLATFORM_PROFILES,
    build_reframed_manifest,
    list_platform_profiles,
    parse_profile_list,
    reframe_project,
    resolve_platform_profile,
)
from agent_motion_video.renderer import detect_browser_executable


def _png_dimensions(path: Path) -> tuple[int, int]:
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    w, h = struct.unpack(">II", raw[16:24])
    return w, h


def test_platform_profiles_aliases_and_reframed_manifest_geometry() -> None:
    profiles = list_platform_profiles()
    names = {p["name"] for p in profiles}
    assert {"bilibili_16x9", "douyin_9x16", "square_1x1", "cover_3x4", "cover_4x3", "cover_16x9"} == names

    assert resolve_platform_profile("16:9").name == "bilibili_16x9"
    assert resolve_platform_profile("9:16").name == "douyin_9x16"
    assert resolve_platform_profile("shorts_9x16").name == "douyin_9x16"
    assert resolve_platform_profile("3:4").name == "cover_3x4"
    assert resolve_platform_profile("4:3").name == "cover_4x3"

    parsed = parse_profile_list("16:9,9:16,douyin_9x16,3:4")
    assert [p.name for p in parsed] == ["bilibili_16x9", "douyin_9x16", "cover_3x4"]

    with pytest.raises(ValueError, match="Unknown reframe profile"):
        resolve_platform_profile("unknown_21x9")

    base_manifest = {
        "format": "amv-studio-1",
        "profile": "open",
        "sync_mode": "timeline",
        "title": "Responsive Demo",
        "width": 1920,
        "height": 1080,
        "fps": 30,
        "subtitle": {"enabled": True, "theme": "dark", "style": "sans", "bottom": "5.2%"},
        "scenes": [{"key": "hero", "duration_sec": 2.0}],
    }
    vert = build_reframed_manifest(base_manifest, "douyin_9x16", safe_zone_overlay=True)
    # Source manifest untouched
    assert base_manifest["width"] == 1920 and base_manifest["height"] == 1080
    assert vert["width"] == 1080 and vert["height"] == 1920
    assert vert["aspect"] == "9:16"
    assert vert["subtitle"]["bottom"] == "20.5%"
    assert vert["subtitle"]["right"] == "16%"
    assert vert["reframe"]["safe_zone_overlay"] is True
    assert vert["reframe"]["safe_zone"]["safe_width"] == 1080 - int(round(0.06 * 1080)) - int(round(0.16 * 1080))

    cover = build_reframed_manifest(base_manifest, "cover_3x4")
    assert cover["width"] == 1200 and cover["height"] == 1600
    assert cover["subtitle"] is False


def test_reframe_cli_list_profiles_and_plan_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli_main(["reframe", "--list-profiles"]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert len(listed["profiles"]) == len(PLATFORM_PROFILES)

    proj = tmp_path / "src_film"
    assert cli_main(["author", "--dir", str(proj), "--title", "Plan Reframe"]) == 0
    capsys.readouterr()

    m_path = proj / "manifest.json"
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    manifest["scenes"] = [
        {"key": "intro", "duration_sec": 1.0},
        {"key": "hero", "duration_sec": 1.5, "cover": True},
    ]
    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    out_dir = tmp_path / "reframe_plan"
    assert (
        cli_main(
            [
                "reframe",
                "--manifest",
                str(m_path),
                "--out-dir",
                str(out_dir),
                "--profiles",
                "16:9,9:16,3:4,4:3",
                "--plan-only",
                "--emit-manifests",
                "--safe-zone-overlay",
            ]
        )
        == 0
    )
    plan = json.loads(capsys.readouterr().out)
    assert plan["plan_only"] is True
    assert plan["cover_scene"] == "hero"
    assert plan["profiles"] == ["bilibili_16x9", "douyin_9x16", "cover_3x4", "cover_4x3"]
    assert len(plan["outputs"]) == 4
    # Standalone reframed manifests emitted into out_dir, source project untouched
    assert (out_dir / "manifest_douyin_9x16.json").is_file()
    assert (out_dir / "manifest_cover_3x4.json").is_file()
    assert {p.name for p in proj.iterdir()} == {"manifest.json", "studio.html", "amv_3d.js", "shots.js"}


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_reframe_end_to_end_multi_aspect_video_and_cover_stills(tmp_path: Path) -> None:
    proj = tmp_path / "reframe_e2e"
    assert cli_main(["author", "--dir", str(proj), "--title", "Multi-Aspect E2E"]) == 0

    m_path = proj / "manifest.json"
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    manifest.update(
        fps=10,
        scenes=[
            {"key": "hero", "clauses": [{"tts": "", "sub": "跨平台 *自适应*", "duration_sec": 0.6}]},
        ],
    )
    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "shots.js").write_text(
        """
        window.shots = {
          hero({ ctx, width, height, t, reframe }) {
            ctx.fillStyle = "#0F1722";
            ctx.fillRect(0, 0, width, height);
            const sz = reframe && reframe.safe_zone;
            const x0 = sz ? sz.safe_x[0] : width * 0.1;
            const y0 = sz ? sz.safe_y[0] : height * 0.1;
            const sw = sz ? sz.safe_width : width * 0.8;
            const sh = sz ? sz.safe_height : height * 0.8;
            ctx.fillStyle = "#3FD394";
            ctx.fillRect(x0 + sw * 0.1 * t, y0 + sh * 0.2, sw * 0.6, sh * 0.3);
          },
        };
        """,
        encoding="utf-8",
    )

    out_dir = tmp_path / "exports"
    res = reframe_project(
        m_path,
        out_dir,
        profiles="16:9,9:16,3:4,4:3",
        safe_zone_overlay=True,
        scale_override=0.25,  # fast 480x270, 270x480, 300x400, 400x300 verification
        tts_mode="silent",
        cache_dir=tmp_path / "reframe_cache",
    )
    by_prof = {item["profile"]: item for item in res["outputs"]}
    assert set(by_prof) == {"bilibili_16x9", "douyin_9x16", "cover_3x4", "cover_4x3"}

    # Verify landscape 16:9 video
    v16 = Path(by_prof["bilibili_16x9"]["path"])
    assert v16.is_file()
    assert audit_video_file(v16, sample_count=2, expected_width=480, expected_height=270)["passed"]

    # Verify vertical 9:16 Douyin video
    v9 = Path(by_prof["douyin_9x16"]["path"])
    assert v9.is_file()
    assert audit_video_file(v9, sample_count=2, expected_width=270, expected_height=480)["passed"]

    # Verify 3:4 & 4:3 cover stills exact dimensions
    c34 = Path(by_prof["cover_3x4"]["path"])
    c43 = Path(by_prof["cover_4x3"]["path"])
    assert c34.is_file() and _png_dimensions(c34) == (300, 400)
    assert c43.is_file() and _png_dimensions(c43) == (400, 300)

    # Verify original manifest was never modified on disk
    disk_manifest = json.loads(m_path.read_text(encoding="utf-8"))
    assert disk_manifest["width"] == 1920 and disk_manifest["height"] == 1080
