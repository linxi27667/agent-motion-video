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
    audit_video_file,
    generate_contact_sheet,
    render_styleframes,
)
from .authoring import SUPPORTED_LOOKS, scaffold_studio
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

    # 1. detect
    sub.add_parser("detect", help="Inspect Python, ffmpeg, Edge/Chrome, and CJK font readiness.")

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
        choices=["edge", "silent"],
        default="edge",
        help="TTS backend ('edge' for Microsoft neural voice, 'silent' for offline dry-run).",
    )
    p_render.add_argument(
        "--sync-mode",
        choices=["atomic", "scene", "fixed"],
        default=None,
        help="Choose clause, scene or fixed timing. Fixed timing requires a fixed manifest.",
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

    # 9. spec (LLM / Subagent authoring contract + optional topic creative brief)
    p_spec = sub.add_parser(
        "spec", help="Output machine-verified AMVKit v0.7 contract & autonomous scene direction for LLM/Subagent authoring."
    )
    spec_source = p_spec.add_mutually_exclusive_group()
    spec_source.add_argument("--mode", choices=tuple(MODE_GUIDES))
    spec_source.add_argument("--blank", action="store_true", help="Film interfaces without reference scenes or preset direction.")
    p_spec.add_argument("--theme", choices=list(SUPPORTED_THEMES), default="cinema", help="Target theme.")
    p_spec.add_argument(
        "--palette",
        choices=["auto", *SUPPORTED_PALETTES],
        default="auto",
        help="Target palette ('auto' selects dynamically from --topic, never hardcoded to warm-white).",
    )
    p_spec.add_argument("--topic", default="", help="Optional video topic/title for tailored palette & narrative archetype selection.")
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
    p_author.add_argument("--profile", choices=["classic", "tutorial"], default="classic",
                          help="Tutorial: one take per scene, word-timed captions, music automation and cue accents.")
    p_audio = sub.add_parser("soundtrack", help="Preview a tutorial mix, dry voice, SRT and frame timeline.")
    p_audio.add_argument("--manifest", required=True, type=Path)
    p_audio.add_argument("--out-dir", required=True, type=Path)
    p_audio.add_argument("--tts-mode", choices=["edge", "silent"], default="edge")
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
            aspect = args.aspect or ("16:9" if args.mode or args.blank or args.example else "9:16")
            result = scaffold_studio(args.dir, args.title, aspect, look=args.look, profile=args.profile, mode=args.mode,
                                     blank=args.blank, example=args.example)
        except ValueError as exc:
            parser.error(str(exc))
        except FileExistsError as exc:
            parser.error(f"Studio files already exist. Choose a new directory: {exc.filename}")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "soundtrack":
        from .tutorial import soundtrack

        result = soundtrack(args.manifest, args.out_dir, tts_mode=args.tts_mode, no_bgm=args.no_bgm)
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
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "audit":
        if args.html is None and args.manifest and (args.video is None or args.check_cinema):
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            args.html = args.manifest.parent / manifest.get("studio_html", "studio.html")
        if args.video is None and args.html is None:
            parser.error("audit requires --manifest, --html or --video")
        if args.check_cinema and args.html is None:
            parser.error("--check-cinema needs --manifest or --html")
        report: dict = {"passed": True}
        if args.html is not None:
            advisory_only = args.check_cinema and not (args.check_layout or args.check_motion or args.min_camera_span > 0)
            html_res = audit_html_anti_slop(args.html)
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
        result = build_agent_authoring_spec(
            theme=args.theme,
            palette=args.palette,
            topic=args.topic,
            aspect=args.aspect,
            mode=args.mode,
            blank=args.blank,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "director-brief":
        result = recommend_scene_direction(topic=args.topic, aspect=args.aspect)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
