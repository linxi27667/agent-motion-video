"""Command-line interface for agent-motion-video (`amv` / `agent-motion-video`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .audit import audit_html_anti_slop, audit_video_file
from .beat_bgm import (
    DEFAULT_BEAT_OFFSET_SEC,
    DEFAULT_BEAT_SEC,
    build_beat_grid,
    mix_narration_and_bgm,
    synthesize_vibe_bgm_wav,
)
from .renderer import detect_environment, render_project
from .templates import scaffold_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="amv",
        description="Deterministic 30/60fps HTML5 Canvas + Headless Chromium/Edge motion video engine.",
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
    p_mix = sub.add_parser("mix-bgm", help="Mix narration audio/video with dynamic sidechain-ducked BGM.")
    p_mix.add_argument("--video", required=True, type=Path, help="Input MP4 video or voiceover WAV/MP3.")
    p_mix.add_argument("--bgm", required=True, type=Path, help="Input BGM WAV/MP3 file.")
    p_mix.add_argument("--out", required=True, type=Path, help="Output mixed MP4/WAV path.")
    p_mix.add_argument(
        "--under-voice-db", default=-18.0, type=float, help="Target BGM level under active speech."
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
    p_render.add_argument("--no-bgm", action="store_true", help="Disable procedural/custom BGM mixing.")
    p_render.add_argument(
        "--tts-mode",
        choices=["edge", "silent"],
        default="edge",
        help="TTS backend ('edge' for Microsoft neural voice, 'silent' for offline dry-run).",
    )
    p_render.add_argument(
        "--voice-only-out", default=None, type=Path, help="Optional voice-only MP4 stem output."
    )

    # 7. audit
    p_audit = sub.add_parser(
        "audit", help="Verify rendered MP4 streams/frames and optional HTML anti-slop hygiene."
    )
    p_audit.add_argument("--video", default=None, type=Path, help="Rendered MP4 video path to inspect.")
    p_audit.add_argument("--html", default=None, type=Path, help="Optional studio.html template to lint.")
    p_audit.add_argument("--samples", default=4, type=int, help="Number of frames to sample across video.")
    p_audit.add_argument(
        "--expected-width", default=1920, type=int, help="Expected frame width (0 to skip)."
    )
    p_audit.add_argument(
        "--expected-height", default=1080, type=int, help="Expected frame height (0 to skip)."
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "detect":
        result = detect_environment()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "init":
        result = scaffold_project(target_dir=args.dir, title=args.title, force=args.force)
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
            bgm_under_voice_db=args.under_voice_db,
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
            tts_mode=args.tts_mode,
            voice_only_out=args.voice_only_out,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "audit":
        if args.video is None and args.html is None:
            parser.error("audit requires at least one of --video or --html")
        report: dict = {"passed": True}
        if args.html is not None:
            html_res = audit_html_anti_slop(args.html)
            report["html_audit"] = html_res
            report["passed"] = report["passed"] and html_res["passed"]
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

    return 1


if __name__ == "__main__":
    sys.exit(main())
