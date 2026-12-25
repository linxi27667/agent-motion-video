"""Real-footage editing primitives, EDL compiler, auto color-grading, and hybrid motion compositing.

Adapted from video-use (MIT License, Copyright (c) 2026 Browser Use):
  - Per-segment extraction with grade & 30ms anti-pop audio fades
  - Uniform-FPS lossless concat (with automatic normalize fallback for mixed sources)
  - PTS-shifted code-motion overlays and subtitles-last compositing
  - Bit-depth-normalized ffmpeg signalstats auto-grading and two-pass -14 LUFS loudnorm
  - Extended with speed retiming (0.25x..4.0x) and audio alignment using imageio-ffmpeg.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import imageio_ffmpeg

DEFAULT_SAMPLE_RATE = 48000
DEFAULT_FADE_MS = 30.0
HDR_TRANSFERS = frozenset({"smpte2084", "arib-std-b67"})

TONEMAP_CHAIN = (
    "zscale=t=linear:npl=100,"
    "format=gbrpf32le,"
    "zscale=p=bt709,"
    "tonemap=tonemap=hable:desat=0,"
    "zscale=t=bt709:m=bt709:r=tv,"
    "format=yuv420p"
)

# Social-media loudness target (YouTube / Reels / TikTok / X / LinkedIn).
LOUDNORM_I = -14.0
LOUDNORM_TP = -1.0
LOUDNORM_LRA = 11.0

SUB_FORCE_STYLE = (
    "FontName=Helvetica,FontSize=18,Bold=1,"
    "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H00000000,"
    "BorderStyle=1,Outline=2,Shadow=0,"
    "Alignment=2,MarginV=90"
)

GRADE_PRESETS: dict[str, str] = {
    "subtle": "eq=contrast=1.03:saturation=0.98",
    "neutral_punch": (
        "eq=contrast=1.06:brightness=0.0:saturation=1.0,"
        "curves=master='0/0 0.25/0.23 0.75/0.77 1/1'"
    ),
    "warm_cinematic": (
        "eq=contrast=1.12:brightness=-0.02:saturation=0.88,"
        "colorbalance="
        "rs=0.02:gs=0.0:bs=-0.03:"
        "rm=0.04:gm=0.01:bm=-0.02:"
        "rh=0.08:gh=0.02:bh=-0.05,"
        "curves=master='0/0 0.25/0.22 0.75/0.78 1/1'"
    ),
    "none": "",
}

_VIDEO_LINE_RE = re.compile(r"Stream #\d+:\d+.*?: Video:\s*([^,\n]+)(.*)")
_AUDIO_LINE_RE = re.compile(r"Stream #\d+:\d+.*?: Audio:\s*([^,\n]+)(.*)")
_DIM_RE = re.compile(r"\b(\d{2,5})x(\d{2,5})\b")
_FPS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*fps")
_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_ROTATION_RE = re.compile(r"rotation of\s*(-?\d+(?:\.\d+)?)\s*degrees|rotate\s*:\s*(-?\d+)", re.IGNORECASE)
_TRANSFER_RE = re.compile(r"\b(smpte2084|arib-std-b67|bt709|bt2020)\b", re.IGNORECASE)


@dataclass
class ClipInfo:
    """Normalized media stream properties extracted via ffmpeg/ffprobe."""

    path: str
    duration_sec: float
    width: int
    height: int
    fps: str
    has_audio: bool
    rotation_deg: int = 0
    color_transfer: str = ""
    video_codec: str = ""
    audio_codec: str = ""
    audio_sample_rate: int = 0
    audio_channels: int = 0

    @property
    def is_portrait(self) -> bool:
        return self.height > self.width

    @property
    def is_hdr(self) -> bool:
        return self.color_transfer.lower() in HDR_TRANSFERS

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "duration_sec": round(self.duration_sec, 4),
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "has_audio": self.has_audio,
            "is_portrait": self.is_portrait,
            "rotation_deg": self.rotation_deg,
            "color_transfer": self.color_transfer or None,
            "is_hdr": self.is_hdr,
            "video_codec": self.video_codec or None,
            "audio_codec": self.audio_codec or None,
        }


def parse_fps(value: str | float | int) -> str:
    """Validate and canonicalize an ffmpeg frame-rate string or number as a bounded rational."""
    text = str(value).strip()
    if len(text) > 32 or not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+)?|[0-9]+/[0-9]+)", text):
        raise ValueError(f"FPS must be a positive number or rational (got {value!r}).")
    try:
        rate = Fraction(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"Invalid FPS value: {value!r}") from exc
    if rate <= 0:
        raise ValueError("FPS must be greater than zero.")
    max_component = 2_147_483_647
    if rate.numerator > max_component or rate.denominator > max_component:
        raise ValueError("FPS precision or magnitude exceeds AVRational limits.")
    return f"{rate.numerator}/{rate.denominator}"


def _fps_float(fps_expr: str) -> float:
    frac = Fraction(parse_fps(fps_expr))
    return float(frac)


def _ffmpeg_has_filter(filter_name: str, ffmpeg_exe: str) -> bool:
    proc = subprocess.run(
        [ffmpeg_exe, "-hide_banner", "-filters"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return bool(re.search(rf"\b{re.escape(filter_name)}\b", proc.stdout))


def _resolve_ffprobe() -> str | None:
    return shutil.which("ffprobe")


def _escape_filter_path(path: Path) -> str:
    """Escape a filesystem path for ffmpeg filter options on Windows/POSIX."""
    return path.resolve().as_posix().replace(":", r"\:").replace("'", r"\'")


def get_grade_preset(name: str) -> str:
    """Return the ffmpeg filter string for a named color-grade preset."""
    if name not in GRADE_PRESETS:
        raise KeyError(f"Unknown grade preset '{name}'. Available: {', '.join(sorted(GRADE_PRESETS))}")
    return GRADE_PRESETS[name]


def resolve_grade_filter(grade_field: str | None) -> str:
    """Resolve a preset name, raw ffmpeg filter string, or 'auto' sentinel."""
    if not grade_field:
        return ""
    if grade_field == "auto":
        return "__AUTO__"
    if re.fullmatch(r"[a-zA-Z0-9_\-]+", grade_field):
        return get_grade_preset(grade_field)
    return grade_field


def build_atempo_chain(speed: float) -> str:
    """Build chained ffmpeg atempo filters for any positive playback speed."""
    if not math.isfinite(speed) or speed < 0.25 or speed > 4.0:
        raise ValueError(f"speed must be in [0.25, 4.0], got {speed}")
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


def probe_clip_info(video_path: Path, ffmpeg_exe: str | None = None) -> ClipInfo:
    """Probe dimensions, rational FPS, duration, audio presence, rotation, and HDR transfer."""
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Media file not found: {video_path}")
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()

    width = height = rotation_deg = 0
    duration_sec = 0.0
    fps = "30/1"
    has_audio = False
    color_transfer = video_codec = audio_codec = ""
    audio_sample_rate = audio_channels = 0

    ffprobe = _resolve_ffprobe()
    if ffprobe:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(video_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            duration_sec = float((data.get("format") or {}).get("duration") or 0.0)
            for stream in data.get("streams") or []:
                stype = stream.get("codec_type")
                if stype == "video" and not width:
                    width = int(stream.get("width") or 0)
                    height = int(stream.get("height") or 0)
                    video_codec = str(stream.get("codec_name") or "")
                    color_transfer = str(stream.get("color_transfer") or "")
                    if not duration_sec:
                        duration_sec = float(stream.get("duration") or 0.0)
                    for field in ("avg_frame_rate", "r_frame_rate"):
                        val = stream.get(field)
                        if val and val != "0/0":
                            try:
                                fps = parse_fps(val)
                                break
                            except ValueError:
                                continue
                    for side in stream.get("side_data_list") or []:
                        if side.get("rotation") is not None:
                            rotation_deg = int(round(float(side["rotation"]))) % 360
                            break
                    if rotation_deg in (90, 270):
                        width, height = height, width
                elif stype == "audio" and not has_audio:
                    has_audio = True
                    audio_codec = str(stream.get("codec_name") or "")
                    audio_sample_rate = int(stream.get("sample_rate") or 0)
                    audio_channels = int(stream.get("channels") or 0)
            return ClipInfo(
                path=str(video_path.resolve()),
                duration_sec=duration_sec,
                width=width,
                height=height,
                fps=fps,
                has_audio=has_audio,
                rotation_deg=rotation_deg,
                color_transfer=color_transfer,
                video_codec=video_codec,
                audio_codec=audio_codec,
                audio_sample_rate=audio_sample_rate,
                audio_channels=audio_channels,
            )

    # Pure ffmpeg fallback (always available via imageio-ffmpeg).
    proc = subprocess.run(
        [exe, "-i", str(video_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    stderr = proc.stderr
    if d_match := _DURATION_RE.search(stderr):
        h, m, s = int(d_match.group(1)), int(d_match.group(2)), float(d_match.group(3))
        duration_sec = h * 3600 + m * 60 + s
    if v_match := _VIDEO_LINE_RE.search(stderr):
        video_codec = v_match.group(1).strip().split()[0]
        rest = v_match.group(2)
        if dim_match := _DIM_RE.search(rest):
            width, height = int(dim_match.group(1)), int(dim_match.group(2))
        if fps_match := _FPS_RE.search(rest):
            fps = parse_fps(fps_match.group(1))
        if tr_match := _TRANSFER_RE.search(rest):
            color_transfer = tr_match.group(1).lower()
    if rot_match := _ROTATION_RE.search(stderr):
        raw_rot = rot_match.group(1) or rot_match.group(2)
        rotation_deg = int(round(float(raw_rot))) % 360
        if rotation_deg in (90, 270):
            width, height = height, width
    if a_match := _AUDIO_LINE_RE.search(stderr):
        has_audio = True
        audio_codec = a_match.group(1).strip().split()[0]
        a_rest = a_match.group(2)
        if hz_m := re.search(r"(\d{4,6})\s*Hz", a_rest):
            audio_sample_rate = int(hz_m.group(1))
        if "stereo" in a_rest.lower():
            audio_channels = 2
        elif "mono" in a_rest.lower():
            audio_channels = 1

    return ClipInfo(
        path=str(video_path.resolve()),
        duration_sec=duration_sec,
        width=width,
        height=height,
        fps=fps,
        has_audio=has_audio,
        rotation_deg=rotation_deg,
        color_transfer=color_transfer,
        video_codec=video_codec,
        audio_codec=audio_codec,
        audio_sample_rate=audio_sample_rate,
        audio_channels=audio_channels,
    )


def _sample_frame_stats(
    video: Path,
    start: float,
    duration: float,
    n_samples: int = 10,
    ffmpeg_exe: str | None = None,
) -> dict[str, float]:
    """Sample frames via ffmpeg signalstats and normalize luma/saturation into [0, 1]."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    fps = max(0.5, min(n_samples / max(duration, 0.1), 10.0))

    with tempfile.NamedTemporaryFile(mode="w+", suffix=".txt", delete=False) as tmp:
        meta_path = Path(tmp.name)

    try:
        escaped_meta = _escape_filter_path(meta_path)
        cmd = [
            exe,
            "-y",
            "-hide_banner",
            "-nostats",
            "-ss",
            f"{start:.3f}",
            "-i",
            str(video),
            "-t",
            f"{max(0.1, duration):.3f}",
            "-vf",
            f"fps={fps:.2f},signalstats,metadata=print:file='{escaped_meta}'",
            "-f",
            "null",
            "-",
        ]
        subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        y_avgs: list[float] = []
        y_mins: list[float] = []
        y_maxs: list[float] = []
        sat_avgs: list[float] = []
        bit_depth = 8

        def _parse_val(line: str) -> float | None:
            try:
                return float(line.rsplit("=", 1)[1])
            except (ValueError, IndexError):
                return None

        if meta_path.exists():
            for raw_line in meta_path.read_text(encoding="utf-8", errors="replace").splitlines():
                line = raw_line.strip()
                if "lavfi.signalstats.YBITDEPTH" in line and (v := _parse_val(line)) is not None:
                    bit_depth = int(v)
                elif "lavfi.signalstats.YAVG" in line and (v := _parse_val(line)) is not None:
                    y_avgs.append(v)
                elif "lavfi.signalstats.YMIN" in line and (v := _parse_val(line)) is not None:
                    y_mins.append(v)
                elif "lavfi.signalstats.YMAX" in line and (v := _parse_val(line)) is not None:
                    y_maxs.append(v)
                elif "lavfi.signalstats.SATAVG" in line and (v := _parse_val(line)) is not None:
                    sat_avgs.append(v)

        if not y_avgs:
            return {"y_mean": 0.5, "y_std": 0.18, "sat_mean": 0.25}

        max_val = float((2**bit_depth) - 1)
        y_mean = (sum(y_avgs) / len(y_avgs)) / max_val
        y_range = (
            ((sum(y_maxs) / len(y_maxs)) - (sum(y_mins) / len(y_mins))) / max_val
            if y_maxs and y_mins
            else 0.7
        )
        sat_mean = ((sum(sat_avgs) / len(sat_avgs)) / max_val) if sat_avgs else 0.25
        return {"y_mean": y_mean, "y_std": y_range / 4.0, "sat_mean": sat_mean}
    finally:
        meta_path.unlink(missing_ok=True)


