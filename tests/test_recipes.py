"""Offline tests for the expanded 26-recipe Canvas 2D shot library (`recipes.py` + `amv_recipes.js`)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from agent_motion_video.cli import main as cli_main
from agent_motion_video.recipes import (
    COMMON_RECIPE_PARAMS,
    RECIPE_CATEGORIES,
    SHOT_RECIPES,
    build_promo_arc_plan,
    get_recipe,
    list_recipe_categories,
    list_recipes,
)
from agent_motion_video.renderer import detect_browser_executable
from agent_motion_video.stage import build_browser_launch_args

RECIPES_JS = Path(__file__).parents[1] / "src" / "agent_motion_video" / "assets" / "amv_recipes.js"

V21_NEW_RECIPES = (
    "kinetic_word_slam",
    "code_diff_walkthrough",
    "benchmark_bar_race",
    "hardware_teardown_callout",
    "pcb_trace_signal_flow",
    "architecture_node_graph",
    "split_screen_verdict",
    "launch_monolith_opener",
    "turntable_3d_pedestal",
    "terminal_command_cascade",
)


V22_HARDWARE_RECIPES = (
    "pcb_layer_peel_compare",
    "mcu_register_bitfield",
    "logic_analyzer_trace",
    "waterfall_cost_perf",
    "architecture_dataflow_pulse",
    "terminal_stream_typewriter",
)


def test_recipes_registry_schemas_and_arc_plan(capsys: pytest.CaptureFixture[str]) -> None:
    all_recipes = list_recipes()
    assert len(all_recipes) == 32
    names = {r["name"] for r in all_recipes}
    assert len(names) == len(SHOT_RECIPES)
    assert set(V21_NEW_RECIPES).issubset(names)
    assert set(V22_HARDWARE_RECIPES).issubset(names)

    # Every recipe exposes typed parameter schemas and common stage params.
    common_names = [p.name for p in COMMON_RECIPE_PARAMS]
    for r in all_recipes:
        assert isinstance(r["params"], dict) and len(r["params"]) >= 1
        assert r["common_params"] == common_names
        for param_spec in r["params"].values():
            assert param_spec["type"] in {"string", "integer", "number", "array", "object", "boolean"}
            assert param_spec["description"]

    categories = list_recipe_categories()
    assert sum(c["count"] for c in categories) == len(SHOT_RECIPES)
    assert {c["category"] for c in categories} == set(RECIPE_CATEGORIES)
    assert {"explainer", "hardware", "comparison", "opening", "typography", "data"}.issubset(RECIPE_CATEGORIES)

    tutorials = list_recipes(tag="tutorial")
    assert len(tutorials) >= 10
    hardware_recipes = list_recipes(category="hardware")
    assert {r["name"] for r in hardware_recipes} == {
        "hardware_teardown_callout",
        "pcb_trace_signal_flow",
        "turntable_3d_pedestal",
        "pcb_layer_peel_compare",
        "mcu_register_bitfield",
        "logic_analyzer_trace",
    }
    data_recipes = list_recipes(category="data")
    assert {r["name"] for r in data_recipes} >= {
        "before_after_slider",
        "oscilloscope_stream",
        "axis_rescale_shock",
        "gauge_needle_selftest",
        "benchmark_bar_race",
        "waterfall_cost_perf",
    }

    assert get_recipe("scanline_annotate_focus")["recommended_sec"] == 5.0
    assert "chipLabel" in get_recipe("pcb_trace_signal_flow")["params"]
    assert "registerName" in get_recipe("mcu_register_bitfield")["params"]
    with pytest.raises(KeyError):
        get_recipe("missing_recipe_xyz")

    arc = build_promo_arc_plan(duration_sec=60.0, fps=30)
    assert len(arc["stages"]) == 4
    assert arc["total_frames"] == 1800
    assert arc["recipe_count"] == 32

    # Ensure every recipe key in Python registry exists verbatim in amv_recipes.js
    js_src = RECIPES_JS.read_text(encoding="utf-8")
    for r in SHOT_RECIPES:
        assert re.search(rf"\b{re.escape(r.name)}\s*\(ctx", js_src), f"Missing JS recipe: {r.name}"

    assert cli_main(["recipes", "list", "--tag", "launch"]) == 0
    ls_json = json.loads(capsys.readouterr().out)
    assert len(ls_json["recipes"]) >= 10

    assert cli_main(["recipes", "show", "pcb_trace_signal_flow"]) == 0
    show_json = json.loads(capsys.readouterr().out)
    assert show_json["category"] == "hardware"
    assert "boardSpec" in show_json["params"]

    assert cli_main(["recipes", "categories"]) == 0
    cat_json = json.loads(capsys.readouterr().out)
    assert cat_json["total_recipes"] == 32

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
                return { version: window.AMVRecipes.version, stats };
            }"""
        )
        browser.close()
    assert errors == []
    assert result["version"] == "2.2.0"
    stats = result["stats"]
    assert len(stats) == len(SHOT_RECIPES)
    py_names = {r.name for r in SHOT_RECIPES}
    assert {item["name"] for item in stats} == py_names
    for item in stats:
        assert item["nonZero"] > 50, f"Recipe drew blank frame: {item}"
        assert item["diff"] > 20, f"Recipe appears static across time: {item}"
