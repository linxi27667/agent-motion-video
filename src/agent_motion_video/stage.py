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
_AMV_RECIPES_JS = Path(__file__).with_name("assets") / "amv_recipes.js"
_AMV_LAUNCH_JS = Path(__file__).with_name("assets") / "launch.js"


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


def project_assets(project_dir: Path, manifest: dict):
    """Read only explicitly named local files, after resolving links and parent components."""
    assets = manifest.get("studio_assets", {})
    if not isinstance(assets, dict):
        raise ValueError("studio_assets must map names to project-relative paths.")
    root = project_dir.resolve()
    for name, filename in assets.items():
        if not name or not isinstance(filename, str) or Path(filename).is_absolute():
            raise ValueError(f"Invalid project asset: {name}")
        file = (root / filename).resolve()
        if not file.is_relative_to(root) or not file.is_file():
            raise ValueError(f"Asset must be a file inside the project: {name}")
        mime = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        yield name, mime, base64.b64encode(file.read_bytes()).decode("ascii")


def load_stage(page: Page, studio_html: Path, manifest: dict, project_dir: Path) -> None:
    page.goto(studio_html.as_uri(), wait_until="load")
    for name, mime, data in project_assets(project_dir, manifest):
        page.evaluate(
            """([name,type,encoded]) => {
                const bytes = Uint8Array.from(atob(encoded), ch => ch.charCodeAt(0));
                (window.amvAssets ??= new Map()).set(name, {
                    bytes, type, text: () => new TextDecoder().decode(bytes),
                    url: "data:" + type + ";base64," + encoded
                });
            }""",
            [name, mime, data],
        )
    scenes = manifest.get("scenes") or []
    current = manifest.get("_render_scene")
    # Local file:// images taint the post-FX canvas. Inline only explicitly declared project images.
    figures: set[str] = set()
    for sc in scenes:
        if current and sc.get("key") != current:
            continue
        for field in ("figure", "before", "after"):
            if ref := sc.get(field):
                if isinstance(ref, str) and ref.strip():
                    figures.add(ref.strip())
    for name in sorted(figures):
        path = (project_dir / name).resolve()
        mime = mimetypes.guess_type(path.name)[0]
        if not path.is_relative_to(project_dir.resolve()) or not mime or not mime.startswith("image/"):
            raise ValueError(f"Figure must be an image inside the project: {name}")
        uri = f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
        page.evaluate("([k,v]) => { (window.amvFigures ??= new Map()).set(k,v); }", [name, uri])

    # For styleframes & headless audit (not alpha video-overlay capture), preload sampled video frames.
    if not manifest.get("_video_composite_scene"):
        from .video_track import extract_video_preview_frames, parse_video_spec

        for sc in scenes:
            if current and sc.get("key") != current:
                continue
            if raw_video := sc.get("video"):
                sk = sc["key"]
                uris = extract_video_preview_frames(
                    project_dir, parse_video_spec(raw_video, sk), count=3
                )
                if uris:
                    page.evaluate(
                        "([k,arr]) => { (window.amvVideoFrames ??= new Map()).set(k, arr); }",
                        [sk, uris],
                    )

    is_open = manifest.get("profile") == "open"
    has_look = bool(
        (manifest.get("look") and manifest.get("look") != "none")
        or any(
            (sc.get("look") and sc.get("look") != "none") or sc.get("post_fx")
            for sc in scenes
        )
    )
    if (not is_open or has_look) and _AMV_CRAFT_JS.is_file():
        has_craft = page.evaluate("() => Boolean(window.AMVCraft)")
        if not has_craft:
            page.evaluate(_AMV_CRAFT_JS.read_text(encoding="utf-8"))
    if not is_open and _AMV_RECIPES_JS.is_file():
        has_recipes = page.evaluate("() => Boolean(window.AMVRecipes)")
        if not has_recipes:
            page.evaluate(_AMV_RECIPES_JS.read_text(encoding="utf-8"))
    needs_launch = (manifest.get("profile") == "launch") or any(
        sc.get("layout") or (not is_open and sc.get("video")) for sc in scenes
    )
    if needs_launch and _AMV_LAUNCH_JS.is_file():
        has_launch = page.evaluate("() => Boolean(window.AMVLaunch)")
        if not has_launch:
            page.evaluate(_AMV_LAUNCH_JS.read_text(encoding="utf-8"))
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


def step_frame(
    page: Page,
    film_id: str | None,
    *frame: str | float | int,
    timing_meta: dict | None = None,
) -> None:
    if film_id:
        args = [film_id, *frame]
    else:
        args = [*frame, timing_meta] if timing_meta is not None else list(frame)
    page.evaluate("args => window.renderSceneFrame(...args)", args)
