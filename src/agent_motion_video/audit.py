"""Frame quality verifier, HTML anti-AI-slop auditor, headless AMVKit layout overlap checker, and contact-sheet builder."""

from __future__ import annotations

import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

from .authoring import STUDIO_FORMAT, validate_studio
from .narration import normalize_scene_clauses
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


def audit_html_anti_slop(html_path: Path) -> dict:
    """Validate an HTML motion studio template against common AI-slop anti-patterns."""
    html_path = Path(html_path)
    text = html_path.read_text(encoding="utf-8")
    violations: list[dict] = []

    if _BG_SLATE_NEON_RE.search(text):
        violations.append(
            {
                "rule": "no_tailwind_slate_neon_bg",
                "message": "Detected Tailwind dark-blue/indigo (#0F172A/#1E1B4B) background card; use semantic palettes (#080A0D, #FAF8F5, #F3F6FA, #0B192C) or #FFFFFF.",
            }
        )
    if _THICK_BORDER_LEFT_RE.search(text):
        violations.append(
            {
                "rule": "no_thick_border_left_crescent",
                "message": "Detected thick border-left (>=3px) callout crescent; use crisp 1-2px full borders.",
            }
        )
    if _PURPLE_GRADIENT_RE.search(text):
        violations.append(
            {
                "rule": "no_ai_purple_gradient",
                "message": "Detected purple/magenta linear-gradient; stick to restrained semantic accents.",
            }
        )
    if _NEON_GLOW_SHADOW_RE.search(text):
        violations.append(
            {
                "rule": "no_neon_glow_shadow",
                "message": "Detected large neon glow box-shadow (>=16px blur at 0 0 offset).",
            }
        )
    if _DECORATIVE_EMOJI_RE.search(text):
        violations.append(
            {
                "rule": "no_decorative_emojis",
                "message": "Detected decorative emojis inside studio HTML; use crisp typographic labels or geometric status dots.",
            }
        )
    if "tabular-nums" not in text:
        violations.append(
            {
                "rule": "require_tabular_nums",
                "message": "Missing font-variant-numeric: tabular-nums; dynamic counters will jitter horizontally across frames.",
            }
        )
    if "renderSceneFrame" not in text:
        violations.append(
            {
                "rule": "require_render_hook",
                "message": "Missing deterministic window.renderSceneFrame(...) hook required by headless frame stepper.",
            }
        )

    return {
        "file": str(html_path),
        "passed": len(violations) == 0,
        "violation_count": len(violations),
        "violations": violations,
    }


_CANVAS_SAFEZONE_LUMA_JS = """() => {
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
  const out = new Array(96 * 48);
  for (let i = 0, j = 0; i < data.length; i += 4, j++) {
    out[j] = Math.round(0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2]);
  }
  return out;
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
) -> dict:
    """Run headless browser across scenes/cues to catch JS errors, AMVKit overlaps, safe-zone breaches, and static PPT slides."""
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

    width = int(manifest.get("width", 1920))
    height = int(manifest.get("height", 1080))
    scenes = manifest.get("scenes") or [{"key": "default_scene", "clauses": [{"sub": "Test"}]}]

    launch_args = build_browser_launch_args()

    js_errors: list[str] = []
    layout_issues: list[dict] = []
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
                "layout_issues": [], "scene_motion": [], "checked_frames": 0,
            }

        if is_studio:
            page.evaluate("() => { window.__amvDisableMotionBlur = true; }")
            page.evaluate(_CANVAS_TEXT_AUDIT_JS.read_text(encoding="utf-8"))

        for s_i, sc in enumerate(scenes):
            sk = sc.get("key", f"scene_{s_i}")
            clause_specs = normalize_scene_clauses(
                sc.get("narration") or "", sc.get("subtitles"), sc.get("clauses")
            )
            fixed = manifest.get("sync_mode") == "fixed"
            subtitles = [clause.sub_html for clause in clause_specs] or ["" if fixed else "Sample"]
            n_cues = len(subtitles)
            zooms_seen: list[float] = []
            foci_seen: list[tuple[float, float]] = []
            best_active_ratio = 0.0
            best_mean_delta = 0.0

            samples = []
            cue_samples = (0.0, 0.22, 0.52, 0.85, 1.0) if is_studio else (0.22, 0.52, 0.85)
            if fixed and n_cues == 1:
                last = max(1, round(sc["duration_sec"] * manifest.get("fps", 30)) - 1)
                beats = {min(last, max(0, e["frame"] + delta)) / last
                         for e in sc.get("events", []) for delta in (-1, 0, 1)}
                cue_samples = sorted(set(cue_samples) | beats)
            for c_i in range(n_cues):
                cue_grids: list[list[int]] = []
                for cp in cue_samples:
                    t_local = min(1.0, (c_i + cp) / n_cues)
                    gp = (s_i + t_local) / max(1, len(scenes))
                    try:
                        if is_studio:
                            page.evaluate("() => window.resetStudioCanvasTextAudit?.()")
                        step_frame(page, manifest.get("film_id"), sk, t_local, subtitles[c_i], gp, cp * 1.5, c_i, cp)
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

                    if check_cinema or cp in (0.22, 0.52):
                        luma_grid = page.evaluate(_CANVAS_SAFEZONE_LUMA_JS)
                        if isinstance(luma_grid, list) and len(luma_grid) > 0:
                            if check_cinema:
                                samples.append((t_local, luma_grid))
                            if cp in (0.22, 0.52):
                                cue_grids.append(luma_grid)

                if len(cue_grids) == 2 and len(cue_grids[0]) == len(cue_grids[1]):
                    g0, g1 = cue_grids[0], cue_grids[1]
                    n_px = len(g0)
                    changed = sum(1 for a, b in zip(g0, g1, strict=False) if abs(a - b) >= 3)
                    active_ratio = changed / n_px
                    mean_delta = sum(abs(a - b) for a, b in zip(g0, g1, strict=False)) / n_px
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
            if check_motion and best_active_ratio < min_motion_ratio:
                layout_issues.append(
                    {
                        "scene": sk,
                        "kind": "low_motion_static_slide",
                        "active_pixel_ratio": round(best_active_ratio, 4),
                        "required_min_ratio": min_motion_ratio,
                        "hint": (
                            "Review the cut. Give the subject a visible action tied to the narration, "
                            "or keep the hold if the pause is intentional."
                        ),
                    }
                )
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
        browser.close()

    return {
        "file": str(html_path),
        "checked_frames": checked_frames,
        "passed": len(js_errors) == 0 and len(layout_issues) == 0,
        "js_errors": js_errors,
        "layout_issue_count": len(layout_issues),
        "layout_issues": layout_issues,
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
        if stats["is_blank_or_solid"]:
            issues.append(
                f"Blank/solid frame detected at {ts:.2f}s (mean={stats['mean_luma']}, std={stats['std_luma']})"
            )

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
