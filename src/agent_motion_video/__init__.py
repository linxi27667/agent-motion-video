"""agent-motion-video: Code-driven 30/60fps HTML5 Canvas + Headless Chromium/Edge film & explainer engine."""

from __future__ import annotations

__version__ = "0.5.1"

from .audit import (
    audit_html_anti_slop,
    audit_html_layout_headless,
    audit_video_file,
    generate_contact_sheet,
)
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
    DEFAULT_SAMPLE_RATE,
    DEFAULT_VOICE,
    VIRAL_SHORT_RATE,
    AtomicClauseSpec,
    build_atomic_scene_timeline,
    estimate_speaking_duration,
    format_paced_tts_text,
    group_subtitles,
    polish_voice_master_wav,
    split_breath_clauses,
    synthesize_tts_mp3,
    tighten_pcm_pauses_s16le,
)
from .templates import SUPPORTED_ASPECTS, SUPPORTED_PALETTES, SUPPORTED_THEMES, scaffold_project

__all__ = [
    "__version__",
    "AtomicClauseSpec",
    "DEFAULT_BAR_BEATS",
    "DEFAULT_BEAT_OFFSET_SEC",
    "DEFAULT_BEAT_SEC",
    "DEFAULT_RATE",
    "DEFAULT_SAMPLE_RATE",
    "DEFAULT_VOICE",
    "SUPPORTED_ASPECTS",
    "SUPPORTED_PALETTES",
    "SUPPORTED_THEMES",
    "VIRAL_SHORT_RATE",
    "audit_html_anti_slop",
    "audit_html_layout_headless",
    "audit_video_file",
    "build_atomic_scene_timeline",
    "build_beat_grid",
    "estimate_speaking_duration",
    "format_paced_tts_text",
    "generate_contact_sheet",
    "group_subtitles",
    "mix_narration_and_bgm",
    "polish_voice_master_wav",
    "scaffold_project",
    "snap_duration_to_beat",
    "snap_scene_timeline",
    "split_breath_clauses",
    "synthesize_tts_mp3",
    "synthesize_vibe_bgm_wav",
    "tighten_pcm_pauses_s16le",
]
