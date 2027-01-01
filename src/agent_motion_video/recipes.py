"""Curated shot-recipe registry, parameter schemas, and promo energy-arc pacing planner.

Original 16 recipe taxonomy, timing targets, and promo-energy-arc blueprint adapted from
video-shotcraft (Apache License 2.0, Vincentwei1021/video-shotcraft), expanded in v2.1.0 to 26
Open Director Canvas 2D recipes covering technical explainers, hardware teardowns, PCB/3D
showcases, kinetic typography, code diffs, benchmark charts, split-screen comparisons, and
keynote launch openers. All Canvas 2D implementations in `assets/amv_recipes.js` are
zero-dependency re-implementations.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class RecipeParam:
    """Typed parameter descriptor for one Canvas 2D shot recipe option."""

    name: str
    type: str
    description: str
    default: str = ""

    def to_dict(self) -> dict:
        out = {"type": self.type, "description": self.description}
        if self.default != "":
            out["default"] = self.default
        return out


COMMON_RECIPE_PARAMS: tuple[RecipeParam, ...] = (
    RecipeParam("width", "integer", "Canvas width in pixels.", "1920"),
    RecipeParam("height", "integer", "Canvas height in pixels.", "1080"),
    RecipeParam("t", "number", "Normalized scene progress in [0.0, 1.0].", "0.5"),
    RecipeParam("title", "string", "Primary headline or focal label.", "AMV RECIPE"),
    RecipeParam("subtitle", "string", "Optional secondary caption or telemetry line.", ""),
    RecipeParam("bg", "string", "Primary background hex color.", "#091119"),
    RecipeParam("accent", "string", "Primary accent hex color.", "#58D8FF"),
    RecipeParam("ink", "string", "Primary foreground text hex color.", "#F4F7FB"),
)


@dataclass(frozen=True)
class ShotRecipe:
    """Metadata describing one built-in Canvas 2D shot recipe in `window.AMVRecipes`."""

    name: str
    category: str
    summary: str
    recommended_sec: float
    energy: str
    tags: tuple[str, ...]
    source_card: str
    params: tuple[RecipeParam, ...] = ()

    def to_dict(self) -> dict:
        data = asdict(self)
        data["tags"] = list(self.tags)
        data["params"] = {p.name: p.to_dict() for p in self.params}
        data["common_params"] = [p.name for p in COMMON_RECIPE_PARAMS]
        return data


SHOT_RECIPES: tuple[ShotRecipe, ...] = (
    ShotRecipe(
        name="letterspace_materialize",
        category="opening",
        summary="Synchronized wide-tracked wordmark stroke crystallization with zero stagger.",
        recommended_sec=3.2,
        energy="low",
        tags=("brand", "title", "outro", "launch"),
        source_card="opening/letterspace-materialize",
        params=(
            RecipeParam("title", "string", "Uppercase wordmark text to crystallize.", "AMV RECIPE"),
            RecipeParam("subtitle", "string", "Tagline revealed beneath architectural baseline rule."),
            RecipeParam("bg2", "string", "Secondary diagonal gradient stop.", "#132231"),
        ),
    ),
    ShotRecipe(
        name="paper_title_card",
        category="typography",
        summary="Letterpress breathing chapter card (1.28->1 stamp, one accent word, rule wipe).",
        recommended_sec=1.8,
        energy="low",
        tags=("chapter", "breather", "tutorial", "launch"),
        source_card="typography/paper-title-card",
        params=(
            RecipeParam("title", "string", "Short chapter heading (2-5 words)."),
            RecipeParam("accentWordIndex", "integer", "0-based word index styled italic in accent color."),
            RecipeParam("bg", "string", "Paper or dark stage fill (auto-adapts ink contrast).", "#F6F2E9"),
        ),
    ),
    ShotRecipe(
        name="crash_zoom_punch",
        category="camera",
        summary="6-frame ease-in punch zoom with anticipation pull-back and rebound or impact shake.",
        recommended_sec=2.6,
        energy="high",
        tags=("callout", "emphasis", "tutorial", "launch"),
        source_card="camera/crash-zoom-punch",
        params=(
            RecipeParam("focusX", "number", "Target zoom center X in pixels."),
            RecipeParam("focusY", "number", "Target zoom center Y in pixels."),
            RecipeParam("variant", "string", "Set 'impact_shake' for damped impact tremor.", ""),
        ),
    ),
    ShotRecipe(
        name="spotlight_hero_card",
        category="camera",
        summary="Slow hero push-in framed by a radial spotlight pool and hairline elevation.",
        recommended_sec=3.8,
        energy="medium",
        tags=("hero", "product", "opening", "launch"),
        source_card="opening/spotlight-hero-card",
        params=(
            RecipeParam("eyebrow", "string", "Monospace kicker above hero title.", "FEATURE SPOTLIGHT"),
            RecipeParam("image", "object", "Optional HTMLImageElement/Canvas rendered inside hero card."),
        ),
    ),
    ShotRecipe(
        name="scanline_annotate_focus",
        category="effects",
        summary="Linear scanline triggers spring-converged corner brackets and typewriter tags in order.",
        recommended_sec=5.0,
        energy="medium",
        tags=("analysis", "ui", "diagram", "tutorial"),
        source_card="effects/scanline-annotate-focus",
        params=(
            RecipeParam(
                "targets",
                "array",
                "List of {label, x, y, w, h} normalized boxes (0..1) annotated as scanline crosses bottom edge.",
            ),
        ),
    ),
    ShotRecipe(
        name="spotlight_sweep_reveal",
        category="effects",
        summary="Dark-stage linear probe-light reveal with luminous edge-hugging trace beam.",
        recommended_sec=3.6,
        energy="low-medium",
        tags=("dark", "reveal", "ui", "transition"),
        source_card="effects/spotlight-sweep-moves",
        params=(
            RecipeParam("variant", "string", "Default horizontal probe or 'corner_expand' radial iris.", ""),
        ),
    ),
    ShotRecipe(
        name="impact_hit_feedback",
        category="effects",
        summary="Escalating combo slam counter with hit-stop timing and final concentration rays.",
        recommended_sec=3.4,
        energy="high",
        tags=("metrics", "combo", "launch"),
        source_card="effects/impact-feedback",
        params=(
            RecipeParam("items", "array", "List of {label, metric} impact cards slammed sequentially."),
        ),
    ),
    ShotRecipe(
        name="marker_underline_title",
        category="typography",
        summary="Tapered hand-marker underline draws briskly left-to-right after title settles.",
        recommended_sec=2.4,
        energy="low",
        tags=("headline", "emphasis", "tutorial"),
        source_card="typography/marker-underline-title",
        params=(
            RecipeParam("title", "string", "Centered headline underlined after settle."),
            RecipeParam("accent", "string", "Hand-marker stroke color.", "#F6B93B"),
        ),
    ),
    ShotRecipe(
        name="type_and_filter",
        category="interaction",
        summary="Search-bar typing -> staggered non-target collapse -> target glide + click ripples.",
        recommended_sec=4.2,
        energy="medium",
        tags=("search", "demo", "ui", "tutorial"),
        source_card="interaction/type-and-filter",
        params=(
            RecipeParam("title", "string", "Search query typed into bar.", "esp32-p4"),
            RecipeParam("items", "array", "6 grid tile strings filtered down to targetIndex."),
            RecipeParam("targetIndex", "integer", "0-based matching tile index.", "1"),
        ),
    ),
    ShotRecipe(
        name="deck_deal_flyin",
        category="ui-entrance",
        summary="Pile crouch anticipation followed by hard-accelerating card deal into real grid slots.",
        recommended_sec=4.8,
        energy="high",
        tags=("gallery", "batch", "launch"),
        source_card="ui-entrance/deck-deal-flyin",
        params=(
            RecipeParam("items", "array", "Up to 9 card titles dealt into a 3x3 showcase grid."),
        ),
    ),
    ShotRecipe(
        name="product_card_assemble",
        category="ui-entrance",
        summary="Progressive autofill cursor, skeleton fade, strike-through price downgrade, highlighter wipe.",
        recommended_sec=5.5,
        energy="medium",
        tags=("spec", "pricing", "product", "launch"),
        source_card="ui-entrance/product-card-progressive-assemble",
        params=(
            RecipeParam("oldPrice", "string", "Original crossed-out value.", "$449"),
            RecipeParam("newPrice", "string", "Highlighted replacement value.", "FREE"),
            RecipeParam("cta", "string", "Bottom call-to-action pill label.", "OPEN STUDIO"),
        ),
    ),
    ShotRecipe(
        name="before_after_slider",
        category="data",
        summary="Fast whip overshoot then slow 5:1 inspection scrub comparing before and after states.",
        recommended_sec=4.5,
        energy="medium",
        tags=("comparison", "grade", "tutorial", "launch"),
        source_card="data/before-after-slider-scrub",
        params=(
            RecipeParam("beforeImage", "object", "Optional before HTMLImageElement/Canvas."),
            RecipeParam("afterImage", "object", "Optional after HTMLImageElement/Canvas."),
            RecipeParam("beforeTitle", "string", "Fallback text on before side.", "RAW DRAFT / NO GRADE"),
        ),
    ),
    ShotRecipe(
        name="oscilloscope_stream",
        category="data",
        summary="Live scrolling waveform stream with deterministic Gaussian spike alert and readout flip.",
        recommended_sec=4.6,
        energy="medium-high",
        tags=("realtime", "signal", "hardware", "tutorial"),
        source_card="data/chart-live-moves",
        params=(
            RecipeParam("danger", "string", "Alert color triggered when spike exceeds threshold.", "#FF6B6B"),
        ),
    ),
    ShotRecipe(
        name="axis_rescale_shock",
        category="data",
        summary="Data series breaches ceiling rule before y-axis rescales smoothly to contain peak.",
        recommended_sec=4.8,
        energy="high",
        tags=("growth", "chart", "launch"),
        source_card="data/chart-live-moves",
        params=(
            RecipeParam("values", "array", "Numeric y-series culminating in a ceiling-breaching peak."),
        ),
    ),
    ShotRecipe(
        name="gauge_needle_selftest",
        category="data",
        summary="Staggered 270-degree ignition needle sweep settling with spring overshoot on real KPIs.",
        recommended_sec=4.2,
        energy="medium-high",
        tags=("kpi", "dashboard", "benchmark", "tutorial"),
        source_card="data/gauge-readout-moves",
        params=(
            RecipeParam("items", "array", "List of {label, value (0..1), readout} dial specs."),
        ),
    ),
    ShotRecipe(
        name="circle_match_iris",
        category="transition",
        summary="Concentric anchor pulse expands into a ring-chart iris reveal locked to the same center.",
        recommended_sec=4.2,
        energy="medium-high",
        tags=("match-cut", "chart", "transition", "launch"),
        source_card="transition/circle-match-iris",
        params=(
            RecipeParam("centerX", "number", "Iris anchor X coordinate in pixels."),
            RecipeParam("centerY", "number", "Iris anchor Y coordinate in pixels."),
            RecipeParam("targetPercent", "number", "Final ring arc proportion in [0, 1].", "0.87"),
        ),
    ),
    # --- v2.1.0 Open Director Cinema Expansion (10 new high-craft recipes) ---
    ShotRecipe(
        name="kinetic_word_slam",
        category="typography",
        summary="Beat-locked kinetic typography word slam with spring scale lock and accent highlight pill.",
        recommended_sec=3.0,
        energy="high",
        tags=("kinetic", "typography", "opener", "launch", "tutorial"),
        source_card="open-director/kinetic-word-slam",
        params=(
            RecipeParam("items", "array", "Sequence of 3-5 punchy words/phrases slammed on beat."),
            RecipeParam("accentIndex", "integer", "Index of keyword wrapped in high-contrast accent pill."),
            RecipeParam("eyebrow", "string", "Top monospace chapter stamp.", "OPEN DIRECTOR · 2.1"),
        ),
    ),
    ShotRecipe(
        name="code_diff_walkthrough",
        category="explainer",
        summary="Editorial unified code diff with struck removals, sliding emerald additions, and cursor rail.",
        recommended_sec=5.0,
        energy="medium",
        tags=("code", "diff", "explainer", "tutorial", "dev"),
        source_card="open-director/code-diff-walkthrough",
        params=(
            RecipeParam("fileName", "string", "Header filename tab.", "src/shots.js"),
            RecipeParam(
                "items",
                "array",
                "Diff lines as {kind: 'ctx'|'del'|'add', code: string, line?: number}.",
            ),
        ),
    ),
    ShotRecipe(
        name="benchmark_bar_race",
        category="data",
        summary="Comparative horizontal benchmark bars with tabular-nums counters, baseline rule, and speedup badge.",
        recommended_sec=4.6,
        energy="medium-high",
        tags=("benchmark", "chart", "data", "launch", "explainer"),
        source_card="open-director/benchmark-bar-race",
        params=(
            RecipeParam("items", "array", "List of {label, value, unit?, highlight?: bool} benchmark bars."),
            RecipeParam("baseline", "number", "Optional reference threshold value drawn as vertical dashed rule."),
            RecipeParam("deltaBadge", "string", "Callout multiplier badge on highlighted winner.", "3.4x FASTER"),
        ),
    ),
    ShotRecipe(
        name="hardware_teardown_callout",
        category="hardware",
        summary="Isometric multi-layer hardware stack smoothly exploding along Z-axis with elbow spec callouts.",
        recommended_sec=5.2,
        energy="medium",
        tags=("hardware", "teardown", "exploded", "explainer", "product"),
        source_card="open-director/hardware-teardown-callout",
        params=(
            RecipeParam("items", "array", "Ordered stack layers as {label, spec, color?} from top to bottom."),
            RecipeParam("explodeSpread", "number", "Vertical explosion factor multiplier.", "1.0"),
        ),
    ),
    ShotRecipe(
        name="pcb_trace_signal_flow",
        category="hardware",
        summary="Dark solder-mask PCB stage with ENIG gold QFN pads, via rings, and luminous animated signal buses.",
        recommended_sec=4.8,
        energy="medium-high",
        tags=("pcb", "hardware", "3d", "signal", "tutorial", "explainer"),
        source_card="open-director/pcb-trace-signal-flow",
        params=(
            RecipeParam("chipLabel", "string", "Central IC silkscreen marking.", "STM32H7 / MCU"),
            RecipeParam("items", "array", "Signal buses as {label, impedance?, color?} routed from center IC."),
            RecipeParam("boardSpec", "string", "Corner fab telemetry string.", "4L · 7628 · 50 OHM CPWG"),
        ),
    ),
    ShotRecipe(
        name="architecture_node_graph",
        category="explainer",
        summary="Staggered system pipeline graph with animated Bezier data packets and active-stage status telemetry.",
        recommended_sec=5.0,
        energy="medium",
        tags=("architecture", "diagram", "system", "explainer", "tutorial"),
        source_card="open-director/architecture-node-graph",
        params=(
            RecipeParam("items", "array", "Ordered pipeline stages as {label, detail?, metric?}."),
            RecipeParam("eyebrow", "string", "Top architecture badge.", "DETERMINISTIC PIPELINE"),
        ),
    ),
    ShotRecipe(
        name="split_screen_verdict",
        category="comparison",
        summary="Crisp side-by-side split-screen comparison with flaw strikes, win checkmarks, and bottom verdict bar.",
        recommended_sec=4.6,
        energy="medium-high",
        tags=("split-screen", "before-after", "comparison", "tutorial", "launch"),
        source_card="open-director/split-screen-verdict",
        params=(
            RecipeParam("leftTitle", "string", "Left column header.", "LEGACY WORKFLOW"),
            RecipeParam("rightTitle", "string", "Right column header.", "OPEN DIRECTOR v2.1"),
            RecipeParam("leftItems", "array", "List of flaw/baseline bullet strings on left pane."),
            RecipeParam("rightItems", "array", "List of upgraded win bullet strings on right pane."),
            RecipeParam("verdict", "string", "Bottom summary ribbon text."),
        ),
    ),
    ShotRecipe(
        name="launch_monolith_opener",
        category="opening",
        summary="Keynote dark monolith reveal parting along a precision light slit into oversized title and release pill.",
        recommended_sec=3.6,
        energy="medium-high",
        tags=("opener", "launch", "hero", "brand", "cinematic"),
        source_card="open-director/launch-monolith-opener",
        params=(
            RecipeParam("title", "string", "Hero launch product or film title."),
            RecipeParam("subtitle", "string", "One-line positioning statement revealed below."),
            RecipeParam("eyebrow", "string", "Release pill badge text.", "OPEN DIRECTOR · v2.1.0"),
        ),
    ),
    ShotRecipe(
        name="turntable_3d_pedestal",
        category="hardware",
        summary="Rotating isometric 3D turntable pedestal with azimuth degree ring, focal reticle, and lens HUD.",
        recommended_sec=5.0,
        energy="medium",
        tags=("3d", "pcb", "showcase", "hardware", "launch"),
        source_card="open-director/turntable-3d-pedestal",
        params=(
            RecipeParam("title", "string", "Hero object model name displayed in reticle HUD."),
            RecipeParam("lensSpec", "string", "Optical telemetry string.", "38mm · f/2.8 · 1080p60"),
            RecipeParam("turns", "number", "Rotation revolutions across t=0..1.", "0.65"),
        ),
    ),
    ShotRecipe(
        name="terminal_command_cascade",
        category="explainer",
        summary="Minimal studio terminal typing a CLI/MCP command and streaming structured [PASS] checks progressively.",
        recommended_sec=4.4,
        energy="medium",
        tags=("cli", "terminal", "code", "explainer", "tutorial", "mcp"),
        source_card="open-director/terminal-command-cascade",
        params=(
            RecipeParam("command", "string", "Shell command typed at the prompt.", "amv audit --manifest film/manifest.json --check-layout"),
            RecipeParam("items", "array", "Output log entries as {tag: 'PASS'|'INFO'|'WARN', text: string}."),
        ),
    ),
    # --- v2.2.0 Hardcore Tech / Embedded / EDA Keynote Expansion (6 new recipes -> 32 total) ---
    ShotRecipe(
        name="pcb_layer_peel_compare",
        category="hardware",
        summary="4-layer PCB stackup copper peel-away reveal contrasting L1 top signal, L2 solid GND, L3 power islands, and L4 return.",
        recommended_sec=5.2,
        energy="medium-high",
        tags=("pcb", "eda", "hardware", "layers", "launch", "explainer"),
        source_card="open-director/pcb-layer-peel-compare",
        params=(
            RecipeParam("layers", "array", "Ordered copper layer specs as {name, role, color?, thickness?}."),
            RecipeParam("boardSpec", "string", "Stackup & impedance readout.", "4L FR4-7628 · 50 OHM CPWG · ENIG"),
            RecipeParam("peelDirection", "string", "Peel curtain sweep: 'lr' (default) or 'tb'.", "lr"),
        ),
    ),
    ShotRecipe(
        name="mcu_register_bitfield",
        category="hardware",
        summary="32-bit MCU peripheral register strip with sequential bit-group spotlight, live hex transition, and decoded bitfield callouts.",
        recommended_sec=4.8,
        energy="medium",
        tags=("mcu", "register", "embedded", "hardware", "tutorial", "explainer"),
        source_card="open-director/mcu-register-bitfield",
        params=(
            RecipeParam("registerName", "string", "Hardware register identifier.", "RCC_PLLCFGR"),
            RecipeParam("address", "string", "Memory-mapped register address.", "0x4002_3804"),
            RecipeParam("resetValue", "string", "Initial hex register value.", "0x2400_3010"),
            RecipeParam("targetValue", "string", "Configured hex register value.", "0x0740_5408"),
            RecipeParam("fields", "array", "Bitfields as {name, hi, lo, desc, value?}."),
        ),
    ),
    ShotRecipe(
        name="logic_analyzer_trace",
        category="hardware",
        summary="Multi-channel synchronized digital logic & analog rail trace with protocol packet pills and delta-T measurement caliper.",
        recommended_sec=4.8,
        energy="medium-high",
        tags=("logic-analyzer", "oscilloscope", "waveform", "hardware", "embedded", "tutorial"),
        source_card="open-director/logic-analyzer-trace",
        params=(
            RecipeParam("channels", "array", "Channel specs as {name, kind: 'clock'|'logic'|'analog', color?}."),
            RecipeParam("packets", "array", "Decoded bus packet pills as {label, start, end} in [0..1]."),
            RecipeParam("sampleRate", "string", "Capture rate telemetry.", "100 MS/s · TRIG RISING CS#"),
            RecipeParam("deltaLabel", "string", "Caliper timing measurement text.", "dt = 12.5 us"),
        ),
    ),
    ShotRecipe(
        name="waterfall_cost_perf",
        category="data",
        summary="Engineering BOM cost or latency/power waterfall chart stepping from baseline through signed deltas to optimized total.",
        recommended_sec=4.8,
        energy="medium-high",
        tags=("waterfall", "bom", "cost", "benchmark", "data", "launch"),
        source_card="open-director/waterfall-cost-perf",
        params=(
            RecipeParam("items", "array", "Waterfall steps as {label, delta, kind?: 'start'|'delta'|'total'}."),
            RecipeParam("unit", "string", "Display unit suffix (e.g. '$', 'ms', 'mW').", "$"),
            RecipeParam("deltaBadge", "string", "Headline net savings pill.", "-38% BOM COST"),
        ),
    ),
    ShotRecipe(
        name="architecture_dataflow_pulse",
        category="explainer",
        summary="Multi-bus hardware/software topology with synchronized glowing data pulses, live throughput metrics, and active-path focus.",
        recommended_sec=5.0,
        energy="medium-high",
        tags=("architecture", "dataflow", "bus", "embedded", "explainer", "launch"),
        source_card="open-director/architecture-dataflow-pulse",
        params=(
            RecipeParam("nodes", "array", "System nodes as {label, sub?, throughput?}."),
            RecipeParam("buses", "array", "Inter-node bus labels (e.g. ['SPI 20MHz', 'DMA CH2', 'CAN-FD'])."),
            RecipeParam("eyebrow", "string", "Header badge text.", "REAL-TIME DATAFLOW TELEMETRY"),
        ),
    ),
    ShotRecipe(
        name="terminal_stream_typewriter",
        category="explainer",
        summary="Dual-pane hardware engineer terminal typing a CLI command while streaming live timestamped RTT/serial log lines and footer KPIs.",
        recommended_sec=4.6,
        energy="medium",
        tags=("terminal", "rtt", "cli", "embedded", "explainer", "tutorial"),
        source_card="open-director/terminal-stream-typewriter",
        params=(
            RecipeParam("command", "string", "Command typed in top prompt pane.", "rtt-viewer-cli protocol-decode capture.log --protocols auto"),
            RecipeParam("logs", "array", "Streamed log entries as {ts, tag, text}."),
            RecipeParam("footerTelemetry", "string", "Pinned status bar readout.", "SWD 4MHz · CRC 100% · 0 DROPS"),
        ),
    ),
)

_RECIPE_BY_NAME = {r.name: r for r in SHOT_RECIPES}
RECIPE_CATEGORIES: tuple[str, ...] = tuple(dict.fromkeys(r.category for r in SHOT_RECIPES))

PROMO_ENERGY_ARC: tuple[dict, ...] = (
    {
        "stage": "opening",
        "share_range": (0.08, 0.12),
        "energy": "low",
        "responsibility": "Brand mark impression with >=1.0s settle hold.",
        "recommended_recipes": ("launch_monolith_opener", "letterspace_materialize", "paper_title_card"),
    },
    {
        "stage": "hero",
        "share_range": (0.12, 0.15),
        "energy": "medium",
        "responsibility": "Single focal hero card or 3D pedestal with one continuous slow push-in.",
        "recommended_recipes": ("spotlight_hero_card", "turntable_3d_pedestal", "spotlight_sweep_reveal"),
    },
    {
        "stage": "feature_climb",
        "share_range": (0.55, 0.65),
        "energy": "alternating high/low",
        "responsibility": "One unique capability per shot; insert breathing paper_title_card between clusters.",
        "recommended_recipes": (
            "architecture_node_graph",
            "architecture_dataflow_pulse",
            "hardware_teardown_callout",
            "pcb_trace_signal_flow",
            "pcb_layer_peel_compare",
            "mcu_register_bitfield",
            "logic_analyzer_trace",
            "code_diff_walkthrough",
            "terminal_command_cascade",
            "terminal_stream_typewriter",
            "split_screen_verdict",
            "deck_deal_flyin",
            "type_and_filter",
            "scanline_annotate_focus",
            "before_after_slider",
            "product_card_assemble",
            "oscilloscope_stream",
        ),
    },
    {
        "stage": "launch_peak",
        "share_range": (0.13, 0.16),
        "energy": "peak",
        "responsibility": "Escalating payoff KPI/growth moment plus >=1.0s sign-off hold.",
        "recommended_recipes": (
            "benchmark_bar_race",
            "waterfall_cost_perf",
            "kinetic_word_slam",
            "impact_hit_feedback",
            "axis_rescale_shock",
            "gauge_needle_selftest",
        ),
    },
)


def list_recipe_categories() -> list[dict]:
    """Return recipe counts grouped by category."""
    counts: dict[str, list[str]] = {}
    for r in SHOT_RECIPES:
        counts.setdefault(r.category, []).append(r.name)
    return [{"category": cat, "count": len(names), "recipes": names} for cat, names in counts.items()]


def list_recipes(*, category: str | None = None, tag: str | None = None) -> list[dict]:
    """Return matching shot recipes filtered by optional category or tag."""
    out: list[dict] = []
    for r in SHOT_RECIPES:
        if category and r.category != category:
            continue
        if tag and tag not in r.tags:
            continue
        out.append(r.to_dict())
    return out


def get_recipe(name: str) -> dict:
    """Return recipe metadata dict by name or raise KeyError."""
    if name not in _RECIPE_BY_NAME:
        available = ", ".join(sorted(_RECIPE_BY_NAME))
        raise KeyError(f"Unknown recipe '{name}'. Available: {available}")
    return _RECIPE_BY_NAME[name].to_dict()


def build_promo_arc_plan(duration_sec: float = 45.0, fps: int = 30) -> dict:
    """Allocate a target film duration across the 4-stage promo energy arc."""
    if duration_sec <= 0 or fps <= 0:
        raise ValueError("duration_sec and fps must be positive.")
    weights = [0.10, 0.14, 0.61, 0.15]
    stages: list[dict] = []
    cursor = 0.0
    for spec, weight in zip(PROMO_ENERGY_ARC, weights, strict=True):
        seg_sec = round(duration_sec * weight, 2)
        frames = max(1, round(seg_sec * fps))
        stages.append(
            {
                "stage": spec["stage"],
                "start_sec": round(cursor, 2),
                "duration_sec": seg_sec,
                "frames": frames,
                "energy": spec["energy"],
                "responsibility": spec["responsibility"],
                "recommended_recipes": list(spec["recommended_recipes"]),
            }
        )
        cursor += seg_sec
    return {
        "total_duration_sec": round(duration_sec, 2),
        "fps": fps,
        "total_frames": sum(s["frames"] for s in stages),
        "stages": stages,
        "recipe_count": len(SHOT_RECIPES),
        "source": "video-shotcraft promo-energy-arc (Apache-2.0) + Open Director v2.1 expansion",
    }
