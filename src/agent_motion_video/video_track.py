"""Native real-video track compositing, speed/trim/crop preparation, and transition specs."""

from __future__ import annotations

import base64
import math
import subprocess
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from .footage import probe_clip_info
from .narration import DEFAULT_SAMPLE_RATE

SUPPORTED_VIDEO_FITS = ("cover", "contain")
SUPPORTED_TRANSITIONS = ("cut", "crossfade", "zoom_through", "wipe")
SUPPORTED_WIPE_DIRECTIONS = ("left", "right", "up", "down")
SUPPORTED_VIDEO_EXTENSIONS = frozenset({".mp4", ".webm", ".mov", ".mkv", ".m4v"})


@dataclass(frozen=True)
class VideoTrackSpec:
    """Normalized native video-track specification attached to a scene."""

    file: str
    trim_start: float = 0.0
    trim_end: float | None = None
    speed: float = 1.0
    fit: str = "cover"
    crop: tuple[int, int, int, int] | None = None
    loop: bool = False
    audio_gain: float = 0.0

    def to_dict(self) -> dict:
        data: dict = {
            "file": self.file,
            "trim": [self.trim_start, self.trim_end],
            "speed": self.speed,
            "fit": self.fit,
            "loop": self.loop,
            "audio_gain": self.audio_gain,
        }
        if self.crop is not None:
            data["crop"] = list(self.crop)
        return data


@dataclass(frozen=True)
class TransitionSpec:
    """Cross-scene transition specification applied on entry to a scene."""

    kind: str = "cut"
    duration_sec: float = 0.35
    direction: str = "left"

    def to_dict(self) -> dict:
        out: dict = {"type": self.kind, "duration_sec": self.duration_sec}
        if self.kind == "wipe":
            out["direction"] = self.direction
        return out


