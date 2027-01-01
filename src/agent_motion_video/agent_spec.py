"""Machine-verified LLM / Subagent authoring contract (`amv spec`) for agent-motion-video v0.7.0.

Combines the Autonomous Screenwriter & Scene-Adaptive Visual Director (`director.py`) with
the exact `manifest.json` schema, `window.AMVKit` (`window.K`) camera + living-actor signatures,
freeform HTML5 2D Canvas freedom rules, and SafeZone/Motion gate constraints.
"""

from __future__ import annotations

from . import __version__
from .authoring import SUPPORTED_LOOKS
from .director import (
    NARRATIVE_ARCHETYPES,
    PALETTE_SCENE_CATALOG,
    recommend_scene_direction,
    resolve_auto_palette,
)
from .modes import MODE_GUIDES, starter
from .recipes import SHOT_RECIPES
from .templates import SUPPORTED_ASPECTS, SUPPORTED_PALETTES, SUPPORTED_THEMES


def creative_tools(aspect: str) -> dict:
    return {
        "blank": f'amv author --blank --aspect {aspect} --dir film --title "Film"',
        "direction": "先根据题材独立设计世界、角色、事件和声音。样片仅供参考，可完全自创美术、模型、动画、镜头和渲染器。",
        "timeline": "In a blank film, add scenes with key and duration_sec. Supply window.shots[key]({ctx,gl,width,height,scene,t}); t runs from 0 to 1. Score is optional.",
        "assets": 'Optional manifest "studio_assets": {"hull":"art/hull.obj"}. In prepareStudio use amvAssets.get("hull").text(), .bytes or .url.',
        "optional_tools": {
            "AMV3D.Mesh": "grid, sphere, tube, ring, obj, upload. Material names or [roughness, metallic, emission].",
            "AMV3D.stage": "stage(canvas,{name:mesh}) returns draw(camera,actors,lighting). Replace vertex or fragment GLSL or use your own renderer.",
            "AMV3D.camera": "camera(eye,target,{mm,gate,roll,focus,aperture}) returns a basis and lens data.",
            "motion": "AMV3D.spline(points,t), spring(seconds,frequency,damping), follow(path,t,response), chain(path,t,count,length,delay)",
        },
        "review": "amv audit --manifest film/manifest.json --check-cinema. Luma notes are advisory. Use styleframes to judge intent and visual quality.",
        "reference": 'amv author --example ocean --dir study --title "Soundings"',
    }


