"""Tests for content-addressed incremental scene render cache (`scene_cache.py`)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

import pytest

from agent_motion_video.audit import audit_video_file
from agent_motion_video.cli import main as cli_main
from agent_motion_video.renderer import detect_browser_executable, render_project
from agent_motion_video.scene_cache import (
    SceneRenderCache,
    compute_scene_cache_key,
    default_scene_cache_dir,
    extract_scene_shots_scope,
)


def test_extract_scene_shots_scope_isolates_sibling_edits() -> None:
    js_v1 = """
    const ACCENT = "#58D8FF";
    window.shots = {
      intro({ ctx, width, height, t }) {
        ctx.fillStyle = ACCENT;
        ctx.fillRect(0, 0, width * t, height);
      },
      body({ ctx, width, height, t }) {
        ctx.fillStyle = "#111827";
        ctx.fillRect(10, 10, 80, 40); // brace in comment }
        const msg = "hello, {world}";
      },
      outro: ({ ctx, width, height }) => {
        ctx.fillStyle = "#0E6B47";
        ctx.fillRect(0, 0, width, height);
      },
    };
    """
    # Edit ONLY `body`
    js_v2 = js_v1.replace("ctx.fillRect(10, 10, 80, 40);", "ctx.fillRect(20, 20, 120, 60);")
    # Edit shared preamble `ACCENT`
    js_v3 = js_v1.replace('#58D8FF', '#F4C26B')

    intro_1, scoped_1 = extract_scene_shots_scope(js_v1, "intro")
    intro_2, scoped_2 = extract_scene_shots_scope(js_v2, "intro")
    intro_3, scoped_3 = extract_scene_shots_scope(js_v3, "intro")
    body_1, scoped_b1 = extract_scene_shots_scope(js_v1, "body")
    body_2, scoped_b2 = extract_scene_shots_scope(js_v2, "body")
    outro_1, scoped_o1 = extract_scene_shots_scope(js_v1, "outro")
    outro_2, scoped_o2 = extract_scene_shots_scope(js_v2, "outro")

    assert scoped_1 and scoped_2 and scoped_3 and scoped_b1 and scoped_b2 and scoped_o1 and scoped_o2
    assert intro_1 == intro_2  # editing body does NOT change intro's scope
    assert outro_1 == outro_2  # editing body does NOT change outro's scope
    assert body_1 != body_2    # editing body DOES change body's scope
    assert intro_1 != intro_3  # editing shared preamble invalidates intro too


def test_extract_scene_shots_scope_falls_back_on_cross_scene_reference() -> None:
    js = """
    window.shots = {
      base({ ctx }) { ctx.fillRect(0, 0, 10, 10); },
      derived(arg) { window.shots.base(arg); },
    };
    """
    _, scoped_base = extract_scene_shots_scope(js, "base")
    src_derived, scoped_derived = extract_scene_shots_scope(js, "derived")
    assert scoped_base is True
    assert scoped_derived is False
    assert src_derived == js


def test_scene_cache_store_lookup_and_clear(tmp_path: Path) -> None:
    cache = SceneRenderCache(tmp_path / "cache")
    fake_mp4 = tmp_path / "chunk.mp4"
    fake_mp4.write_bytes(b"\x00\x00\x00\x18ftypmp42cached-bytes")

    assert cache.lookup("intro", "a" * 64) is None
    stored = cache.store("intro", "a" * 64, fake_mp4, {"width": 1920, "height": 1080})
    assert stored.is_file()
    assert cache.lookup("intro", "a" * 64) == stored
    assert cache.lookup("intro", "b" * 64) is None

    info = cache.inspect()
    assert info["entries"] == 1
    assert info["total_bytes"] == len(fake_mp4.read_bytes())
    assert cache.clear() == 2  # .mp4 + .json
    assert cache.lookup("intro", "a" * 64) is None


def test_compute_scene_cache_key_changes_with_render_settings_and_assets(tmp_path: Path) -> None:
    proj = tmp_path / "proj"
    assert cli_main(["author", "--dir", str(proj), "--title", "Cache Keys"]) == 0
    m_path = proj / "manifest.json"
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    manifest["scenes"] = [
        {"key": "s1", "duration_sec": 1.0, "figure": "fig.svg"},
        {"key": "s2", "duration_sec": 1.0},
    ]
    (proj / "fig.svg").write_text("<svg width='10' height='10'/>", encoding="utf-8")
    (proj / "shots.js").write_text(
        """
        window.shots = {
          s1({ ctx, t }) { ctx.fillRect(0, 0, 100 * t, 50); },
          s2({ ctx, t }) { ctx.fillRect(0, 0, 50 * t, 50); },
        };
        """,
        encoding="utf-8",
    )
    m_path.write_text(json.dumps(manifest), encoding="utf-8")

    plan1 = {"scene_key": "s1", "n_frames": 30, "stage_sec": 1.0, "start_frame": 0, "cues": [(0.0, 1.0, "")]}
    plan2 = {"scene_key": "s2", "n_frames": 30, "stage_sec": 1.0, "start_frame": 30, "cues": [(0.0, 1.0, "")]}

    k1_a = compute_scene_cache_key(
        manifest=manifest,
        plan=plan1,
        studio_html=proj / "studio.html",
        project_dir=proj,
        width=1920,
        height=1080,
        fps=30,
        capture="png",
        supersample=1.0,
        crf=15,
        jpeg_quality=94,
        total_frames=60,
    )
    k2_a = compute_scene_cache_key(
        manifest=manifest,
        plan=plan2,
        studio_html=proj / "studio.html",
        project_dir=proj,
        width=1920,
        height=1080,
        fps=30,
        capture="png",
        supersample=1.0,
        crf=15,
        jpeg_quality=94,
        total_frames=60,
    )
    assert k1_a["scoped_shots"] is True
    assert k2_a["global_timeline_sensitive"] is False

    # Changing s1's asset invalidates s1 ONLY, not s2
    (proj / "fig.svg").write_text("<svg width='20' height='20'/>", encoding="utf-8")
    k1_b = compute_scene_cache_key(
        manifest=manifest,
        plan=plan1,
        studio_html=proj / "studio.html",
        project_dir=proj,
        width=1920,
        height=1080,
        fps=30,
        capture="png",
        supersample=1.0,
        crf=15,
        jpeg_quality=94,
        total_frames=60,
    )
    k2_b = compute_scene_cache_key(
        manifest=manifest,
        plan=plan2,
        studio_html=proj / "studio.html",
        project_dir=proj,
        width=1920,
        height=1080,
        fps=30,
        capture="png",
        supersample=1.0,
        crf=15,
        jpeg_quality=94,
        total_frames=60,
    )
    assert k1_a["digest"] != k1_b["digest"]
    assert k2_a["digest"] == k2_b["digest"]

    # Changing dimensions (e.g. 9:16 reframe) changes digest cleanly
    k2_vert = compute_scene_cache_key(
        manifest=manifest,
        plan=plan2,
        studio_html=proj / "studio.html",
        project_dir=proj,
        width=1080,
        height=1920,
        fps=30,
        capture="png",
        supersample=1.0,
        crf=15,
        jpeg_quality=94,
        total_frames=60,
    )
    assert k2_vert["digest"] != k2_a["digest"]
    assert default_scene_cache_dir(proj) == (proj / ".amv_cache" / "scenes").resolve()


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_incremental_render_cache_reuses_clean_scenes_on_single_scene_edit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    proj = tmp_path / "cached_film"
    assert cli_main(["author", "--dir", str(proj), "--title", "Incremental Cache"]) == 0
    capsys.readouterr()

    m_path = proj / "manifest.json"
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    manifest.update(
        width=320,
        height=180,
        fps=10,
        scenes=[
            {"key": "intro", "duration_sec": 0.6},
            {"key": "middle", "duration_sec": 0.6},
            {"key": "outro", "duration_sec": 0.6},
        ],
    )
    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    shots_v1 = """
    window.shots = {
      intro({ ctx, width, height, t }) {
        ctx.fillStyle = "#101820";
        ctx.fillRect(0, 0, width, height);
        ctx.fillStyle = "#58D8FF";
        ctx.fillRect(10 + t * 80, 40, 60, 60);
      },
      middle({ ctx, width, height, t }) {
        ctx.fillStyle = "#16202A";
        ctx.fillRect(0, 0, width, height);
        ctx.fillStyle = "#3FD394";
        ctx.fillRect(20 + t * 90, 50, 70, 50);
      },
      outro({ ctx, width, height, t }) {
        ctx.fillStyle = "#1C1917";
        ctx.fillRect(0, 0, width, height);
        ctx.fillStyle = "#F4C26B";
        ctx.fillRect(30 + t * 70, 60, 80, 40);
      },
    };
    """
    (proj / "shots.js").write_text(shots_v1, encoding="utf-8")
    cache_dir = tmp_path / "custom_scene_cache"

    # Run 1: cold cache -> 0 hits, 3 misses
    out1 = tmp_path / "run1.mp4"
    res1 = render_project(m_path, out1, tts_mode="silent", cache_dir=cache_dir, use_cache=True)
    assert res1["scene_cache"]["enabled"] is True
    assert res1["scene_cache"]["hits"] == 0
    assert res1["scene_cache"]["misses"] == 3
    assert res1["scene_cache"]["miss_scenes"] == ["intro", "middle", "outro"]
    assert res1["scene_cache"]["saved_frames"] == 0
    assert audit_video_file(out1, sample_count=2, expected_width=320, expected_height=180)["passed"]

    # Run 2: tweak ONLY `middle` in shots.js -> intro & outro MUST hit cache, only middle renders!
    shots_v2 = shots_v1.replace("#3FD394", "#FF6B6B")
    (proj / "shots.js").write_text(shots_v2, encoding="utf-8")

    out2 = tmp_path / "run2.mp4"
    from agent_motion_video import renderer as renderer_mod

    with mock.patch.object(
        renderer_mod, "_render_stage_chunk_worker", wraps=renderer_mod._render_stage_chunk_worker
    ) as spy_worker:
        res2 = render_project(m_path, out2, tts_mode="silent", cache_dir=cache_dir, use_cache=True)
        assert spy_worker.call_count == 1  # ONLY dirty scene `middle` launched Chromium!

    assert res2["scene_cache"]["hits"] == 2
    assert res2["scene_cache"]["misses"] == 1
    assert res2["scene_cache"]["hit_scenes"] == ["intro", "outro"]
    assert res2["scene_cache"]["miss_scenes"] == ["middle"]
    assert res2["scene_cache"]["saved_frames"] == 12
    assert res2["scene_cache"]["rendered_frames"] == 6
    assert res2["scene_cache"]["hit_rate"] == pytest.approx(2 / 3, abs=1e-3)
    aud2 = audit_video_file(out2, sample_count=2, expected_width=320, expected_height=180)
    assert aud2["passed"] is True
    assert abs(aud2["duration_sec"] - 1.8) <= 0.15

    # Run 3: --no-cache forces full re-render (0 hits, 3 misses)
    out3 = tmp_path / "run3.mp4"
    assert (
        cli_main(
            [
                "render",
                "--manifest",
                str(m_path),
                "--out",
                str(out3),
                "--tts-mode",
                "silent",
                "--cache-dir",
                str(cache_dir),
                "--no-cache",
            ]
        )
        == 0
    )
    res3 = json.loads(capsys.readouterr().out)
    assert res3["scene_cache"]["enabled"] is False
    assert res3["scene_cache"]["hits"] == 0
    assert res3["scene_cache"]["misses"] == 3
