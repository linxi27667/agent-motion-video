"""Curated shot-recipe registry and promo energy-arc pacing planner.

Recipe taxonomy, timing targets, and promo-energy-arc blueprint adapted from video-shotcraft
(Apache License 2.0, Vincentwei1021/video-shotcraft). All Canvas 2D implementations in
`assets/amv_recipes.js` are zero-dependency re-implementations.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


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

    def to_dict(self) -> dict:
        data = asdict(self)
        data["tags"] = list(self.tags)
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
    ),
    ShotRecipe(
        name="paper_title_card",
        category="typography",
        summary="Letterpress breathing chapter card (1.28->1 stamp, one accent word, rule wipe).",
        recommended_sec=1.8,
        energy="low",
        tags=("chapter", "breather", "tutorial", "launch"),
        source_card="typography/paper-title-card",
    ),
    ShotRecipe(
        name="crash_zoom_punch",
        category="camera",
        summary="6-frame ease-in punch zoom with anticipation pull-back and rebound or impact shake.",
        recommended_sec=2.6,
        energy="high",
        tags=("callout", "emphasis", "tutorial", "launch"),
        source_card="camera/crash-zoom-punch",
    ),
    ShotRecipe(
        name="spotlight_hero_card",
        category="camera",
        summary="Slow hero push-in framed by a radial spotlight pool and hairline elevation.",
        recommended_sec=3.8,
        energy="medium",
        tags=("hero", "product", "opening", "launch"),
        source_card="opening/spotlight-hero-card",
    ),
    ShotRecipe(
        name="scanline_annotate_focus",
        category="effects",
        summary="Linear scanline triggers spring-converged corner brackets and typewriter tags in order.",
        recommended_sec=5.0,
        energy="medium",
        tags=("analysis", "ui", "diagram", "tutorial"),
        source_card="effects/scanline-annotate-focus",
    ),
    ShotRecipe(
        name="spotlight_sweep_reveal",
        category="effects",
        summary="Dark-stage linear probe-light reveal with luminous edge-hugging trace beam.",
        recommended_sec=3.6,
        energy="low-medium",
        tags=("dark", "reveal", "ui", "transition"),
        source_card="effects/spotlight-sweep-moves",
    ),
    ShotRecipe(
        name="impact_hit_feedback",
        category="effects",
        summary="Escalating combo slam counter with hit-stop timing and final concentration rays.",
        recommended_sec=3.4,
        energy="high",
        tags=("metrics", "combo", "launch"),
        source_card="effects/impact-feedback",
    ),
    ShotRecipe(
        name="marker_underline_title",
        category="typography",
        summary="Tapered hand-marker underline draws briskly left-to-right after title settles.",
        recommended_sec=2.4,
        energy="low",
        tags=("headline", "emphasis", "tutorial"),
        source_card="typography/marker-underline-title",
    ),
    ShotRecipe(
        name="type_and_filter",
        category="interaction",
        summary="Search-bar typing -> staggered non-target collapse -> target glide + click ripples.",
        recommended_sec=4.2,
        energy="medium",
        tags=("search", "demo", "ui", "tutorial"),
        source_card="interaction/type-and-filter",
    ),
    ShotRecipe(
        name="deck_deal_flyin",
        category="ui-entrance",
        summary="Pile crouch anticipation followed by hard-accelerating card deal into real grid slots.",
        recommended_sec=4.8,
        energy="high",
        tags=("gallery", "batch", "launch"),
        source_card="ui-entrance/deck-deal-flyin",
    ),
    ShotRecipe(
        name="product_card_assemble",
        category="ui-entrance",
        summary="Progressive autofill cursor, skeleton fade, strike-through price downgrade, highlighter wipe.",
        recommended_sec=5.5,
        energy="medium",
        tags=("spec", "pricing", "product", "launch"),
        source_card="ui-entrance/product-card-progressive-assemble",
    ),
    ShotRecipe(
        name="before_after_slider",
        category="data",
        summary="Fast whip overshoot then slow 5:1 inspection scrub comparing before and after states.",
        recommended_sec=4.5,
        energy="medium",
        tags=("comparison", "grade", "tutorial", "launch"),
        source_card="data/before-after-slider-scrub",
    ),
    ShotRecipe(
        name="oscilloscope_stream",
        category="data",
        summary="Live scrolling waveform stream with deterministic Gaussian spike alert and readout flip.",
        recommended_sec=4.6,
        energy="medium-high",
        tags=("realtime", "signal", "hardware", "tutorial"),
        source_card="data/chart-live-moves",
    ),
    ShotRecipe(
        name="axis_rescale_shock",
        category="data",
        summary="Data series breaches ceiling rule before y-axis rescales smoothly to contain peak.",
        recommended_sec=4.8,
        energy="high",
        tags=("growth", "chart", "launch"),
        source_card="data/chart-live-moves",
    ),
    ShotRecipe(
        name="gauge_needle_selftest",
        category="data",
        summary="Staggered 270-degree ignition needle sweep settling with spring overshoot on real KPIs.",
        recommended_sec=4.2,
        energy="medium-high",
        tags=("kpi", "dashboard", "benchmark", "tutorial"),
        source_card="data/gauge-readout-moves",
    ),
    ShotRecipe(
        name="circle_match_iris",
        category="transition",
        summary="Concentric anchor pulse expands into a ring-chart iris reveal locked to the same center.",
        recommended_sec=4.2,
        energy="medium-high",
        tags=("match-cut", "chart", "transition", "launch"),
        source_card="transition/circle-match-iris",
    ),
)

_RECIPE_BY_NAME = {r.name: r for r in SHOT_RECIPES}

PROMO_ENERGY_ARC: tuple[dict, ...] = (
    {
        "stage": "opening",
        "share_range": (0.08, 0.12),
        "energy": "low",
        "responsibility": "Brand mark impression with >=1.0s settle hold.",
        "recommended_recipes": ("letterspace_materialize", "paper_title_card"),
    },
    {
        "stage": "hero",
        "share_range": (0.12, 0.15),
        "energy": "medium",
        "responsibility": "Single focal hero card with one continuous slow push-in.",
        "recommended_recipes": ("spotlight_hero_card", "spotlight_sweep_reveal"),
    },
    {
        "stage": "feature_climb",
        "share_range": (0.55, 0.65),
        "energy": "alternating high/low",
        "responsibility": "One unique capability per shot; insert breathing paper_title_card between clusters.",
        "recommended_recipes": (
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
        "recommended_recipes": ("impact_hit_feedback", "axis_rescale_shock", "gauge_needle_selftest"),
    },
)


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
        "source": "video-shotcraft promo-energy-arc (Apache-2.0)",
    }
