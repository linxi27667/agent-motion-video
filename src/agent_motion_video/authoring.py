"""Scaffold and validate a film whose visual direction is supplied by its author."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .narration import DEFAULT_PLAYBACK_SPEED
from .templates import SUPPORTED_ASPECTS, default_audio_settings

_STUDIO_HTML = Path(__file__).with_name("assets") / "studio.html"
STUDIO_FORMAT = "amv-studio-1"


def scaffold_studio(target_dir: Path, title: str, aspect: str) -> dict:
    """Create a blank film workspace without replacing existing creative work."""
    if aspect not in SUPPORTED_ASPECTS:
        raise ValueError(f"Unsupported aspect: {aspect}")
    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    files = {
        "manifest.json": json.dumps(
            {
                "format": STUDIO_FORMAT,
                "title": title,
                "width": width,
                "height": height,
                "fps": 30,
                "sync_mode": "atomic",
                "render": {"speed": DEFAULT_PLAYBACK_SPEED},
                **default_audio_settings(),
                "scenes": [],
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        "studio.html": _STUDIO_HTML.read_text(encoding="utf-8"),
        "shots.js": "window.shots = {\n  // scene_key({ ctx, width, height, t, cueIndex, cueProgress }) {}\n};\n",
    }
    target_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    try:
        for name, content in files.items():
            path = target_dir / name
            with path.open("x", encoding="utf-8") as stream:
                created.append(path)
                stream.write(content)
    except OSError:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise
    return {"manifest": str(target_dir / "manifest.json"), "next": "Write the scenes in manifest.json and shots.js."}


def validate_studio(manifest: dict) -> None:
    """Validate the strict authoring format while accepting existing manifests."""
    if manifest.get("format") != STUDIO_FORMAT:
        return
    scenes = manifest.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Write at least one scene in manifest.json before auditing or rendering.")

    keys: set[str] = set()
    for index, scene in enumerate(scenes, 1):
        key = scene.get("key") if isinstance(scene, dict) else None
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", key):
            raise ValueError(f"Scene {index}: key must be a lowercase identifier of at most 64 characters.")
        if key in keys:
            raise ValueError(f"Duplicate scene key: {key}")
        keys.add(key)

        clauses = scene.get("clauses")
        if not isinstance(clauses, list) or not clauses:
            raise ValueError(f"{key}: supply at least one clause with tts and sub.")
        for clause_index, clause in enumerate(clauses, 1):
            if not isinstance(clause, dict) or any(
                not isinstance(clause.get(field), str) or not clause[field].strip() for field in ("tts", "sub")
            ):
                raise ValueError(f"{key}.clauses[{clause_index}]: tts and sub must be non-empty strings.")
