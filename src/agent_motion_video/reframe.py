"""Multi-aspect auto-reframe & platform export profiles (`amv reframe`).

Exports 16:9 (Bilibili/YouTube), 9:16 (Douyin/Reels/Shorts with platform safe-zone
protection), 1:1 square, and 3:4 / 4:3 / 16:9 cover stills directly from ONE Open
Director `manifest.json` without duplicating project directories or source scripts.
"""

from __future__ import annotations

import copy
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from .authoring import validate_studio
from .narration import normalize_scene_clauses
from .stage import build_browser_launch_args, load_stage, step_frame


@dataclass(frozen=True)
class SafeZoneSpec:
    """Fractional margin reservations (0..1) protecting platform UI overlays."""

    top: float
    bottom: float
    left: float
    right: float
    note: str = ""

    def to_dict(self, width: int, height: int) -> dict[str, Any]:
        top_px = int(round(self.top * height))
        bottom_px = int(round(self.bottom * height))
        left_px = int(round(self.left * width))
        right_px = int(round(self.right * width))
        return {
            "top_frac": self.top,
            "bottom_frac": self.bottom,
            "left_frac": self.left,
            "right_frac": self.right,
            "safe_x": [left_px, max(left_px, width - right_px)],
            "safe_y": [top_px, max(top_px, height - bottom_px)],
            "safe_width": max(0, width - left_px - right_px),
            "safe_height": max(0, height - top_px - bottom_px),
            "note": self.note,
        }


@dataclass(frozen=True)
class PlatformProfile:
    """Target platform geometry, subtitle safe margins, and delivery kind."""

    name: str
    aspect: str
    width: int
    height: int
    kind: str  # "video" | "still"
    platform: str
    safe_zone: SafeZoneSpec
    subtitle: dict[str, Any]
    cover_ext: str = ".png"

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "aspect": self.aspect,
            "width": self.width,
            "height": self.height,
            "kind": self.kind,
            "platform": self.platform,
            "safe_zone": self.safe_zone.to_dict(self.width, self.height),
            "subtitle": dict(self.subtitle),
            "cover_ext": self.cover_ext,
        }


PLATFORM_PROFILES: dict[str, PlatformProfile] = {
    "bilibili_16x9": PlatformProfile(
        name="bilibili_16x9",
        aspect="16:9",
        width=1920,
        height=1080,
        kind="video",
        platform="Bilibili / YouTube 1080p Landscape",
        safe_zone=SafeZoneSpec(
            top=0.06,
            bottom=0.13,
            left=0.05,
            right=0.05,
            note="Clear top title margin & bottom player scrub bar / subtitle zone.",
        ),
        subtitle={
            "bottom": "5.6%",
            "left": "8%",
            "right": "8%",
            "max_width": "84%",
            "font_size": "max(24px, 4.1vmin)",
        },
    ),
    "douyin_9x16": PlatformProfile(
        name="douyin_9x16",
        aspect="9:16",
        width=1080,
        height=1920,
        kind="video",
        platform="Douyin / Reels / Shorts 9:16 Vertical",
        safe_zone=SafeZoneSpec(
            top=0.13,
            bottom=0.24,
            left=0.06,
            right=0.16,
            note="Protects top status/search bar (13%), right like/share icon rail (16%), and bottom author/caption drawer (24%).",
        ),
        subtitle={
            "bottom": "20.5%",
            "left": "6%",
            "right": "16%",
            "max_width": "78%",
            "font_size": "max(26px, 3.6vmin)",
        },
    ),
    "square_1x1": PlatformProfile(
        name="square_1x1",
        aspect="1:1",
        width=1080,
        height=1080,
        kind="video",
        platform="Square 1:1 Social / Docs Feed",
        safe_zone=SafeZoneSpec(
            top=0.07,
            bottom=0.15,
            left=0.06,
            right=0.06,
            note="Balanced square social feed framing with clean bottom caption band.",
        ),
        subtitle={
            "bottom": "7.5%",
            "left": "7%",
            "right": "7%",
            "max_width": "86%",
            "font_size": "max(24px, 3.8vmin)",
        },
    ),
    "cover_3x4": PlatformProfile(
        name="cover_3x4",
        aspect="3:4",
        width=1200,
        height=1600,
        kind="still",
        platform="3:4 Vertical Cover Still (Xiaohongshu / Douyin Feed)",
        safe_zone=SafeZoneSpec(
            top=0.08,
            bottom=0.12,
            left=0.06,
            right=0.06,
            note="3:4 portrait thumbnail safe box avoiding card corner badges.",
        ),
        subtitle={"enabled": False},
        cover_ext=".png",
    ),
    "cover_4x3": PlatformProfile(
        name="cover_4x3",
        aspect="4:3",
        width=1600,
        height=1200,
        kind="still",
        platform="4:3 Editorial Cover Still (Bilibili / Deck)",
        safe_zone=SafeZoneSpec(
            top=0.07,
            bottom=0.11,
            left=0.05,
            right=0.05,
            note="4:3 cover still framing with duration pill clearance at bottom-right.",
        ),
        subtitle={"enabled": False},
        cover_ext=".png",
    ),
    "cover_16x9": PlatformProfile(
        name="cover_16x9",
        aspect="16:9",
        width=1920,
        height=1080,
        kind="still",
        platform="16:9 Widescreen Cover Still (YouTube / Bilibili)",
        safe_zone=SafeZoneSpec(
            top=0.06,
            bottom=0.11,
            left=0.05,
            right=0.05,
            note="16:9 hero thumbnail frame with bottom-right timestamp clearance.",
        ),
        subtitle={"enabled": False},
        cover_ext=".png",
    ),
}

