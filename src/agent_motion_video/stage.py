"""Browser launch configuration and frame-stepping helpers shared by renderer, audit, and styleframes."""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import platform
from pathlib import Path

from playwright.sync_api import Page

_AMV_CRAFT_JS = Path(__file__).with_name("assets") / "amv_craft.js"


def build_browser_launch_args(*, force_software_gl: bool = False) -> list[str]:
    """Return Chromium/Edge headless flags that enable hardware WebGL2 locally and SwiftShader in headless CI."""
    args = [
        "--hide-scrollbars",
        "--mute-audio",
        "--enable-webgl",
        "--ignore-gpu-blocklist",
    ]
    env_sw = os.environ.get("AMV_SOFTWARE_GL", "").strip().lower() in {"1", "true", "yes"}
    use_sw = force_software_gl or env_sw or platform.system() == "Linux"
    if platform.system() == "Linux":
        args.extend(["--no-sandbox", "--disable-dev-shm-usage"])
    if use_sw:
        args.extend(
            [
                "--use-gl=angle",
                "--use-angle=swiftshader",
                "--enable-unsafe-swiftshader",
            ]
        )
    else:
        args.append("--enable-gpu")
    return args


def load_stage(page: Page, studio_html: Path, manifest: dict, project_dir: Path) -> None:
    page.goto(studio_html.as_uri(), wait_until="load")
    if manifest.get("sync_mode") == "paragraph":
        # Local file:// images taint the post-FX canvas. Inline only explicitly declared project assets.
        current = manifest.get("_render_scene")
        figures = {
            sc["figure"]
            for sc in manifest["scenes"]
            if sc.get("figure") and (not current or sc["key"] == current)
        }
        for name in sorted(figures):
            path = (project_dir / name).resolve()
            mime = mimetypes.guess_type(path.name)[0]
            if not path.is_relative_to(project_dir.resolve()) or not mime or not mime.startswith("image/"):
                raise ValueError(f"Figure must be an image inside the project: {name}")
            uri = f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
            page.evaluate("([k,v]) => { (window.amvFigures ??= new Map()).set(k,v); }", [name, uri])
    if _AMV_CRAFT_JS.is_file():
        has_craft = page.evaluate("() => Boolean(window.AMVCraft)")
        if not has_craft:
            page.evaluate(_AMV_CRAFT_JS.read_text(encoding="utf-8"))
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
