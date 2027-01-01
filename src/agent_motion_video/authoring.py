"""Scaffold and validate a film whose visual direction is supplied by its author."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .modes import ASSETS, MODE_GUIDES, starter
from .narration import DEFAULT_PLAYBACK_SPEED, DEFAULT_VOICE
from .templates import SUPPORTED_ASPECTS, default_audio_settings

_ASSETS_DIR = Path(__file__).with_name("assets")
_STUDIO_HTML = _ASSETS_DIR / "studio.html"
_AMV_CRAFT_JS = _ASSETS_DIR / "amv_craft.js"
_AMV_RECIPES_JS = _ASSETS_DIR / "amv_recipes.js"
_LAUNCH_JS = _ASSETS_DIR / "launch.js"

STUDIO_FORMAT = "amv-studio-1"
SUPPORTED_PROFILES = ("open", "classic", "tutorial", "launch")
SUPPORTED_LAUNCH_LAYOUTS = ("full_bleed", "split_wipe", "cinema_pan", "hero_kpi")
SUPPORTED_LIMITERS = ("transparent", "soft_clip", "none")
SUPPORTED_LOOKS = (
    "none",
    "studio_dark",
    "editorial_paper",
    "optical_macro",
    "ink_gold",
)


def scaffold_studio(
    target_dir: Path,
    title: str,
    aspect: str,
    look: str | None = None,
    profile: str = "classic",
    mode: str | None = None,
    blank: bool = False,
    example: str | None = None,
) -> dict:
    """Create a blank film workspace without replacing existing creative work."""
    if aspect not in SUPPORTED_ASPECTS:
        raise ValueError(f"Unsupported aspect: {aspect}")
    if look is not None and look not in SUPPORTED_LOOKS:
        raise ValueError(f"Unsupported look '{look}' (expected one of {SUPPORTED_LOOKS})")

    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    manifest_payload: dict = {
        "format": STUDIO_FORMAT,
        "title": title,
        "width": width,
        "height": height,
        "fps": 30,
        "sync_mode": "atomic",
    }
    if look and look != "none":
        manifest_payload["look"] = look
    manifest_payload["render"] = {
        "capture": "png",
        "supersample": 1.25 if look and look != "none" else 1.0,
        "speed": DEFAULT_PLAYBACK_SPEED,
        "motion_blur_samples": 1,
    }
    manifest_payload.update(default_audio_settings())
    if profile == "open":
        manifest_payload["profile"] = "open"
        manifest_payload["sync_mode"] = "timeline"
        manifest_payload["chrome"] = {"progress_bar": False, "footer": False}
        manifest_payload["subtitle"] = {
            "enabled": True,
            "theme": "dark",
            "style": "sans",
            "bottom": "5.2%",
        }
        manifest_payload["render"] = {
            "capture": "png",
            "supersample": 1.0,
            "speed": 1.0,
            "crf": 15,
            "motion_blur_samples": 1,
        }
        manifest_payload["tts"] = {
            "voice": DEFAULT_VOICE,
            "rate": "+0%",
            "tighten_pauses": False,
            "voice_eq": False,
        }
        manifest_payload["bgm"] = {
            "enabled": False,
            "gain": 1.0,
            "start_sec": 0.0,
            "vocal_pocket_eq": True,
            "outro_fade_sec": 0.0,
            "ducking": {
                "enabled": True,
                "depth_db": -8.0,
                "attack_ms": 15.0,
                "release_ms": 280.0,
            },
        }
        manifest_payload["audio"] = {"voice_gain": 1.0, "limiter": "transparent"}
        manifest_payload["sfx"] = []
    elif profile == "tutorial":
        manifest_payload["sync_mode"] = "paragraph"
        manifest_payload["tts"] = {"voice": manifest_payload["tts"]["voice"], "rate": "+5%"}
        manifest_payload["render"].update(speed=1.055, supersample=1.0)
        manifest_payload["bgm"] = {"enabled": True, "mode": "bundled", "gain": 0.315, "start_sec": 0.0}
    elif profile == "launch":
        manifest_payload["profile"] = "launch"
        manifest_payload["sync_mode"] = "paragraph"
        effective_look = look or "studio_dark"
        if effective_look != "none":
            manifest_payload["look"] = effective_look
        manifest_payload["tts"] = {"voice": manifest_payload["tts"]["voice"], "rate": "+5%"}
        manifest_payload["render"].update(capture="png", speed=1.055, supersample=1.0)
        manifest_payload["bgm"] = {"enabled": True, "mode": "bundled", "gain": 0.28, "start_sec": 0.0}
    elif profile != "classic":
        raise ValueError(f"Unknown studio profile: {profile}")
    manifest_payload["scenes"] = []

    starter_shots = (
        "window.shots = {\n"
        "  // scene_key({ ctx, glCanvas, width, height, t, timeSec, durationSec, globalSec, totalSec, frame, fps, cuts, cueIndex, cueProgress, assets }) {\n"
        "  //   // Full creative freedom: raw Canvas 2D, AMV3D.stage(glCanvas, ...), custom GLSL, or HTML/media overlays.\n"
        "  // }\n"
        "};\n"
    )
    if profile == "launch":
        starter_shots = (
            "// Full-bleed launch mode: scenes auto-bind from layout/video/before+after/figure/kpi.\n"
            "// Define window.shots[scene_key] only when you want custom Canvas/WebGL2 choreography.\n"
            "window.shots = {};\n"
        )
    if blank or example:
        if mode is not None or profile != "classic" or (blank and example):
            raise ValueError("Choose only one of --blank, --example, --mode or --profile tutorial.")
        if example and example != "ocean":
            raise ValueError(f"Unknown example: {example}")
        starter_shots = (
            "// Define one function per scene key. t runs from 0 to 1.\n"
            "// Optional async window.prepareStudio(manifest) runs once before frame sampling.\n"
            "window.shots = {};\n"
        )
        manifest_payload.pop("tts", None)
        manifest_payload.update(sync_mode="fixed", bgm={"enabled": False}, audio={})
        manifest_payload["render"].update(speed=1, crf=16)
    if mode is not None:
        if profile != "classic":
            raise ValueError("Use --mode or --profile tutorial separately.")
        manifest_payload.update(starter(mode, title, width, height))
        if mode != "explainer":
            manifest_payload.pop("tts", None)
        starter_shots = (ASSETS / f"{mode}.js").read_text("utf8")
    if profile == "open":
        open_html = (
            _STUDIO_HTML.read_text(encoding="utf-8")
            .replace('<script src="amv_craft.js"></script>\r\n', "")
            .replace('<script src="amv_craft.js"></script>\n', "")
            .replace('<script src="amv_recipes.js"></script>\r\n', "")
            .replace('<script src="amv_recipes.js"></script>\n', "")
        )
        files: dict[str, str | bytes] = {
            "manifest.json": json.dumps(manifest_payload, ensure_ascii=False, indent=2) + "\n",
            "studio.html": open_html,
            "amv_3d.js": (_ASSETS_DIR / "amv_3d.js").read_text(encoding="utf-8-sig"),
            "shots.js": starter_shots,
        }
    else:
        files = {
            "manifest.json": json.dumps(manifest_payload, ensure_ascii=False, indent=2) + "\n",
            "studio.html": _STUDIO_HTML.read_text(encoding="utf-8"),
            "amv_craft.js": _AMV_CRAFT_JS.read_text(encoding="utf-8"),
            "amv_recipes.js": _AMV_RECIPES_JS.read_text(encoding="utf-8"),
            "amv_3d.js": (_ASSETS_DIR / "amv_3d.js").read_text(encoding="utf-8-sig"),
            "shots.js": starter_shots,
        }
    if example == "ocean":
        from .ocean import OCEAN, score, timeline

        manifest_payload.update(
            mode="cinematic",
            example="ocean",
            scenes=timeline(),
            audio={"voice_track": "score.wav", "trim_to_timeline": True},
        )
        files["manifest.json"] = json.dumps(manifest_payload, ensure_ascii=False, indent=2) + "\n"
        files["score.wav"] = score()
        for name in ("models.js", "render.js", "shots.js"):
            files[name] = (OCEAN / name).read_text(encoding="utf-8-sig")
        files["studio.html"] = str(files["studio.html"]).replace(
            '<script src="shots.js">', '<script src="models.js"></script>\n<script src="render.js"></script>\n<script src="shots.js">'
        )
    if profile == "tutorial":
        files["tutorial.js"] = (_ASSETS_DIR / "tutorial.js").read_text(encoding="utf-8")
        files["studio.html"] += '\n<script src="tutorial.js"></script>\n'
    elif profile == "launch":
        files["launch.js"] = _LAUNCH_JS.read_text(encoding="utf-8")
        files["studio.html"] += '\n<script src="launch.js"></script>\n'
    if mode in {"animation", "cinematic"}:
        files["score.wav"] = (ASSETS / f"{mode}.wav").read_bytes()
    target_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    try:
        for name, content in files.items():
            path = target_dir / name
            with path.open("xb") as stream:
                created.append(path)
                stream.write(content if isinstance(content, bytes) else content.encode("utf8"))
    except OSError:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise
    return {
        "manifest": str(target_dir / "manifest.json"),
        "look": look or "none",
        **({"mode": mode} if mode else {}),
        **({"example": example} if example else {}),
        "next": MODE_GUIDES[mode]["direction"] if mode else "Write scenes in manifest.json and shots.js, inspect with `amv styleframes`, then audit and render.",
    }


def validate_studio(manifest: dict) -> None:
    """Validate the strict authoring format while accepting existing manifests."""
    if manifest.get("format") != STUDIO_FORMAT:
        return
    if "mode" in manifest and manifest["mode"] not in tuple(MODE_GUIDES):
        raise ValueError(f"Unsupported mode: {manifest['mode']}")
    profile = manifest.get("profile")
    if profile is not None and profile not in SUPPORTED_PROFILES:
        raise ValueError(f"Unsupported profile '{profile}' (expected one of {SUPPORTED_PROFILES}).")
    if manifest.get("mode") == "cinematic":
        render = manifest.get("render") or {}
        scale, samples = render.get("scene_scale", 1), render.get("shutter_samples", 1)
        if type(samples) is not int or not 1 <= samples <= 8:
            raise ValueError("shutter_samples must be an integer from 1 to 8.")
        if type(scale) not in (float, int) or not 0.25 <= scale <= 2:
            raise ValueError("scene_scale must be between 0.25 and 2.")
    top_look = manifest.get("look")
    if top_look is not None and not isinstance(top_look, dict):
        if not isinstance(top_look, str) or top_look not in SUPPORTED_LOOKS:
            raise ValueError(f"Unsupported manifest look '{top_look}' (expected one of {SUPPORTED_LOOKS} or dict).")

    scenes = manifest.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Write at least one scene in manifest.json before auditing or rendering.")

    from .video_track import parse_transition_spec, parse_video_spec

    keys: set[str] = set()
    for index, scene in enumerate(scenes, 1):
        key = scene.get("key") if isinstance(scene, dict) else None
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", key):
            raise ValueError(f"Scene {index}: key must be a lowercase identifier of at most 64 characters.")
        if key in keys:
            raise ValueError(f"Duplicate scene key: {key}")
        keys.add(key)
        if "video" in scene and scene["video"] is not None:
            parse_video_spec(scene["video"], key)
        if "transition" in scene and scene["transition"] is not None:
            parse_transition_spec(scene["transition"], key)
        if "layout" in scene and scene["layout"] is not None and profile == "launch":
            if scene["layout"] not in SUPPORTED_LAUNCH_LAYOUTS:
                raise ValueError(
                    f"{key}: unsupported launch layout '{scene['layout']}' (expected one of {SUPPORTED_LAUNCH_LAYOUTS})."
                )
        if manifest.get("mode") == "cinematic" and manifest.get("example") == "sector-07":
            cinema = scene.get("cinema", {})
            if not isinstance(cinema, dict):
                raise ValueError(f"{key}: cinema must be an object.")
            for field in ("wetness", "haze", "flashlight", "handheld"):
                value = cinema.get(field, 1)
                if type(value) not in (int, float) or not 0 <= value <= 2:
                    raise ValueError(f"{key}: cinema.{field} must be between 0 and 2.")

        scene_look = scene.get("look")
        if scene_look is not None and not isinstance(scene_look, dict):
            if not isinstance(scene_look, str) or scene_look not in SUPPORTED_LOOKS:
                raise ValueError(
                    f"{key}: unsupported scene look '{scene_look}' (expected one of {SUPPORTED_LOOKS} or dict)."
                )

        if manifest.get("sync_mode") == "fixed":
            duration = scene.get("duration_sec")
            if type(duration) not in (float, int) or not 0 < duration < float("inf"):
                raise ValueError(f"{key}: fixed timing requires a positive duration_sec.")
            frames = max(1, round(duration * manifest.get("fps", 30)))
            for event in scene.get("events", []):
                if not isinstance(event, dict) or type(event.get("frame")) is not int or not 0 <= event["frame"] < frames:
                    raise ValueError(f"{key}: event frame must be an integer in [0, {frames}).")
            continue

        if manifest.get("sync_mode") == "timeline":
            clauses = scene.get("clauses")
            if not clauses:
                duration = scene.get("duration_sec")
                if type(duration) not in (float, int) or not 0 < duration < float("inf"):
                    raise ValueError(
                        f"{key}: timeline scene without clauses requires a positive duration_sec."
                    )
            else:
                if not isinstance(clauses, list):
                    raise ValueError(f"{key}: clauses must be a list.")
                for clause_index, clause in enumerate(clauses, 1):
                    if not isinstance(clause, dict):
                        raise ValueError(f"{key}.clauses[{clause_index}]: must be an object.")
                    tts_val = clause.get("tts", "")
                    sub_val = clause.get("sub", "")
                    if not isinstance(tts_val, str) or not isinstance(sub_val, str):
                        raise ValueError(f"{key}.clauses[{clause_index}]: tts and sub must be strings.")
                    if sub_val.count("*") % 2:
                        raise ValueError(f"{key}.clauses[{clause_index}]: use paired * markers in sub.")
                    dur_val = clause.get("duration_sec")
                    has_dur = type(dur_val) in (int, float) and 0 < dur_val < float("inf")
                    if not tts_val.strip() and not sub_val.strip() and not has_dur:
                        raise ValueError(
                            f"{key}.clauses[{clause_index}]: supply tts, sub, or a positive duration_sec."
                        )
            continue

        clauses = scene.get("clauses")
        if not isinstance(clauses, list) or not clauses:
            raise ValueError(f"{key}: supply at least one clause with tts and sub.")
        for clause_index, clause in enumerate(clauses, 1):
            if not isinstance(clause, dict) or any(
                not isinstance(clause.get(field), str) or not clause[field].strip() for field in ("tts", "sub")
            ):
                raise ValueError(f"{key}.clauses[{clause_index}]: tts and sub must be non-empty strings.")
    if "subtitle" in manifest and manifest["subtitle"] is not None:
        if not isinstance(manifest["subtitle"], (bool, dict)):
            raise ValueError("manifest.subtitle must be a boolean or object.")
    if "chrome" in manifest and manifest["chrome"] is not None and not isinstance(manifest["chrome"], dict):
        raise ValueError("manifest.chrome must be an object.")
    if "audio" in manifest and manifest["audio"] is not None:
        if not isinstance(manifest["audio"], dict):
            raise ValueError("manifest.audio must be an object.")
        if "limiter" in manifest["audio"] and manifest["audio"]["limiter"] not in SUPPORTED_LIMITERS:
            raise ValueError(f"audio.limiter must be one of {SUPPORTED_LIMITERS}.")
    if manifest.get("sync_mode") in ("paragraph", "timeline"):
        from .tutorial import validate_tutorial

        validate_tutorial(manifest)


def resolve_timeline_plan(
    manifest_path: Path,
    *,
    out_path: Path | None = None,
    tts_mode: str = "silent",
    voicebox_url: str | None = None,
    tts_fallback: str = "silent",
) -> dict:
    """Resolve exact frame windows, durations, and cut timestamps without launching a browser."""
    import tempfile

    import imageio_ffmpeg

    from .narration import estimate_speaking_duration, normalize_scene_clauses
    from .paragraph import build_paragraphs
    from .renderer import plan_fixed_timeline

    m_path = Path(manifest_path).resolve()
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    validate_studio(manifest)
    fps = int(manifest.get("fps", 30))
    sm = manifest.get("sync_mode", "timeline")
    if sm in ("paragraph", "timeline"):
        default_speed = 1.0 if sm == "timeline" else 1.055
        speed = float(manifest.get("render", {}).get("speed", default_speed))
        with tempfile.TemporaryDirectory(prefix="amv_tl_") as td:
            plans = build_paragraphs(
                manifest,
                m_path.parent,
                Path(td) / "voice.wav",
                ffmpeg=imageio_ffmpeg.get_ffmpeg_exe(),
                fps=fps,
                speed=speed,
                tts_mode=tts_mode,
                voicebox_url=voicebox_url,
                tts_fallback=tts_fallback,
            )
    elif sm == "fixed":
        plans, _ = plan_fixed_timeline(
            [(s["key"], s["duration_sec"], s.get("subtitles") or []) for s in manifest["scenes"]], fps
        )
    else:
        plans = []
        cursor_f = 0
        for idx, sc in enumerate(manifest["scenes"]):
            cl = normalize_scene_clauses(sc.get("narration") or "", sc.get("subtitles"), sc.get("clauses"))
            dur = float(
                sc.get("duration_sec")
                or sum(estimate_speaking_duration(c.tts, 0, 0) for c in cl)
                or 2.0
            )
            nf = max(1, round(dur * fps))
            step = (nf / fps) / max(1, len(cl))
            plans.append(
                {
                    "stage_idx": idx,
                    "scene_key": sc["key"],
                    "start_frame": cursor_f,
                    "start_sec": round(cursor_f / fps, 6),
                    "n_frames": nf,
                    "stage_sec": nf / fps,
                    "cuts": [round(i * step * fps) for i in range(max(1, len(cl)))],
                    "cut_secs": [round(i * step, 6) for i in range(max(1, len(cl)))],
                    "cues": [(i * step, (i + 1) * step, c.sub_html) for i, c in enumerate(cl)],
                }
            )
            cursor_f += nf
    total_frames = sum(p["n_frames"] for p in plans)
    result = {
        "fps": fps,
        "frames": total_frames,
        "duration_sec": round(total_frames / fps, 4),
        "stages": plans,
    }
    if out_path is not None:
        resolved_out = Path(out_path).resolve()
        resolved_out.parent.mkdir(parents=True, exist_ok=True)
        resolved_out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
