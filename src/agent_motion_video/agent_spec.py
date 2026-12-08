"""Machine-verified LLM / Subagent authoring contract (`amv spec`) for agent-motion-video v0.6.0.

Allows any AI Agent or LLM pipeline (e.g. DeepSeek, Claude, Gemini, GPT) to query the exact
`manifest.json` schema, `window.AMVKit` (`window.K`) camera + living-actor signatures, and
SafeZone/Motion gate constraints without hallucinating undefined methods or static PPT cards.
"""

from __future__ import annotations

from .templates import SUPPORTED_ASPECTS, SUPPORTED_PALETTES, SUPPORTED_THEMES


def build_agent_authoring_spec(theme: str = "cinema", palette: str = "paper") -> dict:
    """Return structured JSON specification & prompt contract for LLM/Subagent video authoring."""
    if theme not in SUPPORTED_THEMES:
        raise ValueError(f"Unsupported theme '{theme}'. Choose from {SUPPORTED_THEMES}.")
    if palette not in SUPPORTED_PALETTES:
        raise ValueError(f"Unsupported palette '{palette}'. Choose from {SUPPORTED_PALETTES}.")

    return {
        "engine": "agent-motion-video",
        "version": "0.6.0",
        "recommended_theme": theme,
        "recommended_palette": palette,
        "supported_themes": list(SUPPORTED_THEMES),
        "supported_palettes": list(SUPPORTED_PALETTES),
        "supported_aspects": list(SUPPORTED_ASPECTS),
        "safe_zone_1080p_cinema": {
            "canvas_width": 1920,
            "canvas_height": 1080,
            "safe_x": [96, 1824],
            "safe_y": [154, 924],
            "top_hud_reserved_y": [0, 145],
            "bottom_subtitle_reserved_y": [935, 1080],
            "min_gap_between_actors_px": 36,
        },
        "camera_choreography_rules": [
            "Every scene MUST wrap its actors inside `K.cueCamera(ctx, cueIndex, cueProgress, stops, () => { ... })`.",
            "Provide 2 to 4 distinct `{ focusX, focusY, zoom, spotlightR }` stops matching `clauses` so the virtual camera pans and zooms across the complete system diagram (`camera_zoom_span >= 0.05` or `camera_pan_px >= 60`).",
            "Update top-right live telemetry on every frame via `K.setHudMetrics(val1, val2)` paired with `K.rollingNumber(...)`.",
            "Highlight the currently spoken subsystem on each `cueIndex` using `K.drawCircumscribe(ctx, { x, y, w, h, color, pulseT })`.",
        ],
        "amvkit_v06_signatures": {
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
            "uv run amv audit --html studio.html --manifest manifest.json --check-layout --check-motion --min-motion-ratio 0.025 --min-camera-span 0.04",
            "uv run amv render --manifest manifest.json --out film.mp4 --capture png --supersample 1.5 --workers 3 --voice-only-out film_voice.mp4",
            "uv run amv contact-sheet --video film.mp4 --out qa_3x3.jpg --cols 3 --rows 3",
        ],
    }