PROFILE_ALIASES: dict[str, str] = {
    "16:9": "bilibili_16x9",
    "youtube_16x9": "bilibili_16x9",
    "landscape": "bilibili_16x9",
    "9:16": "douyin_9x16",
    "shorts_9x16": "douyin_9x16",
    "reels_9x16": "douyin_9x16",
    "vertical": "douyin_9x16",
    "1:1": "square_1x1",
    "square": "square_1x1",
    "3:4": "cover_3x4",
    "xhs_3x4": "cover_3x4",
    "4:3": "cover_4x3",
    "bilibili_4x3": "cover_4x3",
    "thumb_16x9": "cover_16x9",
}

DEFAULT_REFRAME_PROFILES: tuple[str, ...] = (
    "bilibili_16x9",
    "douyin_9x16",
    "cover_3x4",
    "cover_4x3",
)


def resolve_platform_profile(name: str) -> PlatformProfile:
    """Resolve a profile name or aspect alias (e.g. '9:16', 'douyin_9x16', '3:4') into a PlatformProfile."""
    key = name.strip().lower()
    canonical = PROFILE_ALIASES.get(key, key)
    if canonical not in PLATFORM_PROFILES:
        valid = ", ".join(sorted(PLATFORM_PROFILES))
        aliases = ", ".join(sorted(PROFILE_ALIASES))
        raise ValueError(f"Unknown reframe profile '{name}'. Profiles: {valid} (aliases: {aliases}).")
    return PLATFORM_PROFILES[canonical]


def list_platform_profiles() -> list[dict[str, Any]]:
    """Return metadata for all built-in platform export profiles."""
    return [prof.to_dict() for prof in PLATFORM_PROFILES.values()]


def parse_profile_list(raw: str | list[str] | tuple[str, ...] | None) -> list[PlatformProfile]:
    """Parse a comma-separated string or sequence of profile names into deduplicated PlatformProfiles."""
    if raw is None:
        names = list(DEFAULT_REFRAME_PROFILES)
    elif isinstance(raw, str):
        names = [tok.strip() for tok in raw.split(",") if tok.strip()]
    else:
        names = [str(tok).strip() for tok in raw if str(tok).strip()]
    if not names:
        raise ValueError("At least one reframe profile must be specified.")
    resolved: list[PlatformProfile] = []
    seen: set[str] = set()
    for item in names:
        prof = resolve_platform_profile(item)
        if prof.name not in seen:
            seen.add(prof.name)
            resolved.append(prof)
    return resolved


