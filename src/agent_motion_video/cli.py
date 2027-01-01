"""Command-line interface for agent-motion-video (`amv` / `agent-motion-video`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .agent_spec import build_agent_authoring_spec
from .audit import (
    audit_html_anti_slop,
    audit_html_layout_headless,
    audit_manifest_script,
    audit_video_file,
    generate_contact_sheet,
    probe_frames,
    render_styleframes,
)
from .authoring import SUPPORTED_LOOKS, resolve_timeline_plan, scaffold_studio
from .beat_bgm import (
    DEFAULT_BEAT_OFFSET_SEC,
    DEFAULT_BEAT_SEC,
    DEFAULT_UNDER_VOICE_DB,
    build_beat_grid,
    mix_narration_and_bgm,
    synthesize_vibe_bgm_wav,
)
from .director import recommend_scene_direction
from .modes import MODE_GUIDES
from .renderer import detect_environment, render_project
from .showcase import export_showcase
from .templates import SUPPORTED_ASPECTS, SUPPORTED_PALETTES, SUPPORTED_THEMES, scaffold_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="amv",
        description="Deterministic 30/60fps HTML5 Canvas + Headless Chromium/Edge motion & explainer video engine.",
    )
    parser.add_argument("--version", action="version", version=f"agent-motion-video {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. detect / doctor
    sub.add_parser("detect", help="Inspect Python, ffmpeg, Edge/Chrome, and CJK font readiness.")
    sub.add_parser("doctor", help="Inspect full Open Director readiness (environment, recipe count, MCP schema stats).")

    # 2. init
    p_init = sub.add_parser(
        "init", help="Scaffold a runnable manifest.json + anti-AI-slop studio.html project."
    )
    p_init.add_argument("--dir", required=True, type=Path, help="Target project directory.")
    p_init.add_argument("--title", default="Code-Driven Product Demo", help="Project display title.")
    p_init.add_argument(
        "--theme",
        choices=list(SUPPORTED_THEMES),
        default="cinema",
        help="Visual layout theme: 'vibe' (borderless Vibe知识大赏 cinema + serif subtitles), 'cinema' (HUD stage), or 'split'.",
    )
    p_init.add_argument(
        "--palette",
        choices=["auto", *SUPPORTED_PALETTES],
        default="auto",
        help="Scene palette ('auto' picks by title/topic, or choose from 10 studio palettes: obsidian, blueprint, studio_teal, nordic, daylight, paper, theater, cosmos, reticle, warmnet).",
    )
    p_init.add_argument(
        "--aspect",
        choices=list(SUPPORTED_ASPECTS),
        default="16:9",
        help="Video aspect ratio: '16:9' (1920x1080 landscape) or '9:16' (1080x1920 vertical Douyin/Reels).",
    )
    p_init.add_argument("--force", action="store_true", help="Overwrite existing scaffold files.")

    # 3. beat-grid
    p_beat = sub.add_parser("beat-grid", help="Compute Vibe-Coding or custom BPM beat/bar timestamps.")
    p_beat.add_argument(
        "--duration", required=True, type=float, help="Target timeline duration in seconds."
    )
    p_beat.add_argument(
        "--beat-sec", default=DEFAULT_BEAT_SEC, type=float, help="Seconds per beat (default 1.0628)."
    )
    p_beat.add_argument(
        "--offset-sec",
        default=DEFAULT_BEAT_OFFSET_SEC,
        type=float,
        help="Downbeat offset in seconds (default 0.092).",
    )
    p_beat.add_argument("--bpm", default=None, type=float, help="Optional BPM override (60 / bpm).")

    # 4. synth-bgm
    p_synth = sub.add_parser(
        "synth-bgm", help="Synthesize royalty-free stereo Vibe-Coding minimal electronic BGM WAV."
    )
    p_synth.add_argument("--out", required=True, type=Path, help="Output .wav path.")
    p_synth.add_argument("--duration", default=30.0, type=float, help="Duration in seconds (default 30).")
    p_synth.add_argument("--beat-sec", default=DEFAULT_BEAT_SEC, type=float, help="Beat period in seconds.")
    p_synth.add_argument(
        "--offset-sec", default=DEFAULT_BEAT_OFFSET_SEC, type=float, help="Initial downbeat offset."
    )

    # 5. mix-bgm
    p_mix = sub.add_parser(
        "mix-bgm", help="Mix narration audio/video with bundled/custom BGM, vocal-pocket EQ, and auto-trimming."
    )
    p_mix.add_argument("--video", required=True, type=Path, help="Input MP4 video or voiceover WAV/MP3.")
    p_mix.add_argument(
        "--bgm",
        default=None,
        type=Path,
        help="Optional BGM WAV/MP3 file (defaults to bundled project assets/default_bgm.mp3).",
    )
    p_mix.add_argument("--out", required=True, type=Path, help="Output mixed MP4/WAV path.")
    p_mix.add_argument(
        "--bgm-start",
        default=0.0,
        type=float,
        help="Start offset in seconds inside the BGM track before trimming to video duration (default 0.0).",
    )
    p_mix.add_argument(
        "--under-voice-db",
        default=DEFAULT_UNDER_VOICE_DB,
        type=float,
        help=f"Target BGM level under active speech (default {DEFAULT_UNDER_VOICE_DB} dB, calibrated to Perfect Reference).",
    )
    p_mix.add_argument(
        "--no-vocal-pocket",
        action="store_true",
        help="Disable the -6dB @ 1650Hz vocal-clarity EQ pocket on the BGM stem.",
    )
    p_mix.add_argument(
        "--voice-only-out", default=None, type=Path, help="Optional clean voice-only backup output."
    )

    # 6. render
    p_render = sub.add_parser(
        "render", help="Render manifest.json + studio.html into a 1080p H.264/AAC MP4."
    )
    p_render.add_argument("--manifest", required=True, type=Path, help="Path to project manifest.json.")
    p_render.add_argument("--out", required=True, type=Path, help="Output MP4 file path.")
    p_render.add_argument(
        "--fps", default=None, type=int, help="Optional frame rate override (e.g. 30 or 60)."
    )
    p_render.add_argument("--no-bgm", action="store_true", help="Disable BGM mixing.")
    p_render.add_argument(
        "--bgm-start",
        default=None,
        type=float,
        help="Optional start offset in seconds inside bundled/custom BGM track before trimming to video duration.",
    )
    p_render.add_argument(
        "--tts-mode",
        choices=["edge", "voicebox", "auto", "silent"],
        default="edge",
        help="TTS backend: 'edge' (Microsoft neural), 'voicebox' (local Voicebox server), 'auto' (Voicebox if online else fallback), or 'silent'.",
    )
    p_render.add_argument(
        "--voicebox-url",
        default=None,
        help="Optional local Voicebox base URL (defaults to AMV_VOICEBOX_URL or http://127.0.0.1:17493).",
    )
    p_render.add_argument(
        "--tts-fallback",
        choices=["edge", "silent", "none"],
        default="edge",
        help="Fallback backend when --tts-mode voicebox|auto cannot reach Voicebox (default: edge).",
    )
    p_render.add_argument(
        "--sync-mode",
        choices=["atomic", "scene", "timeline", "fixed"],
        default=None,
        help="Choose clause, scene, timeline or fixed timing.",
    )
    p_render.add_argument(
        "--scene",
        default=None,
        help="Optional single scene key to render quickly with its exact sliced audio window.",
    )
    p_render.add_argument("--quality", choices=["draft", "fine"], help="Override the export quality for this run.")
    p_render.add_argument(
        "--capture",
        choices=["png", "jpeg"],
        default=None,
        help="Frame pipe format: 'png' (lossless RGB 4:4:4) or 'jpeg' (fast draft).",
    )
    p_render.add_argument(
        "--supersample",
        default=None,
        type=float,
        help="Device scale factor supersampling (e.g. 1.5 for 2880x1620 -> Lanczos 1080p).",
    )
    p_render.add_argument(
        "--workers",
        default=None,
        type=int,
        help="Parallel browser worker processes across scenes (e.g. 4 or 5).",
    )
    p_render.add_argument(
        "--speed",
        default=None,
        type=float,
        help="A/V locked playback speed applied to video+voice before 1.0x BGM mix (defaults to manifest render.speed = 1.05).",
    )
    p_render.add_argument(
        "--voice-only-out", default=None, type=Path, help="Optional voice-only MP4 stem output."
    )
    p_render.add_argument(
        "--cache-dir",
        default=None,
        type=Path,
        help="Optional directory for content-addressed per-scene render cache (default: <project>/.amv_cache/scenes).",
    )
    p_render.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable content-addressed scene render cache and force full re-render.",
    )

    # 7. audit
    p_audit = sub.add_parser(
        "audit", help="Verify rendered MP4 streams/frames, HTML anti-slop hygiene, and optional AMVKit layout overlap."
    )
    p_audit.add_argument("--check-cinema", action="store_true", help="Add advisory luminance and continuity notes for a Studio manifest.")
    p_audit.add_argument("--video", default=None, type=Path, help="Rendered MP4 video path to inspect.")
    p_audit.add_argument("--html", default=None, type=Path, help="Optional studio.html template to lint.")
    p_audit.add_argument(
        "--manifest",
        default=None,
        type=Path,
        help="Optional manifest.json for headless --check-layout scene/cue stepping.",
    )
    p_audit.add_argument(
        "--check-layout",
        action="store_true",
        help="Run headless browser across scenes/cues to catch JS errors, AMVKit overlaps, and safe-zone breaches.",
    )
    p_audit.add_argument(
        "--check-motion",
        action="store_true",
        help="Enforce minimum SafeZone inter-frame motion energy so static PPT-like slides fail audit.",
    )
    p_audit.add_argument(
        "--min-motion-ratio",
        default=0.015,
        type=float,
        help="Minimum active SafeZone pixel change ratio per scene when --check-motion is set (default 0.015).",
    )
    p_audit.add_argument(
        "--min-camera-span",
        default=0.0,
        type=float,
        help="Optional minimum camera zoom span (or >=40px focus pan) per scene to enforce K.cueCamera choreography.",
    )
    p_audit.add_argument(
        "--strict-html",
        action="store_true",
        help="Fail on HTML CSS aesthetic regex checks even in open/timeline mode.",
    )
    p_audit.add_argument(
        "--strict-motion",
        action="store_true",
        help="Fail on low-motion holds even in open/timeline mode.",
    )
    p_audit.add_argument(
        "--check-script",
        action="store_true",
        help="Run zero-browser pre-render QA checking subtitle pace vs voiceover rate, text overflow budget, and A/V duration drift.",
    )
    p_audit.add_argument(
        "--timeline",
        default=None,
        type=Path,
        help="Optional resolved timeline.json for exact cue/frame drift verification with --check-script.",
    )
    p_audit.add_argument(
        "--max-cps",
        default=6.5,
        type=float,
        help="Max comfortable effective chars/sec for --check-script (default 6.5).",
    )
    p_audit.add_argument(
        "--max-av-drift",
        default=0.6,
        type=float,
        help="Max allowed total A/V duration drift in seconds for --check-script (default 0.6).",
    )
    p_audit.add_argument(
        "--strict-script",
        action="store_true",
        help="Escalate --check-script warnings (pace/overflow/drift advisories) into hard failures.",
    )
    p_audit.add_argument("--samples", default=4, type=int, help="Number of frames to sample across video.")
    p_audit.add_argument(
        "--expected-width", default=1920, type=int, help="Expected frame width (0 to skip)."
    )
    p_audit.add_argument(
        "--expected-height", default=1080, type=int, help="Expected frame height (0 to skip)."
    )

    # 8. contact-sheet
    p_cs = sub.add_parser(
        "contact-sheet", help="Generate a cols x rows keyframe contact-sheet grid image from a rendered MP4."
    )
    p_cs.add_argument("--video", required=True, type=Path, help="Input MP4 video path.")
    p_cs.add_argument("--out", required=True, type=Path, help="Output contact-sheet image (.jpg/.png).")
    p_cs.add_argument("--cols", default=4, type=int, help="Grid columns (default 4).")
    p_cs.add_argument("--rows", default=4, type=int, help="Grid rows (default 4).")
    p_cs.add_argument("--tile-width", default=480, type=int, help="Per-cell thumbnail width in px (default 480).")

    # 9. spec (Open Director contract by default; legacy AMVKit contract when explicitly requested)
    p_spec = sub.add_parser(
        "spec", help="Output Open Director contract by default, or legacy AMVKit contract with --theme/--palette/--legacy-amvkit."
    )
    spec_source = p_spec.add_mutually_exclusive_group()
    spec_source.add_argument("--mode", choices=tuple(MODE_GUIDES))
    spec_source.add_argument("--blank", action="store_true", help="Film interfaces without reference scenes or preset direction.")
    p_spec.add_argument("--legacy-amvkit", action="store_true", help="Output legacy v0.7 AMVKit/palette/archetype specification.")
    p_spec.add_argument("--theme", choices=list(SUPPORTED_THEMES), default=None, help="Optional legacy theme.")
    p_spec.add_argument(
        "--palette",
        choices=["auto", *SUPPORTED_PALETTES],
        default=None,
        help="Optional legacy palette.",
    )
    p_spec.add_argument("--topic", default="", help="Optional video topic/title.")
    p_spec.add_argument("--aspect", choices=list(SUPPORTED_ASPECTS), default="16:9", help="Aspect ratio.")

    # 10. director-brief (Autonomous Screenwriter & Visual Mood Director)
    p_dir = sub.add_parser(
        "director-brief",
        help="Generate an autonomous screenwriting archetype, 10-palette scene mood recommendation, and multi-scene arc for any topic.",
    )
    p_dir.add_argument("--topic", required=True, help="Video topic, question, or system to explain.")
    p_dir.add_argument("--aspect", choices=list(SUPPORTED_ASPECTS), default="16:9", help="Aspect ratio.")

    p_author = sub.add_parser("author", help="Create a blank studio or use --mode for a ready-to-render film.")
    p_author.add_argument("--dir", required=True, type=Path, help="Project directory.")
    p_author.add_argument("--title", required=True, help="Film title.")
    p_author.add_argument("--aspect", choices=SUPPORTED_ASPECTS)
    p_author.add_argument("--mode", choices=tuple(MODE_GUIDES), help="Create a ready-to-render film starter.")
    p_author.add_argument("--blank", action="store_true", help="Empty fixed timeline without a preset, voice or score.")
    p_author.add_argument("--example", choices=["ocean"], help="Copy an editable example.")
    gallery = sub.add_parser("showcase", help="Export all three modes as one standalone HTML preview.")
    gallery.add_argument("--example", choices=["ocean"])
    gallery.add_argument("--out", required=True, type=Path)
    sub.add_parser("modes", help="List film modes.")
    p_author.add_argument("--profile", choices=["open", "classic", "tutorial", "launch"], default=None,
                          help="Studio profile: default 'open' (zero-template hybrid timeline), 'launch', 'tutorial', or 'classic'.")
    p_timeline = sub.add_parser(
        "timeline", help="Resolve exact frame windows, durations, and cut timestamps without launching a browser."
    )
    p_timeline.add_argument("--manifest", required=True, type=Path)
    p_timeline.add_argument("--out", default=None, type=Path, help="Optional path to write timeline.json.")
    p_timeline.add_argument("--tts-mode", choices=["edge", "voicebox", "auto", "silent"], default="silent")
    p_timeline.add_argument("--voicebox-url", default=None)
    p_timeline.add_argument("--tts-fallback", choices=["edge", "silent", "none"], default="silent")

    p_probe = sub.add_parser(
        "probe", help="Render targeted frames by scene:cue:cp, single scene, or film timestamps for rapid visual review."
    )
    p_probe.add_argument("--manifest", required=True, type=Path)
    p_probe.add_argument("--out", required=True, type=Path, help="Output folder (for PNGs) or grid image path (.jpg/.png).")
    p_probe.add_argument("--frames", default=None, help="Comma list: scene:cue:cp[:t],...")
    p_probe.add_argument("--scene", default=None, help="Sample evenly within a single scene key.")
    p_probe.add_argument("--samples", default=3, type=int, help="Number of samples when using --scene (default 3).")
    p_probe.add_argument("--at", default=None, help="Comma list of film timestamps in seconds.")
    p_probe.add_argument("--grid", default=None, type=Path, help="Optional combined contact-grid image output.")
    p_probe.add_argument("--timeline", default=None, type=Path, help="Optional timeline.json for exact --at mapping.")
    p_probe.add_argument("--tile-width", default=960, type=int)
    p_probe.add_argument("--no-label", action="store_true", help="Do not stamp scene/time badges onto grid cells.")
    p_audio = sub.add_parser("soundtrack", help="Preview a tutorial mix, dry voice, SRT and frame timeline.")
    p_audio.add_argument("--manifest", required=True, type=Path)
    p_audio.add_argument("--out-dir", required=True, type=Path)
    p_audio.add_argument("--tts-mode", choices=["edge", "voicebox", "auto", "silent"], default="edge")
    p_audio.add_argument("--voicebox-url", default=None)
    p_audio.add_argument("--tts-fallback", choices=["edge", "silent", "none"], default="edge")
    p_audio.add_argument("--no-bgm", action="store_true")
    p_author.add_argument(
        "--look",
        choices=list(SUPPORTED_LOOKS),
        default=None,
        help="Optional visual craft look-dev preset: studio_dark, editorial_paper, optical_macro, ink_gold, or none.",
    )

    p_sf = sub.add_parser(
        "styleframes",
        help="Render high-resolution art-direction styleframes directly from manifest + studio HTML before full rendering.",
    )
    p_sf.add_argument("--manifest", required=True, type=Path, help="Path to project manifest.json.")
    p_sf.add_argument("--out", required=True, type=Path, help="Output styleframes grid image (.png/.jpg).")
    p_sf.add_argument(
        "--samples-per-scene",
        default=1,
        type=int,
        help="Number of key poses sampled per scene (1=hero mid, 2=early+late, 3=start/mid/end).",
    )
    p_sf.add_argument("--cols", default=None, type=int, help="Optional grid column override.")
    p_sf.add_argument(
        "--tile-width", default=960, type=int, help="Per-cell width in px for crisp art review (default 960)."
    )
    p_sf.add_argument(
        "--frames-dir", default=None, type=Path, help="Optional directory to also save full-resolution individual PNGs."
    )

    # 11. footage (video-use editing primitives & hybrid EDL composer)
    p_ft = sub.add_parser(
        "footage",
        help="Real-footage editing primitives (probe, trim, concat, grade, align-audio, compose, render-edl).",
    )
    ft_sub = p_ft.add_subparsers(dest="footage_cmd", required=True)

    p_ft_probe = ft_sub.add_parser("probe", help="Inspect clip resolution, rational FPS, rotation, HDR, and audio.")
    p_ft_probe.add_argument("--input", required=True, type=Path)

    p_ft_trim = ft_sub.add_parser("trim", help="Trim/retime/grade a clip with 30ms anti-pop edge audio fades.")
    p_ft_trim.add_argument("--input", required=True, type=Path)
    p_ft_trim.add_argument("--out", required=True, type=Path)
    p_ft_trim.add_argument("--start", default=0.0, type=float)
    p_ft_trim.add_argument("--end", default=None, type=float)
    p_ft_trim.add_argument("--duration", default=None, type=float)
    p_ft_trim.add_argument("--speed", default=1.0, type=float)
    p_ft_trim.add_argument("--grade", default=None, help="Preset (auto, subtle, neutral_punch, warm_cinematic, none) or ffmpeg filter.")
    p_ft_trim.add_argument("--width", default=None, type=int)
    p_ft_trim.add_argument("--height", default=None, type=int)
    p_ft_trim.add_argument("--fps", default=None)
    p_ft_trim.add_argument("--draft", action="store_true")
    p_ft_trim.add_argument("--preview", action="store_true")

    p_ft_concat = ft_sub.add_parser("concat", help="Concatenate clips losslessly when uniform, else normalize first.")
    p_ft_concat.add_argument("--inputs", required=True, nargs="+", type=Path)
    p_ft_concat.add_argument("--out", required=True, type=Path)
    p_ft_concat.add_argument("--width", default=None, type=int)
    p_ft_concat.add_argument("--height", default=None, type=int)
    p_ft_concat.add_argument("--fps", default=None)

    p_ft_grade = ft_sub.add_parser("grade", help="Auto-analyze or color-grade a footage clip.")
    p_ft_grade.add_argument("--input", required=True, type=Path)
    p_ft_grade.add_argument("--out", default=None, type=Path)
    p_ft_grade.add_argument("--preset", default="auto")
    p_ft_grade.add_argument("--analyze-only", action="store_true")

    p_ft_align = ft_sub.add_parser("align-audio", help="Align external voiceover/BGM/SFX to a video clip.")
    p_ft_align.add_argument("--video", required=True, type=Path)
    p_ft_align.add_argument("--audio", required=True, type=Path)
    p_ft_align.add_argument("--out", required=True, type=Path)
    p_ft_align.add_argument("--mode", choices=["replace", "mix"], default="mix")
    p_ft_align.add_argument("--offset", default=0.0, type=float)
    p_ft_align.add_argument("--gain-db", default=0.0, type=float)
    p_ft_align.add_argument("--base-gain-db", default=0.0, type=float)
    p_ft_align.add_argument("--loudnorm", action="store_true")

    p_ft_comp = ft_sub.add_parser("compose", help="Composite PTS-shifted code-motion overlay over footage + burn SRT last.")
    p_ft_comp.add_argument("--base", required=True, type=Path)
    p_ft_comp.add_argument("--overlay", default=None, type=Path)
    p_ft_comp.add_argument("--out", required=True, type=Path)
    p_ft_comp.add_argument("--start", default=0.0, type=float)
    p_ft_comp.add_argument("--duration", default=None, type=float)
    p_ft_comp.add_argument("--x", default="0")
    p_ft_comp.add_argument("--y", default="0")
    p_ft_comp.add_argument("--opacity", default=1.0, type=float)
    p_ft_comp.add_argument("--subtitles", default=None, type=Path)
    p_ft_comp.add_argument("--loudnorm", action="store_true")

    p_ft_edl = ft_sub.add_parser("render-edl", help="Compile a video-use-compatible EDL JSON into a final MP4.")
    p_ft_edl.add_argument("--edl", required=True, type=Path)
    p_ft_edl.add_argument("--out", required=True, type=Path)
    p_ft_edl.add_argument("--fps", default=None)
    p_ft_edl.add_argument("--width", default=None, type=int)
    p_ft_edl.add_argument("--height", default=None, type=int)
    p_ft_edl.add_argument("--preview", action="store_true")
    p_ft_edl.add_argument("--draft", action="store_true")
    p_ft_edl.add_argument("--no-loudnorm", action="store_true")

    # 12. reverse (rea-video shot-by-shot decomposer -> editable manifest.json skeleton)
    p_rev = sub.add_parser(
        "reverse",
        help="Reverse-decompose a reference video into shot cuts, pacing, transitions, and an editable manifest.json skeleton.",
    )
    p_rev.add_argument("--video", required=True, type=Path)
    p_rev.add_argument("--out", required=True, type=Path, help="Output manifest.json path.")
    p_rev.add_argument("--breakdown-out", default=None, type=Path, help="Optional detailed breakdown JSON output.")
    p_rev.add_argument("--write-shots", action="store_true", help="Also emit starter shots.js using AMVRecipes placeholders.")
    p_rev.add_argument("--title", default=None)
    p_rev.add_argument("--look", choices=list(SUPPORTED_LOOKS), default="studio_dark")
    p_rev.add_argument("--sync-mode", choices=["fixed", "atomic"], default="fixed")
    p_rev.add_argument("--sample-fps", default=None, type=float)
    p_rev.add_argument("--min-shot", default=0.35, type=float)
    p_rev.add_argument("--cut-threshold", default=0.30, type=float)
    p_rev.add_argument("--no-dissolve", action="store_true")

    # 13. recipes (video-shotcraft curated Canvas 2D shot recipes & promo arc)
    p_rec = sub.add_parser("recipes", help="Browse curated Canvas 2D shot recipes and promo energy-arc pacing plans.")
    rec_sub = p_rec.add_subparsers(dest="recipes_cmd", required=True)
    p_rec_ls = rec_sub.add_parser("list", help="List built-in shot recipes.")
    p_rec_ls.add_argument("--category", default=None)
    p_rec_ls.add_argument("--tag", default=None)
    p_rec_show = rec_sub.add_parser("show", help="Show details for a single shot recipe.")
    p_rec_show.add_argument("name")
    p_rec_arc = rec_sub.add_parser("arc", help="Compute a 4-stage promo energy-arc duration plan.")
    p_rec_arc.add_argument("--duration", default=45.0, type=float)
    p_rec_arc.add_argument("--fps", default=30, type=int)
    rec_sub.add_parser("categories", help="List shot-recipe counts grouped by category.")

    # 14. tts (Voicebox local TTS server probe & voices)
    p_tts = sub.add_parser("tts", help="Inspect optional local Voicebox TTS server readiness and voice profiles.")
    tts_sub = p_tts.add_subparsers(dest="tts_cmd", required=True)
    p_tts_probe = tts_sub.add_parser("probe", help="Check whether a local Voicebox server is reachable.")
    p_tts_probe.add_argument("--url", default=None)
    p_tts_voices = tts_sub.add_parser("voices", help="List voices exposed by a local Voicebox server.")
    p_tts_voices.add_argument("--url", default=None)

    # 15. render-3d (optional Blender studio render bridge with WebGL2 fallback)
    p_3d = sub.add_parser(
        "render-3d",
        help="Render a 3D model (.glb/.obj/.stl/.step) into a cinema studio MP4 via optional Blender (or --fallback-webgl).",
    )
    p_3d.add_argument("--model", required=True, type=Path, help="Input 3D model path.")
    p_3d.add_argument("--out", required=True, type=Path, help="Output MP4 path.")
    p_3d.add_argument("--camera", choices=["turntable", "macro_sweep", "top_tilt"], default="turntable")
    p_3d.add_argument("--duration", default=5.0, type=float)
    p_3d.add_argument("--fps", default=30, type=int)
    p_3d.add_argument("--width", default=1920, type=int)
    p_3d.add_argument("--height", default=1080, type=int)
    p_3d.add_argument("--material", choices=["pcb_dark_gold", "brushed_metal", "matte_product", "preserve"], default="pcb_dark_gold")
    p_3d.add_argument("--engine", choices=["cycles", "eevee"], default="cycles")
    p_3d.add_argument("--samples", default=48, type=int)
    p_3d.add_argument("--dof-fstop", default=2.8, type=float)
    p_3d.add_argument("--script-out", default=None, type=Path)
    p_3d.add_argument("--blender-exe", default=None)
    p_3d.add_argument("--dry-run", action="store_true")
    p_3d.add_argument("--fallback-webgl", action="store_true")

    # 16. reframe (multi-aspect auto-reframe & platform export profiles)
    p_ref = sub.add_parser(
        "reframe",
        help="Export 16:9 (Bilibili/YouTube), 9:16 (Douyin/Shorts with safe zones), 1:1, and 3:4/4:3 cover stills from one manifest.",
    )
    p_ref.add_argument("--manifest", default=None, type=Path, help="Path to source manifest.json.")
    p_ref.add_argument("--out-dir", default=None, type=Path, help="Output directory for reframed MP4s and cover stills.")
    p_ref.add_argument(
        "--profiles",
        default="bilibili_16x9,douyin_9x16,cover_3x4,cover_4x3",
        help="Comma-separated platform profiles or aspect aliases (e.g. '16:9,9:16,cover_3x4,cover_4x3').",
    )
    p_ref.add_argument("--list-profiles", action="store_true", help="List all built-in platform profiles and exit.")
    p_ref.add_argument("--cover-scene", default=None, help="Scene key used for cover still extraction (default: cover=true or first scene).")
    p_ref.add_argument("--cover-t", default=0.55, type=float, help="Normalized scene time [0..1] for cover still extraction (default 0.55).")
    p_ref.add_argument("--safe-zone-overlay", action="store_true", help="Draw platform safe-zone guide overlays for QA preview.")
    p_ref.add_argument("--stills-only", action="store_true", help="Export only cover still PNGs across all selected profiles.")
    p_ref.add_argument("--plan-only", action="store_true", help="Compute reframed dimensions, safe zones, and output plan without rendering.")
    p_ref.add_argument("--emit-manifests", action="store_true", help="Write standalone reframed manifest_<profile>.json files into --out-dir.")
    p_ref.add_argument("--extract-video-covers", action="store_true", help="Also extract cover PNG stills for every selected video profile.")
    p_ref.add_argument("--scale", default=1.0, type=float, help="Optional resolution scale multiplier (e.g. 0.5 for fast draft previews).")
    p_ref.add_argument("--fps", default=None, type=int)
    p_ref.add_argument("--no-bgm", action="store_true")
    p_ref.add_argument("--tts-mode", choices=["edge", "voicebox", "auto", "silent"], default="edge")
    p_ref.add_argument("--voicebox-url", default=None)
    p_ref.add_argument("--tts-fallback", choices=["edge", "silent", "none"], default="edge")
    p_ref.add_argument("--quality", choices=["draft", "fine"], default=None)
    p_ref.add_argument("--capture", choices=["png", "jpeg"], default=None)
    p_ref.add_argument("--supersample", default=None, type=float)
    p_ref.add_argument("--workers", default=None, type=int)
    p_ref.add_argument("--cache-dir", default=None, type=Path)
    p_ref.add_argument("--no-cache", action="store_true")

    # 17. mcp (zero-dependency stdio JSON-RPC 2.0 MCP Server)
    p_mcp = sub.add_parser(
        "mcp",
        help="Start zero-dependency stdio JSON-RPC 2.0 MCP server exposing curated Open Director tools.",
    )
    p_mcp.add_argument(
        "--schema-stats",
        action="store_true",
        help="Print compact MCP tool count & JSON schema byte-size stats and exit.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "showcase":
        try:
            if args.example:
                from .ocean import export_ocean

                result = export_ocean(args.out)
            else:
                result = export_showcase(args.out)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "modes":
        print(json.dumps(MODE_GUIDES, ensure_ascii=False, indent=2))
        return 0

    if args.command == "author":
        try:
            if (
                args.profile is None
                and args.mode is None
                and not args.blank
                and args.example is None
                and args.look is None
            ):
                eff_profile = "open"
            else:
                eff_profile = args.profile or "classic"
            aspect = args.aspect or (
                "16:9" if args.mode or args.blank or args.example or eff_profile in ("open", "launch") else "9:16"
            )
            result = scaffold_studio(args.dir, args.title, aspect, look=args.look, profile=eff_profile, mode=args.mode,
                                     blank=args.blank, example=args.example)
        except ValueError as exc:
            parser.error(str(exc))
        except FileExistsError as exc:
            parser.error(f"Studio files already exist. Choose a new directory: {exc.filename}")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "timeline":
        result = resolve_timeline_plan(
            args.manifest,
            out_path=args.out,
            tts_mode=args.tts_mode,
            voicebox_url=args.voicebox_url,
            tts_fallback=args.tts_fallback,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "probe":
        try:
            result = probe_frames(
                manifest_path=args.manifest,
                out_path=args.out,
                frames=args.frames,
                scene=args.scene,
                samples=args.samples,
                at_secs=args.at,
                grid_out=args.grid,
                timeline_path=args.timeline,
                label=not args.no_label,
                tile_width=args.tile_width,
            )
        except (ValueError, FileNotFoundError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["passed"] else 1

    if args.command == "soundtrack":
        from .tutorial import soundtrack

        result = soundtrack(
            args.manifest,
            args.out_dir,
            tts_mode=args.tts_mode,
            no_bgm=args.no_bgm,
            voicebox_url=args.voicebox_url,
            tts_fallback=args.tts_fallback,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "styleframes":
        result = render_styleframes(
            manifest_path=args.manifest,
            out_image=args.out,
            samples_per_scene=args.samples_per_scene,
            cols=args.cols,
            tile_width=args.tile_width,
            frames_dir=args.frames_dir,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["passed"] else 1

    if args.command == "detect":
        result = detect_environment()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "doctor":
        from .mcp_server import dispatch_tool

        result = dispatch_tool("amv_doctor", {})
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "init":
        result = scaffold_project(
            target_dir=args.dir,
            title=args.title,
            theme=args.theme,
            palette=args.palette,
            aspect=args.aspect,
            force=args.force,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "beat-grid":
        result = build_beat_grid(
            duration_sec=args.duration,
            beat_sec=args.beat_sec,
            offset_sec=args.offset_sec,
            bpm=args.bpm,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "synth-bgm":
        out = synthesize_vibe_bgm_wav(
            out_wav=args.out,
            duration_sec=args.duration,
            beat_sec=args.beat_sec,
            offset_sec=args.offset_sec,
        )
        result = {
            "bgm_wav": str(out),
            "duration_sec": args.duration,
            "beat_sec": args.beat_sec,
            "size_bytes": out.stat().st_size,
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "mix-bgm":
        result = mix_narration_and_bgm(
            source_media=args.video,
            bgm_media=args.bgm,
            out_media=args.out,
            bgm_start_sec=args.bgm_start,
            bgm_under_voice_db=args.under_voice_db,
            vocal_pocket_eq=not args.no_vocal_pocket,
            voice_only_out=args.voice_only_out,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "render":
        result = render_project(
            manifest_path=args.manifest,
            out_mp4=args.out,
            fps_override=args.fps,
            no_bgm=args.no_bgm,
            bgm_start_sec=args.bgm_start,
            tts_mode=args.tts_mode,
            sync_mode=args.sync_mode,
            quality=args.quality,
            capture=args.capture,
            supersample=args.supersample,
            workers=args.workers,
            speed=args.speed,
            voice_only_out=args.voice_only_out,
            voicebox_url=args.voicebox_url,
            tts_fallback=args.tts_fallback,
            scene_filter=args.scene,
            cache_dir=args.cache_dir,
            use_cache=not args.no_cache,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "audit":
        manifest_obj: dict = {}
        if args.manifest and args.manifest.is_file():
            manifest_obj = json.loads(args.manifest.read_text(encoding="utf-8"))
        if args.html is None and args.manifest and (args.video is None or args.check_cinema):
            cand_html = args.manifest.parent / manifest_obj.get("studio_html", "studio.html")
            if cand_html.is_file() or not args.check_script:
                args.html = cand_html
        if args.video is None and args.html is None and not args.check_script:
            parser.error("audit requires --manifest, --html or --video")
        if args.check_script and args.manifest is None:
            parser.error("--check-script requires --manifest")
        if args.check_cinema and args.html is None:
            parser.error("--check-cinema needs --manifest or --html")
        is_open = manifest_obj.get("profile") == "open" or manifest_obj.get("sync_mode") == "timeline"
        report: dict = {"passed": True}
        if args.check_script and args.manifest is not None:
            script_res = audit_manifest_script(
                args.manifest,
                timeline_path=args.timeline,
                max_cps=args.max_cps,
                max_av_drift_sec=args.max_av_drift,
                strict_script=args.strict_script,
            )
            report["script_audit"] = script_res
            report["passed"] = report["passed"] and script_res["passed"]
        if args.html is not None:
            advisory_only = args.check_cinema and not (args.check_layout or args.check_motion or args.min_camera_span > 0)
            html_res = audit_html_anti_slop(
                args.html,
                strict_style=(args.strict_html or not is_open),
            )
            report["html_audit"] = html_res
            if not advisory_only:
                report["passed"] = report["passed"] and html_res["passed"]
            if args.check_cinema or args.check_layout or args.check_motion or args.min_camera_span > 0.0:
                layout_res = audit_html_layout_headless(
                    args.html,
                    manifest_path=args.manifest,
                    check_motion=args.check_motion,
                    check_cinema=args.check_cinema,
                    min_motion_ratio=args.min_motion_ratio,
                    min_camera_span=args.min_camera_span,
                    strict_motion=args.strict_motion,
                )
                report["layout_audit"] = layout_res
                if advisory_only:
                    report["passed"] = not layout_res["js_errors"] and not layout_res.get("skipped_no_browser")
                else:
                    report["passed"] = report["passed"] and layout_res["passed"]
        if args.video is not None:
            ew = args.expected_width if args.expected_width > 0 else None
            eh = args.expected_height if args.expected_height > 0 else None
            vid_res = audit_video_file(
                args.video,
                sample_count=args.samples,
                expected_width=ew,
                expected_height=eh,
            )
            report["video_audit"] = vid_res
            report["passed"] = report["passed"] and vid_res["passed"]
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["passed"] else 1

    if args.command == "contact-sheet":
        result = generate_contact_sheet(
            video_path=args.video,
            out_image=args.out,
            cols=args.cols,
            rows=args.rows,
            tile_width=args.tile_width,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "spec":
        use_open = (
            args.mode is None
            and not args.blank
            and args.theme is None
            and args.palette is None
            and not args.legacy_amvkit
        )
        result = build_agent_authoring_spec(
            theme=args.theme or "cinema",
            palette=args.palette or "auto",
            topic=args.topic,
            aspect=args.aspect,
            mode=args.mode,
            blank=args.blank,
            open_director=use_open,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "director-brief":
        result = recommend_scene_direction(topic=args.topic, aspect=args.aspect)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "footage":
        from .footage import (
            align_audio_to_video,
            apply_grade,
            auto_grade_for_clip,
            composite_overlays,
            concat_clips,
            probe_clip_info,
            render_edl,
            trim_clip,
        )

        fc = args.footage_cmd
        if fc == "probe":
            result = probe_clip_info(args.input).to_dict()
        elif fc == "trim":
            result = trim_clip(
                args.input,
                args.out,
                start_sec=args.start,
                end_sec=args.end,
                duration_sec=args.duration,
                speed=args.speed,
                grade=args.grade,
                width=args.width,
                height=args.height,
                fps=args.fps,
                preview=args.preview,
                draft=args.draft,
            )
        elif fc == "concat":
            result = concat_clips(
                args.inputs,
                args.out,
                width=args.width,
                height=args.height,
                fps=args.fps,
            )
        elif fc == "grade":
            if args.analyze_only or args.out is None:
                flt, stats = auto_grade_for_clip(args.input)
                result = {"input": str(args.input), "filter": flt, "stats": stats}
            else:
                result = apply_grade(args.input, args.out, grade=args.preset)
        elif fc == "align-audio":
            result = align_audio_to_video(
                args.video,
                args.audio,
                args.out,
                mode=args.mode,
                offset_sec=args.offset,
                gain_db=args.gain_db,
                base_gain_db=args.base_gain_db,
                loudnorm=args.loudnorm,
            )
        elif fc == "compose":
            overlays = []
            if args.overlay is not None:
                ov_item: dict = {
                    "file": str(args.overlay),
                    "start_in_output": args.start,
                    "x": args.x,
                    "y": args.y,
                    "opacity": args.opacity,
                }
                if args.duration is not None:
                    ov_item["duration"] = args.duration
                overlays.append(ov_item)
            result = composite_overlays(
                args.base,
                overlays,
                args.out,
                subtitles_path=args.subtitles,
                loudnorm=args.loudnorm,
            )
        else:  # render-edl
            result = render_edl(
                args.edl,
                args.out,
                fps=args.fps,
                width=args.width,
                height=args.height,
                preview=args.preview,
                draft=args.draft,
                loudnorm=not args.no_loudnorm,
            )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "reverse":
        from .reverse import reverse_video_to_manifest

        result = reverse_video_to_manifest(
            args.video,
            args.out,
            breakdown_out=args.breakdown_out,
            write_shots=args.write_shots,
            title=args.title,
            look=args.look,
            sync_mode=args.sync_mode,
            sample_fps=args.sample_fps,
            min_shot_s=args.min_shot,
            cut_threshold=args.cut_threshold,
            detect_dissolve=not args.no_dissolve,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "recipes":
        from .recipes import (
            SHOT_RECIPES,
            build_promo_arc_plan,
            get_recipe,
            list_recipe_categories,
            list_recipes,
        )

        rc = args.recipes_cmd
        if rc == "list":
            result = {"recipes": list_recipes(category=args.category, tag=args.tag)}
        elif rc == "show":
            try:
                result = get_recipe(args.name)
            except KeyError as exc:
                parser.error(str(exc))
        elif rc == "categories":
            result = {"total_recipes": len(SHOT_RECIPES), "categories": list_recipe_categories()}
        else:
            result = build_promo_arc_plan(duration_sec=args.duration, fps=args.fps)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "tts":
        from .tts_provider import list_voicebox_voices, probe_voicebox

        if args.tts_cmd == "probe":
            result = probe_voicebox(args.url).to_dict()
        else:
            result = {"voices": list_voicebox_voices(args.url)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "render-3d":
        from .blender_3d import render_3d_studio

        try:
            result = render_3d_studio(
                args.model,
                args.out,
                camera=args.camera,
                duration_sec=args.duration,
                fps=args.fps,
                width=args.width,
                height=args.height,
                material=args.material,
                engine=args.engine,
                samples=args.samples,
                dof_fstop=args.dof_fstop,
                script_out=args.script_out,
                blender_exe=args.blender_exe,
                dry_run=args.dry_run,
                fallback_webgl=args.fallback_webgl,
            )
        except (ValueError, FileNotFoundError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result.get("status") == "blender_missing" else 0

    if args.command == "reframe":
        from .reframe import list_platform_profiles, reframe_project

        if args.list_profiles:
            print(json.dumps({"profiles": list_platform_profiles()}, ensure_ascii=False, indent=2))
            return 0
        if args.manifest is None or args.out_dir is None:
            parser.error("reframe requires --manifest and --out-dir (or pass --list-profiles)")
        try:
            result = reframe_project(
                manifest_path=args.manifest,
                out_dir=args.out_dir,
                profiles=args.profiles,
                cover_scene=args.cover_scene,
                cover_t=args.cover_t,
                safe_zone_overlay=args.safe_zone_overlay,
                stills_only=args.stills_only,
                plan_only=args.plan_only,
                emit_manifests=args.emit_manifests,
                extract_video_covers=args.extract_video_covers,
                scale_override=args.scale,
                fps_override=args.fps,
                no_bgm=args.no_bgm,
                tts_mode=args.tts_mode,
                capture=args.capture,
                supersample=args.supersample,
                workers=args.workers,
                quality=args.quality,
                use_cache=not args.no_cache,
                cache_dir=args.cache_dir,
                voicebox_url=args.voicebox_url,
                tts_fallback=args.tts_fallback,
            )
        except (ValueError, FileNotFoundError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "mcp":
        from .mcp_server import get_schema_stats, serve_stdio

        if args.schema_stats:
            print(json.dumps(get_schema_stats(), ensure_ascii=False, indent=2))
            return 0
        return serve_stdio()

    return 1


if __name__ == "__main__":
    sys.exit(main())