def auto_grade_for_clip(
    video: Path,
    start: float = 0.0,
    duration: float | None = None,
    ffmpeg_exe: str | None = None,
) -> tuple[str, dict[str, float]]:
    """Compute a bounded, neutral corrective ffmpeg `eq=` filter for a clip range."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    if duration is None:
        info = probe_clip_info(video, ffmpeg_exe=exe)
        duration = max(0.1, info.duration_sec - start)
    stats = _sample_frame_stats(Path(video), start, duration, ffmpeg_exe=exe)
    y_mean = stats["y_mean"]
    y_range = stats["y_std"] * 4.0
    sat_mean = stats["sat_mean"]

    if y_range < 0.65:
        t = max(0.0, min(1.0, (y_range - 0.50) / 0.15))
        contrast_adj = 1.08 - 0.05 * t
    else:
        contrast_adj = 1.03

    gamma_adj = 1.0
    if y_mean < 0.42:
        t = max(0.0, min(1.0, (y_mean - 0.30) / 0.12))
        gamma_adj = 1.10 - 0.08 * t
    elif y_mean > 0.60:
        gamma_adj = 0.97

    sat_adj = 0.98
    if sat_mean < 0.18:
        sat_adj = 1.04
    elif sat_mean > 0.38:
        sat_adj = 0.96

    contrast_adj = max(0.94, min(1.08, contrast_adj))
    gamma_adj = max(0.94, min(1.10, gamma_adj))
    sat_adj = max(0.94, min(1.06, sat_adj))

    eq_parts: list[str] = []
    if abs(contrast_adj - 1.0) > 0.005:
        eq_parts.append(f"contrast={contrast_adj:.3f}")
    if abs(gamma_adj - 1.0) > 0.005:
        eq_parts.append(f"gamma={gamma_adj:.3f}")
    if abs(sat_adj - 1.0) > 0.005:
        eq_parts.append(f"saturation={sat_adj:.3f}")
    filter_string = ("eq=" + ":".join(eq_parts)) if eq_parts else ""
    return filter_string, stats


def apply_grade(
    input_path: Path,
    output_path: Path,
    grade: str | None = "auto",
    *,
    crf: int = 18,
    preset: str = "fast",
    ffmpeg_exe: str | None = None,
) -> dict:
    """Apply a named preset, raw ffmpeg filter, or auto correction to a clip."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    input_path = Path(input_path).resolve()
    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    resolved = resolve_grade_filter(grade)
    stats: dict[str, float] | None = None
    if resolved == "__AUTO__":
        filter_str, stats = auto_grade_for_clip(input_path, ffmpeg_exe=exe)
    else:
        filter_str = resolved

    if not filter_str:
        cmd = [exe, "-y", "-i", str(input_path), "-c", "copy", str(output_path)]
    else:
        cmd = [
            exe,
            "-y",
            "-i",
            str(input_path),
            "-vf",
            filter_str,
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return {"output": str(output_path), "filter": filter_str, "stats": stats}


def _scale_pad_filter(info: ClipInfo, width: int | None, height: int | None, draft: bool) -> str:
    if width and height:
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
        )
    if draft:
        return "scale=-2:1280" if info.is_portrait else "scale=1280:-2"
    return "scale=-2:1920" if info.is_portrait else "scale=1920:-2"


