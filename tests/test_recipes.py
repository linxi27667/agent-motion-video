"""Offline tests for the curated Canvas 2D shot-recipe library (`recipes.py` + `amv_recipes.js`)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from agent_motion_video.cli import main as cli_main
from agent_motion_video.recipes import (
    SHOT_RECIPES,
    build_promo_arc_plan,
    get_recipe,
    list_recipes,
)
from agent_motion_video.renderer import detect_browser_executable
from agent_motion_video.stage import build_browser_launch_args

RECIPES_JS = Path(__file__).parents[1] / "src" / "agent_motion_video" / "assets" / "amv_recipes.js"


def test_recipes_registry_and_arc_plan(capsys: pytest.CaptureFixture[str]) -> None:
    all_recipes = list_recipes()
    assert len(all_recipes) == 16
    names = {r["name"] for r in all_recipes}
    assert len(names) == len(SHOT_RECIPES)

    tutorials = list_recipes(tag="tutorial")
    assert len(tutorials) >= 6
    data_recipes = list_recipes(category="data")
    assert {r["name"] for r in data_recipes} >= {
        "before_after_slider",
        "oscilloscope_stream",
        "axis_rescale_shock",
        "gauge_needle_selftest",
    }

    assert get_recipe("scanline_annotate_focus")["recommended_sec"] == 5.0
    with pytest.raises(KeyError):
        get_recipe("missing_recipe_xyz")

    arc = build_promo_arc_plan(duration_sec=60.0, fps=30)
    assert len(arc["stages"]) == 4
    assert arc["total_frames"] == 1800

    # Ensure every recipe key in Python registry exists verbatim in amv_recipes.js
    js_src = RECIPES_JS.read_text(encoding="utf-8")
    for r in SHOT_RECIPES:
        assert re.search(rf"\b{re.escape(r.name)}\s*\(ctx", js_src), f"Missing JS recipe: {r.name}"

    assert cli_main(["recipes", "list", "--tag", "launch"]) == 0
    ls_json = json.loads(capsys.readouterr().out)
    assert len(ls_json["recipes"]) >= 6

    assert cli_main(["recipes", "show", "crash_zoom_punch"]) == 0
    show_json = json.loads(capsys.readouterr().out)
    assert show_json["category"] == "camera"

    assert cli_main(["recipes", "arc", "--duration", "45", "--fps", "30"]) == 0
    arc_json = json.loads(capsys.readouterr().out)
    assert len(arc_json["stages"]) == 4


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_all_js_recipes_render_without_errors() -> None:
    js_src = RECIPES_JS.read_text(encoding="utf-8")
    browser_exe = detect_browser_executable()
    with sync_playwright() as pw:
        launch_kwargs: dict = {"headless": True, "args": build_browser_launch_args()}
        if browser_exe:
            launch_kwargs["executable_path"] = browser_exe
        browser = pw.chromium.launch(**launch_kwargs)
        page = browser.new_page(viewport={"width": 640, "height": 360})
        page.set_content('<canvas id="cv" width="640" height="360"></canvas>')
        page.evaluate(js_src)
        errors: list[str] = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))

        result = page.evaluate(
            """() => {
                const cv = document.getElementById('cv');
                const ctx = cv.getContext('2d');
                const names = window.AMVRecipes.list();
                const stats = [];
                for (const name of names) {
                  ctx.clearRect(0, 0, cv.width, cv.height);
                  window.AMVRecipes.draw(name, ctx, { width: 640, height: 360, t: 0.25, title: 'DEMO SHOT', subtitle: 'Testing motion' });
                  const a = ctx.getImageData(0, 0, 640, 360).data;
                  ctx.clearRect(0, 0, cv.width, cv.height);
                  window.AMVRecipes.draw(name, ctx, { width: 640, height: 360, t: 0.72, title: 'DEMO SHOT', subtitle: 'Testing motion' });
                  const b = ctx.getImageData(0, 0, 640, 360).data;
                  let diff = 0;
                  let nonZero = 0;
                  for (let i = 0; i < b.length; i += 16) {
                    if (b[i] + b[i+1] + b[i+2] > 0) nonZero++;
                    if (Math.abs(a[i] - b[i]) + Math.abs(a[i+1] - b[i+1]) + Math.abs(a[i+2] - b[i+2]) > 6) diff++;
                  }
                  stats.push({ name, nonZero, diff });
                }
                return stats;
            }"""
        )
        browser.close()
    assert errors == []
    assert len(result) == len(SHOT_RECIPES)
    py_names = {r.name for r in SHOT_RECIPES}
    assert {item["name"] for item in result} == py_names
    for item in result:
        assert item["nonZero"] > 50, f"Recipe drew blank frame: {item}"
        assert item["diff"] > 20, f"Recipe appears static across time: {item}"