def _is_finite_number(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(float(value))


def parse_video_spec(raw: object, scene_key: str = "scene") -> VideoTrackSpec:
    """Validate and normalize a scene's `video` field (string path or dict)."""
    if isinstance(raw, str):
        file_str = raw.strip()
        if not file_str:
            raise ValueError(f"{scene_key}: video path must be a non-empty string.")
        return VideoTrackSpec(file=file_str)

    if not isinstance(raw, dict):
        raise ValueError(f"{scene_key}: video must be a file path string or an object.")

    file_val = raw.get("file")
    if not isinstance(file_val, str) or not file_val.strip():
        raise ValueError(f"{scene_key}: video.file must be a non-empty string.")
    file_str = file_val.strip()

    trim_start = 0.0
    trim_end: float | None = None
    if "trim" in raw and raw["trim"] is not None:
        trim_raw = raw["trim"]
        if not isinstance(trim_raw, (list, tuple)) or len(trim_raw) != 2:
            raise ValueError(f"{scene_key}: video.trim must be a [start, end] pair.")
        if not _is_finite_number(trim_raw[0]) or float(trim_raw[0]) < 0.0:
            raise ValueError(f"{scene_key}: video.trim[0] must be a finite number >= 0.")
        trim_start = float(trim_raw[0])
        if trim_raw[1] is not None:
            if not _is_finite_number(trim_raw[1]) or float(trim_raw[1]) <= trim_start:
                raise ValueError(f"{scene_key}: video.trim[1] must be null or > trim[0].")
            trim_end = float(trim_raw[1])

    speed = 1.0
    if "speed" in raw and raw["speed"] is not None:
        if not _is_finite_number(raw["speed"]):
            raise ValueError(f"{scene_key}: video.speed must be a finite number.")
        speed = float(raw["speed"])
        if not 0.25 <= speed <= 8.0:
            raise ValueError(f"{scene_key}: video.speed must be in [0.25, 8.0], got {speed}.")

    fit = str(raw.get("fit", "cover")).lower()
    if fit not in SUPPORTED_VIDEO_FITS:
        raise ValueError(f"{scene_key}: video.fit must be one of {SUPPORTED_VIDEO_FITS}, got '{fit}'.")

    crop: tuple[int, int, int, int] | None = None
    if "crop" in raw and raw["crop"] is not None:
        crop_raw = raw["crop"]
        if not isinstance(crop_raw, (list, tuple)) or len(crop_raw) != 4:
            raise ValueError(f"{scene_key}: video.crop must be [x, y, w, h].")
        if not all(_is_finite_number(v) for v in crop_raw):
            raise ValueError(f"{scene_key}: video.crop values must be finite numbers.")
        cx, cy, cw, ch = (int(round(float(v))) for v in crop_raw)
        if cx < 0 or cy < 0 or cw <= 0 or ch <= 0:
            raise ValueError(f"{scene_key}: video.crop requires x>=0, y>=0, w>0, h>0.")
        crop = (cx, cy, cw, ch)

    loop_raw = raw.get("loop", False)
    if not isinstance(loop_raw, bool):
        raise ValueError(f"{scene_key}: video.loop must be a boolean.")

    audio_gain = 0.0
    if "audio_gain" in raw and raw["audio_gain"] is not None:
        if not _is_finite_number(raw["audio_gain"]) or float(raw["audio_gain"]) < 0.0:
            raise ValueError(f"{scene_key}: video.audio_gain must be a finite number >= 0.")
        audio_gain = float(raw["audio_gain"])

    return VideoTrackSpec(
        file=file_str,
        trim_start=trim_start,
        trim_end=trim_end,
        speed=speed,
        fit=fit,
        crop=crop,
        loop=loop_raw,
        audio_gain=audio_gain,
    )


def parse_transition_spec(raw: object, scene_key: str = "scene") -> TransitionSpec:
    """Validate and normalize a scene's entry `transition` specification."""
    if raw is None:
        return TransitionSpec(kind="cut", duration_sec=0.0)
    if isinstance(raw, str):
        kind = raw.strip().lower()
        if kind not in SUPPORTED_TRANSITIONS:
            raise ValueError(
                f"{scene_key}: transition must be one of {SUPPORTED_TRANSITIONS}, got '{raw}'."
            )
        return TransitionSpec(kind=kind, duration_sec=0.0 if kind == "cut" else 0.35)
    if not isinstance(raw, dict):
        raise ValueError(f"{scene_key}: transition must be a string or an object.")

    kind = str(raw.get("type", "crossfade")).strip().lower()
    if kind not in SUPPORTED_TRANSITIONS:
        raise ValueError(
            f"{scene_key}: transition.type must be one of {SUPPORTED_TRANSITIONS}, got '{kind}'."
        )
    direction = str(raw.get("direction", "left")).strip().lower()
    if direction not in SUPPORTED_WIPE_DIRECTIONS:
        raise ValueError(
            f"{scene_key}: transition.direction must be one of {SUPPORTED_WIPE_DIRECTIONS}, got '{direction}'."
        )
    if kind == "cut":
        return TransitionSpec(kind="cut", duration_sec=0.0, direction=direction)

    dur_raw = raw.get("duration_sec", 0.35)
    if not _is_finite_number(dur_raw):
        raise ValueError(f"{scene_key}: transition.duration_sec must be a finite number.")
    dur = float(dur_raw)
    if not 0.05 <= dur <= 1.5:
        raise ValueError(f"{scene_key}: transition.duration_sec must be in [0.05, 1.5], got {dur}.")
    return TransitionSpec(kind=kind, duration_sec=dur, direction=direction)


def xfade_filter_name(spec: TransitionSpec) -> str:
    """Map a normalized TransitionSpec to an FFmpeg xfade transition name."""
    if spec.kind == "crossfade":
        return "fade"
    if spec.kind == "zoom_through":
        return "zoomin"
    if spec.kind == "wipe":
        return f"wipe{spec.direction}"
    raise ValueError(f"Transition '{spec.kind}' does not map to an xfade filter.")


def resolve_video_path(project_dir: Path, file_str: str) -> Path:
    """Resolve a project-local video path safely without escaping project_dir."""
    if not file_str or Path(file_str).is_absolute():
        raise ValueError(f"Video path must be relative to the project directory: {file_str!r}")
    root = project_dir.resolve()
    resolved = (root / file_str).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"Video path escapes project directory: {file_str!r}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Video file not found: {resolved}")
    return resolved