def trim_clip(
    source: Path,
    out_path: Path,
    start_sec: float = 0.0,
    end_sec: float | None = None,
    *,
    duration_sec: float | None = None,
    speed: float = 1.0,
    grade: str | None = None,
    width: int | None = None,
    height: int | None = None,
    fps: str | float | int | None = None,
    fade_ms: float = DEFAULT_FADE_MS,
    preview: bool = False,
    draft: bool = False,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Trim, optionally retime/grade/scale, and bake edge audio fades onto a footage segment."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    source = Path(source).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    info = probe_clip_info(source, ffmpeg_exe=exe)
    if start_sec < 0:
        raise ValueError(f"start_sec must be >= 0, got {start_sec}")
    if end_sec is not None and duration_sec is not None:
        raise ValueError("Specify either end_sec or duration_sec, not both.")
    if end_sec is not None:
        src_dur = end_sec - start_sec
    elif duration_sec is not None:
        src_dur = duration_sec
    else:
        src_dur = max(0.0, info.duration_sec - start_sec)
    if src_dur <= 0:
        raise ValueError(f"Segment duration must be positive (got {src_dur:.3f}s).")
    if not math.isfinite(speed) or speed < 0.25 or speed > 4.0:
        raise ValueError(f"speed must be in [0.25, 4.0], got {speed}")

    out_dur = src_dur / speed
    out_rate = parse_fps(fps) if fps is not None else info.fps

    resolved_grade = resolve_grade_filter(grade)
    if resolved_grade == "__AUTO__":
        grade_filter, _ = auto_grade_for_clip(source, start=start_sec, duration=src_dur, ffmpeg_exe=exe)
    else:
        grade_filter = resolved_grade

    vf_parts: list[str] = []
    if info.is_hdr and _ffmpeg_has_filter("zscale", exe):
        vf_parts.append(TONEMAP_CHAIN)
    vf_parts.append(_scale_pad_filter(info, width, height, draft))
    if grade_filter:
        vf_parts.append(grade_filter)
    if abs(speed - 1.0) > 1e-4:
        vf_parts.append(f"setpts=PTS/{speed:.6f}")
    vf = ",".join(vf_parts)

    fade_s = max(0.0, min(fade_ms / 1000.0, out_dur * 0.45))
    fade_out_st = max(0.0, out_dur - fade_s)
    af_fade = f"afade=t=in:st=0:d={fade_s:.4f},afade=t=out:st={fade_out_st:.4f}:d={fade_s:.4f}" if fade_s > 0 else "anull"

    if draft:
        preset, crf = "ultrafast", "28"
    elif preview:
        preset, crf = "medium", "22"
    else:
        preset, crf = "fast", "20"

    if info.has_audio:
        af = f"{build_atempo_chain(speed)},{af_fade},aresample={sample_rate}"
        audio_inputs: list[str] = []
        audio_map = ["-map", "0:v:0", "-map", "0:a:0", "-af", af]
    else:
        # Synthesize silent stereo audio so downstream concat never drops audio tracks.
        audio_inputs = ["-f", "lavfi", "-t", f"{out_dur:.4f}", "-i", f"anullsrc=r={sample_rate}:cl=stereo"]
        audio_map = ["-map", "0:v:0", "-map", "1:a:0", "-shortest"]

    cmd = [
        exe,
        "-y",
        "-ss",
        f"{start_sec:.3f}",
        "-t",
        f"{src_dur:.3f}",
        "-i",
        str(source),
        *audio_inputs,
        *audio_map,
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        crf,
        "-pix_fmt",
        "yuv420p",
        "-r",
        out_rate,
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        str(sample_rate),
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        str(out_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return {
        "source": str(source),
        "output": str(out_path),
        "start_sec": round(start_sec, 4),
        "src_duration_sec": round(src_dur, 4),
        "out_duration_sec": round(out_dur, 4),
        "speed": speed,
        "fps": out_rate,
        "grade_filter": grade_filter,
        "has_source_audio": info.has_audio,
    }


def concat_clips(
    clip_paths: list[Path],
    out_path: Path,
    *,
    width: int | None = None,
    height: int | None = None,
    fps: str | float | int | None = None,
    crf: int = 20,
    preset: str = "fast",
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Concatenate clips losslessly when uniform, or normalize & concat when specs differ."""
    if not clip_paths:
        raise ValueError("clip_paths must not be empty.")
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    resolved = [Path(p).resolve() for p in clip_paths]
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    infos = [probe_clip_info(p, ffmpeg_exe=exe) for p in resolved]
    uniform_video = (
        len(
            {
                (
                    i.width,
                    i.height,
                    _fps_float(i.fps),
                    i.video_codec,
                    i.audio_codec,
                    i.audio_sample_rate,
                    i.audio_channels,
                )
                for i in infos
            }
        )
        == 1
        and all(i.has_audio for i in infos)
    )
    wants_override = width is not None or height is not None or fps is not None

    if uniform_video and not wants_override:
        with tempfile.NamedTemporaryFile("w", suffix=".concat.txt", delete=False, encoding="utf-8") as tmp:
            concat_file = Path(tmp.name)
            for p in resolved:
                escaped = p.as_posix().replace("'", r"'\''")
                tmp.write(f"file '{escaped}'\n")
        try:
            subprocess.run(
                [
                    exe,
                    "-y",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(concat_file),
                    "-c",
                    "copy",
                    "-movflags",
                    "+faststart",
                    str(out_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
        finally:
            concat_file.unlink(missing_ok=True)
        return {"output": str(out_path), "mode": "stream_copy", "clip_count": len(resolved)}

    target_w = width or infos[0].width or 1920
    target_h = height or infos[0].height or 1080
    target_fps = parse_fps(fps) if fps is not None else infos[0].fps

    with tempfile.TemporaryDirectory(prefix="amv_concat_") as tmp_dir:
        norm_paths: list[Path] = []
        for idx, p in enumerate(resolved):
            dst = Path(tmp_dir) / f"norm_{idx:03d}.mp4"
            trim_clip(
                p,
                dst,
                width=target_w,
                height=target_h,
                fps=target_fps,
                fade_ms=10.0,
                sample_rate=sample_rate,
                ffmpeg_exe=exe,
            )
            norm_paths.append(dst)
        concat_file = Path(tmp_dir) / "list.txt"
        concat_file.write_text(
            "".join(f"file '{p.as_posix()}'\n" for p in norm_paths),
            encoding="utf-8",
        )
        subprocess.run(
            [
                exe,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(out_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
    return {
        "output": str(out_path),
        "mode": "normalized_concat",
        "clip_count": len(resolved),
        "width": target_w,
        "height": target_h,
        "fps": target_fps,
    }


def measure_loudness(video_path: Path, ffmpeg_exe: str | None = None) -> dict[str, str] | None:
    """Run ffmpeg EBU R128 loudnorm pass 1 and return parsed JSON measurements."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    af = f"loudnorm=I={LOUDNORM_I}:TP={LOUDNORM_TP}:LRA={LOUDNORM_LRA}:print_format=json"
    proc = subprocess.run(
        [exe, "-y", "-hide_banner", "-nostats", "-i", str(video_path), "-af", af, "-vn", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    stderr = proc.stderr
    start = stderr.rfind("{")
    end = stderr.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        data = json.loads(stderr[start : end + 1])
    except json.JSONDecodeError:
        return None
    needed = {"input_i", "input_tp", "input_lra", "input_thresh", "target_offset"}
    return data if needed.issubset(data.keys()) else None


def apply_loudnorm_two_pass(
    input_path: Path,
    output_path: Path,
    *,
    preview: bool = False,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Normalize loudness to -14 LUFS / -1 dBTP / LRA 11 (two-pass unless preview=True)."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    input_path = Path(input_path).resolve()
    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    measurement = None if preview else measure_loudness(input_path, ffmpeg_exe=exe)
    if measurement is None:
        af = f"loudnorm=I={LOUDNORM_I}:TP={LOUDNORM_TP}:LRA={LOUDNORM_LRA}"
        mode = "1-pass"
    else:
        af = (
            f"loudnorm=I={LOUDNORM_I}:TP={LOUDNORM_TP}:LRA={LOUDNORM_LRA}"
            f":measured_I={measurement['input_i']}"
            f":measured_TP={measurement['input_tp']}"
            f":measured_LRA={measurement['input_lra']}"
            f":measured_thresh={measurement['input_thresh']}"
            f":offset={measurement['target_offset']}"
            ":linear=true"
        )
        mode = "2-pass"

    subprocess.run(
        [
            exe,
            "-y",
            "-hide_banner",
            "-nostats",
            "-i",
            str(input_path),
            "-c:v",
            "copy",
            "-af",
            af,
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            str(sample_rate),
            "-movflags",
            "+faststart",
            str(output_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    return {"output": str(output_path), "mode": mode, "measured": measurement}


def align_audio_to_video(
    video_path: Path,
    audio_path: Path,
    out_path: Path,
    *,
    mode: str = "replace",
    offset_sec: float = 0.0,
    gain_db: float = 0.0,
    base_gain_db: float = 0.0,
    loudnorm: bool = False,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Align external audio (voiceover/BGM/SFX) to a video track by offset, replacing or mixing."""
    if mode not in {"replace", "mix"}:
        raise ValueError(f"mode must be 'replace' or 'mix', got {mode!r}")
    if offset_sec < 0:
        raise ValueError("offset_sec must be >= 0.")
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    video_path = Path(video_path).resolve()
    audio_path = Path(audio_path).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    info = probe_clip_info(video_path, ffmpeg_exe=exe)
    delay_ms = int(round(offset_sec * 1000.0))
    target_dur = max(0.1, info.duration_sec)
    ext_chain = f"volume={gain_db:.2f}dB"
    if delay_ms > 0:
        ext_chain = f"adelay={delay_ms}|{delay_ms},{ext_chain}"
    ext_chain = f"{ext_chain},apad=whole_dur={target_dur:.4f},atrim=0:{target_dur:.4f},aresample={sample_rate}"

    if mode == "replace" or not info.has_audio:
        filter_complex = f"[1:a]{ext_chain}[outa]"
    else:
        base_chain = f"volume={base_gain_db:.2f}dB,apad=whole_dur={target_dur:.4f},atrim=0:{target_dur:.4f},aresample={sample_rate}"
        filter_complex = f"[0:a]{base_chain}[ba];[1:a]{ext_chain}[ea];[ba][ea]amix=inputs=2:duration=first:normalize=0[outa]"

    target_tmp = out_path.with_suffix(".prealign.mp4") if loudnorm else out_path
    try:
        subprocess.run(
            [
                exe,
                "-y",
                "-i",
                str(video_path),
                "-i",
                str(audio_path),
                "-filter_complex",
                filter_complex,
                "-map",
                "0:v:0",
                "-map",
                "[outa]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                str(sample_rate),
                "-ac",
                "2",
                "-movflags",
                "+faststart",
                str(target_tmp),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        if loudnorm:
            apply_loudnorm_two_pass(target_tmp, out_path, sample_rate=sample_rate, ffmpeg_exe=exe)
    finally:
        if loudnorm:
            target_tmp.unlink(missing_ok=True)
    return {
        "video": str(video_path),
        "audio": str(audio_path),
        "output": str(out_path),
        "mode": mode,
        "offset_sec": offset_sec,
        "duration_sec": round(target_dur, 4),
        "loudnorm": loudnorm,
    }


def composite_overlays(
    base_video: Path,
    overlays: list[dict],
    out_path: Path,
    *,
    base_dir: Path | None = None,
    subtitles_path: Path | None = None,
    force_style: str = SUB_FORCE_STYLE,
    loudnorm: bool = False,
    crf: int = 18,
    preset: str = "fast",
    ffmpeg_exe: str | None = None,
) -> dict:
    """Composite PTS-shifted code-motion overlays onto base footage and burn subtitles last."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    base_video = Path(base_video).resolve()
    out_path = Path(out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    root = (base_dir or base_video.parent).resolve()

    has_overlays = bool(overlays)
    has_subs = subtitles_path is not None and Path(subtitles_path).exists()
    base_info = probe_clip_info(base_video, ffmpeg_exe=exe)

    if not has_overlays and not has_subs:
        if loudnorm:
            apply_loudnorm_two_pass(base_video, out_path, ffmpeg_exe=exe)
        elif base_video != out_path:
            shutil.copy2(base_video, out_path)
        return {"output": str(out_path), "overlay_count": 0, "subtitles": False, "loudnorm": loudnorm}

    inputs: list[str] = ["-i", str(base_video)]
    filter_parts: list[str] = []
    for ov in overlays:
        ov_path = Path(ov["file"])
        if not ov_path.is_absolute():
            ov_path = (root / ov_path).resolve()
        if not ov_path.exists():
            raise FileNotFoundError(f"Overlay file not found: {ov_path}")
        inputs.extend(["-i", str(ov_path)])

    current = "[0:v]"
    for idx, ov in enumerate(overlays, start=1):
        start_t = float(ov.get("start_in_output", ov.get("start_sec", 0.0)))
        dur = ov.get("duration", ov.get("duration_sec"))
        if dur is None:
            dur = probe_clip_info(Path(inputs[2 * idx + 1]), ffmpeg_exe=exe).duration_sec
        end_t = start_t + float(dur)
        x_expr = str(ov.get("x", "0"))
        y_expr = str(ov.get("y", "0"))
        opacity = float(ov.get("opacity", 1.0))
        prep = f"[{idx}:v]setpts=PTS-STARTPTS+{start_t:.4f}/TB"
        if opacity < 0.999:
            prep += f",format=rgba,colorchannelmixer=aa={max(0.0, min(1.0, opacity)):.3f}"
        if (ow := ov.get("width")) and (oh := ov.get("height")):
            prep += f",scale={int(ow)}:{int(oh)}"
        prep += f"[ov{idx}]"
        filter_parts.append(prep)
        nxt = f"[v{idx}]"
        filter_parts.append(
            f"{current}[ov{idx}]overlay=x={x_expr}:y={y_expr}:enable='between(t,{start_t:.3f},{end_t:.3f})'{nxt}"
        )
        current = nxt

    if has_subs:
        sub_escaped = _escape_filter_path(Path(subtitles_path))  # type: ignore[arg-type]
        filter_parts.append(f"{current}subtitles='{sub_escaped}':force_style='{force_style}'[outv]")
    else:
        filter_parts.append(f"{current}null[outv]")

    target_tmp = out_path.with_suffix(".precomp.mp4") if loudnorm else out_path
    cmd = [
        exe,
        "-y",
        *inputs,
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[outv]",
        *(["-map", "0:a"] if base_info.has_audio else []),
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        *(["-c:a", "copy"] if base_info.has_audio else []),
        "-movflags",
        "+faststart",
        str(target_tmp),
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if loudnorm:
            apply_loudnorm_two_pass(target_tmp, out_path, ffmpeg_exe=exe)
    finally:
        if loudnorm:
            target_tmp.unlink(missing_ok=True)
    return {
        "output": str(out_path),
        "overlay_count": len(overlays),
        "subtitles": has_subs,
        "loudnorm": loudnorm,
    }


def render_edl(
    edl_source: Path | dict,
    out_path: Path,
    *,
    fps: str | float | int | None = None,
    width: int | None = None,
    height: int | None = None,
    preview: bool = False,
    draft: bool = False,
    loudnorm: bool = True,
    work_dir: Path | None = None,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Compile a video-use-compatible EDL (live footage + motion clips) into a finished MP4."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    out_path = Path(out_path).resolve()
    if isinstance(edl_source, dict):
        edl = edl_source
        edit_dir = Path.cwd()
    else:
        edl_path = Path(edl_source).resolve()
        if not edl_path.exists():
            raise FileNotFoundError(f"EDL not found: {edl_path}")
        edl = json.loads(edl_path.read_text(encoding="utf-8"))
        edit_dir = edl_path.parent

    sources = edl.get("sources") or {}
    ranges = edl.get("ranges") or []
    if not sources or not ranges:
        raise ValueError("EDL must contain non-empty 'sources' and 'ranges'.")

    def _resolve_src(val: str) -> Path:
        p = Path(val)
        return p if p.is_absolute() else (edit_dir / p).resolve()

    first_src = _resolve_src(sources[ranges[0]["source"]])
    first_info = probe_clip_info(first_src, ffmpeg_exe=exe)
    out_rate = parse_fps(fps) if fps is not None else (parse_fps(edl["fps"]) if edl.get("fps") else first_info.fps)
    target_w = width or edl.get("width")
    target_h = height or edl.get("height")
    if target_w is None or target_h is None:
        if draft:
            target_w, target_h = (720, 1280) if first_info.is_portrait else (1280, 720)
        elif first_info.width and first_info.height:
            target_w, target_h = first_info.width, first_info.height
        else:
            target_w, target_h = (1080, 1920) if first_info.is_portrait else (1920, 1080)

    managed_tmp = tempfile.TemporaryDirectory(prefix="amv_edl_") if work_dir is None else None
    scratch = Path(work_dir) if work_dir is not None else Path(managed_tmp.name)  # type: ignore[union-attr]
    scratch.mkdir(parents=True, exist_ok=True)
    try:
        seg_paths: list[Path] = []
        seg_reports: list[dict] = []
        default_grade = edl.get("grade")
        for idx, rng in enumerate(ranges):
            src_name = rng["source"]
            if src_name not in sources:
                raise KeyError(f"EDL range[{idx}] references unknown source '{src_name}'.")
            src_path = _resolve_src(sources[src_name])
            seg_out = scratch / f"seg_{idx:03d}_{src_name}.mp4"
            rep = trim_clip(
                src_path,
                seg_out,
                start_sec=float(rng.get("start", 0.0)),
                end_sec=float(rng["end"]) if "end" in rng else None,
                duration_sec=float(rng["duration"]) if "duration" in rng else None,
                speed=float(rng.get("speed", 1.0)),
                grade=rng.get("grade", default_grade),
                width=int(target_w),
                height=int(target_h),
                fps=out_rate,
                preview=preview,
                draft=draft,
                ffmpeg_exe=exe,
            )
            seg_paths.append(seg_out)
            seg_reports.append(rep)

        base_mp4 = scratch / "base.mp4"
        concat_clips(seg_paths, base_mp4, ffmpeg_exe=exe)

        if audio_cfg := edl.get("audio_align"):
            aligned_mp4 = scratch / "aligned.mp4"
            align_audio_to_video(
                base_mp4,
                _resolve_src(audio_cfg["file"]),
                aligned_mp4,
                mode=audio_cfg.get("mode", "mix"),
                offset_sec=float(audio_cfg.get("offset_sec", 0.0)),
                gain_db=float(audio_cfg.get("gain_db", 0.0)),
                base_gain_db=float(audio_cfg.get("base_gain_db", 0.0)),
                loudnorm=False,
                ffmpeg_exe=exe,
            )
            base_mp4 = aligned_mp4

        subs_path: Path | None = None
        if raw_subs := edl.get("subtitles"):
            cand = _resolve_src(raw_subs)
            if not cand.exists():
                raise FileNotFoundError(f"EDL subtitles file not found: {cand}")
            subs_path = cand

        overlays = edl.get("overlays") or []
        comp = composite_overlays(
            base_mp4,
            overlays,
            out_path,
            base_dir=edit_dir,
            subtitles_path=subs_path,
            loudnorm=loudnorm,
            ffmpeg_exe=exe,
        )
        total_dur = sum(r["out_duration_sec"] for r in seg_reports)
        return {
            "output": str(out_path),
            "segment_count": len(seg_reports),
            "duration_sec": round(total_dur, 4),
            "width": int(target_w),
            "height": int(target_h),
            "fps": out_rate,
            "overlay_count": comp["overlay_count"],
            "subtitles": comp["subtitles"],
            "loudnorm": loudnorm,
        }
    finally:
        if managed_tmp is not None:
            managed_tmp.cleanup()