def build_open_director_spec(topic: str = "", aspect: str = "16:9") -> dict:
    """Zero-template Open Director contract: pure stage, clock, 3D projection, mixing, probe, and gates."""
    return {
        "engine": "agent-motion-video",
        "version": __version__,
        "profile": "open",
        "sync_mode": "timeline",
        "topic": topic or None,
        "aspect": aspect,
        "charter": "docs/AGENT_DIRECTOR_CHARTER.md",
        "create": f'amv author --dir film --title "Title" --aspect {aspect}',
        "principles": [
            "You own 100% of art direction, composition, palette, motion, camera, pacing, and audio.",
            "Write freeform Canvas 2D, AMV3D.stage(glCanvas, ...) with custom GLSL, or raw WebGL2 directly.",
            "Mix visual-only scenes (duration_sec only), spoken scenes (clauses), silent-sub scenes (sub: ''), and custom SFX freely.",
        ],
        "frame_arguments": {
            "graphics": ["ctx", "canvas", "glCanvas", "width", "height", "assets", "figures", "videoFrames", "transparentBase"],
            "timing": ["t", "timeSec", "durationSec", "globalSec", "totalSec", "frame", "globalFrame", "fps", "cuts", "cueIndex", "cueProgress", "cueElapsed", "progress"],
            "optional_on_demand": ["shader (lazy AMVCraft WebGL2)", "craft", "recipes", "launch"],
        },
        "timeline_manifest": {
            "chrome": "{ progress_bar: false, footer: false }",
            "subtitle": "false | { enabled, theme, style, bottom, max_width, font_size, highlight_color }",
            "tts": "{ voice, rate: '+0%', tighten_pauses: false, voice_eq: false }",
            "bgm": "{ enabled, file, gain, start_sec, vocal_pocket_eq, outro_fade_sec: 0.0, ducking: { enabled, depth_db, attack_ms, release_ms } }",
            "audio": "{ voice_gain: 1.0, limiter: 'transparent' | 'soft_clip' | 'none' }",
            "sfx": "[{ file | accent, scene, clause?, at_sec?, offset_sec?, gain?, pan?: -1..1, duck?: false }]",
            "scene_audit": "{ allow_offscreen_text?: bool, allow_subtitle_overlap?: bool, allow_hold?: bool }",
            "scene_video": "{ file, trim: [start, end], speed, fit, crop, loop, audio_gain }",
            "scene_transition": "cut | crossfade | zoom_through | { type: 'wipe', direction, duration_sec }",
        },
        "amv3d_primitives": [
            "new AMV3D.Mesh(): grid, sphere, tube, ring, quad, box, disc, obj, upload",
            "AMV3D.camera(eye, target, { mm, gate, roll, focus, aperture })",
            "AMV3D.project(cam, [x, y, z], width, height) -> { x, y, depth, visible }",
            "AMV3D.stage(glCanvas, models, { vertex, fragment, alpha })",
            "AMV3D.spline / spring / follow / chain",
        ],
        "workflow": [
            "amv author --dir film --title 'Title'",
            "amv timeline --manifest film/manifest.json --out film/timeline.json --tts-mode silent",
            "amv probe --manifest film/manifest.json --scene opening --samples 4 --out film/probe_open.jpg",
            "amv probe --manifest film/manifest.json --frames 'opening:0:0.5,main:1:0.8' --out film/probe_grid.jpg",
            "amv render --manifest film/manifest.json --scene opening --out film/opening.mp4 --tts-mode silent",
            "amv soundtrack --manifest film/manifest.json --out-dir film/listen --tts-mode edge",
            "amv audit --manifest film/manifest.json --check-layout --check-motion",
            "amv render --manifest film/manifest.json --out film/final.mp4 --voice-only-out film/dry.mp4 --capture png",
            "amv reframe --manifest film/manifest.json --out-dir film/exports --profiles bilibili_16x9,douyin_9x16,cover_3x4,cover_4x3",
            "amv audit --video film/final.mp4",
        ],
        "incremental_scene_cache": {
            "default_dir": "<project>/.amv_cache/scenes",
            "flags": ["--cache-dir <path>", "--no-cache"],
            "behavior": "Content-addressed per-scene H.264 chunk caching with scoped shots.js hashing & lossless -c:v copy splice.",
        },
        "multi_aspect_reframe": {
            "command": "amv reframe --manifest film/manifest.json --out-dir exports --profiles 16:9,9:16,cover_3x4,cover_4x3",
            "profiles": ["bilibili_16x9", "douyin_9x16", "square_1x1", "cover_3x4", "cover_4x3", "cover_16x9"],
        },
        "mcp_server": {
            "command": "amv mcp",
            "schema_stats": "amv mcp --schema-stats",
            "transport": "stdio JSON-RPC 2.0 (zero external SDK)",
        },
        "recipe_catalog": {
            "count": len(SHOT_RECIPES),
            "command": "amv recipes list|show|arc|categories",
        },
        "legacy_note": "Legacy templates/palettes/AMVKit are demoted and opt-in only via `--theme`, `--palette`, `--profile tutorial|launch`, or `--legacy-amvkit`.",
    }


