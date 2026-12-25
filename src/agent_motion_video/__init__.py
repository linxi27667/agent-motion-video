"""agent-motion-video: Code-driven 30/60fps HTML5 Canvas + Headless Chromium/Edge film & explainer engine."""

from __future__ import annotations

__version__ = "1.3.0"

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
    DEFAULT_BAR_BEATS,
    DEFAULT_BEAT_OFFSET_SEC,
    DEFAULT_BEAT_SEC,
    DEFAULT_BUNDLED_BGM_PATH,
    build_beat_grid,
    get_default_bgm_path,
    mix_narration_and_bgm,
    snap_duration_to_beat,
    snap_scene_timeline,
    synthesize_vibe_bgm_wav,
)
from .director import (
    NARRATIVE_ARCHETYPES,
    PALETTE_SCENE_CATALOG,
    recommend_scene_direction,
    resolve_auto_palette,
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
    "DEFAULT_BUNDLED_BGM_PATH",
    "DEFAULT_RATE",
    "DEFAULT_SAMPLE_RATE",
    "DEFAULT_VOICE",
    "NARRATIVE_ARCHETYPES",
    "PALETTE_SCENE_CATALOG",
    "SUPPORTED_ASPECTS",
    "SUPPORTED_LOOKS",
    "SUPPORTED_PALETTES",
    "SUPPORTED_THEMES",
    "VIRAL_SHORT_RATE",
    "audit_html_anti_slop",
    "audit_html_layout_headless",
    "audit_video_file",
    "build_agent_authoring_spec",
    "build_atomic_scene_timeline",
    "build_beat_grid",
    "estimate_speaking_duration",
    "format_paced_tts_text",
    "generate_contact_sheet",
    "get_default_bgm_path",
    "group_subtitles",
    "mix_narration_and_bgm",
    "polish_voice_master_wav",
    "recommend_scene_direction",
    "render_styleframes",
    "resolve_auto_palette",
    "scaffold_project",
    "scaffold_studio",
    "snap_duration_to_beat",
    "snap_scene_timeline",
    "split_breath_clauses",
    "synthesize_tts_mp3",
    "synthesize_vibe_bgm_wav",
    "tighten_pcm_pauses_s16le",
]