def build_reframed_manifest(
    manifest: dict[str, Any],
    profile: str | PlatformProfile,
    *,
    safe_zone_overlay: bool = False,
    hide_subtitle_on_still: bool = True,
    scale_override: float = 1.0,
) -> dict[str, Any]:
    """Return a reframed manifest copy for `profile` without mutating the source manifest on disk."""
    prof = resolve_platform_profile(profile) if isinstance(profile, str) else profile
    if scale_override <= 0.0 or scale_override > 2.5:
        raise ValueError(f"scale_override must be in (0, 2.5], got {scale_override}")

    reframed = copy.deepcopy(manifest)
    src_w = int(manifest.get("width", 1920))
    src_h = int(manifest.get("height", 1080))
    # Even dimensions required by H.264 yuv420p
    tgt_w = max(64, int(round(prof.width * scale_override / 2.0)) * 2)
    tgt_h = max(64, int(round(prof.height * scale_override / 2.0)) * 2)

    reframed["width"] = tgt_w
    reframed["height"] = tgt_h
    reframed["aspect"] = prof.aspect

    # Adjust subtitle placement cleanly without clobbering explicit subtitle=False
    orig_sub = manifest.get("subtitle")
    if prof.kind == "still" and hide_subtitle_on_still:
        reframed["subtitle"] = False
    elif orig_sub is False:
        reframed["subtitle"] = False
    else:
        merged_sub = dict(orig_sub) if isinstance(orig_sub, dict) else {"enabled": True}
        merged_sub.update(prof.subtitle)
        reframed["subtitle"] = merged_sub

    reframed["reframe"] = {
        "profile": prof.name,
        "aspect": prof.aspect,
        "platform": prof.platform,
        "kind": prof.kind,
        "source_width": src_w,
        "source_height": src_h,
        "target_width": tgt_w,
        "target_height": tgt_h,
        "safe_zone": prof.safe_zone.to_dict(tgt_w, tgt_h),
        "safe_zone_overlay": bool(safe_zone_overlay),
    }
    return reframed


def _pick_cover_scene(manifest: dict[str, Any], cover_scene: str | None) -> tuple[int, dict[str, Any]]:
    scenes = manifest.get("scenes") or []
    if not scenes:
        raise ValueError("Manifest contains no scenes.")
    if cover_scene:
        for idx, sc in enumerate(scenes):
            if sc.get("key") == cover_scene:
                return idx, sc
        known = ", ".join(str(sc.get("key")) for sc in scenes)
        raise ValueError(f"Unknown cover_scene '{cover_scene}' (available: {known}).")
    for idx, sc in enumerate(scenes):
        if sc.get("cover") is True:
            return idx, sc
    return 0, scenes[0]