def build_agent_authoring_spec(
    theme: str = "cinema",
    palette: str = "auto",
    topic: str = "",
    aspect: str = "16:9",
    mode: str | None = None,
    blank: bool = False,
    open_director: bool = False,
) -> dict:
    """Return structured JSON specification for LLM/Subagent authoring."""
    if open_director and mode is None and not blank:
        if aspect not in SUPPORTED_ASPECTS:
            raise ValueError(f"Unsupported aspect '{aspect}'. Choose from {SUPPORTED_ASPECTS}.")
        return build_open_director_spec(topic=topic, aspect=aspect)
    if theme not in SUPPORTED_THEMES:
        raise ValueError(f"Unsupported theme '{theme}'. Choose from {SUPPORTED_THEMES}.")
    if aspect not in SUPPORTED_ASPECTS:
        raise ValueError(f"Unsupported aspect '{aspect}'. Choose from {SUPPORTED_ASPECTS}.")

    if blank:
        if mode is not None:
            raise ValueError("Choose --blank or --mode.")
        tools = creative_tools(aspect)
        tools.pop("reference")
        return {
            "engine": "agent-motion-video",
            "version": __version__,
            "topic": topic,
            "aspect": aspect,
            "create": tools.pop("blank"),
            **tools,
            "project": "Edit manifest.json and shots.js. Load reusable assets once in async window.prepareStudio(manifest). Derive motion from t for seeking and parallel renders.",
            "sound": "Optional audio.voice_track points to a project-local mix. Set render.speed=1 for a real-time score.",
            "preview": "amv styleframes --manifest film/manifest.json --samples-per-scene 3 --out review.jpg",
            "render": "amv render --manifest film/manifest.json --capture png --out film.mp4",
        }
    if mode is not None:
        width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
        sample = starter(mode, topic, width, height)
        return {
            "engine": "agent-motion-video",
            "version": __version__,
            "video_modes": MODE_GUIDES,
            "creative_tools": creative_tools(aspect),
            "mode": mode,
            **MODE_GUIDES[mode],
            "topic": topic,
            "aspect": aspect,
            "create": f'amv author --mode {mode} --aspect {aspect} --dir film --title "Film"',
            "example_manifest": sample,
            "workflow": [
                "Choose a blank project or adapt any parts of an example. Invent assets, shots and sound for the subject.",
                "Use window.prepareStudio(manifest) for reusable resources.",
                "Implement window.shots[key]({ctx,width,height,t,scene,cueIndex,cueProgress}) deterministically.",
                "amv styleframes --manifest film/manifest.json --out review.jpg",
                "amv audit --manifest film/manifest.json --check-cinema",
                "amv render --manifest film/manifest.json --quality fine --out film.mp4",
                "amv audit --video film.mp4",
            ],
        }

    resolved_palette = resolve_auto_palette(palette=palette, title=topic, theme=theme)
    if resolved_palette not in SUPPORTED_PALETTES:
        raise ValueError(f"Unsupported palette '{palette}'. Choose from {SUPPORTED_PALETTES} or 'auto'.")

    direction = recommend_scene_direction(topic=topic, aspect=aspect)

    return {
        "engine": "agent-motion-video",
        "version": __version__,
        "creative_tools": creative_tools(aspect),
        "tutorial": {
            "create": "amv author --profile tutorial --aspect 16:9 --dir ./lesson --title Subject",
            "preview": "amv soundtrack --manifest ./lesson/manifest.json --out-dir ./listen",
            "timing": "One continuous take per scene. Split clauses at word boundaries. Include punctuation and spaces in tts. Wrap emphasis in *pairs* in sub.",
            "controls": "scene.music_gain is linear. Scene/clause accent: step, cut, confirm, keys, ready. cueIndex tracks the spoken clause.",
        },
        "original_studio": "Use `amv author --look <studio_dark|editorial_paper|optical_macro|ink_gold>` and preview art direction with `amv styleframes` before full rendering.",
        "visual_craft_v1": {
            "supported_looks": list(SUPPORTED_LOOKS),
            "dual_layer_stage": "Bottom #gl-canvas (WebGL2/GLSL shaders) + middle #hero-canvas (2D optics/typography/2.5D images) + Look-Dev #post-canvas (paper texture, thresholded optical bloom, vignette, deterministic film grain, optional render.motion_blur_samples) + top adaptive #subtitle.",
            "builtin_shaders": ["volumetric_fog", "studio_backdrop", "ink_wash", "caustics_optics"],
            "craft_helpers": [
                "shader.preset(name, uniforms) / shader.compile(id, glsl) / shader.draw(id, uniforms)",
                "craft.fx.paperTexture / glassPanel / droplet / lightBeam / inkStroke / depthImage / camera",
                "craft.type.headline / callout",
                "craft.transition.curtain",
            ],
            "styleframe_gate": "amv styleframes --manifest manifest.json --out styleframes.png --samples-per-scene 1",
        },
        "topic": topic or None,
        "recommended_theme": direction["recommended_theme"] if topic else theme,
        "recommended_palette": resolved_palette,
        "suggested_scene_palette_arc": direction["suggested_scene_palette_arc"],
        "recommended_narrative_archetype": direction["recommended_archetype"],
        "archetype_blueprint": direction["archetype_blueprint"],
        "creative_freedom_principles": direction["creative_freedom_principles"],
        "supported_themes": list(SUPPORTED_THEMES),
        "supported_palettes": list(SUPPORTED_PALETTES),
        "supported_aspects": list(SUPPORTED_ASPECTS),
        "palette_scene_catalog": PALETTE_SCENE_CATALOG,
        "narrative_archetypes": NARRATIVE_ARCHETYPES,
        "per_scene_palette_switching": (
            "Each scene in `manifest.json` (`scenes[i]`) may set its own `\"palette\": \"<name>\"` "
            "(e.g. Act 1 `reticle` mystery hook -> Act 2 `blueprint` or `studio_teal` deep dive -> "
            "Act 3 `daylight` or `nordic` synthesis). Omitted scenes revert deterministically to top-level `manifest.palette`."
        ),
        "bundled_signature_bgm": (
            "Every project defaults to `render.speed = 1.05` (applied to video+voice first) and `bgm.mode = 'bundled'`, "
            "automatically mixing 1.00x original-tempo `assets/default_bgm.mp3` trimmed to exact post-speed duration at "
            "calibrated `-12.5 dB` under-voice (`~ -21.8 dBFS` speech-gap bed matching `画板过程完美素材`, `-4.5 dB @ 1650Hz` vocal pocket)."
        ),
        "safe_zone_1080p_cinema": {
            "canvas_width": 1920,
            "canvas_height": 1080,
            "safe_x": [96, 1824],
            "safe_y": [154, 924],
            "top_hud_reserved_y": [0, 145],
            "bottom_subtitle_reserved_y": [935, 1080],
            "min_gap_between_actors_px": 36,
        },
        "camera_and_canvas_freedom_rules": [
            "Design an original script and visual layout for the topic — NEVER copy a fixed warm-white template blindly.",
            "Wrap each scene in `K.cueCamera(ctx, cueIndex, cueProgress, stops, () => { ... })` with 2-4 distinct `{ focusX, focusY, zoom, spotlightR }` stops (`camera_zoom_span >= 0.04` or `camera_pan_px >= 40`).",
            "Freely mix `AMVKit` high-level actors with bespoke HTML5 2D Canvas procedural drawings (custom geometry, animated state machines, vector fields, particle flows) inside the camera callback!",
            "Update top-right live telemetry via `K.setHudMetrics(val1Str, val2Str)` (always pass formatted strings, never raw objects).",
        ],
        "amvkit_v07_signatures": {
            "camera_and_math": [
                "K.cueCamera(ctx, cueIndex, cueProgress, [{ focusX, focusY, zoom, entranceZoom, spotlightR }], () => { ... })",
                "K.setHudMetrics(val1Str, val2Str)",
                "K.rollingNumber(from, to, progress, { decimals, prefix, suffix, log })",
                "K.spring(t, 'gentle' | 'bouncy' | 'snappy')",
                "K.stagger(index, progress, delayStep, span)",
                "K.subProgress(t, t0, t1)",
                "K.lerp(a, b, t)",
                "K.clamp(v, a, b)",
            ],
            "living_physics_and_circuit_actors": [
                "K.drawCrystalClock(ctx, { id, x, y, w, h, title, badge, crystalLabel, capLabel, divRatio, divLabel, pulseT, frameless })",
                "K.drawFilterStage(ctx, { id, x, y, w, h, mode: 'lc_lowpass'|'ferrite_bead'|'rc_delay', title, cutoffLabel, seriesLabel, shuntLabel, inLabel, outLabel, cleanProgress, pulseT, frameless })",
                "K.drawBalunStage(ctx, { id, x, y, w, h, title, readout, tx1Label, tx2Label, balunTitle, balunSub, feedLabel, showCard, cardLabel, rxActive, rxLabel, pulseT, frameless })",
                "K.drawSpectrumBars(ctx, { id, x, y, w, h, title, cutoffText, cutoffU, filterProgress, pulseT, bars: [{ label, raw, filtered, color }], frameless })",
                "K.drawPinBus(ctx, { id, x, y, w, h, title, strapBadge, pulseT, lanes: [{ name, dir: 'right'|'left', kind: 'clock'|'data'|'ctrl'|'irq', color }], frameless })",
                "K.drawPcbStackup(ctx, { id, x, y, w, h, title, badge, chipLabel, pulseT, frameless })",
                "K.drawChipActor(ctx, { id, x, y, w, h, chipCode, badge, title, accent, active, pulseT, appear })",
                "K.drawWaveScope(ctx, { id, x, y, w, h, title, readout, active, accent, phase, series: [{ color, width, fn: (u, ph) => number }] })",
                "K.drawPhysicalMorph(ctx, { id, x, y, w, h, title, fromLabel, fromSub, toLabel, toPercent, targetScale, morph, pulseT })",
                "K.drawTransformer(ctx, { id, x, y, w, h, title, primaryLabel, gapLabel, secondaryLabel, gapWidth, flux, pulseT })",
                "K.drawOptocoupler(ctx, { id, x, y, w, h, active, direction, pulseT })",
                "K.drawEvolvingPath(ctx, { points: [[x,y], ...], progress, color, width, particles, pulseT, label, labelDy })",
                "K.drawCircumscribe(ctx, { x, y, w, h, color, pulseT })",
                "K.drawCompareBars(ctx, { id, x, y, w, h, title, progress, items: [{ label, value, max, displayValue, color }] })",
            ],
        },
        "quality_gates": [
            "uv run amv audit --html studio.html --manifest manifest.json --check-layout --check-motion --min-motion-ratio 0.020 --min-camera-span 0.04",
            "uv run amv render --manifest manifest.json --out film.mp4 --capture png --supersample 1.5 --workers 3 --voice-only-out film_voice.mp4",
            "uv run amv contact-sheet --video film.mp4 --out qa_3x3.jpg --cols 3 --rows 3",
        ],
        "fusion_capabilities": {
            "native_video_track": "scene.video supports local .mp4/.webm/.mov with trim:[start,end], speed (0.25..8.0), fit:cover|contain, crop:[x,y,w,h], loop, audio_gain (default 0.0 muted).",
            "launch_mode": "amv author --profile launch creates a 100% full-bleed keynote studio with 4 optional operators (full_bleed, split_wipe, cinema_pan, hero_kpi) and scene.transition (cut|crossfade|zoom_through|wipe).",
            "blender_3d_bridge": "amv render-3d --model board.glb --out orbit.mp4 [--camera turntable|macro_sweep|top_tilt --material pcb_dark_gold --dry-run --fallback-webgl].",
            "footage_editing": "amv footage {probe|trim|concat|align-audio|compose|render-edl|grade} (video-use MIT primitives: speed ramp, 30ms fades, signalstats auto-grade, hybrid motion overlays, subtitles-last, -14 LUFS loudnorm).",
            "reference_reverse": "amv reverse --video ref.mp4 --out manifest.json [--breakdown-out breakdown.json --write-shots] (rea-video Apache-2.0 heuristics, zero OpenCV).",
            "shot_recipes": f"window.AMVRecipes ({len(SHOT_RECIPES)} zero-dependency Canvas 2D recipes). Query via `amv recipes list|show|arc|categories`.",
            "local_tts": "amv tts {probe|voices} and --tts-mode {edge|voicebox|auto|silent} [--voicebox-url URL --tts-fallback edge|silent|none] (Voicebox MIT OpenAI-compatible HTTP adapter).",
        },
    }
