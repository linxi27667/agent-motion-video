"""Reference-video shot-by-shot reverse decomposer -> editable amv-studio-1 manifest.json.

Adapted from rea-video (Apache License 2.0, Copyright 2026 JuneYaooo):
  - Shot boundary heuristics: HSV/color-histogram Bhattacharyya distance + adaptive pixel-change
    ratio, local-median baseline, flat-card color-swap detection, jump-cut detection, brief flash/glitch
    rejection, fades through black/white, multi-scale dissolve residual check, and block-grid wipes.
  - Container metadata provenance scanner (camera/editor/renderer/generator/screen/platform signatures
    and GB 45438-2025 implicit AIGC label parsing), skipping compressed `mdat` boxes.

Rewritten purely with imageio-ffmpeg + numpy (zero OpenCV dependency) and extended to output an
editable amv-studio-1 manifest skeleton with recipe recommendations from `recipes.py`.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from .authoring import STUDIO_FORMAT, SUPPORTED_LOOKS, validate_studio
from .footage import probe_clip_info
from .templates import default_audio_settings

THUMB_W = 96
THUMB_H = 54
FLAT_STD = 8.0
JUMP_MIN_CHANGED, JUMP_RATIO, JUMP_QUIET, JUMP_MIN_RETURN = 0.17, 2.5, 2, 0.7
SHORT_SHOT_S = 0.12

_SKIP_BOXES = frozenset({b"mdat", b"free", b"skip", b"wide"})
_SIGNATURES: tuple[tuple[str, str, str], ...] = (
    (r"kling|kuaishou.*ai|可灵", "generator", "Kling"),
    (r"jimeng|dreamina|即梦", "generator", "Jimeng/Dreamina"),
    (r"seedance|doubao.*video", "generator", "Seedance"),
    (r"hailuo|minimax", "generator", "MiniMax/Hailuo"),
    (r"\bveo\b|google.*(deepmind|veo)|synthid", "generator", "Google Veo"),
    (r"\bsora\b|openai", "generator", "OpenAI Sora"),
    (r"runway|gen-?4", "generator", "Runway"),
    (r"pika(?:[ ._-]?(?:labs|art|ai))?(?![a-z])", "generator", "Pika"),
    (r"vidu|shengshu|生数", "generator", "Vidu"),
    (r"wanx|tongyi|万相", "generator", "Wan/Tongyi"),
    (r"capcut|剪映|jianying", "editor", "CapCut/JianYing"),
    (r"premiere|adobe", "editor", "Adobe"),
    (r"final ?cut|imovie", "editor", "Apple editor"),
    (r"davinci|resolve", "editor", "DaVinci Resolve"),
    (r"remotion", "renderer", "Remotion"),
    (r"blender", "renderer", "Blender"),
    (r"after ?effects", "renderer", "After Effects"),
    (r"motion ?canvas", "renderer", "Motion Canvas"),
    (r"puppeteer|playwright|headless ?chrom", "renderer", "Headless browser"),
    (r"obs ?studio|\bobs\b", "screen", "OBS"),
    (r"screen ?record|屏幕录制|quicktime player", "screen", "Screen recorder"),
    (r"douyin|抖音|bytedance", "platform", "Douyin"),
    (r"xiaohongshu|小红书", "platform", "Xiaohongshu"),
    (r"kuaishou|快手", "platform", "Kuaishou"),
    (r"ISO Media file produced by Google", "platform", "YouTube"),
)


@dataclass
class FrameTrack:
    """Lightweight thumbnail & metric sequence extracted from a reference video."""

    fps: float
    duration_sec: float
    hist_dist: np.ndarray
    pix_diff: np.ndarray
    changed: np.ndarray
    luma: np.ndarray
    luma_std: np.ndarray
    thumbs: np.ndarray  # (N, H, W) uint8 grayscale
    color_changed: np.ndarray | None = None

    @property
    def n(self) -> int:
        return int(self.luma.shape[0])


@dataclass
class DetectedShot:
    """Single shot span with transition, boundary score, and heuristic visual cue."""

    index: int
    start_frame: int
    end_frame: int  # exclusive
    fps: float
    transition_in: str = "start"
    boundary_score: float = 0.0
    flash_sec: float = 0.0
    mean_luma: float = 0.0
    mean_luma_std: float = 0.0
    motion_energy: float = 0.0
    beats: list[int] = field(default_factory=list)

    @property
    def start_sec(self) -> float:
        return self.start_frame / self.fps

    @property
    def end_sec(self) -> float:
        return self.end_frame / self.fps

    @property
    def duration_sec(self) -> float:
        return max(0.0, self.end_sec - self.start_sec)

    @property
    def pacing(self) -> str:
        d = self.duration_sec
        if d < 1.5:
            return "fast"
        if d < 4.0:
            return "medium"
        return "measured"

    @property
    def visual_guess(self) -> str:
        if self.mean_luma < 22.0:
            return "dark_or_fade"
        if self.mean_luma_std < 38.0 or self.motion_energy < 0.015:
            return "card_or_ui"
        return "live_or_textured"

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "start_sec": round(self.start_sec, 3),
            "end_sec": round(self.end_sec, 3),
            "duration_sec": round(self.duration_sec, 3),
            "start_frame": self.start_frame,
            "end_frame": self.end_frame,
            "transition_in": self.transition_in,
            "boundary_score": round(self.boundary_score, 3),
            "flash_sec": round(self.flash_sec, 3) if self.flash_sec > 0 else 0.0,
            "pacing": self.pacing,
            "mean_luma": round(self.mean_luma, 1),
            "mean_luma_std": round(self.mean_luma_std, 1),
            "motion_energy": round(self.motion_energy, 4),
            "visual_guess": self.visual_guess,
            "beats_sec": [round(b / self.fps, 3) for b in self.beats],
        }


def _scan_container_bytes(path: Path, limit: int = 4 << 20) -> bytes:
    """Read MP4/MOV metadata boxes while skipping compressed mdat payloads."""
    size = path.stat().st_size
    out: list[bytes] = []
    with path.open("rb") as f:
        pos, total, iso = 0, 0, False
        while pos + 8 <= size and total < limit:
            f.seek(pos)
            hdr = f.read(16)
            if len(hdr) < 8:
                break
            box_size = int.from_bytes(hdr[:4], "big")
            kind = hdr[4:8]
            head = 8
            if not re.fullmatch(rb"[a-zA-Z0-9 \xa9]{4}", kind):
                break
            if box_size == 1 and len(hdr) >= 16:
                box_size = int.from_bytes(hdr[8:16], "big")
                head = 16
            elif box_size == 0:
                box_size = size - pos
            if box_size < head:
                break
            iso = iso or kind == b"ftyp"
            if kind not in _SKIP_BOXES:
                f.seek(pos)
                chunk = f.read(min(box_size, limit - total))
                out.append(chunk)
                total += len(chunk)
            pos += box_size
        if iso:
            return b"".join(out)
        f.seek(0)
        head_bytes = f.read(min(2 << 20, size))
        return head_bytes


def parse_aigc_label(text: str) -> dict | None:
    """Parse GB 45438-2025 implicit AIGC JSON label if present."""
    match = re.search(r"\{[^{}]*(?:Label|label)[^{}]*\}", text)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    label = str(data.get("Label", data.get("label", ""))).strip()
    if label not in {"1", "2", "3"}:
        return None
    return {
        "label": label,
        "content_producer": str(data.get("ContentProducer", "")),
        "produce_id": str(data.get("ProduceID", "")),
    }


def inspect_provenance(video_path: Path) -> dict:
    """Scan container metadata boxes for editor/renderer/camera/generator/platform hints."""
    path = Path(video_path).resolve()
    raw_bytes = _scan_container_bytes(path)
    printable = " ".join(m.decode("ascii") for m in re.findall(rb"[\x20-\x7e]{5,}", raw_bytes))
    hints: dict[str, list[str]] = {}
    for pattern, category, label in _SIGNATURES:
        if re.search(rf"(?<![a-z0-9])(?:{pattern})", printable, re.IGNORECASE):
            hints.setdefault(category, [])
            if label not in hints[category]:
                hints[category].append(label)
    aigc = parse_aigc_label(printable)
    has_c2pa = b"c2pa" in raw_bytes or b"jumb" in raw_bytes
    return {
        "hints": hints,
        "aigc_label": aigc,
        "has_c2pa_box": has_c2pa,
    }


def _color_hist(rgb: np.ndarray) -> np.ndarray:
    """Compact 4x4x4 RGB L1-normalized histogram (~64 bins, pure NumPy)."""
    q = (rgb >> 6).astype(np.int32)
    idx = (q[:, :, 0] << 4) | (q[:, :, 1] << 2) | q[:, :, 2]
    hist = np.bincount(idx.ravel(), minlength=64).astype(np.float32)
    total = float(hist.sum())
    if total > 0:
        hist /= total
    return hist


def _bhattacharyya(h1: np.ndarray, h2: np.ndarray) -> float:
    bc = float(np.sqrt(np.maximum(0.0, h1 * h2)).sum())
    return math.sqrt(max(0.0, 1.0 - min(1.0, bc)))


def decode_thumbnail_track(
    video_path: Path,
    *,
    thumb_w: int = THUMB_W,
    thumb_h: int = THUMB_H,
    sample_fps: float | None = None,
    max_frames: int = 3600,
    ffmpeg_exe: str | None = None,
) -> tuple[np.ndarray, float, float]:
    """Decode small RGB thumbnails via ffmpeg rawvideo pipe into shape (N, H, W, 3) uint8."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    info = probe_clip_info(video_path, ffmpeg_exe=exe)
    native_fps = float(eval_rational(info.fps))
    fps = float(sample_fps) if sample_fps else min(native_fps, 30.0)
    vf = f"fps={fps:.4f},scale={thumb_w}:{thumb_h}:flags=area"
    cmd = [
        exe,
        "-v",
        "error",
        "-i",
        str(video_path),
        "-vf",
        vf,
        "-frames:v",
        str(max_frames),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    frame_bytes = thumb_w * thumb_h * 3
    n_frames = len(proc.stdout) // frame_bytes
    if n_frames == 0:
        raise ValueError(f"Decoded 0 frames from {video_path}")
    arr = np.frombuffer(proc.stdout[: n_frames * frame_bytes], dtype=np.uint8)
    frames = arr.reshape((n_frames, thumb_h, thumb_w, 3))
    return frames, fps, info.duration_sec


def eval_rational(fps_str: str) -> float:
    if "/" in fps_str:
        num, den = fps_str.split("/", 1)
        return float(num) / max(1.0, float(den))
    return float(fps_str)


def build_frame_track(frames_rgb: np.ndarray, fps: float, duration_sec: float = 0.0) -> FrameTrack:
    """Compute per-frame color histogram distance, luminance diff, and changed pixel ratios."""
    n = int(frames_rgb.shape[0])
    if n == 0:
        empty = np.zeros(0, dtype=np.float32)
        return FrameTrack(fps, duration_sec, empty, empty, empty, empty, empty, np.zeros((0, 0, 0), dtype=np.uint8))

    gray_f = (
        0.2126 * frames_rgb[:, :, :, 0].astype(np.float32)
        + 0.7152 * frames_rgb[:, :, :, 1].astype(np.float32)
        + 0.0722 * frames_rgb[:, :, :, 2].astype(np.float32)
    )
    thumbs = np.clip(np.rint(gray_f), 0, 255).astype(np.uint8)
    luma = gray_f.mean(axis=(1, 2)).astype(np.float32)
    luma_std = gray_f.std(axis=(1, 2)).astype(np.float32)

    hist_dist = np.zeros(n, dtype=np.float32)
    pix_diff = np.zeros(n, dtype=np.float32)
    changed = np.zeros(n, dtype=np.float32)
    color_changed = np.zeros(n, dtype=np.float32)

    prev_h = _color_hist(frames_rgb[0])
    for i in range(1, n):
        cur_h = _color_hist(frames_rgb[i])
        hist_dist[i] = _bhattacharyya(prev_h, cur_h)
        d_luma = np.abs(gray_f[i] - gray_f[i - 1])
        pix_diff[i] = float(d_luma.mean() / 255.0)
        thr = max(6.0, 0.35 * float(min(luma_std[i], luma_std[i - 1])))
        dc = np.abs(frames_rgb[i].astype(np.float32) - frames_rgb[i - 1].astype(np.float32)).max(axis=2)
        color_changed[i] = float((dc > max(12.0, thr)).mean())
        if luma_std[i] < FLAT_STD or luma_std[i - 1] < FLAT_STD:
            changed[i] = float((dc > thr).mean())
        else:
            changed[i] = float((d_luma > thr).mean())
        prev_h = cur_h

    return FrameTrack(
        fps=fps,
        duration_sec=duration_sec if duration_sec > 0 else n / fps,
        hist_dist=hist_dist,
        pix_diff=pix_diff,
        changed=changed,
        luma=luma,
        luma_std=luma_std,
        thumbs=thumbs,
        color_changed=color_changed,
    )


def _local_median(arr: np.ndarray, radius: int) -> np.ndarray:
    n = len(arr)
    out = np.empty(n, dtype=np.float32)
    for i in range(n):
        lo = max(0, i - radius)
        hi = min(n, i + radius + 1)
        if hi - lo > 1:
            window = np.concatenate([arr[lo:i], arr[i + 1 : hi]])
            out[i] = float(np.median(window))
        else:
            out[i] = float(arr[i])
    return out


def _returns_ratio(thumbs: np.ndarray, i: int, span: int = 4) -> float:
    n = thumbs.shape[0]
    if i < 1 or i + 1 >= n:
        return 1.0
    cur = thumbs[i].astype(np.float32)
    first = float(np.abs(cur - thumbs[i - 1].astype(np.float32)).mean()) + 1e-6
    best = float("inf")
    for j in range(max(0, i - 3), i):
        a = thumbs[j].astype(np.float32)
        jump = float(np.abs(cur - a).mean()) + 1e-6
        if jump < 0.2 * first:
            continue
        later = min(float(np.abs(thumbs[k].astype(np.float32) - a).mean()) for k in range(i + 1, min(n, i + 1 + span)))
        best = min(best, later / jump)
    return best if best != float("inf") else 1.0


def _brief_flash(track: FrameTrack, i: int) -> bool:
    if i < 1 or i + 2 >= track.n:
        return False
    pre = float(track.luma[max(0, i - 3) : i].min())
    rise = float(track.luma[i]) - pre
    if rise <= 5.0:
        return False
    return (float(track.luma[i + 2]) - pre) < 0.5 * rise and _returns_ratio(track.thumbs, i) < 0.6


def _back_to_before(thumbs: np.ndarray, i: int) -> bool:
    if i < 3:
        return False
    cur = thumbs[i].astype(np.float32)
    first = float(np.abs(cur - thumbs[i - 1].astype(np.float32)).mean())
    if first < 0.5:
        return False
    return min(float(np.abs(cur - thumbs[j].astype(np.float32)).mean()) for j in (i - 3, i - 2)) < 0.3 * first


def _is_jump_cut(track: FrameTrack, i: int) -> bool:
    n = track.n
    if i < 4 or i + 4 > n:
        return False
    c, d = track.changed, track.pix_diff
    if c[i] < JUMP_MIN_CHANGED:
        return False
    side_c = max(float(np.median(c[max(0, i - 6) : i])), float(np.median(c[i + 1 : i + 7])))
    side_d = max(float(np.median(d[max(0, i - 6) : i])), float(np.median(d[i + 1 : i + 7])))
    if c[i] < JUMP_RATIO * (side_c + 0.02) or d[i] < 2.0 * (side_d + 0.004):
        return False
    near = np.concatenate([c[i - JUMP_QUIET : i], c[i + 1 : i + 1 + JUMP_QUIET]])
    if float(near.max()) > 0.5 * float(c[i]):
        return False
    return _returns_ratio(track.thumbs, i) >= JUMP_MIN_RETURN


def _detect_wipe_frames(
    thumbs: np.ndarray,
    score: np.ndarray,
    cut_threshold: float,
    existing: dict[int, tuple[str, float]],
    fps: float,
) -> list[tuple[int, float]]:
    """Lightweight block-grid spatial wipe detector (pure NumPy)."""
    n, h, w = thumbs.shape
    half = max(3, int(round(fps * 0.25)))
    if n <= 2 * half + 2 or h < 12 or w < 16:
        return []
    found: list[tuple[int, float]] = []
    bh, bw = h // 4, w // 6
    step = max(1, half // 2)
    for i in range(half, n - half, step):
        if any(abs(i - b) <= half * 2 for b in existing):
            continue
        if float(score[i - half + 1 : i + half + 1].max()) >= cut_threshold:
            continue
        a = thumbs[i - half].astype(np.float32)
        b = thumbs[i + half].astype(np.float32)
        m = thumbs[i].astype(np.float32)
        if float(np.abs(b - a).mean()) < 14.0:
            continue
        old_blocks = 0
        new_blocks = 0
        for r in range(4):
            for c in range(6):
                pa = a[r * bh : (r + 1) * bh, c * bw : (c + 1) * bw]
                pb = b[r * bh : (r + 1) * bh, c * bw : (c + 1) * bw]
                pm = m[r * bh : (r + 1) * bh, c * bw : (c + 1) * bw]
                dab = float(np.abs(pb - pa).mean())
                if dab < 10.0:
                    continue
                da = float(np.abs(pm - pa).mean()) / dab
                db = float(np.abs(pm - pb).mean()) / dab
                if da < 0.30 and db > 0.65:
                    old_blocks += 1
                elif db < 0.30 and da > 0.65:
                    new_blocks += 1
        total_split = old_blocks + new_blocks
        if old_blocks >= 4 and new_blocks >= 4 and total_split >= 14:
            strength = round(min(1.0, total_split / 24.0), 3)
            if all(abs(i - prev_i) > half * 2 for prev_i, _ in found):
                found.append((i, strength))
    return found


def _flash_decay_sec(luma: np.ndarray, start_f: int, end_f: int, fps: float) -> float:
    span = min(end_f - start_f, max(3, int(round(fps * 0.45))))
    if span < 3:
        return 0.0
    head = float(luma[start_f])
    tail = float(np.median(luma[start_f + span // 2 : start_f + span]))
    if head >= 210.0 and (head - tail) >= 45.0:
        return round(span / fps, 3)
    return 0.0


def detect_shots(
    track: FrameTrack,
    *,
    min_shot_s: float = 0.35,
    cut_threshold: float = 0.30,
    detect_dissolve: bool = True,
) -> list[DetectedShot]:
    """Detect shots, transitions (cut/jump/fade/dissolve/wipe/flash), and pacing beats."""
    n = track.n
    if n == 0:
        return []
    fps = track.fps
    score = 0.6 * track.hist_dist + 0.4 * np.clip(track.pix_diff * 4.0, 0.0, 1.0)
    score[0] = 0.0
    radius = max(4, int(round(fps * 0.5)))
    base = _local_median(score, radius)
    chg = track.changed
    c_chg = track.color_changed if track.color_changed is not None else chg
    chg_base = _local_median(chg, radius)

    boundaries: dict[int, tuple[str, float]] = {}

    # 1. Hard cuts, frozen card swaps, isoluminant color swaps, and same-camera jump cuts.
    for i in range(1, n):
        s = float(score[i])
        strong = s > cut_threshold and s > float(base[i]) * 2.5 + 0.06 and float(chg[i]) > 0.25
        relative = float(chg[i]) > 0.45 and float(chg[i]) > float(chg_base[i]) * 3.0 + 0.2 and s > float(base[i]) * 4.0 + 0.03
        still_swap = (
            s > cut_threshold
            and float(track.hist_dist[i]) > 0.25
            and float(chg[i]) > 0.18
            and float(chg_base[i]) < 0.01
            and s > float(base[i]) * 5.0 + 0.1
            and i >= 3
            and float(track.pix_diff[i - 3 : i].max()) < 1e-3
        )
        color_swap = (
            s > cut_threshold
            and float(track.hist_dist[i]) > 0.65
            and float(c_chg[i]) > 0.35
            and s > float(base[i]) * 4.0 + 0.10
        )
        jump = _is_jump_cut(track, i)
        if strong or relative or still_swap or color_swap or jump:
            if _brief_flash(track, i) or _back_to_before(track.thumbs, i):
                continue
            same_take = jump and not color_swap and float(track.hist_dist[i]) < 0.4 and float(chg[i]) < 0.5
            b_strength = float(max(s, c_chg[i] if color_swap else chg[i]))
            boundaries[i] = ("jump" if same_take else "cut", b_strength)

    # 2. Fades through black / white (upgrade spurious cut/jump triggered on dip entry).
    lo_l = min(10.0, float(np.percentile(track.luma, 50)) * 0.35)
    extreme = (track.luma < lo_l) | (track.luma > 248.0)
    idx = 0
    while idx < n:
        if extreme[idx]:
            j = idx
            while j < n and extreme[j]:
                j += 1
            flat = float(track.luma_std[idx:j].min()) < 4.0
            if 0 < idx and j < n and (j - idx) <= fps * 2.5 and flat:
                is_black_dip = float(track.luma[idx:j].mean()) < 128.0
                ramp = max(2, int(round(fps * 0.35)))
                for b in list(boundaries):
                    if boundaries[b][0] not in {"cut", "jump"}:
                        continue
                    in_dip = (idx - 2) <= b <= j
                    step = float(track.luma[b]) - float(track.luma[b - 1])
                    moving_out = step >= -1.0 if is_black_dip else step <= 1.0
                    moving_in = step <= 1.0 if is_black_dip else step >= -1.0
                    in_fade_ramp = float(track.pix_diff[b]) < 0.18 and (
                        (j < b <= j + ramp and moving_out)
                        or (idx - ramp <= b < idx - 2 and moving_in)
                    )
                    if in_dip or in_fade_ramp:
                        boundaries.pop(b)
                if not any(abs(j - b) < radius for b in boundaries):
                    boundaries[j] = ("fade", 0.55)
            idx = j
        else:
            idx += 1

    # 3. Linear dissolves / cross-fades across multi-scale windows.
    if detect_dissolve and n > int(2 * fps):
        ks = sorted({max(2, round(fps * 0.12)), max(3, round(fps * 0.20)), max(5, round(fps * 0.45))})
        for k in ks:
            cands: list[tuple[int, float]] = []
            for i in range(k, n - k):
                if float(score[i - k + 1 : i + k + 1].max()) >= cut_threshold:
                    continue
                a = track.thumbs[i - k].astype(np.float32)
                b = track.thumbs[i + k].astype(np.float32)
                m = track.thumbs[i].astype(np.float32)
                d = b - a
                thr = max(6.0, 0.35 * float(min(a.std(), b.std())))
                if float((np.abs(d) > thr).mean()) < 0.15:
                    continue
                denom = float((d * d).sum())
                if denom <= 0:
                    continue
                alpha = float(((m - a) * d).sum() / denom)
                if not 0.2 <= alpha <= 0.8:
                    continue
                resid = float(np.abs(m - (a + alpha * d)).mean() / (np.abs(d).mean() + 1e-6))
                if resid < 0.20:
                    cands.append((i, resid))
            cands.sort(key=lambda item: item[1])
            for i, resid in cands:
                if all(abs(i - bnd) > 2 * k for bnd in boundaries):
                    boundaries[i] = ("dissolve", round(1.0 - resid, 3))

        # 4. Spatial wipes / split-region replacements.
        for i, strength in _detect_wipe_frames(track.thumbs, score, cut_threshold, boundaries, fps):
            boundaries[i] = ("wipe", strength)

    # 5. Assemble shots with minimum-length suppression (keeping crisp short inserts).
    min_len = max(1, round(min_shot_s * fps))
    short_len = max(1, round(SHORT_SHOT_S * fps))

    def _clean(b: int) -> bool:
        kind, st = boundaries[b]
        return kind in {"cut", "jump"} and st >= 0.35

    kept: list[int] = []
    for b in sorted(boundaries):
        prev = kept[-1] if kept else 0
        gap = b - prev
        if gap >= min_len or (
            gap >= short_len
            and _clean(b)
            and (not kept or _clean(prev))
            and float(chg[prev + 1 : b].max(initial=0.0)) < 0.30
        ):
            kept.append(b)
        elif kept and boundaries[b][1] > boundaries[prev][1]:
            if b - (kept[-2] if len(kept) > 1 else 0) >= short_len:
                kept[-1] = b
    if kept and n - kept[-1] < min_len:
        tail_held = (
            (n - kept[-1]) >= short_len
            and _clean(kept[-1])
            and float(chg[kept[-1] + 1 : n].max(initial=0.0)) < 0.30
        )
        if not tail_held:
            kept.pop()

    # Sub-shot visual beat spikes (cards/slides/MG reveals inside one shot).
    beat_marks = [
        i
        for i in range(1, n)
        if i not in boundaries and float(chg[i]) > 0.08 and float(chg[i]) > float(chg_base[i]) * 3.0 + 0.03
    ]

    shots: list[DetectedShot] = []
    start, tr_in, bscore = 0, "start", 0.0
    for end in [*kept, n]:
        shot_luma = float(track.luma[start:end].mean())
        shot_std = float(track.luma_std[start:end].mean())
        shot_motion = float(track.pix_diff[start + 1 : end].mean()) if end - start > 1 else 0.0
        flash_s = _flash_decay_sec(track.luma, start, end, fps) if tr_in == "cut" else 0.0
        if flash_s > 0:
            tr_in = "flash"
        shots.append(
            DetectedShot(
                index=len(shots) + 1,
                start_frame=start,
                end_frame=end,
                fps=fps,
                transition_in=tr_in,
                boundary_score=bscore,
                flash_sec=flash_s,
                mean_luma=shot_luma,
                mean_luma_std=shot_std,
                motion_energy=shot_motion,
                beats=[b for b in beat_marks if start + min_len <= b <= end - min_len],
            )
        )
        if end < n:
            tr_in, bscore = boundaries[end]
        start = end
    return shots


def _suggest_recipe_for_shot(shot: DetectedShot, total_shots: int) -> str:
    if shot.index == 1:
        return "letterspace_materialize" if shot.duration_sec >= 2.0 else "spotlight_hero_card"
    if shot.index == total_shots:
        return "paper_title_card"
    if shot.transition_in == "fade":
        return "spotlight_sweep_reveal"
    if shot.transition_in == "wipe":
        return "before_after_slider"
    if shot.pacing == "fast":
        return "crash_zoom_punch" if shot.transition_in == "flash" else "impact_hit_feedback"
    if shot.visual_guess == "card_or_ui":
        return "scanline_annotate_focus" if shot.duration_sec >= 3.0 else "marker_underline_title"
    return "deck_deal_flyin" if shot.motion_energy >= 0.03 else "spotlight_hero_card"


def _summarize_pacing(shots: list[DetectedShot], total_dur: float) -> dict:
    if not shots:
        return {"shot_count": 0, "avg_shot_sec": 0.0, "cuts_per_min": 0.0, "pacing_profile": "empty", "transitions": {}}
    durs = [s.duration_sec for s in shots]
    avg_d = sum(durs) / len(durs)
    cpm = ((len(shots) - 1) / max(total_dur, 0.1)) * 60.0
    transitions: dict[str, int] = {}
    for s in shots:
        transitions[s.transition_in] = transitions.get(s.transition_in, 0) + 1
    if avg_d < 1.8:
        profile = "fast"
    elif avg_d < 4.0:
        profile = "medium"
    else:
        profile = "measured"
    return {
        "shot_count": len(shots),
        "avg_shot_sec": round(avg_d, 3),
        "min_shot_sec": round(min(durs), 3),
        "max_shot_sec": round(max(durs), 3),
        "cuts_per_min": round(cpm, 1),
        "pacing_profile": profile,
        "transitions": transitions,
    }


def analyze_video(
    video_path: Path,
    *,
    sample_fps: float | None = None,
    min_shot_s: float = 0.35,
    cut_threshold: float = 0.30,
    detect_dissolve: bool = True,
    max_frames: int = 3600,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Run offline shot-by-shot analysis on a reference video and return structured breakdown JSON."""
    path = Path(video_path).resolve()
    info = probe_clip_info(path, ffmpeg_exe=ffmpeg_exe)
    frames_rgb, fps, dur_sec = decode_thumbnail_track(
        path,
        sample_fps=sample_fps,
        max_frames=max_frames,
        ffmpeg_exe=ffmpeg_exe,
    )
    track = build_frame_track(frames_rgb, fps=fps, duration_sec=dur_sec)
    shots = detect_shots(
        track,
        min_shot_s=min_shot_s,
        cut_threshold=cut_threshold,
        detect_dissolve=detect_dissolve,
    )
    provenance = inspect_provenance(path)
    pacing = _summarize_pacing(shots, track.duration_sec)
    shot_dicts = [
        {**sh.to_dict(), "suggested_recipe": _suggest_recipe_for_shot(sh, len(shots))}
        for sh in shots
    ]
    return {
        "source": info.to_dict(),
        "sample_fps": round(fps, 3),
        "analyzed_frames": track.n,
        "pacing": pacing,
        "provenance": provenance,
        "shots": shot_dicts,
    }


def build_manifest_skeleton(
    analysis: dict,
    *,
    title: str | None = None,
    look: str = "studio_dark",
    sync_mode: str = "fixed",
) -> dict:
    """Convert a breakdown dictionary into a valid, editable amv-studio-1 manifest.json skeleton."""
    if look not in SUPPORTED_LOOKS:
        raise ValueError(f"Unsupported look '{look}' (expected one of {SUPPORTED_LOOKS})")
    if sync_mode not in {"fixed", "atomic"}:
        raise ValueError(f"Unsupported skeleton sync_mode '{sync_mode}' (expected 'fixed' or 'atomic').")

    src = analysis.get("source") or {}
    w = int(src.get("width") or 1920)
    h = int(src.get("height") or 1080)
    out_w, out_h = (1080, 1920) if h > w else (1920, 1080)
    fps = 30
    shots = analysis.get("shots") or []
    if not shots:
        raise ValueError("Breakdown contains no shots to build manifest skeleton.")

    scenes: list[dict] = []
    for sh in shots:
        idx = int(sh["index"])
        dur = max(0.2, float(sh["duration_sec"]))
        tr = str(sh.get("transition_in", "cut"))
        recipe = str(sh.get("suggested_recipe", "spotlight_hero_card"))
        visual = str(sh.get("visual_guess", "live_or_textured"))
        pacing = str(sh.get("pacing", "medium"))
        sc: dict = {
            "key": f"shot_{idx:02d}",
            "duration_sec": round(dur, 3),
            "transition_in": tr,
            "pacing": pacing,
            "suggested_recipe": recipe,
            "visual_hint": {
                "visual_guess": visual,
                "source_start_sec": sh["start_sec"],
                "source_end_sec": sh["end_sec"],
                "boundary_score": sh["boundary_score"],
                "mean_luma": sh["mean_luma"],
                "motion_energy": sh["motion_energy"],
                "beats_sec": sh.get("beats_sec", []),
            },
            "clauses": [
                {
                    "tts": f"[占位口播 镜头 {idx:02d} · {dur:.1f}s] 在此填入该镜头解说词。",
                    "sub": f"[占位画面 镜头 {idx:02d} · {recipe}]",
                }
            ],
        }
        scenes.append(sc)

    manifest: dict = {
        "format": STUDIO_FORMAT,
        "title": title or f"Reverse Skeleton ({Path(str(src.get('path', 'reference'))).stem})",
        "width": out_w,
        "height": out_h,
        "fps": fps,
        "sync_mode": sync_mode,
        "render": {
            "capture": "png",
            "supersample": 1.0,
            "speed": 1.0 if sync_mode == "fixed" else 1.05,
            "motion_blur_samples": 1,
        },
        "reverse_source": {
            "source_file": src.get("path"),
            "source_resolution": f"{w}x{h}",
            "source_duration_sec": src.get("duration_sec"),
            "pacing": analysis.get("pacing"),
            "provenance": analysis.get("provenance"),
        },
        "scenes": scenes,
    }
    if look != "none":
        manifest["look"] = look
    if sync_mode == "fixed":
        manifest["bgm"] = {"enabled": False}
        manifest["audio"] = {}
    else:
        manifest.update(default_audio_settings())
    validate_studio(manifest)
    return manifest


def generate_skeleton_shots_js(manifest: dict) -> str:
    """Emit a runnable starter shots.js wired to window.AMVRecipes placeholders."""
    lines = [
        "// Auto-generated shot skeleton from `amv reverse`. Replace placeholders with real visuals.",
        "window.shots = {",
    ]
    for sc in manifest.get("scenes") or []:
        key = sc["key"]
        recipe = sc.get("suggested_recipe", "spotlight_hero_card")
        hint = sc.get("visual_hint") or {}
        dur = sc.get("duration_sec", 2.0)
        title_str = f"{key.upper()} · {dur:.1f}s"
        sub_str = f"{hint.get('visual_guess', 'scene')} · transition: {sc.get('transition_in', 'cut')}"
        lines.extend(
            [
                f"  {key}({{ ctx, width, height, t, cueIndex, cueProgress, look }}) {{",
                "    const accent = (look && look.accent) || '#58D8FF';",
                "    const bg = (look && look.bg) || '#0A0D12';",
                "    const ink = (look && look.ink) || '#F4F6FA';",
                "    ctx.fillStyle = bg;",
                "    ctx.fillRect(0, 0, width, height);",
                "    if (window.AMVRecipes && typeof window.AMVRecipes.draw === 'function') {",
                f"      window.AMVRecipes.draw({json.dumps(recipe)}, ctx, {{",
                "        width, height, t, cueIndex, cueProgress, accent, ink, bg,",
                f"        title: {json.dumps(title_str)},",
                f"        subtitle: {json.dumps(sub_str)},",
                "      });",
                "    }",
                "  },",
            ]
        )
    lines.append("};")
    lines.append("")
    return "\n".join(lines)


def reverse_video_to_manifest(
    video_path: Path,
    out_manifest: Path,
    *,
    breakdown_out: Path | None = None,
    write_shots: bool = False,
    title: str | None = None,
    look: str = "studio_dark",
    sync_mode: str = "fixed",
    sample_fps: float | None = None,
    min_shot_s: float = 0.35,
    cut_threshold: float = 0.30,
    detect_dissolve: bool = True,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Decompose a reference video and persist editable manifest.json (plus optional breakdown & shots.js)."""
    out_manifest = Path(out_manifest).resolve()
    out_manifest.parent.mkdir(parents=True, exist_ok=True)
    analysis = analyze_video(
        video_path,
        sample_fps=sample_fps,
        min_shot_s=min_shot_s,
        cut_threshold=cut_threshold,
        detect_dissolve=detect_dissolve,
        ffmpeg_exe=ffmpeg_exe,
    )
    manifest = build_manifest_skeleton(analysis, title=title, look=look, sync_mode=sync_mode)
    out_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    result: dict = {
        "manifest": str(out_manifest),
        "shot_count": len(manifest["scenes"]),
        "pacing": analysis["pacing"],
        "provenance": analysis["provenance"],
    }
    if breakdown_out is not None:
        bp = Path(breakdown_out).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bp.write_text(json.dumps(analysis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result["breakdown"] = str(bp)
    if write_shots:
        shots_path = out_manifest.parent / "shots.js"
        if not shots_path.exists():
            shots_path.write_text(generate_skeleton_shots_js(manifest), encoding="utf-8")
            result["shots_js"] = str(shots_path)
        assets_dir = Path(__file__).with_name("assets")
        studio_files: list[str] = []
        for asset_name in ("studio.html", "amv_craft.js", "amv_recipes.js", "amv_3d.js"):
            src_asset = assets_dir / asset_name
            dst_asset = out_manifest.parent / asset_name
            if src_asset.is_file() and not dst_asset.exists():
                dst_asset.write_bytes(src_asset.read_bytes())
                studio_files.append(str(dst_asset))
        if studio_files:
            result["studio_files"] = studio_files
    return result
