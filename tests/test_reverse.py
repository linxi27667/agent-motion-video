"""Offline tests for reference-video shot-by-shot reverse decomposition (`reverse.py`)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
import pytest

from agent_motion_video.authoring import validate_studio
from agent_motion_video.cli import main as cli_main
from agent_motion_video.recipes import get_recipe
from agent_motion_video.reverse import (
    analyze_video,
    build_manifest_skeleton,
    inspect_provenance,
    parse_aigc_label,
    reverse_video_to_manifest,
)


def _make_multishot_video(out_mp4: Path, *, with_fade: bool = True) -> Path:
    """Synthesize a deterministic 3-shot reference video (with optional fade through black)."""
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    if with_fade:
        # Shot 1: navy blue (1.2s) -> fade out/in through pure black (0.5s) -> Shot 2: warm amber (1.2s) -> hard cut -> Shot 3: teal (1.2s)
        fc = (
            "[0:v]fade=t=out:st=1.0:d=0.25[v0];"
            "[1:v]fade=t=in:st=0.0:d=0.25[v1];"
            "[v0][v1][2:v]concat=n=3:v=1:a=0[outv]"
        )
    else:
        fc = "[0:v][1:v][2:v]concat=n=3:v=1:a=0[outv]"
    cmd = [
        exe,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=0x102848:s=320x180:r=20:d=1.25",
        "-f",
        "lavfi",
        "-i",
        "color=c=0xd07020:s=320x180:r=20:d=1.25",
        "-f",
        "lavfi",
        "-i",
        "color=c=0x188878:s=320x180:r=20:d=1.2",
        "-filter_complex",
        fc,
        "-map",
        "[outv]",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        "-metadata",
        "comment=Edited with Remotion pipeline",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_mp4


def test_parse_aigc_label() -> None:
    parsed = parse_aigc_label('meta {"Label": "1", "ContentProducer": "demo-gen", "ProduceID": "id-42"} tail')
    assert parsed == {"label": "1", "content_producer": "demo-gen", "produce_id": "id-42"}
    assert parse_aigc_label('{"Label": "9"}') is None
    assert parse_aigc_label("ordinary text") is None


def test_reverse_hard_cuts_and_manifest_skeleton(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ref = _make_multishot_video(tmp_path / "ref_cuts.mp4", with_fade=False)
    analysis = analyze_video(ref, sample_fps=20, min_shot_s=0.35, cut_threshold=0.25)
    assert len(analysis["shots"]) == 3, analysis["shots"]
    assert analysis["pacing"]["shot_count"] == 3
    assert analysis["shots"][0]["transition_in"] == "start"
    assert analysis["shots"][1]["transition_in"] == "cut"
    assert analysis["shots"][2]["transition_in"] == "cut"
    # Every suggested recipe must exist in the built-in recipes registry.
    for shot in analysis["shots"]:
        assert get_recipe(shot["suggested_recipe"])["name"] == shot["suggested_recipe"]

    prov = inspect_provenance(ref)
    assert "Remotion" in (prov["hints"].get("renderer") or [])

    manifest = build_manifest_skeleton(analysis, title="Reverse Test", look="studio_dark", sync_mode="fixed")
    validate_studio(manifest)
    assert len(manifest["scenes"]) == 3
    assert manifest["scenes"][0]["key"] == "shot_01"

    out_manifest = tmp_path / "rev_proj" / "manifest.json"
    out_breakdown = tmp_path / "rev_proj" / "breakdown.json"
    assert (
        cli_main(
            [
                "reverse",
                "--video",
                str(ref),
                "--out",
                str(out_manifest),
                "--breakdown-out",
                str(out_breakdown),
                "--write-shots",
                "--title",
                "CLI Reverse Demo",
                "--cut-threshold",
                "0.25",
            ]
        )
        == 0
    )
    cli_res = json.loads(capsys.readouterr().out)
    assert cli_res["shot_count"] == 3
    assert out_manifest.is_file()
    assert out_breakdown.is_file()
    shots_js = (out_manifest.parent / "shots.js").read_text(encoding="utf-8")
    assert "window.AMVRecipes.draw" in shots_js
    assert "shot_01" in shots_js and "shot_03" in shots_js

    # Also test convenience helper directly (atomic sync mode)
    atomic_manifest = tmp_path / "atomic_manifest.json"
    res2 = reverse_video_to_manifest(ref, atomic_manifest, sync_mode="atomic", cut_threshold=0.25)
    assert res2["shot_count"] == 3
    validate_studio(json.loads(atomic_manifest.read_text(encoding="utf-8")))


def test_reverse_detects_fade_through_black(tmp_path: Path) -> None:
    ref = _make_multishot_video(tmp_path / "ref_fade.mp4", with_fade=True)
    analysis = analyze_video(ref, sample_fps=20, min_shot_s=0.35, cut_threshold=0.25)
    assert len(analysis["shots"]) >= 3, analysis["shots"]
    transitions = {s["transition_in"] for s in analysis["shots"]}
    assert "fade" in transitions, analysis["shots"]


def test_reverse_isoluminant_color_cut_and_studio_scaffold(tmp_path: Path) -> None:
    """Detect nearly isoluminant color cuts with textured overlays and emit runnable studio assets."""
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    ref = tmp_path / "isoluminant.mp4"
    # Both colors have very similar luma (~82-86), and the bright bars push luma_std above FLAT_STD (8.0).
    cmd = [
        exe,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=0x8c4a1d:s=320x180:r=20:d=1.2",
        "-f",
        "lavfi",
        "-i",
        "color=c=0x14635c:s=320x180:r=20:d=1.2",
        "-filter_complex",
        (
            "[0:v]drawbox=x=20:y=20:w=280:h=16:color=white:t=fill[v0];"
            "[1:v]drawbox=x=20:y=20:w=280:h=16:color=white:t=fill[v1];"
            "[v0][v1]concat=n=2:v=1:a=0[outv]"
        ),
        "-map",
        "[outv]",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        str(ref),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out_manifest = tmp_path / "remake" / "manifest.json"
    res = reverse_video_to_manifest(ref, out_manifest, write_shots=True, sample_fps=20)
    assert res["shot_count"] == 2, res
    proj = out_manifest.parent
    for fname in ("studio.html", "amv_craft.js", "amv_recipes.js", "amv_3d.js", "shots.js"):
        assert (proj / fname).is_file(), f"Missing emitted studio file: {fname}"
    assert "studio_files" in res
