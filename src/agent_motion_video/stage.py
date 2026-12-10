"""Browser calls shared by the frame renderer and visual audit."""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import Page


def load_stage(page: Page, studio_html: Path, manifest: dict, project_dir: Path) -> None:
    page.goto(studio_html.as_uri(), wait_until="load")
    if manifest:
        page.evaluate(
            "m => { if (typeof window.initStudioManifest === 'function') window.initStudioManifest(m); }",
            manifest,
        )
    if init_json_rel := manifest.get("init_data_json"):
        payload = json.loads((project_dir / init_json_rel).read_text(encoding="utf-8"))
        page.evaluate(
            "([fn, data]) => { if (typeof window[fn] === 'function') window[fn](data); }",
            [manifest.get("init_hook", "initBoards"), payload],
        )
    page.evaluate(
        "async m => { await window.prepareStudio?.(m); await document.fonts.ready; }", manifest
    )


def step_frame(page: Page, film_id: str | None, *frame: str | float | int) -> None:
    args = [film_id, *frame] if film_id else list(frame)
    page.evaluate("args => window.renderSceneFrame(...args)", args)
