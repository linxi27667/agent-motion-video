"""Frame quality verifier and HTML anti-AI-slop design auditor."""

from __future__ import annotations

import math
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg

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
                "message": "Detected Tailwind dark-blue/indigo (#0F172A/#1E1B4B) background card; use #FFFFFF Swiss flat-white or #0E1013 ISA-101 neutral charcoal.",
            }
        )
    if _THICK_BORDER_LEFT_RE.search(text):
        violations.append(
            {
                "rule": "no_thick_border_left_crescent",
                "message": "Detected thick border-left (>=3px) callout crescent; use crisp 1px solid hairline grids.",
            }
        )
    if _PURPLE_GRADIENT_RE.search(text):
        violations.append(
            {
                "rule": "no_ai_purple_gradient",
                "message": "Detected purple/magenta linear-gradient; stick to single functional accent (#1677FF).",
            }
        )
    if _NEON_GLOW_SHADOW_RE.search(text):
        violations.append(
            {
                "rule": "no_neon_glow_shadow",
                "message": "Detected large neon glow box-shadow (>=16px blur).",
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
    # Skip single whitespace byte after maxval
    idx += 1
    payload = ppm_bytes[idx:]
    expected_len = width * height * 3
    if len(payload) < expected_len:
        raise ValueError(f"Truncated PPM payload ({len(payload)} < {expected_len})")

    # Stride-sample ~12,000 pixels for fast, exact luminance statistics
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

    return {
        "file": str(video_path),
        "size_bytes": video_path.stat().st_size,
        "duration_sec": round(duration_sec, 3),
        "video_codec": video_codec,
        "pix_fmt": pix_fmt,
        "width": width,
        "height": height,
        "fps": fps,
        "audio_codec": audio_codec,
        "audio_sample_rate": audio_hz,
        "sampled_frames": sampled_frames,
        "passed": len(issues) == 0,
        "issues": issues,
    }
