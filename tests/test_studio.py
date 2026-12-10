from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent_motion_video.audit import audit_html_layout_headless
from agent_motion_video.authoring import scaffold_studio, validate_studio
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
