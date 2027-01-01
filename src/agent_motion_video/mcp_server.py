"""Zero-dependency stdio JSON-RPC 2.0 MCP Server for `agent-motion-video` (`amv mcp`).

Exposes 13 curated Open Director tools with a compact, low-token JSON schema (<10 KB)
built strictly on the Python standard library (zero external MCP SDK required).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO

from . import __version__
from .agent_spec import build_agent_authoring_spec
from .audit import (
    audit_html_anti_slop,
    audit_html_layout_headless,
    audit_manifest_script,
    audit_video_file,
    probe_frames,
    render_styleframes,
)
from .authoring import (
    SUPPORTED_LOOKS,
    SUPPORTED_PROFILES,
    resolve_timeline_plan,
    scaffold_studio,
)
from .blender_3d import (
    SUPPORTED_CAMERA_PRESETS,
    SUPPORTED_MATERIAL_PRESETS,
    SUPPORTED_RENDER_ENGINES,
    render_3d_studio,
)
from .modes import MODE_GUIDES
from .recipes import (
    SHOT_RECIPES,
    build_promo_arc_plan,
    get_recipe,
    list_recipe_categories,
    list_recipes,
)
from .reframe import list_platform_profiles, reframe_project
from .renderer import detect_environment, render_project
from .reverse import reverse_video_to_manifest
from .templates import SUPPORTED_ASPECTS, SUPPORTED_PALETTES, SUPPORTED_THEMES
from .tutorial import soundtrack

MCP_PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "amv_doctor",
        "description": "Probe Python, FFmpeg, Edge/Chrome browser, CJK fonts, Voicebox TTS, Blender 3D, recipe count, and MCP schema size.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "amv_spec",
        "description": "Return the Open Director v2.2 authoring contract (or opt-in mode/blank/legacy AMVKit contract).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "default": ""},
                "aspect": {"type": "string", "enum": list(SUPPORTED_ASPECTS), "default": "16:9"},
                "mode": {"type": "string", "enum": list(MODE_GUIDES)},
                "blank": {"type": "boolean", "default": False},
                "legacy_amvkit": {"type": "boolean", "default": False},
                "theme": {"type": "string", "enum": list(SUPPORTED_THEMES)},
                "palette": {"type": "string", "enum": ["auto", *SUPPORTED_PALETTES]},
            },
        },
    },
    {
        "name": "amv_author",
        "description": "Scaffold an Open Director workspace (profile='open' default) or opt-in tutorial/launch/classic/mode/blank project.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "dir": {"type": "string"},
                "title": {"type": "string"},
                "aspect": {"type": "string", "enum": list(SUPPORTED_ASPECTS)},
                "profile": {"type": "string", "enum": list(SUPPORTED_PROFILES)},
                "look": {"type": "string", "enum": list(SUPPORTED_LOOKS)},
                "mode": {"type": "string", "enum": list(MODE_GUIDES)},
                "blank": {"type": "boolean", "default": False},
                "example": {"type": "string", "enum": ["ocean"]},
            },
            "required": ["dir", "title"],
        },
    },
    {
        "name": "amv_timeline",
        "description": "Resolve exact hybrid timeline frame windows, scene durations, and cut timestamps without launching a browser.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string"},
                "out": {"type": "string"},
                "tts_mode": {"type": "string", "enum": ["edge", "voicebox", "auto", "silent"], "default": "silent"},
                "voicebox_url": {"type": "string"},
                "tts_fallback": {"type": "string", "enum": ["edge", "silent", "none"], "default": "silent"},
            },
            "required": ["manifest"],
        },
    },
    {
        "name": "amv_probe",
        "description": "Render targeted visual review frames by frames ('scene:cue:cp[:t],...'), single scene + samples, or film timestamps 'at'.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string"},
                "out": {"type": "string"},
                "frames": {"type": "string"},
                "scene": {"type": "string"},
                "samples": {"type": "integer", "default": 3},
                "at": {"type": "string"},
                "grid": {"type": "string"},
                "timeline": {"type": "string"},
                "tile_width": {"type": "integer", "default": 960},
                "label": {"type": "boolean", "default": True},
            },
            "required": ["manifest", "out"],
        },
    },
    {
        "name": "amv_soundtrack",
        "description": "Preview mix.wav, voice.wav, captions.srt, and timeline.json with RMS sidechain ducking and SFX (no browser).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string"},
                "out_dir": {"type": "string"},
                "tts_mode": {"type": "string", "enum": ["edge", "voicebox", "auto", "silent"], "default": "silent"},
                "voicebox_url": {"type": "string"},
                "tts_fallback": {"type": "string", "enum": ["edge", "silent", "none"], "default": "edge"},
                "no_bgm": {"type": "boolean", "default": False},
            },
            "required": ["manifest", "out_dir"],
        },
    },
    {
        "name": "amv_audit",
        "description": "Run tiered HTML anti-slop, headless layout/motion/cinema checks, and/or rendered MP4 stream, AV-sync, loudness & black-frame audit.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string"},
                "html": {"type": "string"},
                "video": {"type": "string"},
                "check_layout": {"type": "boolean", "default": False},
                "check_motion": {"type": "boolean", "default": False},
                "check_cinema": {"type": "boolean", "default": False},
                "check_script": {"type": "boolean", "default": False},
                "timeline": {"type": "string"},
                "min_motion_ratio": {"type": "number", "default": 0.015},
                "min_camera_span": {"type": "number", "default": 0.0},
                "strict_html": {"type": "boolean", "default": False},
                "strict_motion": {"type": "boolean", "default": False},
                "samples": {"type": "integer", "default": 4},
                "expected_width": {"type": "integer", "default": 1920},
                "expected_height": {"type": "integer", "default": 1080},
            },
        },
    },
    {
        "name": "amv_render",
        "description": "Render full manifest or single scene slice to H.264/AAC MP4 with incremental scene render cache telemetry.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string"},
                "out": {"type": "string"},
                "scene": {"type": "string"},
                "fps": {"type": "integer"},
                "tts_mode": {"type": "string", "enum": ["edge", "voicebox", "auto", "silent"], "default": "edge"},
                "voicebox_url": {"type": "string"},
                "tts_fallback": {"type": "string", "enum": ["edge", "silent", "none"], "default": "edge"},
                "sync_mode": {"type": "string", "enum": ["atomic", "scene", "timeline", "fixed"]},
                "quality": {"type": "string", "enum": ["draft", "fine"]},
                "capture": {"type": "string", "enum": ["png", "jpeg"]},
                "supersample": {"type": "number"},
                "workers": {"type": "integer"},
                "speed": {"type": "number"},
                "no_bgm": {"type": "boolean", "default": False},
                "bgm_start": {"type": "number"},
                "voice_only_out": {"type": "string"},
                "use_cache": {"type": "boolean", "default": True},
                "cache_dir": {"type": "string"},
            },
            "required": ["manifest", "out"],
        },
    },
    {
        "name": "amv_reframe",
        "description": "Multi-aspect auto-reframe (16:9, 9:16 Douyin safe zones, 1:1, 3:4/4:3 cover stills) from one manifest without duplicating projects.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string"},
                "out_dir": {"type": "string"},
                "profiles": {"type": "string", "default": "bilibili_16x9,douyin_9x16,cover_3x4,cover_4x3"},
                "list_profiles": {"type": "boolean", "default": False},
                "cover_scene": {"type": "string"},
                "cover_t": {"type": "number", "default": 0.55},
                "safe_zone_overlay": {"type": "boolean", "default": False},
                "stills_only": {"type": "boolean", "default": False},
                "plan_only": {"type": "boolean", "default": False},
                "emit_manifests": {"type": "boolean", "default": False},
                "scale": {"type": "number", "default": 1.0},
                "tts_mode": {"type": "string", "enum": ["edge", "voicebox", "auto", "silent"], "default": "edge"},
                "use_cache": {"type": "boolean", "default": True},
                "cache_dir": {"type": "string"},
            },
        },
    },
    {
        "name": "amv_recipes",
        "description": f"Query the {len(SHOT_RECIPES)} built-in Canvas 2D shot recipes, typed parameter schemas, categories, and promo energy-arc planner.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "show", "arc", "categories"], "default": "list"},
                "name": {"type": "string"},
                "category": {"type": "string"},
                "tag": {"type": "string"},
                "duration": {"type": "number", "default": 45.0},
                "fps": {"type": "integer", "default": 30},
            },
        },
    },
    {
        "name": "amv_reverse_plan",
        "description": "Reverse-decompose a reference video (FFmpeg + NumPy) into shot cuts, pacing, provenance, and editable manifest.json (+ optional shots.js).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "video": {"type": "string"},
                "out": {"type": "string"},
                "breakdown_out": {"type": "string"},
                "write_shots": {"type": "boolean", "default": False},
                "title": {"type": "string"},
                "look": {"type": "string", "enum": list(SUPPORTED_LOOKS), "default": "studio_dark"},
                "sync_mode": {"type": "string", "enum": ["fixed", "atomic"], "default": "fixed"},
                "sample_fps": {"type": "number"},
                "min_shot": {"type": "number", "default": 0.35},
                "cut_threshold": {"type": "number", "default": 0.30},
                "detect_dissolve": {"type": "boolean", "default": True},
            },
            "required": ["video", "out"],
        },
    },
    {
        "name": "amv_styleframes",
        "description": "Render an art-direction styleframes contact grid across all scenes before committing to full rendering.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string"},
                "out": {"type": "string"},
                "samples_per_scene": {"type": "integer", "default": 1},
                "cols": {"type": "integer"},
                "tile_width": {"type": "integer", "default": 960},
                "frames_dir": {"type": "string"},
            },
            "required": ["manifest", "out"],
        },
    },
    {
        "name": "amv_render_3d",
        "description": "Render a 3D model (.glb/.obj/.stl/.step) via Blender studio rig or WebGL2 fallback (dry_run supported) into an MP4 clip.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {"type": "string"},
                "out": {"type": "string"},
                "camera": {"type": "string", "enum": list(SUPPORTED_CAMERA_PRESETS), "default": "turntable"},
                "material": {"type": "string", "enum": list(SUPPORTED_MATERIAL_PRESETS), "default": "pcb_dark_gold"},
                "engine": {"type": "string", "enum": list(SUPPORTED_RENDER_ENGINES), "default": "cycles"},
                "duration": {"type": "number", "default": 5.0},
                "fps": {"type": "integer", "default": 30},
                "width": {"type": "integer", "default": 1920},
                "height": {"type": "integer", "default": 1080},
                "samples": {"type": "integer", "default": 48},
                "dof_fstop": {"type": "number", "default": 2.8},
                "script_out": {"type": "string"},
                "blender_exe": {"type": "string"},
                "dry_run": {"type": "boolean", "default": False},
                "fallback_webgl": {"type": "boolean", "default": False},
            },
            "required": ["model", "out"],
        },
    },
]


def schema_size_bytes() -> int:
    """Measure serialized UTF-8 JSON byte size of tools/list schema (for token-budget assertions)."""
    return len(json.dumps({"tools": TOOLS}, ensure_ascii=False).encode("utf-8"))


def get_schema_stats() -> dict[str, Any]:
    """Return compact MCP server schema & token-budget statistics."""
    sz = schema_size_bytes()
    return {
        "server": "agent-motion-video",
        "version": __version__,
        "protocol_version": MCP_PROTOCOL_VERSION,
        "tool_count": len(TOOLS),
        "schema_bytes": sz,
        "schema_kb": round(sz / 1024.0, 2),
        "estimated_tokens": round(sz / 4.0),
        "tools": [t["name"] for t in TOOLS],
    }


def _require_str(args: dict[str, Any], key: str) -> str:
    val = args.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"Missing required string parameter '{key}'.")
    return val


def dispatch_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Dispatch a single MCP tool call to the underlying Open Director engine."""
    if not isinstance(args, dict):
        raise ValueError("Tool arguments must be a JSON object.")

    if name == "amv_doctor":
        env = detect_environment()
        stats = get_schema_stats()
        return {
            "version": __version__,
            "recipe_count": len(SHOT_RECIPES),
            "mcp_tool_count": stats["tool_count"],
            "mcp_schema_bytes": stats["schema_bytes"],
            **env,
        }

    if name == "amv_spec":
        mode = args.get("mode")
        blank = bool(args.get("blank", False))
        theme = args.get("theme")
        palette = args.get("palette")
        legacy = bool(args.get("legacy_amvkit", False))
        use_open = mode is None and not blank and theme is None and palette is None and not legacy
        return build_agent_authoring_spec(
            theme=str(theme or "cinema"),
            palette=str(palette or "auto"),
            topic=str(args.get("topic", "")),
            aspect=str(args.get("aspect", "16:9")),
            mode=mode,
            blank=blank,
            open_director=use_open,
        )

    if name == "amv_author":
        target_dir = Path(_require_str(args, "dir"))
        title = _require_str(args, "title")
        profile = args.get("profile")
        mode = args.get("mode")
        blank = bool(args.get("blank", False))
        example = args.get("example")
        look = args.get("look")
        if profile is None and mode is None and not blank and example is None and look is None:
            eff_profile = "open"
        else:
            eff_profile = str(profile or "classic")
        aspect = str(
            args.get("aspect")
            or ("16:9" if mode or blank or example or eff_profile in ("open", "launch") else "9:16")
        )
        return scaffold_studio(
            target_dir,
            title,
            aspect,
            look=look,
            profile=eff_profile,
            mode=mode,
            blank=blank,
            example=example,
        )

    if name == "amv_timeline":
        manifest = Path(_require_str(args, "manifest"))
        out_path = Path(str(args["out"])) if args.get("out") else None
        return resolve_timeline_plan(
            manifest,
            out_path=out_path,
            tts_mode=str(args.get("tts_mode", "silent")),
            voicebox_url=args.get("voicebox_url"),
            tts_fallback=str(args.get("tts_fallback", "silent")),
        )

    if name == "amv_probe":
        return probe_frames(
            manifest_path=Path(_require_str(args, "manifest")),
            out_path=Path(_require_str(args, "out")),
            frames=args.get("frames"),
            scene=args.get("scene"),
            samples=int(args.get("samples", 3)),
            at_secs=args.get("at"),
            grid_out=Path(str(args["grid"])) if args.get("grid") else None,
            timeline_path=Path(str(args["timeline"])) if args.get("timeline") else None,
            label=bool(args.get("label", True)),
            tile_width=int(args.get("tile_width", 960)),
        )

    if name == "amv_soundtrack":
        return soundtrack(
            Path(_require_str(args, "manifest")),
            Path(_require_str(args, "out_dir")),
            tts_mode=str(args.get("tts_mode", "silent")),
            no_bgm=bool(args.get("no_bgm", False)),
            voicebox_url=args.get("voicebox_url"),
            tts_fallback=str(args.get("tts_fallback", "edge")),
        )

    if name == "amv_audit":
        manifest_arg = Path(str(args["manifest"])) if args.get("manifest") else None
        html_arg = Path(str(args["html"])) if args.get("html") else None
        video_arg = Path(str(args["video"])) if args.get("video") else None
        check_layout = bool(args.get("check_layout", False))
        check_motion = bool(args.get("check_motion", False))
        check_cinema = bool(args.get("check_cinema", False))
        check_script = bool(args.get("check_script", False))
        timeline_arg = Path(str(args["timeline"])) if args.get("timeline") else None
        min_motion_ratio = float(args.get("min_motion_ratio", 0.015))
        min_camera_span = float(args.get("min_camera_span", 0.0))
        strict_html = bool(args.get("strict_html", False))
        strict_motion = bool(args.get("strict_motion", False))

        manifest_obj: dict[str, Any] = {}
        if manifest_arg and manifest_arg.is_file():
            manifest_obj = json.loads(manifest_arg.read_text(encoding="utf-8"))
        if html_arg is None and manifest_arg and (video_arg is None or check_cinema):
            cand_html = manifest_arg.parent / manifest_obj.get("studio_html", "studio.html")
            if cand_html.is_file() or not check_script:
                html_arg = cand_html
        if video_arg is None and html_arg is None and not check_script:
            raise ValueError("amv_audit requires at least one of 'manifest', 'html', or 'video'.")
        if check_script and manifest_arg is None:
            raise ValueError("check_script requires 'manifest'.")
        if check_cinema and html_arg is None:
            raise ValueError("check_cinema requires 'manifest' or 'html'.")

        is_open = manifest_obj.get("profile") == "open" or manifest_obj.get("sync_mode") == "timeline"
        report: dict[str, Any] = {"passed": True}
        if check_script and manifest_arg is not None:
            script_res = audit_manifest_script(manifest_arg, timeline_path=timeline_arg)
            report["script_audit"] = script_res
            report["passed"] = report["passed"] and script_res["passed"]
        if html_arg is not None:
            advisory_only = check_cinema and not (check_layout or check_motion or min_camera_span > 0.0)
            html_res = audit_html_anti_slop(html_arg, strict_style=(strict_html or not is_open))
            report["html_audit"] = html_res
            if not advisory_only:
                report["passed"] = report["passed"] and html_res["passed"]
            if check_cinema or check_layout or check_motion or min_camera_span > 0.0:
                layout_res = audit_html_layout_headless(
                    html_arg,
                    manifest_path=manifest_arg,
                    check_motion=check_motion,
                    check_cinema=check_cinema,
                    min_motion_ratio=min_motion_ratio,
                    min_camera_span=min_camera_span,
                    strict_motion=strict_motion,
                )
                report["layout_audit"] = layout_res
                if advisory_only:
                    report["passed"] = not layout_res["js_errors"] and not layout_res.get("skipped_no_browser")
                else:
                    report["passed"] = report["passed"] and layout_res["passed"]
        if video_arg is not None:
            ew_raw = int(args.get("expected_width", 1920))
            eh_raw = int(args.get("expected_height", 1080))
            vid_res = audit_video_file(
                video_arg,
                sample_count=int(args.get("samples", 4)),
                expected_width=ew_raw if ew_raw > 0 else None,
                expected_height=eh_raw if eh_raw > 0 else None,
            )
            report["video_audit"] = vid_res
            report["passed"] = report["passed"] and vid_res["passed"]
        return report

    if name == "amv_render":
        return render_project(
            manifest_path=Path(_require_str(args, "manifest")),
            out_mp4=Path(_require_str(args, "out")),
            fps_override=int(args["fps"]) if args.get("fps") is not None else None,
            no_bgm=bool(args.get("no_bgm", False)),
            bgm_start_sec=float(args["bgm_start"]) if args.get("bgm_start") is not None else None,
            tts_mode=str(args.get("tts_mode", "edge")),
            sync_mode=args.get("sync_mode"),
            quality=args.get("quality"),
            capture=args.get("capture"),
            supersample=float(args["supersample"]) if args.get("supersample") is not None else None,
            workers=int(args["workers"]) if args.get("workers") is not None else None,
            speed=float(args["speed"]) if args.get("speed") is not None else None,
            voice_only_out=Path(str(args["voice_only_out"])) if args.get("voice_only_out") else None,
            voicebox_url=args.get("voicebox_url"),
            tts_fallback=str(args.get("tts_fallback", "edge")),
            scene_filter=args.get("scene"),
            use_cache=bool(args.get("use_cache", True)),
            cache_dir=Path(str(args["cache_dir"])) if args.get("cache_dir") else None,
        )

    if name == "amv_reframe":
        if bool(args.get("list_profiles", False)):
            return {"profiles": list_platform_profiles()}
        return reframe_project(
            manifest_path=Path(_require_str(args, "manifest")),
            out_dir=Path(_require_str(args, "out_dir")),
            profiles=args.get("profiles"),
            cover_scene=args.get("cover_scene"),
            cover_t=float(args.get("cover_t", 0.55)),
            safe_zone_overlay=bool(args.get("safe_zone_overlay", False)),
            stills_only=bool(args.get("stills_only", False)),
            plan_only=bool(args.get("plan_only", False)),
            emit_manifests=bool(args.get("emit_manifests", False)),
            scale_override=float(args.get("scale", 1.0)),
            tts_mode=str(args.get("tts_mode", "edge")),
            use_cache=bool(args.get("use_cache", True)),
            cache_dir=Path(str(args["cache_dir"])) if args.get("cache_dir") else None,
        )

    if name == "amv_recipes":
        action = str(args.get("action", "list")).lower()
        if action == "list":
            items = list_recipes(category=args.get("category"), tag=args.get("tag"))
            return {"count": len(items), "recipes": items}
        if action == "show":
            return get_recipe(_require_str(args, "name"))
        if action == "arc":
            return build_promo_arc_plan(
                duration_sec=float(args.get("duration", 45.0)),
                fps=int(args.get("fps", 30)),
            )
        if action == "categories":
            cats = list_recipe_categories()
            return {"total_recipes": len(SHOT_RECIPES), "categories": cats}
        raise ValueError(f"Unsupported amv_recipes action '{action}' (expected list|show|arc|categories).")

    if name == "amv_reverse_plan":
        return reverse_video_to_manifest(
            Path(_require_str(args, "video")),
            Path(_require_str(args, "out")),
            breakdown_out=Path(str(args["breakdown_out"])) if args.get("breakdown_out") else None,
            write_shots=bool(args.get("write_shots", False)),
            title=args.get("title"),
            look=str(args.get("look", "studio_dark")),
            sync_mode=str(args.get("sync_mode", "fixed")),
            sample_fps=float(args["sample_fps"]) if args.get("sample_fps") is not None else None,
            min_shot_s=float(args.get("min_shot", 0.35)),
            cut_threshold=float(args.get("cut_threshold", 0.30)),
            detect_dissolve=bool(args.get("detect_dissolve", True)),
        )

    if name == "amv_styleframes":
        return render_styleframes(
            manifest_path=Path(_require_str(args, "manifest")),
            out_image=Path(_require_str(args, "out")),
            samples_per_scene=int(args.get("samples_per_scene", 1)),
            cols=int(args["cols"]) if args.get("cols") is not None else None,
            tile_width=int(args.get("tile_width", 960)),
            frames_dir=Path(str(args["frames_dir"])) if args.get("frames_dir") else None,
        )

    if name == "amv_render_3d":
        return render_3d_studio(
            Path(_require_str(args, "model")),
            Path(_require_str(args, "out")),
            camera=str(args.get("camera", "turntable")),
            duration_sec=float(args.get("duration", 5.0)),
            fps=int(args.get("fps", 30)),
            width=int(args.get("width", 1920)),
            height=int(args.get("height", 1080)),
            material=str(args.get("material", "pcb_dark_gold")),
            engine=str(args.get("engine", "cycles")),
            samples=int(args.get("samples", 48)),
            dof_fstop=float(args.get("dof_fstop", 2.8)),
            script_out=Path(str(args["script_out"])) if args.get("script_out") else None,
            blender_exe=args.get("blender_exe"),
            dry_run=bool(args.get("dry_run", False)),
            fallback_webgl=bool(args.get("fallback_webgl", False)),
        )

    raise KeyError(f"Unknown MCP tool: {name}")


