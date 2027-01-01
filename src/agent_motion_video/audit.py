"""Frame quality verifier, HTML anti-AI-slop auditor, headless AMVKit layout overlap checker, and contact-sheet builder."""

from __future__ import annotations

import json
import math
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

from .authoring import STUDIO_FORMAT, validate_studio
from .narration import (
    estimate_speaking_duration,
    normalize_scene_clauses,
    strip_html_tags,
)
from .stage import build_browser_launch_args, load_stage, step_frame

_CANVAS_TEXT_AUDIT_JS = Path(__file__).with_name("assets") / "canvas_text_audit.js"

_BG_SLATE_NEON_RE = re.compile(
    r"background(?:-color)?\s*:\s*[^;{}]*(?:#0f172a|#1e1b4b|#312e81)",
    re.IGNORECASE,
)
_THICK_BORDER_LEFT_RE = re.compile(
    r"border-left(?:-width)?\s*:\s*(?:[3-9]|\d{2,})px\b",
    re.IGNORECASE,
)
_PURPLE_GRADIENT_RE = re.compile(
    r"linear-gradient\s*\([^)]*(?:#8b5cf6|#6366f1|#a855f7|#ec4899|#7c3aed|#d946ef)",
    re.IGNORECASE,
)
_NEON_GLOW_SHADOW_RE = re.compile(
    r"box-shadow\s*:\s*0(?:px)?\s+0(?:px)?\s+(?:1[6-9]|[2-9]\d|\d{3,})px",
    re.IGNORECASE,
)
_DECORATIVE_EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2728\u26A1\U0001F680]")
_VIDEO_STREAM_RE = re.compile(
    r"Stream #\d+:\d+.*?: Video:\s*([a-zA-Z0-9_]+).*?,\s*([a-zA-Z0-9_]+)(?:\([^)]*\))?,\s*(\d+)x(\d+)",
)
_FPS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*fps")
_AUDIO_STREAM_RE = re.compile(r"Stream #\d+:\d+.*?: Audio:\s*([a-zA-Z0-9_]+).*?,\s*(\d+)\s*Hz")


def audit_html_anti_slop(html_path: Path, *, strict_style: bool = True) -> dict:
    """Validate an HTML motion studio template against structural hooks and optional aesthetic checks."""
    html_path = Path(html_path)
    text = html_path.read_text(encoding="utf-8")
    violations: list[dict] = []
    advisories: list[dict] = []

    def _emit(item: dict, *, structural: bool = False) -> None:
        if structural or strict_style:
            violations.append(item)
        else:
            advisories.append(item)

    if _BG_SLATE_NEON_RE.search(text):
        _emit(
            {
                "rule": "no_tailwind_slate_neon_bg",
                "message": "Detected Tailwind dark-blue/indigo (#0F172A/#1E1B4B) background card; use semantic palettes (#080A0D, #FAF8F5, #F3F6FA, #0B192C) or #FFFFFF.",
            }
        )
    if _THICK_BORDER_LEFT_RE.search(text):
        _emit(
            {
                "rule": "no_thick_border_left_crescent",
                "message": "Detected thick border-left (>=3px) callout crescent; use crisp 1-2px full borders.",
            }
        )
    if _PURPLE_GRADIENT_RE.search(text):
        _emit(
            {
                "rule": "no_ai_purple_gradient",
                "message": "Detected purple/magenta linear-gradient; stick to restrained semantic accents.",
            }
        )
    if _NEON_GLOW_SHADOW_RE.search(text):
        _emit(
            {
                "rule": "no_neon_glow_shadow",
                "message": "Detected large neon glow box-shadow (>=16px blur at 0 0 offset).",
            }
        )
    if _DECORATIVE_EMOJI_RE.search(text):
        _emit(
            {
                "rule": "no_decorative_emojis",
                "message": "Detected decorative emojis inside studio HTML; use crisp typographic labels or geometric status dots.",
            }
        )
    if "tabular-nums" not in text:
        _emit(
            {
                "rule": "require_tabular_nums",
                "message": "Missing font-variant-numeric: tabular-nums; dynamic counters will jitter horizontally across frames.",
            }
        )
    if "renderSceneFrame" not in text:
        _emit(
            {
                "rule": "require_render_hook",
                "message": "Missing deterministic window.renderSceneFrame(...) hook required by headless frame stepper.",
            },
            structural=True,
        )

    return {
        "file": str(html_path),
        "passed": len(violations) == 0,
        "violation_count": len(violations),
        "violations": violations,
        "advisories": advisories,
    }


_CANVAS_SAFEZONE_RGB_JS = """() => {
  const hero = document.getElementById("hero-canvas");
  const glCv = document.getElementById("gl-canvas");
  const postCv = document.getElementById("post-canvas");
  const ref = hero || glCv;
  if (!ref || ref.width <= 0 || ref.height <= 0) return null;

  let probe = window.__amvLumaProbeCanvas;
  if (!probe) {
    probe = document.createElement("canvas");
    probe.width = 96;
    probe.height = 48;
    window.__amvLumaProbeCanvas = probe;
  }
  const pctx = probe.getContext("2d", { willReadFrequently: true });
  if (!pctx) return null;
  pctx.clearRect(0, 0, 96, 48);

  const sx = Math.round(ref.width * 0.05);
  const sw = Math.max(32, Math.round(ref.width * 0.90));
  const sy = Math.round(ref.height * 0.12);
  const sh = Math.max(32, Math.round(ref.height * 0.72));

  const postVisible = postCv && getComputedStyle(postCv).display !== "none" && postCv.width > 0;
  try {
    if (postVisible) {
      pctx.drawImage(postCv, sx, sy, sw, sh, 0, 0, 96, 48);
    } else {
      if (glCv && glCv.width > 0 && glCv.height > 0) {
        pctx.drawImage(glCv, sx, sy, sw, sh, 0, 0, 96, 48);
      }
      if (hero && hero.width > 0 && hero.height > 0) {
        pctx.drawImage(hero, sx, sy, sw, sh, 0, 0, 96, 48);
      }
    }
  } catch (_) {
    return null;
  }
  const data = pctx.getImageData(0, 0, 96, 48).data;
  const n = 96 * 48;
  const luma = new Array(n);
  const rgb = new Array(n * 3);
  for (let i = 0, j = 0, k = 0; i < data.length; i += 4, j++, k += 3) {
    const r = data[i], g = data[i + 1], b = data[i + 2];
    luma[j] = Math.round(0.2126 * r + 0.7152 * g + 0.0722 * b);
    rgb[k] = r;
    rgb[k + 1] = g;
    rgb[k + 2] = b;
  }
  return { luma, rgb };
}"""


