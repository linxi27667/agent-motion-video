from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent_motion_video.audit import (
    audit_html_anti_slop,
    audit_html_layout_headless,
    audit_video_file,
    render_styleframes,
)
from agent_motion_video.authoring import SUPPORTED_LOOKS, scaffold_studio, validate_studio
from agent_motion_video.cli import main as cli_main
from agent_motion_video.renderer import detect_browser_executable
from agent_motion_video.templates import build_default_manifest


def test_studio_scaffold_preserves_existing_shots_and_rejects_duplicate_keys(tmp_path: Path) -> None:
    shots = tmp_path / "shots.js"
    shots.write_text("// original work", encoding="utf-8")
    with pytest.raises(FileExistsError):
        scaffold_studio(tmp_path, "Untouched", "9:16")
    assert shots.read_text(encoding="utf-8") == "// original work"
    assert {path.name for path in tmp_path.iterdir()} == {"shots.js"}

    project = tmp_path / "original"
    scaffold_studio(project, "New film", "9:16")
    manifest = json.loads((project / "manifest.json").read_text(encoding="utf-8"))
    assert (manifest["width"], manifest["height"]) == (1080, 1920)
    legacy_demo = build_default_manifest()
    assert manifest["tts"] == legacy_demo["tts"]
    assert manifest["bgm"] == legacy_demo["bgm"]
    assert manifest["render"]["speed"] == legacy_demo["render"]["speed"]
    with pytest.raises(ValueError, match="at least one scene"):
        validate_studio(manifest)

    scene = {"key": "opening", "clauses": [{"tts": "First line", "sub": "First line"}]}
    manifest["scenes"] = [scene]
    validate_studio(manifest)
    manifest["scenes"].append(scene)
    with pytest.raises(ValueError, match="Duplicate scene key: opening"):
        validate_studio(manifest)


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_studio_audit_checks_matching_shots_and_subtitle_length(tmp_path: Path) -> None:
    scaffold_studio(tmp_path, "New film", "9:16")
    manifest_path = tmp_path / "manifest.json"
    studio_path = tmp_path / "studio.html"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["scenes"] = [{"key": "opening", "clauses": [{"tts": "Hello", "sub": "一" * 120}]}]
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")

    missing = audit_html_layout_headless(studio_path, manifest_path)
    assert not missing["passed"]
    assert any("Missing shot for scene: opening" in error for error in missing["js_errors"])

    (tmp_path / "shots.js").write_text(
        """
        window.prepareStudio = async () => { window.ready = true; };
        window.shots = { opening({ctx, width, height}) {
          if (!window.ready) throw new Error("Studio not prepared");
          ctx.fillRect(0, 0, width, height);
        }};
        """,
        encoding="utf-8",
    )
    overflow = audit_html_layout_headless(studio_path, manifest_path)
    assert not overflow["js_errors"]
    assert any(issue["kind"] == "subtitle_exceeds_two_lines" for issue in overflow["layout_issues"])

    manifest["scenes"][0]["clauses"][0]["sub"] = "你好"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    assert audit_html_layout_headless(studio_path, manifest_path)["passed"]

    (tmp_path / "shots.js").write_text(
        """
        window.shots = { opening({ctx}) {
          ctx.translate(497, 1640);
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.font = "62px sans-serif";
          ctx.fillText("Canvas caption", 0, 0);
          ctx.fillText("Outside", -610, -1100);
        }};
        """,
        encoding="utf-8",
    )
    collisions = audit_html_layout_headless(studio_path, manifest_path)
    assert not collisions["passed"]
    kinds = {issue["kind"] for issue in collisions["layout_issues"]}
    assert {"canvas_text_over_subtitle", "canvas_text_out_of_frame"} <= kinds