def extract_cover_stills(
    manifest_path: Path,
    out_dir: Path,
    profiles: list[PlatformProfile],
    *,
    cover_scene: str | None = None,
    cover_t: float = 0.55,
    safe_zone_overlay: bool = False,
    hide_subtitle: bool = True,
    scale_override: float = 1.0,
    file_prefix: str = "cover",
) -> list[dict[str, Any]]:
    """Render crisp reframed cover still PNGs for one or more profiles in a single browser session."""
    from .renderer import detect_browser_executable

    m_path = Path(manifest_path).resolve()
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    validate_studio(manifest)
    project_dir = m_path.parent
    studio_html = (project_dir / manifest.get("studio_html", "studio.html")).resolve()
    if not studio_html.is_file():
        raise FileNotFoundError(f"Studio HTML not found: {studio_html}")

    out_root = Path(out_dir).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    s_idx, sc = _pick_cover_scene(manifest, cover_scene)
    sk = str(sc["key"])
    t_val = max(0.0, min(1.0, float(cover_t)))
    fps = int(manifest.get("fps", 30))
    dur_sec = float(sc.get("duration_sec") or 4.0)
    cl_specs = normalize_scene_clauses(sc.get("narration") or "", sc.get("subtitles"), sc.get("clauses"))
    n_cues = max(1, len(cl_specs))
    pos = min(n_cues - 1e-4, t_val * n_cues)
    c_idx = int(pos)
    c_prog = max(0.0, min(1.0, pos - c_idx))
    sub_text = "" if hide_subtitle else (cl_specs[c_idx].sub_html if cl_specs else "")
    total_sec = sum(float(item.get("duration_sec") or 4.0) for item in (manifest.get("scenes") or [])) or dur_sec
    start_sec = sum(float(item.get("duration_sec") or 4.0) for item in (manifest.get("scenes") or [])[:s_idx])
    time_sec = t_val * dur_sec
    global_sec = start_sec + time_sec
    gp = min(1.0, global_sec / max(1e-6, total_sec))

    browser_exe = detect_browser_executable()
    launch_args = build_browser_launch_args()
    outputs: list[dict[str, Any]] = []

    with sync_playwright() as pw_ctx:
        launch_kwargs: dict[str, Any] = {"headless": True, "args": launch_args}
        if browser_exe:
            launch_kwargs["executable_path"] = browser_exe
        browser = pw_ctx.chromium.launch(**launch_kwargs)
        try:
            for prof in profiles:
                reframed = build_reframed_manifest(
                    manifest,
                    prof,
                    safe_zone_overlay=safe_zone_overlay,
                    hide_subtitle_on_still=hide_subtitle,
                    scale_override=scale_override,
                )
                reframed["_render_scene"] = sk
                w = int(reframed["width"])
                h = int(reframed["height"])
                page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
                js_errors: list[str] = []
                page.on("pageerror", lambda err, _errs=js_errors: _errs.append(str(err)))
                try:
                    load_stage(page, studio_html, reframed, project_dir)
                    timing_meta = {
                        "fps": fps,
                        "timeSec": time_sec,
                        "durationSec": dur_sec,
                        "globalSec": global_sec,
                        "totalSec": total_sec,
                        "frame": round(time_sec * fps),
                        "globalFrame": round(global_sec * fps),
                        "cuts": [round(i * dur_sec / n_cues, 6) for i in range(n_cues)],
                    }
                    step_frame(
                        page,
                        reframed.get("film_id"),
                        sk,
                        t_val,
                        sub_text,
                        gp,
                        c_prog * 1.5,
                        c_idx,
                        c_prog,
                        timing_meta=timing_meta,
                    )
                    if js_errors:
                        raise RuntimeError(f"Cover render failed for {prof.name}/{sk}: {js_errors[0]}")
                    out_file = out_root / f"{file_prefix}_{prof.name}{prof.cover_ext}"
                    shot_type = "jpeg" if prof.cover_ext.lower() in (".jpg", ".jpeg") else "png"
                    if shot_type == "jpeg":
                        out_file.write_bytes(page.screenshot(type="jpeg", quality=94))
                    else:
                        out_file.write_bytes(page.screenshot(type="png"))
                finally:
                    page.close()

                outputs.append(
                    {
                        "profile": prof.name,
                        "kind": "still",
                        "aspect": prof.aspect,
                        "platform": prof.platform,
                        "width": w,
                        "height": h,
                        "cover_scene": sk,
                        "cover_t": round(t_val, 4),
                        "safe_zone_overlay": safe_zone_overlay,
                        "safe_zone": reframed["reframe"]["safe_zone"],
                        "path": str(out_file),
                        "size_bytes": out_file.stat().st_size,
                    }
                )
        finally:
            browser.close()

    return outputs