def cinema_notes(scene: str, samples: list[tuple[float, list[int]]]) -> dict:
    """Describe sampled canvas luma. These hints never contribute to pass/fail."""
    notes = []
    frames = []
    previous = None
    for t, grid in samples:
        if not grid:
            continue
        ordered = sorted(grid)
        n = len(grid)
        low, high = ordered[n // 20], ordered[n * 19 // 20]
        frame = {"t": round(t, 4), "p05": low, "p95": high, "mean": round(sum(grid) / n, 2)}
        if high < 18:
            notes.append({"t": frame["t"], "hint": "near_black"})
        elif low > 238:
            notes.append({"t": frame["t"], "hint": "near_white"})
        elif high - low < 14:
            notes.append({"t": frame["t"], "hint": "low_contrast"})
        if previous is not None:
            before, prev = previous
            delta = sum(abs(x-y) for x, y in zip(grid, prev, strict=True)) / n
            frame["mean_abs_change"] = round(delta, 2)
            if delta > 75 or (delta < .6 and t - before >= .12):
                notes.append({"from": round(before, 4), "t": frame["t"],
                              "hint": "large_change" if delta > 75 else "possible_hold"})
        frames.append(frame)
        previous = t, grid
    if not frames:
        notes.append({"hint": "canvas_unavailable"})
    return {"scene": scene, "frames": frames, "notes": notes}


def audit_html_layout_headless(
    html_path: Path,
    manifest_path: Path | None = None,
    check_motion: bool = False,
    min_motion_ratio: float = 0.015,
    min_camera_span: float = 0.0,
    check_cinema: bool = False,
    strict_motion: bool = False,
) -> dict:
    """Run headless browser across scenes/cues to catch JS errors, layout overlaps, and motion metrics."""
    from .renderer import detect_browser_executable

    html_path = Path(html_path).resolve()
    browser_exe = detect_browser_executable()
    manifest_file = Path(manifest_path).resolve() if manifest_path else html_path.parent / "manifest.json"
    manifest = (
        json.loads(manifest_file.read_text(encoding="utf-8"))
        if manifest_path or manifest_file.is_file()
        else {}
    )
    validate_studio(manifest)
    is_studio = manifest.get("format") == STUDIO_FORMAT
    is_open = manifest.get("profile") == "open" or manifest.get("sync_mode") == "timeline"

    width = int(manifest.get("width", 1920))
    height = int(manifest.get("height", 1080))
    fps = int(manifest.get("fps", 30))
    scenes = manifest.get("scenes") or [{"key": "default_scene", "clauses": [{"sub": "Test"}]}]
    scene_durs = [float(sc.get("duration_sec") or 4.0) for sc in scenes]
    total_est_sec = max(0.1, sum(scene_durs))

    launch_args = build_browser_launch_args()

    js_errors: list[str] = []
    layout_issues: list[dict] = []
    advisories: list[dict] = []
    scene_motion: list[dict] = []
    cinema: list[dict] = []
    checked_frames = 0

    with sync_playwright() as pw_ctx:
        if browser_exe is None and not Path(pw_ctx.chromium.executable_path).is_file():
            return {
                "file": str(html_path),
                "skipped_no_browser": True,
                "passed": not is_studio,
                "js_errors": [],
                "layout_issues": [],
                "advisories": [],
                "scene_motion": [],
            }
        browser = pw_ctx.chromium.launch(executable_path=browser_exe, headless=True, args=launch_args)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.on("pageerror", lambda exc: js_errors.append(str(exc)))
        try:
            load_stage(page, html_path, manifest, manifest_file.parent)
        except Exception as exc:
            return {
                "file": str(html_path), "passed": False, "js_errors": [str(exc)],
                "layout_issues": [], "advisories": [], "scene_motion": [], "checked_frames": 0,
            }

        if is_studio:
            page.evaluate("() => { window.__amvDisableMotionBlur = true; }")
            page.evaluate(_CANVAS_TEXT_AUDIT_JS.read_text(encoding="utf-8"))

        cursor_sec = 0.0
        for s_i, sc in enumerate(scenes):
            sk = sc.get("key", f"scene_{s_i}")
            sc_dur = scene_durs[s_i]
            clause_specs = normalize_scene_clauses(
                sc.get("narration") or "", sc.get("subtitles"), sc.get("clauses")
            )
            fixed = manifest.get("sync_mode") == "fixed"
            is_silent_scene = fixed or not clause_specs
            subtitles = [clause.sub_html for clause in clause_specs] or ["" if is_silent_scene else "Sample"]
            n_cues = len(subtitles)
            cut_secs = [round(i * sc_dur / n_cues, 6) for i in range(n_cues)]
            zooms_seen: list[float] = []
            foci_seen: list[tuple[float, float]] = []
            best_active_ratio = 0.0
            best_mean_delta = 0.0

            samples = []
            cue_samples = (0.0, 0.22, 0.52, 0.85, 1.0) if is_studio else (0.22, 0.52, 0.85)
            if fixed and n_cues == 1:
                last = max(1, round(sc["duration_sec"] * fps) - 1)
                beats = {min(last, max(0, e["frame"] + delta)) / last
                         for e in sc.get("events", []) for delta in (-1, 0, 1)}
                cue_samples = sorted(set(cue_samples) | beats)
            for c_i in range(n_cues):
                cue_grids: list[dict] = []
                for cp in cue_samples:
                    t_local = min(1.0, (c_i + cp) / n_cues)
                    gp = (s_i + t_local) / max(1, len(scenes))
                    time_sec = t_local * sc_dur
                    global_sec = cursor_sec + time_sec
                    timing_meta = {
                        "fps": fps,
                        "timeSec": time_sec,
                        "durationSec": sc_dur,
                        "globalSec": global_sec,
                        "totalSec": total_est_sec,
                        "frame": round(time_sec * fps),
                        "globalFrame": round(global_sec * fps),
                        "cuts": cut_secs,
                    }
                    try:
                        if is_studio:
                            page.evaluate("() => window.resetStudioCanvasTextAudit?.()")
                        step_frame(
                            page,
                            manifest.get("film_id"),
                            sk,
                            t_local,
                            subtitles[c_i],
                            gp,
                            cp * 1.5,
                            c_i,
                            cp,
                            timing_meta=timing_meta if is_studio else None,
                        )
                    except Exception as eval_exc:
                        err_msg = f"[{sk} cue={c_i} t={t_local:.2f}] {eval_exc}"
                        if err_msg not in js_errors:
                            js_errors.append(err_msg)
                        continue
                    checked_frames += 1
                    if is_studio:
                        issues = page.evaluate("""() => {
                            const issues = window.getStudioCanvasTextIssues?.() ?? [];
                            if (window.studioSubtitleOverflow?.()) issues.push({kind: "subtitle_exceeds_two_lines"});
                            return issues;
                        }""")
                        for issue in issues:
                            layout_issues.append({"scene": sk, "cue_index": c_i, "t_local": round(t_local, 3), **issue})

                    diag = page.evaluate(
                        "() => (window.AMVKit && typeof window.AMVKit.getDiagnostics === 'function') ? window.AMVKit.getDiagnostics() : null"
                    )
                    if diag:
                        if "cam_zoom" in diag:
                            zooms_seen.append(float(diag["cam_zoom"]))
                        cf = diag.get("cam_focus")
                        if isinstance(cf, list) and len(cf) >= 2:
                            foci_seen.append((float(cf[0]), float(cf[1])))
                        if diag.get("overlap_count", 0) > 0:
                            layout_issues.append(
                                {
                                    "scene": sk,
                                    "cue_index": c_i,
                                    "t_local": round(t_local, 3),
                                    "kind": "box_overlap",
                                    "details": diag["overlaps"],
                                }
                            )
                        if diag.get("out_of_safe_count", 0) > 0:
                            layout_issues.append(
                                {
                                    "scene": sk,
                                    "cue_index": c_i,
                                    "t_local": round(t_local, 3),
                                    "kind": "out_of_safe_zone",
                                    "details": diag["out_of_safe"],
                                }
                            )

                    if check_cinema or check_motion:
                        snap = page.evaluate(_CANVAS_SAFEZONE_RGB_JS)
                        if isinstance(snap, dict) and snap.get("luma"):
                            if check_cinema:
                                samples.append((t_local, snap["luma"]))
                            if check_motion:
                                cue_grids.append(snap)

                # Evaluate max RGB/luma activity across ALL consecutive sampled pairs (no 0.22->0.52 blind spot).
                for idx_g in range(len(cue_grids) - 1):
                    g0, g1 = cue_grids[idx_g], cue_grids[idx_g + 1]
                    l0, l1 = g0["luma"], g1["luma"]
                    r0, r1 = g0["rgb"], g1["rgb"]
                    n_px = len(l0)
                    if n_px == 0 or len(l1) != n_px:
                        continue
                    changed = 0
                    delta_sum = 0
                    for p in range(n_px):
                        k = p * 3
                        max_ch = max(abs(r0[k] - r1[k]), abs(r0[k + 1] - r1[k + 1]), abs(r0[k + 2] - r1[k + 2]))
                        if max_ch >= 4:
                            changed += 1
                        delta_sum += abs(l0[p] - l1[p])
                    active_ratio = changed / n_px
                    mean_delta = delta_sum / n_px
                    if active_ratio > best_active_ratio:
                        best_active_ratio = active_ratio
                        best_mean_delta = mean_delta

            if check_cinema:
                cinema.append(cinema_notes(sk, samples))
            zoom_span = (max(zooms_seen) - min(zooms_seen)) if len(zooms_seen) >= 2 else 0.0
            pan_px = 0.0
            if len(foci_seen) >= 2:
                pan_px = max(
                    math.hypot(a[0] - b[0], a[1] - b[1])
                    for idx_a, a in enumerate(foci_seen)
                    for b in foci_seen[idx_a + 1 :]
                )
            scene_motion.append(
                {
                    "scene": sk,
                    "active_pixel_ratio": round(best_active_ratio, 4),
                    "mean_luma_delta": round(best_mean_delta, 3),
                    "camera_zoom_span": round(zoom_span, 4),
                    "camera_pan_px": round(pan_px, 1),
                }
            )
            allow_hold = bool((sc.get("audit") or {}).get("allow_hold", False))
            if check_motion and best_active_ratio < min_motion_ratio:
                motion_note = {
                    "scene": sk,
                    "kind": "low_motion_static_slide",
                    "active_pixel_ratio": round(best_active_ratio, 4),
                    "required_min_ratio": min_motion_ratio,
                    "hint": (
                        "Review the cut. Give the subject a visible action tied to the narration, "
                        "or keep the hold if the pause is intentional."
                    ),
                }
                if (is_open and not strict_motion) or allow_hold:
                    advisories.append(motion_note)
                else:
                    layout_issues.append(motion_note)
            if min_camera_span > 0.0 and zoom_span < min_camera_span and pan_px < 40.0:
                layout_issues.append(
                    {
                        "scene": sk,
                        "kind": "static_camera_choreography",
                        "camera_zoom_span": round(zoom_span, 4),
                        "camera_pan_px": round(pan_px, 1),
                        "required_min_zoom_span": min_camera_span,
                        "hint": (
                            "Virtual camera did not pan or zoom across clauses. "
                            "Pass 2-4 distinct {focusX, focusY, zoom} stops to K.cueCamera(...) so the camera tracks each spoken subsystem."
                        ),
                    }
                )
            cursor_sec += sc_dur
        browser.close()

    return {
        "file": str(html_path),
        "checked_frames": checked_frames,
        "passed": len(js_errors) == 0 and len(layout_issues) == 0,
        "js_errors": js_errors,
        "layout_issue_count": len(layout_issues),
        "layout_issues": layout_issues,
        "advisories": advisories,
        "scene_motion": scene_motion,
        **({"cinema_advisory": cinema} if check_cinema else {}),
    }


def _parse_ppm_stats(ppm_bytes: bytes) -> dict:
    """Parse binary P6 PPM frame bytes and compute luminance mean & std-dev."""
    if not ppm_bytes.startswith(b"P6"):
        raise ValueError("Invalid PPM frame output from ffmpeg")

    idx = 2
    tokens: list[bytes] = []
    n = len(ppm_bytes)
    while len(tokens) < 3 and idx < n:
        while idx < n and ppm_bytes[idx] in b" \t\r\n":
            idx += 1
        if idx < n and ppm_bytes[idx] == ord("#"):
            while idx < n and ppm_bytes[idx] != ord("\n"):
                idx += 1
            continue
        start = idx
        while idx < n and ppm_bytes[idx] not in b" \t\r\n":
            idx += 1
        if idx > start:
            tokens.append(ppm_bytes[start:idx])

    if len(tokens) < 3:
        raise ValueError("Incomplete PPM header")
    width = int(tokens[0])
    height = int(tokens[1])
    idx += 1
    payload = ppm_bytes[idx:]
    expected_len = width * height * 3
    if len(payload) < expected_len:
        raise ValueError(f"Truncated PPM payload ({len(payload)} < {expected_len})")

    total_px = width * height
    stride = max(1, total_px // 12000) * 3
    samples: list[float] = []
    for offset in range(0, expected_len - 2, stride):
        r = payload[offset]
        g = payload[offset + 1]
        b = payload[offset + 2]
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
        samples.append(lum)

    count = max(1, len(samples))
    mean_lum = sum(samples) / count
    variance = sum((x - mean_lum) ** 2 for x in samples) / count
    std_lum = math.sqrt(variance)

    return {
        "width": width,
        "height": height,
        "mean_luma": round(mean_lum, 2),
        "std_luma": round(std_lum, 2),
        "is_blank_or_solid": std_lum < 3.0 or mean_lum < 2.0 or mean_lum > 253.5,
    }


def audit_video_file(
    video_path: Path,
    sample_count: int = 4,
    expected_width: int | None = 1920,
    expected_height: int | None = 1080,
    frames_out_dir: Path | None = None,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Inspect rendered MP4 streams, dimensions, duration, and sampled frame health."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    proc = subprocess.run(
        [exe, "-i", str(video_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    stderr = proc.stderr

    duration_sec = 0.0
    for line in stderr.splitlines():
        if "Duration:" in line:
            raw = line.split("Duration:", 1)[1].split(",", 1)[0].strip()
            parts = raw.split(":")
            if len(parts) == 3:
                duration_sec = int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
                break

    v_match = _VIDEO_STREAM_RE.search(stderr)
    a_match = _AUDIO_STREAM_RE.search(stderr)
    fps_match = _FPS_RE.search(stderr)

    issues: list[str] = []
    video_codec = v_match.group(1) if v_match else None
    pix_fmt = v_match.group(2) if v_match else None
    width = int(v_match.group(3)) if v_match else 0
    height = int(v_match.group(4)) if v_match else 0
    fps = float(fps_match.group(1)) if fps_match else 0.0
    audio_codec = a_match.group(1) if a_match else None
    audio_hz = int(a_match.group(2)) if a_match else 0

    if not video_codec:
        issues.append("Missing video stream")
    if not audio_codec:
        issues.append("Missing audio stream")
    if expected_width is not None and width != expected_width:
        issues.append(f"Expected width {expected_width}, got {width}")
    if expected_height is not None and height != expected_height:
        issues.append(f"Expected height {expected_height}, got {height}")
    if duration_sec <= 0.1:
        issues.append(f"Suspiciously short duration: {duration_sec}s")

    if frames_out_dir is not None:
        Path(frames_out_dir).mkdir(parents=True, exist_ok=True)

    sampled_frames: list[dict] = []
    advisories: list[str] = []
    n_samples = max(1, sample_count)
    for i in range(n_samples):
        frac = (i + 0.5) / n_samples
        ts = max(0.0, min(max(0.0, duration_sec - 0.05), duration_sec * frac))
        frame_proc = subprocess.run(
            [
                exe,
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                "-f",
                "image2pipe",
                "-vcodec",
                "ppm",
                "-",
            ],
            capture_output=True,
            check=False,
        )
        if frame_proc.returncode != 0 or not frame_proc.stdout:
            issues.append(f"Failed extracting sample frame at {ts:.2f}s")
            continue

        stats = _parse_ppm_stats(frame_proc.stdout)
        stats["timestamp_sec"] = round(ts, 3)
        stats["sample_index"] = i

        if frames_out_dir is not None:
            png_out = Path(frames_out_dir) / f"audit_frame_{i:02d}_{int(ts * 1000):06d}ms.png"
            subprocess.run(
                [exe, "-y", "-ss", f"{ts:.3f}", "-i", str(video_path), "-frames:v", "1", str(png_out)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            stats["saved_png"] = str(png_out)

        sampled_frames.append(stats)

    # Distinguish intentional edge fade-in/out from broken interior/all-black renders.
    blank_frames = [f for f in sampled_frames if f["is_blank_or_solid"]]
    if blank_frames:
        all_blank = len(blank_frames) == len(sampled_frames)
        for bf in blank_frames:
            idx_b = bf["sample_index"]
            msg = f"Blank/solid frame detected at {bf['timestamp_sec']:.2f}s (mean={bf['mean_luma']}, std={bf['std_luma']})"
            is_edge = n_samples >= 4 and idx_b in (0, n_samples - 1) and not all_blank
            if is_edge:
                advisories.append(f"{msg} (edge sample; confirm intentional fade)")
            else:
                issues.append(msg)

    # Lightweight stream-level A/V sync, audio peak (clipping), and black-interval diagnostics.
    video_duration_sec: float | None = None
    audio_duration_sec: float | None = None
    av_sync_diff_sec: float | None = None
    audio_mean_volume_db: float | None = None
    audio_max_volume_db: float | None = None
    black_intervals: list[dict] = []

    import shutil

    ffprobe_exe = shutil.which("ffprobe")
    if ffprobe_exe and video_codec and audio_codec:
        pr = subprocess.run(
            [
                ffprobe_exe,
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,duration",
                "-of",
                "json",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if pr.returncode == 0 and pr.stdout.strip():
            try:
                pdata = json.loads(pr.stdout)
                for st in pdata.get("streams") or []:
                    dur_val = st.get("duration")
                    if dur_val is None or dur_val == "N/A":
                        continue
                    if st.get("codec_type") == "video" and video_duration_sec is None:
                        video_duration_sec = round(float(dur_val), 4)
                    elif st.get("codec_type") == "audio" and audio_duration_sec is None:
                        audio_duration_sec = round(float(dur_val), 4)
                if video_duration_sec is not None and audio_duration_sec is not None:
                    av_sync_diff_sec = round(abs(video_duration_sec - audio_duration_sec), 4)
                    if av_sync_diff_sec > 0.5:
                        issues.append(
                            f"A/V stream duration drift {av_sync_diff_sec:.3f}s "
                            f"(video={video_duration_sec:.3f}s, audio={audio_duration_sec:.3f}s)"
                        )
            except (ValueError, TypeError):
                pass

    if audio_codec:
        vd = subprocess.run(
            [exe, "-hide_banner", "-nostats", "-i", str(video_path), "-af", "volumedetect", "-vn", "-f", "null", "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if m_mean := re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", vd.stderr):
            audio_mean_volume_db = float(m_mean.group(1))
        if m_max := re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", vd.stderr):
            audio_max_volume_db = float(m_max.group(1))

    if video_codec:
        bd = subprocess.run(
            [
                exe,
                "-hide_banner",
                "-nostats",
                "-i",
                str(video_path),
                "-vf",
                "blackdetect=d=0.25:pix_th=0.05",
                "-an",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        for bm in re.finditer(
            r"black_start:(\d+(?:\.\d+)?)\s+black_end:(\d+(?:\.\d+)?)\s+black_duration:(\d+(?:\.\d+)?)",
            bd.stderr,
        ):
            black_intervals.append(
                {
                    "start_sec": float(bm.group(1)),
                    "end_sec": float(bm.group(2)),
                    "duration_sec": float(bm.group(3)),
                }
            )

    return {
        "file": str(video_path),
        "size_bytes": video_path.stat().st_size,
        "duration_sec": round(duration_sec, 3),
        "video_duration_sec": video_duration_sec,
        "audio_duration_sec": audio_duration_sec,
        "av_sync_diff_sec": av_sync_diff_sec,
        "video_codec": video_codec,
        "pix_fmt": pix_fmt,
        "width": width,
        "height": height,
        "fps": fps,
        "audio_codec": audio_codec,
        "audio_sample_rate": audio_hz,
        "audio_mean_volume_db": audio_mean_volume_db,
        "audio_max_volume_db": audio_max_volume_db,
        "black_intervals": black_intervals,
        "sampled_frames": sampled_frames,
        "passed": len(issues) == 0,
        "issues": issues,
        "advisories": advisories,
    }


def generate_contact_sheet(
    video_path: Path,
    out_image: Path,
    cols: int = 4,
    rows: int = 4,
    tile_width: int = 480,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Build a cols x rows keyframe contact sheet image across the full MP4 timeline for instant visual QA."""
    if cols < 1 or rows < 1:
        raise ValueError(f"cols and rows must be >= 1, got {cols}x{rows}")
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    video_path = Path(video_path).resolve()
    out_image = Path(out_image).resolve()
    out_image.parent.mkdir(parents=True, exist_ok=True)

    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    proc = subprocess.run(
        [exe, "-i", str(video_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    duration_sec = 1.0
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            raw = line.split("Duration:", 1)[1].split(",", 1)[0].strip()
            parts = raw.split(":")
            if len(parts) == 3:
                duration_sec = max(0.1, int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2]))
                break

    total_cells = cols * rows
    sample_fps = total_cells / max(0.2, duration_sec)
    vf = f"fps={sample_fps:.6f},scale={tile_width}:-1:flags=lanczos,tile={cols}x{rows}"
    cmd = [exe, "-y", "-i", str(video_path), "-vf", vf, "-frames:v", "1"]
    if out_image.suffix.lower() in {".jpg", ".jpeg"}:
        cmd.extend(["-q:v", "2"])
    cmd.append(str(out_image))

    res = subprocess.run(cmd, capture_output=True, text=True, errors="replace", check=False)
    if res.returncode != 0 or not out_image.exists():
        raise RuntimeError(f"Failed generating contact sheet: {res.stderr[-500:]}")

    timestamps = [round(((i + 0.5) / total_cells) * duration_sec, 2) for i in range(total_cells)]
    return {
        "video": str(video_path),
        "contact_sheet": str(out_image),
        "grid": f"{cols}x{rows}",
        "cell_count": total_cells,
        "duration_sec": round(duration_sec, 3),
        "cell_timestamps_sec": timestamps,
        "size_bytes": out_image.stat().st_size,
    }


def render_styleframes(
    manifest_path: Path,
    out_image: Path,
    samples_per_scene: int = 1,
    cols: int | None = None,
    tile_width: int = 960,
    frames_dir: Path | None = None,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Render high-res art-direction styleframes directly from manifest + studio HTML (no TTS or full render)."""
    from .renderer import detect_browser_executable

    if samples_per_scene < 1 or samples_per_scene > 6:
        raise ValueError(f"samples_per_scene must be between 1 and 6, got {samples_per_scene}")
    manifest_file = Path(manifest_path).resolve()
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    validate_studio(manifest)
    project_dir = manifest_file.parent
    studio_html = (project_dir / manifest.get("studio_html", "studio.html")).resolve()
    if not studio_html.is_file():
        raise FileNotFoundError(f"Studio HTML not found: {studio_html}")

    width = int(manifest.get("width", 1920))
    height = int(manifest.get("height", 1080))
    scenes = manifest.get("scenes") or []
    if not scenes:
        raise ValueError("Manifest contains no scenes to sample for styleframes.")

    sample_map = {
        1: (0.55,),
        2: (0.24, 0.78),
        3: (0.15, 0.55, 0.88),
    }
    fractions = sample_map.get(
        samples_per_scene,
        tuple(round((i + 0.5) / samples_per_scene, 4) for i in range(samples_per_scene)),
    )

    out_path = Path(out_image).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_dir = Path(frames_dir).resolve() if frames_dir is not None else None
    if save_dir is not None:
        save_dir.mkdir(parents=True, exist_ok=True)

    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    browser_exe = detect_browser_executable()
    launch_args = build_browser_launch_args()
    js_errors: list[str] = []
    frame_records: list[dict] = []

    with tempfile.TemporaryDirectory(prefix="amv_styleframes_") as tmp_dir:
        tmp = Path(tmp_dir)
        with sync_playwright() as pw_ctx:
            launch_kwargs: dict = {"headless": True, "args": launch_args}
            if browser_exe:
                launch_kwargs["executable_path"] = browser_exe
            browser = pw_ctx.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.on("pageerror", lambda exc: js_errors.append(str(exc)))
            load_stage(page, studio_html, manifest, project_dir)

            frame_idx = 0
            n_scenes = len(scenes)
            for s_i, sc in enumerate(scenes):
                sk = sc.get("key", f"scene_{s_i}")
                clause_specs = normalize_scene_clauses(
                    sc.get("narration") or "", sc.get("subtitles"), sc.get("clauses")
                )
                subtitles = [clause.sub_html for clause in clause_specs] or [""]
                n_cues = len(subtitles)
                for frac in fractions:
                    cue_pos = min(n_cues - 1e-4, frac * n_cues)
                    c_i = int(cue_pos)
                    c_prog = min(1.0, max(0.0, cue_pos - c_i))
                    gp = (s_i + frac) / max(1, n_scenes)
                    step_frame(
                        page,
                        manifest.get("film_id"),
                        sk,
                        frac,
                        subtitles[c_i],
                        gp,
                        c_prog * 1.5,
                        c_i,
                        c_prog,
                    )
                    png_bytes = page.screenshot(type="png")
                    seq_file = tmp / f"sf_{frame_idx:03d}.png"
                    seq_file.write_bytes(png_bytes)
                    saved_path = None
                    if save_dir is not None:
                        named = save_dir / f"{s_i + 1:02d}_{sk}_t{int(round(frac * 100)):02d}.png"
                        named.write_bytes(png_bytes)
                        saved_path = str(named)
                    frame_records.append(
                        {
                            "index": frame_idx,
                            "scene": sk,
                            "t_local": frac,
                            "cue_index": c_i,
                            "saved_png": saved_path,
                        }
                    )
                    frame_idx += 1
            browser.close()

        total_frames = len(frame_records)
        if cols is not None and cols >= 1:
            grid_cols = cols
        elif samples_per_scene in (2, 3):
            grid_cols = samples_per_scene
        elif total_frames <= 3:
            grid_cols = total_frames
        elif total_frames == 4:
            grid_cols = 2
        else:
            grid_cols = 3
        grid_rows = math.ceil(total_frames / grid_cols)

        vf = f"scale={tile_width}:-1:flags=lanczos,tile={grid_cols}x{grid_rows}:padding=8:margin=8:color=0x0b0e12"
        cmd = [
            exe,
            "-y",
            "-framerate",
            "1",
            "-i",
            str(tmp / "sf_%03d.png"),
            "-vf",
            vf,
            "-frames:v",
            "1",
        ]
        if out_path.suffix.lower() in {".jpg", ".jpeg"}:
            cmd.extend(["-q:v", "2"])
        cmd.append(str(out_path))
        res = subprocess.run(cmd, capture_output=True, text=True, errors="replace", check=False)
        if res.returncode != 0 or not out_path.exists():
            raise RuntimeError(f"Failed building styleframes grid: {res.stderr[-500:]}")

    return {
        "manifest": str(manifest_file),
        "styleframes": str(out_path),
        "scene_count": len(scenes),
        "frame_count": len(frame_records),
        "grid": f"{grid_cols}x{grid_rows}",
        "frames": frame_records,
        "js_errors": js_errors,
        "passed": len(js_errors) == 0,
        "size_bytes": out_path.stat().st_size,
    }


def probe_frames(
    manifest_path: Path,
    out_path: Path,
    *,
    frames: str | None = None,
    scene: str | None = None,
    samples: int = 3,
    at_secs: str | None = None,
    grid_out: Path | None = None,
    timeline_path: Path | None = None,
    label: bool = True,
    tile_width: int = 960,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Built-in targeted visual probe (`amv probe`) replacing ad-hoc per-project probe scripts.

    Supports three selection modes (or combine them):
      - `frames`: comma-separated `"scene:cue:cp[:t],..."`
      - `scene` + `samples`: evenly spaced samples inside a single scene
      - `at_secs`: comma-separated film timestamps in seconds mapped via `timeline_path` or `duration_sec`
    """
    from .renderer import detect_browser_executable

    manifest_file = Path(manifest_path).resolve()
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    validate_studio(manifest)
    project_dir = manifest_file.parent
    studio_html = (project_dir / manifest.get("studio_html", "studio.html")).resolve()
    if not studio_html.is_file():
        raise FileNotFoundError(f"Studio HTML not found: {studio_html}")

    width = int(manifest.get("width", 1920))
    height = int(manifest.get("height", 1080))
    fps = int(manifest.get("fps", 30))
    raw_scenes = manifest.get("scenes") or []
    scenes_by_key = {sc["key"]: (idx, sc) for idx, sc in enumerate(raw_scenes)}

    # Build scene timing lookup from timeline.json if provided or duration_sec fallback
    stage_windows: list[dict] = []
    if timeline_path is not None:
        tl = json.loads(Path(timeline_path).resolve().read_text(encoding="utf-8"))
        tl_fps = int(tl.get("fps", fps))
        for st in tl.get("stages") or []:
            sf = int(st.get("start_frame", 0))
            nf = int(st.get("n_frames", 1))
            cuts_f = list(st.get("cuts") or [0])
            cues_raw = list(st.get("cues") or [(0.0, nf / tl_fps, "")])
            stage_windows.append(
                {
                    "key": st["scene_key"],
                    "start_sec": sf / tl_fps,
                    "end_sec": (sf + nf) / tl_fps,
                    "dur_sec": nf / tl_fps,
                    "start_frame": sf,
                    "n_frames": nf,
                    "cuts": [c / tl_fps for c in cuts_f],
                    "cues": cues_raw,
                }
            )
    else:
        cursor = 0.0
        cur_f = 0
        for sc in raw_scenes:
            d = float(sc.get("duration_sec") or 4.0)
            nf = max(1, round(d * fps))
            cl_specs = normalize_scene_clauses(sc.get("narration") or "", sc.get("subtitles"), sc.get("clauses"))
            n_c = max(1, len(cl_specs))
            c_step = d / n_c
            stage_windows.append(
                {
                    "key": sc["key"],
                    "start_sec": cursor,
                    "end_sec": cursor + d,
                    "dur_sec": d,
                    "start_frame": cur_f,
                    "n_frames": nf,
                    "cuts": [i * c_step for i in range(n_c)],
                    "cues": [(i * c_step, (i + 1) * c_step, cl_specs[i].sub_html) for i in range(len(cl_specs))]
                    or [(0.0, d, "")],
                }
            )
            cursor += d
            cur_f += nf
    win_by_key = {w["key"]: w for w in stage_windows}
    total_sec = sum(w["dur_sec"] for w in stage_windows) or 1.0

    specs: list[tuple[str, int, float, float | None]] = []
    if frames:
        for raw in frames.split(","):
            tok = raw.strip()
            if not tok:
                continue
            parts = tok.split(":")
            if len(parts) < 3:
                raise ValueError(f"Invalid frame spec '{tok}' (expected scene:cue:cp[:t])")
            sk = parts[0].strip()
            if sk not in scenes_by_key:
                raise ValueError(f"Unknown scene '{sk}' in --frames")
            ci = int(parts[1])
            cp = float(parts[2])
            t_override = float(parts[3]) if len(parts) > 3 else None
            specs.append((sk, ci, cp, t_override))
    if scene:
        if scene not in scenes_by_key:
            raise ValueError(f"Unknown scene '{scene}' (available: {', '.join(scenes_by_key)})")
        n_samp = max(1, int(samples))
        _, sc_obj = scenes_by_key[scene]
        cl_len = max(1, len(sc_obj.get("clauses") or []))
        fracs = (0.5,) if n_samp == 1 else tuple(i / (n_samp - 1) for i in range(n_samp))
        for f in fracs:
            pos = min(cl_len - 1e-4, f * cl_len)
            ci = int(pos)
            cp = max(0.0, min(1.0, pos - ci))
            specs.append((scene, ci, cp, f))
    if at_secs:
        for raw in at_secs.split(","):
            tok = raw.strip()
            if not tok:
                continue
            g_sec = max(0.0, min(total_sec, float(tok)))
            chosen = stage_windows[-1]
            for w in stage_windows:
                if w["start_sec"] <= g_sec < w["end_sec"]:
                    chosen = w
                    break
            rel = max(0.0, min(chosen["dur_sec"], g_sec - chosen["start_sec"]))
            t_loc = rel / max(1e-6, chosen["dur_sec"])
            c_idx = 0
            c_prog = t_loc
            for idx_c, (cs, ce, _) in enumerate(chosen["cues"]):
                if cs <= rel <= ce or idx_c == len(chosen["cues"]) - 1:
                    c_idx = idx_c
                    c_prog = max(0.0, min(1.0, (rel - cs) / max(1e-4, ce - cs)))
                    break
            specs.append((chosen["key"], c_idx, c_prog, t_loc))

    if not specs:
        raise ValueError("probe requires at least one of --frames, --scene, or --at")

    out_p = Path(out_path).resolve()
    out_is_image = out_p.suffix.lower() in {".jpg", ".jpeg", ".png"}
    eff_grid = Path(grid_out).resolve() if grid_out is not None else (out_p if out_is_image else None)
    eff_dir = out_p.parent if out_is_image else out_p

    unique_scenes = {sk for sk, _, _, _ in specs}
    load_manifest = {**manifest, "_render_scene": next(iter(unique_scenes))} if len(unique_scenes) == 1 else manifest

    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    browser_exe = detect_browser_executable()
    launch_args = build_browser_launch_args()
    js_errors: list[str] = []
    frame_records: list[dict] = []

    with tempfile.TemporaryDirectory(prefix="amv_probe_") as tmp_dir:
        tmp = Path(tmp_dir)
        save_dir = eff_dir if not out_is_image else None
        if save_dir is not None:
            save_dir.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as pw_ctx:
            launch_kwargs: dict = {"headless": True, "args": launch_args}
            if browser_exe:
                launch_kwargs["executable_path"] = browser_exe
            browser = pw_ctx.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.on("pageerror", lambda exc: js_errors.append(str(exc)))
            page.on("console", lambda m: js_errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
            load_stage(page, studio_html, load_manifest, project_dir)

            for idx, (sk, ci, cp, t_override) in enumerate(specs):
                s_i, sc = scenes_by_key[sk]
                win = win_by_key[sk]
                cl_specs = normalize_scene_clauses(sc.get("narration") or "", sc.get("subtitles"), sc.get("clauses"))
                n_cues = max(1, len(cl_specs))
                ci = max(0, min(n_cues - 1, ci))
                cp = max(0.0, min(1.0, cp))
                t_val = t_override if t_override is not None else min(1.0, (ci + cp) / n_cues)
                sub_text = cl_specs[ci].sub_html if cl_specs else ""
                time_sec = t_val * win["dur_sec"]
                global_sec = win["start_sec"] + time_sec
                gp = global_sec / max(1e-6, total_sec)
                timing_meta = {
                    "fps": fps,
                    "timeSec": time_sec,
                    "durationSec": win["dur_sec"],
                    "globalSec": global_sec,
                    "totalSec": total_sec,
                    "frame": round(time_sec * fps),
                    "globalFrame": win["start_frame"] + round(time_sec * fps),
                    "cuts": win["cuts"],
                }
                step_frame(
                    page,
                    manifest.get("film_id"),
                    sk,
                    t_val,
                    sub_text,
                    gp,
                    cp * 1.5,
                    ci,
                    cp,
                    timing_meta=timing_meta,
                )
                png_bytes = page.screenshot(type="png")
                saved_png = None
                if save_dir is not None:
                    named = save_dir / f"{idx:02d}_{sk}_c{ci}_p{int(round(cp * 100)):03d}.png"
                    named.write_bytes(png_bytes)
                    saved_png = str(named)
                if eff_grid is not None and label:
                    stamp_text = f"{sk}  c{ci}  {time_sec:.2f}s"
                    page.evaluate(
                        """txt => {
                            let el = document.getElementById('__amv_probe_tag');
                            if (!el) {
                              el = document.createElement('div');
                              el.id = '__amv_probe_tag';
                              el.style.cssText = 'position:fixed;top:14px;left:14px;z-index:99999;padding:6px 12px;border-radius:6px;background:rgba(0,0,0,0.72);color:#f2f7fc;font:600 22px/1.2 Consolas,monospace;pointer-events:none;';
                              document.body.appendChild(el);
                            }
                            el.textContent = txt;
                            el.style.display = 'block';
                        }""",
                        stamp_text,
                    )
                    grid_png_bytes = page.screenshot(type="png")
                    page.evaluate("() => { const el = document.getElementById('__amv_probe_tag'); if (el) el.style.display = 'none'; }")
                else:
                    grid_png_bytes = png_bytes
                (tmp / f"probe_{idx:03d}.png").write_bytes(grid_png_bytes)
                frame_records.append(
                    {
                        "index": idx,
                        "scene": sk,
                        "cue_index": ci,
                        "cue_progress": round(cp, 3),
                        "t_local": round(t_val, 4),
                        "time_sec": round(time_sec, 3),
                        "global_sec": round(global_sec, 3),
                        "saved_png": saved_png,
                    }
                )
            browser.close()

        grid_meta = None
        if eff_grid is not None:
            eff_grid.parent.mkdir(parents=True, exist_ok=True)
            total_f = len(frame_records)
            grid_cols = total_f if total_f <= 3 else (2 if total_f == 4 else 3)
            grid_rows = math.ceil(total_f / grid_cols)
            vf = (
                f"scale={tile_width}:-1:flags=lanczos,"
                f"tile={grid_cols}x{grid_rows}:padding=8:margin=8:color=0x0b0e12"
            )
            cmd = [
                exe,
                "-y",
                "-framerate",
                "1",
                "-i",
                str(tmp / "probe_%03d.png"),
                "-vf",
                vf,
                "-frames:v",
                "1",
            ]
            if eff_grid.suffix.lower() in {".jpg", ".jpeg"}:
                cmd.extend(["-q:v", "2"])
            cmd.append(str(eff_grid))
            res = subprocess.run(cmd, capture_output=True, text=True, errors="replace", check=False)
            if res.returncode != 0 or not eff_grid.exists():
                raise RuntimeError(f"Failed building probe grid: {res.stderr[-500:]}")
            grid_meta = {"path": str(eff_grid), "grid": f"{grid_cols}x{grid_rows}", "size_bytes": eff_grid.stat().st_size}

    return {
        "manifest": str(manifest_file),
        "frame_count": len(frame_records),
        "frames": frame_records,
        "grid": grid_meta,
        "js_errors": js_errors,
        "passed": len(js_errors) == 0,
    }


_RATE_PCT_RE = re.compile(r"^\s*([+-]?\d+(?:\.\d+)?)\s*%\s*$")
_MARKDOWN_HL_RE = re.compile(r"\*([^*]+)\*")
_SCRIPT_TOKEN_RE = re.compile(r"[A-Za-z0-9_./+\-×%Ω°]+|[\u4e00-\u9fff]|[^\s]")
_UNPUNCT_RUN_SPLIT_RE = re.compile(r"[。！？；：，、,!?;:\n]+")


def _parse_tts_rate_multiplier(rate_str: str | None) -> float:
    if not rate_str:
        return 1.0
    m = _RATE_PCT_RE.match(str(rate_str))
    if not m:
        return 1.0
    pct = float(m.group(1))
    return max(0.4, min(2.5, 1.0 + pct / 100.0))


def _plain_subtitle_text(raw_sub: str) -> str:
    txt = strip_html_tags(raw_sub or "")
    txt = _MARKDOWN_HL_RE.sub(r"\1", txt)
    return re.sub(r"\s+", " ", txt).strip()


def _effective_script_weight(text: str) -> float:
    total = 0.0
    for tok in _SCRIPT_TOKEN_RE.findall(text):
        if len(tok) == 1 and "\u4e00" <= tok <= "\u9fff":
            total += 1.0
        elif len(tok) == 1 and tok in "。！？；：，、,!?;:":
            continue
        elif re.match(r"^[A-Za-z0-9_./+\-×%Ω°]+$", tok):
            total += max(1.2, min(3.8, len(tok) * 0.42))
        else:
            total += 0.5
    return total


def _estimate_subtitle_pixel_width(plain_text: str, font_size: float) -> float:
    px = 0.0
    for ch in plain_text:
        if "\u4e00" <= ch <= "\u9fff" or "\u3000" <= ch <= "\u303f" or "\uff00" <= ch <= "\uffef":
            px += font_size * 1.02
        elif ch.isspace():
            px += font_size * 0.34
        elif ch in ".,;:!|'\"`ilI1":
            px += font_size * 0.38
        elif ch in "MW@#%&":
            px += font_size * 0.78
        else:
            px += font_size * 0.58
    return px


def _wav_duration_sec(wav_path: Path) -> float | None:
    if not wav_path.is_file() or wav_path.suffix.lower() != ".wav":
        return None
    try:
        with wave.open(str(wav_path), "rb") as wf:
            rate = wf.getframerate()
            return round(wf.getnframes() / float(rate), 3) if rate > 0 else None
    except Exception:
        return None


def audit_manifest_script(
    manifest_path: Path,
    *,
    timeline_path: Path | None = None,
    max_cps: float = 6.5,
    min_cps: float = 1.4,
    max_subtitle_lines: int = 2,
    max_av_drift_sec: float = 0.6,
    strict_script: bool = False,
) -> dict:
    """Zero-browser pre-render QA auditor for subtitle pacing, text overflow budget, and A/V duration drift.

    Validates three production failure modes before committing compute to TTS/Chromium/FFmpeg:
      1. Subtitle duration vs voiceover speaking-rate matching (too rushed, too stalled, sub-0.45s flash).
      2. Text overflow safety budget (subtitle wrap lines vs canvas width/font_size, dense unpunctuated runs, title budget).
      3. Audio/Video total & per-scene duration drift (manifest vs estimated speech vs timeline.json, SFX/video-trim/BGM bounds).
    """
    manifest_file = Path(manifest_path).resolve()
    if not manifest_file.is_file():
        raise FileNotFoundError(f"Manifest not found: {manifest_file}")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    validate_studio(manifest)

    project_dir = manifest_file.parent
    width = int(manifest.get("width", 1920))
    height = int(manifest.get("height", 1080))
    fps = max(1, int(manifest.get("fps", 30)))
    is_open = manifest.get("profile") == "open" or manifest.get("sync_mode") == "timeline"

    # Speaking rate & playback speed resolution
    tts_cfg = manifest.get("tts") if isinstance(manifest.get("tts"), dict) else {}
    rate_mult = _parse_tts_rate_multiplier(tts_cfg.get("rate") or manifest.get("rate"))
    render_cfg = manifest.get("render") if isinstance(manifest.get("render"), dict) else {}
    playback_speed = float(render_cfg.get("speed") or (1.0 if is_open else 1.05))
    ref_cps = round(4.2 * rate_mult * playback_speed, 3)

    # Subtitle visual container budget
    sub_cfg = manifest.get("subtitle")
    sub_enabled = sub_cfg is not False and not (isinstance(sub_cfg, dict) and sub_cfg.get("enabled") is False)
    is_portrait = height > width
    default_sub_max_w = int(width * (0.78 if is_portrait else 0.82))
    default_sub_fs = 36.0 if width < 1400 else 42.0
    if isinstance(sub_cfg, dict):
        sub_max_w = int(sub_cfg.get("max_width") or default_sub_max_w)
        sub_font_size = float(sub_cfg.get("font_size") or default_sub_fs)
    else:
        sub_max_w = default_sub_max_w
        sub_font_size = default_sub_fs

    # Optional timeline.json exact cue windows
    tl_by_scene: dict[str, dict] = {}
    tl_total_sec: float | None = None
    tl_frame_sec: float | None = None
    if timeline_path is not None:
        tl_file = Path(timeline_path).resolve()
        if not tl_file.is_file():
            raise FileNotFoundError(f"Timeline file not found: {tl_file}")
        tl_obj = json.loads(tl_file.read_text(encoding="utf-8"))
        tl_fps = max(1, int(tl_obj.get("fps", fps)))
        tl_total_sec = float(tl_obj.get("duration_sec")) if tl_obj.get("duration_sec") is not None else None
        total_tl_frames = 0
        for st in tl_obj.get("stages") or []:
            nf = int(st.get("n_frames", 0))
            total_tl_frames += nf
            tl_by_scene[str(st.get("scene_key", ""))] = {
                "dur_sec": nf / tl_fps,
                "n_frames": nf,
                "cues": list(st.get("cues") or []),
            }
        if total_tl_frames > 0:
            tl_frame_sec = round(total_tl_frames / tl_fps, 4)

    issues: list[dict] = []
    warnings: list[dict] = []

    def _emit(item: dict, *, hard: bool = False) -> None:
        if hard or strict_script:
            issues.append(item)
        else:
            warnings.append(item)

    # Check title text budget
    film_title = str(manifest.get("title") or "").strip()
    if film_title:
        title_fs = 56.0 if width >= 1400 else 44.0
        title_px = _estimate_subtitle_pixel_width(film_title, title_fs)
        if title_px > width * 0.92:
            _emit(
                {
                    "code": "TITLE_OVERFLOW_RISK",
                    "scene": "__manifest__",
                    "message": f"Film title '{film_title[:40]}' estimates {title_px:.0f}px (>92% of {width}px width).",
                    "hint": "Shorten title or wrap onto two lines in opening card.",
                },
                hard=False,
            )

    scenes = list(manifest.get("scenes") or [])
    if not scenes:
        issues.append({"code": "EMPTY_SCENES", "scene": "__manifest__", "message": "Manifest declares zero scenes."})

    scene_reports: list[dict] = []
    total_video_sec = 0.0
    total_audio_expected_sec = 0.0
    total_clauses = 0
    max_cps_seen = 0.0
    max_lines_seen = 0

    for s_idx, sc in enumerate(scenes):
        sk = str(sc.get("key") or f"scene_{s_idx}")
        raw_clauses = list(sc.get("clauses") or [])
        clause_specs = normalize_scene_clauses(
            sc.get("narration") or "", sc.get("subtitles"), sc.get("clauses")
        )
        explicit_scene_dur = float(sc["duration_sec"]) if sc.get("duration_sec") is not None else None
        tl_scene = tl_by_scene.get(sk)

        # Estimate spoken/visual duration per clause
        clause_details: list[dict] = []
        scene_est_audio_sec = 0.0
        scene_alloc_sum = 0.0
        has_spoken = False

        for c_i, cspec in enumerate(clause_specs):
            total_clauses += 1
            raw_c = raw_clauses[c_i] if c_i < len(raw_clauses) and isinstance(raw_clauses[c_i], dict) else {}
            tts_plain = strip_html_tags(cspec.tts_text)
            sub_plain = _plain_subtitle_text(cspec.sub_html)
            tts_w = _effective_script_weight(tts_plain)
            sub_w = _effective_script_weight(sub_plain)

            est_dur = (
                estimate_speaking_duration(tts_plain, chars_per_sec=ref_cps)
                if tts_plain
                else (round(max(0.8, sub_w / max(2.2, ref_cps) + 0.35), 3) if sub_plain else 0.0)
            )
            if tts_plain:
                has_spoken = True

            # Determine allocated window for this clause
            alloc_dur: float | None = None
            timing_source = "estimated"
            if tl_scene and c_i < len(tl_scene["cues"]):
                cue_tuple = tl_scene["cues"][c_i]
                if isinstance(cue_tuple, (list, tuple)) and len(cue_tuple) >= 2:
                    alloc_dur = max(0.0, float(cue_tuple[1]) - float(cue_tuple[0]))
                    timing_source = "timeline"
            if alloc_dur is None and raw_c.get("duration_sec") is not None:
                alloc_dur = float(raw_c["duration_sec"])
                timing_source = "clause_duration"
            elif alloc_dur is None and explicit_scene_dur is not None and clause_specs:
                alloc_dur = explicit_scene_dur / len(clause_specs)
                timing_source = "scene_duration_split"
            elif alloc_dur is None:
                alloc_dur = est_dur

            scene_est_audio_sec += est_dur
            scene_alloc_sum += alloc_dur

            # 1. Pace / duration matching checks
            ref_weight = max(tts_w, sub_w)
            actual_cps = round(ref_weight / max(0.05, alloc_dur), 2) if ref_weight > 0 else 0.0
            max_cps_seen = max(max_cps_seen, actual_cps)

            if ref_weight > 0 and timing_source != "estimated":
                if alloc_dur < 0.45:
                    _emit(
                        {
                            "code": "CLAUSE_DURATION_TOO_SHORT",
                            "scene": sk,
                            "clause_index": c_i,
                            "duration_sec": round(alloc_dur, 3),
                            "message": f"Clause {c_i} duration ({alloc_dur:.2f}s) is too brief to read '{sub_plain[:24]}'.",
                            "hint": "Increase clause duration to >= 0.8s or merge with adjacent clause.",
                        },
                        hard=True,
                    )
                elif actual_cps > max_cps * 1.35 or (est_dur > 0 and alloc_dur < est_dur * 0.55):
                    _emit(
                        {
                            "code": "SUBTITLE_PACE_TOO_FAST",
                            "scene": sk,
                            "clause_index": c_i,
                            "actual_cps": actual_cps,
                            "max_cps": max_cps,
                            "allocated_sec": round(alloc_dur, 3),
                            "estimated_speech_sec": round(est_dur, 3),
                            "message": (
                                f"Clause {c_i} speaking/reading pace ({actual_cps:.1f} cps, {alloc_dur:.2f}s vs est {est_dur:.2f}s) "
                                "severely exceeds comfortable broadcast speed."
                            ),
                            "hint": "Split clause into shorter breath units or extend allocated duration.",
                        },
                        hard=True,
                    )
                elif actual_cps > max_cps:
                    _emit(
                        {
                            "code": "SUBTITLE_PACE_TOO_FAST",
                            "scene": sk,
                            "clause_index": c_i,
                            "actual_cps": actual_cps,
                            "max_cps": max_cps,
                            "allocated_sec": round(alloc_dur, 3),
                            "estimated_speech_sec": round(est_dur, 3),
                            "message": f"Clause {c_i} pace ({actual_cps:.1f} cps) exceeds target max {max_cps:.1f} cps.",
                            "hint": "Tighten wording or add 0.4-0.8s breathing margin.",
                        },
                        hard=False,
                    )
                elif actual_cps < min_cps and alloc_dur >= 4.0 and est_dur > 0 and alloc_dur > est_dur * 2.4:
                    _emit(
                        {
                            "code": "SUBTITLE_PACE_TOO_SLOW",
                            "scene": sk,
                            "clause_index": c_i,
                            "actual_cps": actual_cps,
                            "min_cps": min_cps,
                            "allocated_sec": round(alloc_dur, 3),
                            "estimated_speech_sec": round(est_dur, 3),
                            "message": f"Clause {c_i} holds too long ({alloc_dur:.2f}s vs est {est_dur:.2f}s, {actual_cps:.2f} cps).",
                            "hint": "Add a visual beat or trim dead air to keep pacing tight.",
                        },
                        hard=False,
                    )

            # 2. Text overflow safety budget
            est_lines = 0
            sub_px = 0.0
            if sub_enabled and sub_plain:
                sub_px = round(_estimate_subtitle_pixel_width(sub_plain, sub_font_size), 1)
                usable_line_px = max(120.0, sub_max_w * 0.94)
                est_lines = max(1, math.ceil(sub_px / usable_line_px))
                max_lines_seen = max(max_lines_seen, est_lines)
                if est_lines > max_subtitle_lines:
                    _emit(
                        {
                            "code": "SUBTITLE_LINE_OVERFLOW",
                            "scene": sk,
                            "clause_index": c_i,
                            "estimated_lines": est_lines,
                            "max_lines": max_subtitle_lines,
                            "estimated_px": sub_px,
                            "max_width_px": sub_max_w,
                            "message": (
                                f"Subtitle overflows {max_subtitle_lines}-line budget (est {est_lines} lines, "
                                f"{sub_px:.0f}px inside {sub_max_w}px container)."
                            ),
                            "hint": "Split into two shorter clauses or reduce subtitle.font_size.",
                        },
                        hard=(est_lines > max_subtitle_lines),
                    )
                # Dense unpunctuated clause readability check
                longest_run = max(
                    (_effective_script_weight(seg) for seg in _UNPUNCT_RUN_SPLIT_RE.split(sub_plain) if seg.strip()),
                    default=0.0,
                )
                if longest_run > 24.0:
                    _emit(
                        {
                            "code": "SUBTITLE_UNPUNCTUATED_RUN",
                            "scene": sk,
                            "clause_index": c_i,
                            "run_weight": round(longest_run, 1),
                            "message": f"Dense unpunctuated subtitle run ({longest_run:.0f} eff-chars > 24).",
                            "hint": "Insert punctuation or split into breath-sized clauses.",
                        },
                        hard=False,
                    )

            clause_details.append(
                {
                    "clause_index": c_i,
                    "timing_source": timing_source,
                    "allocated_sec": round(alloc_dur, 3),
                    "estimated_speech_sec": round(est_dur, 3),
                    "actual_cps": actual_cps,
                    "subtitle_px": sub_px,
                    "estimated_lines": est_lines,
                }
            )

        # Scene video vs audio duration resolution
        if tl_scene is not None:
            scene_video_sec = tl_scene["dur_sec"]
        elif explicit_scene_dur is not None:
            scene_video_sec = explicit_scene_dur
        elif clause_specs:
            scene_video_sec = scene_alloc_sum
        else:
            scene_video_sec = 4.0

        scene_audio_sec = scene_est_audio_sec if has_spoken else scene_video_sec
        scene_drift = round(scene_video_sec - scene_audio_sec, 3)

        if explicit_scene_dur is not None and has_spoken:
            abs_drift = abs(scene_drift)
            if abs_drift > max(1.2, max_av_drift_sec * 1.5):
                _emit(
                    {
                        "code": "SCENE_AV_DURATION_DRIFT",
                        "scene": sk,
                        "video_sec": round(scene_video_sec, 3),
                        "estimated_audio_sec": round(scene_audio_sec, 3),
                        "drift_sec": scene_drift,
                        "message": (
                            f"Scene '{sk}' declared {scene_video_sec:.2f}s diverges from estimated speech "
                            f"{scene_audio_sec:.2f}s by {scene_drift:+.2f}s."
                        ),
                        "hint": "Let timeline auto-fit clauses or adjust scene duration_sec to match voiceover.",
                    },
                    hard=(abs_drift > max(3.0, max_av_drift_sec * 4.0)),
                )

        # Optional embedded video clip trim sanity check
        vid_cfg = sc.get("video")
        if isinstance(vid_cfg, dict):
            trim = vid_cfg.get("trim")
            if isinstance(trim, (list, tuple)) and len(trim) == 2:
                t0, t1 = float(trim[0]), float(trim[1])
                if t1 <= t0:
                    _emit(
                        {
                            "code": "VIDEO_TRIM_INVALID",
                            "scene": sk,
                            "trim": [t0, t1],
                            "message": f"Scene '{sk}' video.trim end ({t1}s) <= start ({t0}s).",
                        },
                        hard=True,
                    )
                else:
                    v_speed = max(0.1, float(vid_cfg.get("speed") or 1.0))
                    clip_dur = (t1 - t0) / v_speed
                    if not bool(vid_cfg.get("loop", False)) and clip_dur + 0.15 < scene_video_sec:
                        _emit(
                            {
                                "code": "VIDEO_CLIP_SHORTER_THAN_SCENE",
                                "scene": sk,
                                "clip_sec": round(clip_dur, 3),
                                "scene_sec": round(scene_video_sec, 3),
                                "message": (
                                    f"Scene '{sk}' non-looping video trim ({clip_dur:.2f}s) is shorter than scene ({scene_video_sec:.2f}s)."
                                ),
                                "hint": "Enable video.loop=true, extend trim window, or shorten scene duration.",
                            },
                            hard=False,
                        )

        total_video_sec += scene_video_sec
        total_audio_expected_sec += scene_audio_sec
        scene_reports.append(
            {
                "scene": sk,
                "video_sec": round(scene_video_sec, 3),
                "audio_expected_sec": round(scene_audio_sec, 3),
                "drift_sec": scene_drift,
                "clause_count": len(clause_specs),
                "clauses": clause_details,
            }
        )

    # 3. Total A/V duration drift, timeline alignment, SFX & BGM duration checks
    av_drift_sec = round(abs(total_video_sec - total_audio_expected_sec), 3)
    av_drift_pct = round((av_drift_sec / max(0.1, total_video_sec)) * 100.0, 2)
    if av_drift_sec > max_av_drift_sec:
        _emit(
            {
                "code": "AV_TOTAL_DURATION_DRIFT",
                "video_total_sec": round(total_video_sec, 3),
                "audio_expected_sec": round(total_audio_expected_sec, 3),
                "drift_sec": av_drift_sec,
                "max_av_drift_sec": max_av_drift_sec,
                "message": (
                    f"Total video duration ({total_video_sec:.2f}s) drifts from expected audio "
                    f"({total_audio_expected_sec:.2f}s) by {av_drift_sec:.2f}s (> {max_av_drift_sec:.2f}s)."
                ),
                "hint": "Run `amv timeline` to synchronize frame windows to voiceover or rebalance scene durations.",
            },
            hard=(av_drift_sec > max(2.0, max_av_drift_sec * 3.0)),
        )

    if tl_total_sec is not None and tl_frame_sec is not None:
        tl_quant_drift = round(abs(tl_total_sec - tl_frame_sec), 4)
        if tl_quant_drift > max_av_drift_sec:
            _emit(
                {
                    "code": "TIMELINE_FRAME_DRIFT",
                    "timeline_duration_sec": tl_total_sec,
                    "frame_quantized_sec": tl_frame_sec,
                    "drift_sec": tl_quant_drift,
                    "message": (
                        f"timeline.json duration_sec ({tl_total_sec:.3f}s) drifts from quantized frames "
                        f"({tl_frame_sec:.3f}s) by {tl_quant_drift:.3f}s."
                    ),
                },
                hard=True,
            )

    # SFX timestamp bounds check
    for idx_s, sfx in enumerate(manifest.get("sfx") or []):
        if isinstance(sfx, dict) and sfx.get("at_sec") is not None:
            at_s = float(sfx["at_sec"])
            if at_s < 0 or at_s > total_video_sec + 0.05:
                _emit(
                    {
                        "code": "SFX_OUT_OF_TIMELINE",
                        "sfx_index": idx_s,
                        "at_sec": at_s,
                        "total_video_sec": round(total_video_sec, 3),
                        "message": f"SFX #{idx_s} at_sec={at_s:.2f}s falls outside total timeline (0..{total_video_sec:.2f}s).",
                    },
                    hard=True,
                )

    # Optional local WAV BGM duration check
    bgm_cfg = manifest.get("bgm")
    if isinstance(bgm_cfg, dict) and bgm_cfg.get("enabled", True) and bgm_cfg.get("file"):
        bgm_path = (project_dir / str(bgm_cfg["file"])).resolve()
        bgm_dur = _wav_duration_sec(bgm_path)
        bgm_start = float(bgm_cfg.get("start_sec") or 0.0)
        if bgm_dur is not None and (bgm_dur - bgm_start) + 0.25 < total_video_sec:
            _emit(
                {
                    "code": "BGM_SHORTER_THAN_TIMELINE",
                    "bgm_usable_sec": round(max(0.0, bgm_dur - bgm_start), 3),
                    "total_video_sec": round(total_video_sec, 3),
                    "message": (
                        f"Local BGM '{bgm_cfg['file']}' usable length ({max(0.0, bgm_dur - bgm_start):.2f}s) "
                        f"is shorter than film ({total_video_sec:.2f}s)."
                    ),
                    "hint": "Lower bgm.start_sec or provide a longer/loopable BGM bed.",
                },
                hard=False,
            )

    return {
        "manifest": str(manifest_file),
        "passed": len(issues) == 0,
        "issue_count": len(issues),
        "warning_count": len(warnings),
        "issues": issues,
        "warnings": warnings,
        "summary": {
            "scene_count": len(scenes),
            "clause_count": total_clauses,
            "video_total_sec": round(total_video_sec, 3),
            "audio_expected_sec": round(total_audio_expected_sec, 3),
            "av_drift_sec": av_drift_sec,
            "av_drift_pct": av_drift_pct,
            "max_cps_observed": round(max_cps_seen, 2),
            "max_subtitle_lines_observed": max_lines_seen,
            "subtitle_max_width_px": sub_max_w,
            "subtitle_font_size_px": sub_font_size,
            "tts_rate_multiplier": round(rate_mult, 3),
            "playback_speed": round(playback_speed, 3),
            "reference_cps": ref_cps,
        },
        "scenes": scene_reports,
    }