def test_studio_look_presets_and_validation(tmp_path: Path) -> None:
    assert {"none", "studio_dark", "editorial_paper", "optical_macro", "ink_gold"} == set(SUPPORTED_LOOKS)
    proj = tmp_path / "look_film"
    info = scaffold_studio(proj, "Look Dev Film", "16:9", look="optical_macro")
    assert info["look"] == "optical_macro"
    assert (proj / "amv_craft.js").is_file()
    assert audit_html_anti_slop(proj / "studio.html")["passed"] is True

    manifest = json.loads((proj / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["look"] == "optical_macro"
    assert manifest["render"]["speed"] == pytest.approx(1.05)
    assert manifest["bgm"]["mode"] == "bundled"

    manifest["scenes"] = [{"key": "hero", "look": "ink_gold", "clauses": [{"tts": "好", "sub": "好"}]}]
    validate_studio(manifest)

    manifest["scenes"][0]["look"] = "unknown_look_xyz"
    with pytest.raises(ValueError, match="unsupported scene look"):
        validate_studio(manifest)

    with pytest.raises(ValueError, match="Unsupported look"):
        scaffold_studio(tmp_path / "bad_look", "Bad", "16:9", look="neon_slop")


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_studio_webgl2_lookdev_motion_blur_and_styleframes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    proj = tmp_path / "craft_cinema"
    assert (
        cli_main(
            [
                "author",
                "--dir",
                str(proj),
                "--title",
                "WebGL2 Craft Cinema",
                "--aspect",
                "16:9",
                "--look",
                "optical_macro",
            ]
        )
        == 0
    )
    capsys.readouterr()

    manifest_path = proj / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["fps"] = 10
    manifest["render"]["motion_blur_samples"] = 3
    manifest["render"]["supersample"] = 1.0
    manifest["scenes"] = [
        {
            "key": "steam_optics",
            "clauses": [
                {"tts": "热蒸汽遇冷镜面凝成水珠。", "sub": "热蒸汽遇冷镜面凝成水珠"},
            ],
        },
        {
            "key": "ink_ending",
            "look": "ink_gold",
            "clauses": [
                {"tts": "落墨成圆，光影定格。", "sub": "落墨成圆，光影定格"},
            ],
        },
    ]
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    (proj / "shots.js").write_text(
        """
        window.shots = {
          steam_optics({ ctx, shader, craft, width, height, t }) {
            // Pure WebGL2 volumetric shader backdrop (animates across t)
            shader.preset("volumetric_fog", {
              u_time: 1.0 + t * 5.0,
              u_density: 0.95,
              u_lightPos: [0.35 + 0.35 * t, 0.78],
            });
            // Optical 2D craft overlay: caustic droplet + glowing beam + editorial headline
            craft.type.headline(ctx, {
              eyebrow: "OPTICS LAB",
              title: "冷镜凝露",
              x: 110,
              y: 120,
              reveal: 0.4 + 0.6 * t,
            });
            craft.fx.lightBeam(ctx, 320, 420, 960 + 280 * t, 640, { progress: 0.4 + 0.6 * t, pulse: t });
            craft.fx.droplet(ctx, 960 + 180 * t, 540, 48, 42);
          },
          ink_ending({ ctx, shader, craft, width, height, t }) {
            shader.preset("ink_wash", { u_time: t * 2.0, u_spread: 0.25 + 0.45 * t });
            const pts = [];
            for (let i = 0; i < 42; i++) {
              const a = -Math.PI * 0.6 + (i / 41) * Math.PI * 1.85;
              pts.push([width * 0.5 + Math.cos(a) * 230, height * 0.46 + Math.sin(a) * 210]);
            }
            craft.fx.inkStroke(ctx, pts, { maxWidth: 42, goldAccent: "#C29434", progress: 0.3 + 0.7 * t });
          },
        };
        """,
        encoding="utf-8",
    )

    # 1. Headless audit must pass WebGL2+2D motion check with 0 JS/layout errors
    audit_res = audit_html_layout_headless(
        proj / "studio.html",
        manifest_path,
        check_motion=True,
        min_motion_ratio=0.015,
    )
    assert audit_res["passed"] is True, audit_res
    assert len(audit_res["scene_motion"]) == 2
    assert all(m["active_pixel_ratio"] >= 0.015 for m in audit_res["scene_motion"])

    # 2. Styleframes command renders fast art-direction sheet + individual full-res PNGs
    sf_out = tmp_path / "styleframes.png"
    sf_frames = tmp_path / "sf_frames"
    assert (
        cli_main(
            [
                "styleframes",
                "--manifest",
                str(manifest_path),
                "--out",
                str(sf_out),
                "--samples-per-scene",
                "2",
                "--frames-dir",
                str(sf_frames),
            ]
        )
        == 0
    )
    sf_json = json.loads(capsys.readouterr().out)
    assert sf_json["passed"] is True
    assert sf_json["frame_count"] == 4
    assert sf_out.is_file() and sf_out.stat().st_size > 10_000
    assert len(list(sf_frames.glob("*.png"))) == 4

    # Direct Python API check too
    sf_direct = render_styleframes(manifest_path, tmp_path / "sf_one.jpg", samples_per_scene=1)
    assert sf_direct["passed"] is True and sf_direct["frame_count"] == 2

    # 3. Full render with motion blur + WebGL2 + Look-Dev Post-FX + silent TTS passes video audit
    out_mp4 = tmp_path / "craft_out.mp4"
    assert (
        cli_main(
            [
                "render",
                "--manifest",
                str(manifest_path),
                "--out",
                str(out_mp4),
                "--tts-mode",
                "silent",
                "--capture",
                "png",
                "--no-bgm",
            ]
        )
        == 0
    )
    capsys.readouterr()
    vid_audit = audit_video_file(out_mp4, sample_count=2, expected_width=1920, expected_height=1080)
    assert vid_audit["passed"] is True, vid_audit


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_tutorial_figures_and_original_shots_can_share_the_stage(tmp_path: Path) -> None:
    scaffold_studio(tmp_path, "Two shots", "16:9", look="studio_dark", profile="tutorial")
    path = tmp_path / "manifest.json"
    data = json.loads(path.read_text("utf-8"))
    line = {"tts": "A", "sub": "A *word*"}
    data.update(
        width=640,
        height=360,
        scenes=[
            {"key": "diagram", "figure": "ports.svg", "clauses": [line]},
            {"key": "handwritten", "clauses": [line]},
        ],
    )
    path.write_text(json.dumps(data), encoding="utf-8")
    (tmp_path / "ports.svg").write_bytes(
        (Path(__file__).parents[1] / "examples/tutorial/ports.svg").read_bytes()
    )
    (tmp_path / "shots.js").write_text(
        "window.shots = { handwritten({ctx}) { ctx.fillRect(0,0,100,100); } };", encoding="utf-8"
    )
    report = audit_html_layout_headless(tmp_path / "studio.html", path)
    assert report["passed"] and report["checked_frames"] == 10, report