def reframe_project(
    manifest_path: Path,
    out_dir: Path,
    *,
    profiles: str | list[str] | tuple[str, ...] | None = None,
    cover_scene: str | None = None,
    cover_t: float = 0.55,
    safe_zone_overlay: bool = False,
    stills_only: bool = False,
    plan_only: bool = False,
    emit_manifests: bool = False,
    extract_video_covers: bool = False,
    scale_override: float = 1.0,
    fps_override: int | None = None,
    no_bgm: bool = False,
    tts_mode: str = "edge",
    capture: str | None = None,
    supersample: float | None = None,
    workers: int | None = None,
    quality: str | None = None,
    use_cache: bool = True,
    cache_dir: Path | None = None,
    voicebox_url: str | None = None,
    tts_fallback: str = "edge",
) -> dict[str, Any]:
    """Export multi-aspect videos and cover stills from ONE manifest without duplicating projects."""
    from .renderer import render_project

    t0 = time.time()
    m_path = Path(manifest_path).resolve()
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    validate_studio(manifest)
    out_root = Path(out_dir).resolve()
    selected = parse_profile_list(profiles)
    _, picked_scene = _pick_cover_scene(manifest, cover_scene)
    picked_scene_key = str(picked_scene["key"])

    if plan_only or emit_manifests:
        out_root.mkdir(parents=True, exist_ok=True)

    emitted_manifest_paths: dict[str, str] = {}
    planned_items: list[dict[str, Any]] = []
    for prof in selected:
        reframed = build_reframed_manifest(
            manifest,
            prof,
            safe_zone_overlay=safe_zone_overlay,
            hide_subtitle_on_still=(prof.kind == "still"),
            scale_override=scale_override,
        )
        eff_kind = "still" if stills_only else prof.kind
        out_path = (
            out_root / f"cover_{prof.name}{prof.cover_ext}"
            if eff_kind == "still"
            else out_root / f"video_{prof.name}.mp4"
        )
        if emit_manifests:
            mp = out_root / f"manifest_{prof.name}.json"
            mp.write_text(json.dumps(reframed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            emitted_manifest_paths[prof.name] = str(mp)
        planned_items.append(
            {
                "profile": prof.name,
                "kind": eff_kind,
                "aspect": prof.aspect,
                "platform": prof.platform,
                "width": reframed["width"],
                "height": reframed["height"],
                "subtitle": reframed.get("subtitle"),
                "safe_zone": reframed["reframe"]["safe_zone"],
                "safe_zone_overlay": safe_zone_overlay,
                "planned_path": str(out_path),
                **({"manifest_path": emitted_manifest_paths[prof.name]} if prof.name in emitted_manifest_paths else {}),
            }
        )

    if plan_only:
        return {
            "source_manifest": str(m_path),
            "out_dir": str(out_root),
            "plan_only": True,
            "stills_only": stills_only,
            "cover_scene": picked_scene_key,
            "cover_t": round(float(cover_t), 4),
            "profiles": [p.name for p in selected],
            "outputs": planned_items,
            "wall_sec": round(time.time() - t0, 2),
        }

    out_root.mkdir(parents=True, exist_ok=True)
    outputs: list[dict[str, Any]] = []
    still_profiles: list[PlatformProfile] = []
    video_profiles: list[PlatformProfile] = []

    for prof in selected:
        if stills_only or prof.kind == "still":
            still_profiles.append(prof)
        else:
            video_profiles.append(prof)
            if extract_video_covers:
                still_profiles.append(prof)

    for prof in video_profiles:
        reframed = build_reframed_manifest(
            manifest,
            prof,
            safe_zone_overlay=safe_zone_overlay,
            hide_subtitle_on_still=False,
            scale_override=scale_override,
        )
        out_mp4 = out_root / f"video_{prof.name}.mp4"
        render_res = render_project(
            manifest_path=m_path,
            out_mp4=out_mp4,
            fps_override=fps_override,
            no_bgm=no_bgm,
            tts_mode=tts_mode,
            capture=capture,
            supersample=supersample,
            workers=workers,
            quality=quality,
            voicebox_url=voicebox_url,
            tts_fallback=tts_fallback,
            use_cache=use_cache,
            cache_dir=cache_dir,
            manifest_override=reframed,
        )
        outputs.append(
            {
                "profile": prof.name,
                "kind": "video",
                "aspect": prof.aspect,
                "platform": prof.platform,
                "width": reframed["width"],
                "height": reframed["height"],
                "subtitle": reframed.get("subtitle"),
                "safe_zone": reframed["reframe"]["safe_zone"],
                "safe_zone_overlay": safe_zone_overlay,
                "path": render_res["out_mp4"],
                "duration_sec": render_res["duration_sec"],
                "frames": render_res["frames"],
                "size_mb": render_res["size_mb"],
                "scene_cache": render_res.get("scene_cache"),
                **({"manifest_path": emitted_manifest_paths[prof.name]} if prof.name in emitted_manifest_paths else {}),
            }
        )

    if still_profiles:
        # Deduplicate preserving order
        uniq_stills: list[PlatformProfile] = []
        seen_s: set[str] = set()
        for sp in still_profiles:
            if sp.name not in seen_s:
                seen_s.add(sp.name)
                uniq_stills.append(sp)
        still_outputs = extract_cover_stills(
            m_path,
            out_root,
            uniq_stills,
            cover_scene=picked_scene_key,
            cover_t=cover_t,
            safe_zone_overlay=safe_zone_overlay,
            hide_subtitle=True,
            scale_override=scale_override,
        )
        for item in still_outputs:
            if item["profile"] in emitted_manifest_paths:
                item["manifest_path"] = emitted_manifest_paths[item["profile"]]
            outputs.append(item)

    return {
        "source_manifest": str(m_path),
        "out_dir": str(out_root),
        "plan_only": False,
        "stills_only": stills_only,
        "cover_scene": picked_scene_key,
        "cover_t": round(float(cover_t), 4),
        "profiles": [p.name for p in selected],
        "outputs": outputs,
        "wall_sec": round(time.time() - t0, 2),
    }