def _build_atempo_chain_wide(speed: float) -> str:
    """Chain FFmpeg `atempo` stages to support speeds in [0.25, 8.0]."""
    if not math.isfinite(speed) or speed < 0.25 or speed > 8.0:
        raise ValueError(f"speed must be in [0.25, 8.0], got {speed}")
    if abs(speed - 1.0) < 1e-4:
        return "anull"
    stages: list[str] = []
    remaining = float(speed)
    while remaining > 2.0 + 1e-6:
        stages.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5 - 1e-6:
        stages.append("atempo=0.5")
        remaining /= 0.5
    stages.append(f"atempo={remaining:.6f}")
    return ",".join(stages)


def _fit_filter(spec: VideoTrackSpec, width: int, height: int) -> str:
    if spec.fit == "cover":
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1"
        )
    return (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
    )


def prepare_video_base_chunk(
    project_dir: Path,
    spec: VideoTrackSpec,
    out_mp4: Path,
    *,
    width: int,
    height: int,
    fps: int,
    n_frames: int,
    crf: int = 16,
    ffmpeg_exe: str | None = None,
) -> Path:
    """Trim, crop, fit, retime, and frame-lock a real video clip to an exact silent base MP4."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    src = resolve_video_path(project_dir, spec.file)
    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    target_sec = max(1, n_frames) / max(1, fps)

    vf_parts: list[str] = []
    if spec.crop is not None:
        cx, cy, cw, ch = spec.crop
        vf_parts.append(f"crop={cw}:{ch}:{cx}:{cy}")
    vf_parts.append(_fit_filter(spec, width, height))
    if abs(spec.speed - 1.0) > 1e-4:
        vf_parts.append(f"setpts=PTS/{spec.speed:.6f}")
    vf_parts.append(f"fps={fps}")
    if not spec.loop:
        vf_parts.append(f"tpad=stop_mode=clone:stop_duration={target_sec + 2.0:.3f}")
    vf = ",".join(vf_parts)

    has_trim = spec.trim_start > 1e-6 or spec.trim_end is not None
    if spec.loop and has_trim:
        with tempfile.TemporaryDirectory(prefix="amv_vloop_") as tmp_dir:
            trimmed = Path(tmp_dir) / "trimmed.mp4"
            trim_cmd = [exe, "-v", "error", "-y"]
            if spec.trim_start > 1e-6:
                trim_cmd.extend(["-ss", f"{spec.trim_start:.4f}"])
            if spec.trim_end is not None:
                trim_cmd.extend(["-t", f"{spec.trim_end - spec.trim_start:.4f}"])
            trim_cmd.extend(
                [
                    "-i",
                    str(src),
                    "-an",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
                    "-crf",
                    str(max(12, crf - 2)),
                    "-pix_fmt",
                    "yuv420p",
                    str(trimmed),
                ]
            )
            subprocess.run(trim_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            cmd = [
                exe,
                "-v",
                "error",
                "-y",
                "-stream_loop",
                "-1",
                "-i",
                str(trimmed),
                "-vf",
                vf,
                "-an",
                "-frames:v",
                str(n_frames),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                str(crf),
                "-pix_fmt",
                "yuv420p",
                "-movie_timescale",
                str(DEFAULT_SAMPLE_RATE),
                str(out_mp4),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        return out_mp4

    cmd = [exe, "-v", "error", "-y"]
    if spec.loop:
        cmd.extend(["-stream_loop", "-1"])
    elif has_trim:
        if spec.trim_start > 1e-6:
            cmd.extend(["-ss", f"{spec.trim_start:.4f}"])
        if spec.trim_end is not None:
            cmd.extend(["-t", f"{spec.trim_end - spec.trim_start:.4f}"])
    cmd.extend(
        [
            "-i",
            str(src),
            "-vf",
            vf,
            "-an",
            "-frames:v",
            str(n_frames),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-movie_timescale",
            str(DEFAULT_SAMPLE_RATE),
            str(out_mp4),
        ]
    )
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out_mp4


def extract_video_preview_frames(
    project_dir: Path,
    spec: VideoTrackSpec,
    *,
    count: int = 3,
    max_width: int = 1280,
    ffmpeg_exe: str | None = None,
) -> list[str]:
    """Extract JPEG data-URI preview frames for styleframes & headless layout/motion audit."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    src = resolve_video_path(project_dir, spec.file)
    info = probe_clip_info(src, ffmpeg_exe=exe)
    clip_dur = max(0.05, info.duration_sec)
    start = min(max(0.0, spec.trim_start), max(0.0, clip_dur - 0.05))
    end = min(clip_dur, spec.trim_end) if spec.trim_end is not None else clip_dur
    span = max(0.05, end - start)

    n = max(1, count)
    if n == 1:
        fracs = [0.5]
    elif n == 3:
        fracs = [0.15, 0.50, 0.85]
    else:
        fracs = [i / max(1, n - 1) for i in range(n)]

    vf_parts: list[str] = []
    if spec.crop is not None:
        cx, cy, cw, ch = spec.crop
        vf_parts.append(f"crop={cw}:{ch}:{cx}:{cy}")
    vf_parts.append(f"scale='min({max_width},iw)':-2")
    vf = ",".join(vf_parts)

    uris: list[str] = []
    for frac in fracs:
        ts = min(max(0.0, clip_dur - 0.03), start + span * frac)
        proc = subprocess.run(
            [
                exe,
                "-v",
                "error",
                "-ss",
                f"{ts:.4f}",
                "-i",
                str(src),
                "-frames:v",
                "1",
                "-vf",
                vf,
                "-q:v",
                "3",
                "-f",
                "image2pipe",
                "-vcodec",
                "mjpeg",
                "-",
            ],
            capture_output=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            uris.append("data:image/jpeg;base64," + base64.b64encode(proc.stdout).decode("ascii"))
    if not uris:
        proc = subprocess.run(
            [
                exe,
                "-v",
                "error",
                "-i",
                str(src),
                "-frames:v",
                "1",
                "-vf",
                vf,
                "-q:v",
                "3",
                "-f",
                "image2pipe",
                "-vcodec",
                "mjpeg",
                "-",
            ],
            capture_output=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            uris.append("data:image/jpeg;base64," + base64.b64encode(proc.stdout).decode("ascii"))
    return uris


def extract_video_audio_f32le(
    project_dir: Path,
    spec: VideoTrackSpec,
    *,
    target_samples: int,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    ffmpeg_exe: str | None = None,
) -> np.ndarray | None:
    """Decode optional trimmed/retimed/looped audio from a video clip as stereo float32."""
    if spec.audio_gain <= 0.0 or target_samples <= 0:
        return None
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    src = resolve_video_path(project_dir, spec.file)
    info = probe_clip_info(src, ffmpeg_exe=exe)
    if not info.has_audio:
        return None

    target_sec = target_samples / max(1, sample_rate)
    fade_s = min(0.025, target_sec * 0.25)
    fade_out_st = max(0.0, target_sec - fade_s)
    af = (
        f"{_build_atempo_chain_wide(spec.speed)},"
        f"volume={spec.audio_gain:.4f},"
        f"afade=t=in:st=0:d={fade_s:.4f},"
        f"afade=t=out:st={fade_out_st:.4f}:d={fade_s:.4f},"
        f"aresample={sample_rate}"
    )

    def _decode(input_args: list[str]) -> np.ndarray:
        proc = subprocess.run(
            [
                exe,
                "-v",
                "error",
                *input_args,
                "-vn",
                "-af",
                af,
                "-t",
                f"{target_sec:.4f}",
                "-ar",
                str(sample_rate),
                "-ac",
                "2",
                "-f",
                "f32le",
                "-",
            ],
            capture_output=True,
            check=True,
        )
        raw = np.frombuffer(proc.stdout, dtype="<f4")
        usable = (raw.size // 2) * 2
        if usable == 0:
            return np.zeros((target_samples, 2), dtype=np.float32)
        arr = raw[:usable].reshape(-1, 2)
        if arr.shape[0] >= target_samples:
            return arr[:target_samples].copy()
        return np.pad(arr, ((0, target_samples - arr.shape[0]), (0, 0)))

    has_trim = spec.trim_start > 1e-6 or spec.trim_end is not None
    if spec.loop and has_trim:
        with tempfile.TemporaryDirectory(prefix="amv_aloop_") as tmp_dir:
            trimmed = Path(tmp_dir) / "trimmed.wav"
            trim_cmd = [exe, "-v", "error", "-y"]
            if spec.trim_start > 1e-6:
                trim_cmd.extend(["-ss", f"{spec.trim_start:.4f}"])
            if spec.trim_end is not None:
                trim_cmd.extend(["-t", f"{spec.trim_end - spec.trim_start:.4f}"])
            trim_cmd.extend(["-i", str(src), "-vn", "-ar", str(sample_rate), "-ac", "2", str(trimmed)])
            subprocess.run(trim_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            return _decode(["-stream_loop", "-1", "-i", str(trimmed)])

    in_args: list[str] = []
    if spec.loop:
        in_args.extend(["-stream_loop", "-1"])
    elif has_trim:
        if spec.trim_start > 1e-6:
            in_args.extend(["-ss", f"{spec.trim_start:.4f}"])
        if spec.trim_end is not None:
            in_args.extend(["-t", f"{spec.trim_end - spec.trim_start:.4f}"])
    in_args.extend(["-i", str(src)])
    return _decode(in_args)


def overlay_scene_video_audio_on_wav(
    base_wav: Path,
    out_wav: Path,
    manifest: dict,
    plans: list[dict],
    project_dir: Path,
    *,
    fps: int,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    ffmpeg_exe: str | None = None,
) -> bool:
    """Mix any scene `video.audio_gain > 0` audio beds onto a master WAV without touching dry voice."""
    from .paragraph import soft_clip

    scene_by_key = {sc["key"]: sc for sc in manifest.get("scenes") or []}
    active_items: list[tuple[dict, VideoTrackSpec]] = []
    for plan in plans:
        sc = scene_by_key.get(plan["scene_key"])
        if not sc or not sc.get("video"):
            continue
        spec = parse_video_spec(sc["video"], plan["scene_key"])
        if spec.audio_gain > 0.0:
            active_items.append((plan, spec))
    if not active_items:
        return False

    with wave.open(str(base_wav), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        n_frames = wf.getnframes()
        raw_i16 = np.frombuffer(wf.readframes(n_frames), dtype="<i2").astype(np.float32) / 32768.0
    if ch == 1:
        stereo = np.repeat(raw_i16[:, None], 2, axis=1)
    elif ch == 2:
        stereo = raw_i16.reshape(-1, 2)
    else:
        stereo = raw_i16.reshape(-1, ch)[:, :2]
    if sr != sample_rate:
        raise ValueError(f"Expected {sample_rate}Hz base WAV, got {sr}Hz.")

    total_samples = stereo.shape[0]
    mixed = stereo.copy()
    any_added = False
    for plan, spec in active_items:
        start_sample = int(round(plan["start_frame"] * sample_rate / fps))
        scene_samples = int(round(plan["n_frames"] * sample_rate / fps))
        if start_sample >= total_samples or scene_samples <= 0:
            continue
        seg = extract_video_audio_f32le(
            project_dir,
            spec,
            target_samples=scene_samples,
            sample_rate=sample_rate,
            ffmpeg_exe=ffmpeg_exe,
        )
        if seg is None:
            continue
        end_sample = min(total_samples, start_sample + seg.shape[0])
        mixed[start_sample:end_sample] += seg[: end_sample - start_sample]
        any_added = True

    if not any_added:
        return False

    clamped = np.clip(soft_clip(mixed, 0.85, 0.25), -1.0, 1.0)
    out_wav = Path(out_wav).resolve()
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setparams((2, 2, sample_rate, 0, "NONE", "not compressed"))
        wf.writeframes((clamped * 32767.0).astype("<i2").tobytes())
    return True