def handle_rpc_request(req: Any) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP message and return response dict (or None for notifications)."""
    if not isinstance(req, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request: expected JSON object."},
        }

    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params")
    if params is None:
        params = {}

    if not isinstance(method, str) or not method:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32600, "message": "Invalid Request: missing string 'method'."},
        }

    if method == "notifications/initialized" or (method.startswith("notifications/") and req_id is None):
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "agent-motion-video", "version": __version__},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        if not isinstance(params, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: expected object."},
            }
        tname = params.get("name", "")
        targs = params.get("arguments")
        if targs is None:
            targs = {}
        if not isinstance(tname, str) or not tname:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid params: missing tool 'name'."},
            }
        try:
            payload = dispatch_tool(tname, targs)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=False)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(
                                {"error": str(exc), "error_type": type(exc).__name__, "tool": tname},
                                ensure_ascii=False,
                            ),
                        }
                    ],
                    "isError": True,
                },
            }

    if req_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(in_stream: TextIO | None = None, out_stream: TextIO | None = None) -> int:
    """Run line-delimited JSON-RPC 2.0 MCP server on stdin/stdout."""
    if in_stream is None and out_stream is None:
        for stream in (sys.stdin, sys.stdout, sys.stderr):
            if hasattr(stream, "reconfigure"):
                try:
                    stream.reconfigure(encoding="utf-8", errors="replace")
                except Exception:
                    pass
    reader = in_stream if in_stream is not None else sys.stdin
    writer = out_stream if out_stream is not None else sys.stdout

    for raw_line in reader:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            writer.write(json.dumps(err, ensure_ascii=False) + "\n")
            writer.flush()
            continue
        resp = handle_rpc_request(req)
        if resp is not None:
            writer.write(json.dumps(resp, ensure_ascii=False) + "\n")
            writer.flush()
    return 0
