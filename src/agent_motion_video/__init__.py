"""agent-motion-video: Code-driven 30/60fps HTML5 Canvas + Headless Chromium/Edge film engine."""

from __future__ import annotations

__version__ = "0.1.0"

from .audit import audit_html_anti_slop, audit_video_file
from .beat_bgm import (
    DEFAULT_BAR_BEATS,
    DEFAULT_BEAT_OFFSET_SEC,
    DEFAULT_BEAT_SEC,
    build_beat_grid,
    mix_narration_and_bgm,
    snap_duration_to_beat,
    snap_scene_timeline,
    synthesize_vibe_bgm_wav,
)
from .narration import (
    DEFAULT_RATE,
    DEFAULT_VOICE,
    estimate_speaking_duration,
    format_paced_tts_text,
    group_subtitles,
    split_breath_clauses,
    synthesize_tts_mp3,
)
from .templates import scaffold_project

__all__ = [
    "__version__",
    "DEFAULT_BAR_BEATS",
    "DEFAULT_BEAT_OFFSET_SEC",
    "DEFAULT_BEAT_SEC",
    "DEFAULT_RATE",
    "DEFAULT_VOICE",
    "audit_html_anti_slop",
    "audit_video_file",
    "build_beat_grid",
    "estimate_speaking_duration",
    "format_paced_tts_text",
    "group_subtitles",
    "mix_narration_and_bgm",
    "scaffold_project",
    "snap_duration_to_beat",
    "snap_scene_timeline",
    "split_breath_clauses",
    "synthesize_tts_mp3",
    "synthesize_vibe_bgm_wav",
]
