"""Vibe-Coding beat-grid calculator, procedural minimal electronic BGM synthesizer, and ffmpeg auto-ducker."""

from __future__ import annotations

import array
import math
import shutil
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg

from .narration import probe_media_duration

# Iconic Vibe-Coding / "We Never" minimal electronic rhythm constants:
# 1.06285s beat (~56.45 BPM half-time / 112.9 BPM pulse), 4.2514s 4-beat bar, 0.092s downbeat offset.
DEFAULT_BEAT_SEC = 1.0628
DEFAULT_BAR_BEATS = 4
DEFAULT_BEAT_OFFSET_SEC = 0.092
DEFAULT_BUNDLED_BGM_PATH = Path(__file__).resolve().parent / "assets" / "default_bgm.mp3"


def get_default_bgm_path() -> Path:
    """Return the built-in signature project BGM track (`assets/default_bgm.mp3`)."""
    if not DEFAULT_BUNDLED_BGM_PATH.exists():
        raise FileNotFoundError(f"Bundled project BGM not found: {DEFAULT_BUNDLED_BGM_PATH}")
    return DEFAULT_BUNDLED_BGM_PATH


def resolve_beat_sec(beat_sec: float = DEFAULT_BEAT_SEC, bpm: float | None = None) -> float:
    """Resolve beat period in seconds from either beat_sec or BPM."""
    if bpm is not None:
        if bpm <= 0:
            raise ValueError(f"bpm must be positive, got {bpm}")
        return 60.0 / bpm
    if beat_sec <= 0:
        raise ValueError(f"beat_sec must be positive, got {beat_sec}")
    return beat_sec


def build_beat_grid(
    duration_sec: float,
    beat_sec: float = DEFAULT_BEAT_SEC,
    offset_sec: float = DEFAULT_BEAT_OFFSET_SEC,
    beats_per_bar: int = DEFAULT_BAR_BEATS,
    bpm: float | None = None,
) -> dict:
    """Compute exact beat and bar timestamps across a target video duration."""
    if duration_sec <= 0:
        raise ValueError("duration_sec must be positive")
    if beats_per_bar < 1:
        raise ValueError("beats_per_bar must be >= 1")
    period = resolve_beat_sec(beat_sec=beat_sec, bpm=bpm)
    bar_sec = period * beats_per_bar

    beats: list[dict] = []
    bars: list[float] = []
    idx = 0
    while True:
        t = offset_sec + idx * period
        if t > duration_sec + 1e-6:
            break
        if t >= 0.0:
            is_downbeat = (idx % beats_per_bar) == 0
            t_round = round(t, 4)
            beats.append(
                {
                    "beat_index": idx,
                    "bar_index": idx // beats_per_bar,
                    "beat_in_bar": (idx % beats_per_bar) + 1,
                    "time_sec": t_round,
                    "is_downbeat": is_downbeat,
                }
            )
            if is_downbeat:
                bars.append(t_round)
        idx += 1

    return {
        "duration_sec": round(duration_sec, 4),
        "beat_sec": round(period, 6),
        "bar_sec": round(bar_sec, 6),
        "bpm": round(60.0 / period, 3),
        "offset_sec": round(offset_sec, 4),
        "beats_per_bar": beats_per_bar,
        "beat_count": len(beats),
        "bar_count": len(bars),
        "bars": bars,
        "beats": beats,
    }


def snap_duration_to_beat(
    raw_duration_sec: float,
    beat_sec: float = DEFAULT_BEAT_SEC,
    min_tail_sec: float = 0.20,
    snap_bars: bool = False,
    beats_per_bar: int = DEFAULT_BAR_BEATS,
) -> float:
    """Snap a scene's raw voice duration upward to a clean beat (or bar) multiple."""
    if raw_duration_sec <= 0:
        raise ValueError("raw_duration_sec must be positive")
    quantum = beat_sec * beats_per_bar if snap_bars else beat_sec
    needed = raw_duration_sec + max(0.0, min_tail_sec)
    steps = max(1, math.ceil(needed / quantum - 1e-9))
    return round(steps * quantum, 4)


def snap_scene_timeline(
    raw_durations: list[float],
    beat_sec: float = DEFAULT_BEAT_SEC,
    offset_sec: float = DEFAULT_BEAT_OFFSET_SEC,
    min_tail_sec: float = 0.20,
) -> list[dict]:
    """Align sequential scene transitions onto exact musical beat boundaries."""
    timeline: list[dict] = []
    cursor = 0.0
    for idx, raw_dur in enumerate(raw_durations):
        if idx == 0:
            # First scene absorbs initial offset_sec so cut 1->2 lands strictly on offset + k*beat
            needed_end = raw_dur + max(0.0, min_tail_sec)
            k_beats = max(1, math.ceil((needed_end - offset_sec) / beat_sec - 1e-9))
            end_t = offset_sec + k_beats * beat_sec
        else:
            snapped = snap_duration_to_beat(raw_dur, beat_sec=beat_sec, min_tail_sec=min_tail_sec)
            k_beats = max(1, round(snapped / beat_sec))
            end_t = cursor + k_beats * beat_sec

        dur = end_t - cursor
        timeline.append(
            {
                "scene_index": idx,
                "start_sec": round(cursor, 4),
                "end_sec": round(end_t, 4),
                "raw_duration_sec": round(raw_dur, 4),
                "snapped_duration_sec": round(dur, 4),
                "beats": k_beats,
            }
        )
        cursor = end_t
    return timeline


def _render_single_bar_stereo(
    bar_samples: int,
    beat_samples: int,
    sample_rate: int,
    bass_hz: float,
    chord_hz: tuple[float, float, float, float],
    shimmer_hz: float,
    gain: float,
) -> tuple[array.array, array.array]:
    """Synthesize one 4-beat bar of Vibe-Coding minimal electronic stereo audio."""
    left = array.array("f", [0.0]) * bar_samples
    right = array.array("f", [0.0]) * bar_samples

    two_pi = 2.0 * math.pi
    inv_sr = 1.0 / sample_rate
    c0, c1, c2, c3 = chord_hz

    w_b1 = two_pi * bass_hz * inv_sr
    w_b2 = two_pi * (bass_hz * 2.0) * inv_sr
    w_c0_l = two_pi * (c0 * 0.9985) * inv_sr
    w_c0_r = two_pi * (c0 * 1.0015) * inv_sr
    w_c1 = two_pi * c1 * inv_sr
    w_c2_l = two_pi * (c2 * 1.0012) * inv_sr
    w_c2_r = two_pi * (c2 * 0.9988) * inv_sr
    w_c3 = two_pi * c3 * inv_sr
    w_sh1 = two_pi * shimmer_hz * inv_sr
    w_sh2 = two_pi * (shimmer_hz * 1.4983) * inv_sr

    sin = math.sin
    exp = math.exp
    bar_dur = bar_samples * inv_sr

    for i in range(bar_samples):
        t_bar = i * inv_sr
        in_beat = i % beat_samples
        t_beat = in_beat * inv_sr

        # 1. Deep sub-bass pulse + subtle pitch-drop thump on every beat
        kick_pitch = 2.2 * exp(-t_beat * 36.0)
        sub_env = min(1.0, t_beat / 0.012) * exp(-t_beat * 3.1)
        sub = sub_env * (0.48 * sin(w_b1 * i + kick_pitch) + 0.12 * sin(w_b2 * i))

        # 2. Warm minor-seventh stereo chord pad (gently sidechain-pumped against beat pulse)
        pump = 0.52 + 0.48 * (1.0 - exp(-t_beat * 4.5))
        bar_swell = 0.85 + 0.15 * sin(math.pi * min(1.0, t_bar / max(0.1, bar_dur)))
        pad_env = 0.135 * pump * bar_swell
        pad_l = pad_env * (
            sin(w_c0_l * i) + 0.82 * sin(w_c1 * i + 0.3) + 0.68 * sin(w_c2_l * i) + 0.52 * sin(w_c3 * i)
        )
        pad_r = pad_env * (
            sin(w_c0_r * i)
            + 0.82 * sin(w_c1 * i - 0.3)
            + 0.68 * sin(w_c2_r * i)
            + 0.52 * sin(w_c3 * i + 0.5)
        )

        # 3. Off-beat minimal groove pulse (soft high-passed metallic tick on the '&' half-beat)
        half_beat = beat_samples // 2
        groove = 0.0
        if in_beat >= half_beat:
            t_off = (in_beat - half_beat) * inv_sr
            if t_off < 0.085:
                # Deterministic pseudo-noise metallic shimmer via inharmonic FM pair
                hat = sin(i * 1.713 + 2.4 * sin(i * 0.631))
                groove = 0.055 * exp(-t_off * 52.0) * hat

        # 4. Downbeat crystal shimmer on beat 1 of the bar
        shimmer_l = 0.0
        shimmer_r = 0.0
        if t_bar < 1.65:
            sh_env = min(1.0, t_bar / 0.008) * exp(-t_bar * 2.8) * 0.075
            shimmer_l = sh_env * (sin(w_sh1 * i) + 0.45 * sin(w_sh2 * i))
            shimmer_r = sh_env * (0.85 * sin(w_sh1 * i + 0.6) + 0.60 * sin(w_sh2 * i - 0.4))

        left[i] = (sub + pad_l + groove * 0.85 + shimmer_l) * gain
        right[i] = (sub + pad_r + groove * 1.15 + shimmer_r) * gain

    return left, right


def synthesize_vibe_bgm_wav(
    out_wav: Path,
    duration_sec: float = 30.0,
    beat_sec: float = DEFAULT_BEAT_SEC,
    offset_sec: float = DEFAULT_BEAT_OFFSET_SEC,
    sample_rate: int = 44100,
    master_gain: float = 0.72,
) -> Path:
    """Synthesize a 100% royalty-free stereo Vibe-Coding Minimal Electronic BGM WAV in pure Python."""
    if duration_sec <= 0:
        raise ValueError("duration_sec must be positive")
    if sample_rate < 8000:
        raise ValueError("sample_rate must be >= 8000")

    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    total_frames = max(1, int(round(duration_sec * sample_rate)))
    offset_frames = max(0, int(round(offset_sec * sample_rate)))
    beat_samples = max(64, int(round(beat_sec * sample_rate)))
    bar_samples = beat_samples * DEFAULT_BAR_BEATS

    # Classic nocturnal Vibe-Coding 4-bar progression: Am9 -> Fmaj7 -> Cmaj9 -> G6
    progression = [
        (55.00, (220.00, 261.63, 329.63, 392.00), 880.00),  # Am7
        (43.65, (174.61, 220.00, 261.63, 329.63), 659.25),  # Fmaj7
        (65.41, (196.00, 261.63, 329.63, 392.00), 783.99),  # Cmaj7
        (49.00, (196.00, 246.94, 293.66, 329.63), 587.33),  # G6
    ]

    bars_lr: list[tuple[array.array, array.array]] = []
    # Only render unique bars actually needed (up to 4 bars)
    needed_bars = min(4, max(1, math.ceil(max(1, total_frames - offset_frames) / bar_samples)))
    for b_idx in range(needed_bars):
        bass_hz, chord_hz, shimmer_hz = progression[b_idx % len(progression)]
        bars_lr.append(
            _render_single_bar_stereo(
                bar_samples=bar_samples,
                beat_samples=beat_samples,
                sample_rate=sample_rate,
                bass_hz=bass_hz,
                chord_hz=chord_hz,
                shimmer_hz=shimmer_hz,
                gain=master_gain,
            )
        )

    cycle_bars = len(bars_lr)
    pcm = array.array("h", [0]) * (total_frames * 2)

    fade_in_frames = min(int(0.85 * sample_rate), total_frames // 3)
    fade_out_frames = min(int(1.80 * sample_rate), total_frames // 3)
    fade_out_start = total_frames - fade_out_frames

    for idx in range(offset_frames, total_frames):
        rel = idx - offset_frames
        bar_no = (rel // bar_samples) % cycle_bars
        pos = rel % bar_samples
        bl, br = bars_lr[bar_no]
        val_l = bl[pos]
        val_r = br[pos]

        env = 1.0
        if fade_in_frames > 0 and idx < fade_in_frames:
            env *= idx / fade_in_frames
        if fade_out_frames > 0 and idx >= fade_out_start:
            env *= (total_frames - idx) / fade_out_frames

        sl = int(max(-32767.0, min(32767.0, val_l * env * 32767.0)))
        sr = int(max(-32767.0, min(32767.0, val_r * env * 32767.0)))
        pcm[2 * idx] = sl
        pcm[2 * idx + 1] = sr

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())

    return out_wav


def mix_narration_and_bgm(
    source_media: Path,
    bgm_media: Path | None = None,
    out_media: Path | None = None,
    bgm_start_sec: float = 0.0,
    bgm_under_voice_db: float = -18.0,
    bgm_breather_lift_db: float = 5.5,
    fade_in_sec: float = 0.8,
    fade_out_sec: float = 1.8,
    vocal_pocket_eq: bool = True,
    sample_rate: int = 48000,
    audio_bitrate: str = "320k",
    voice_only_out: Path | None = None,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Mix voiceover (audio or MP4 video) with BGM using vocal-pocket EQ + dynamic sidechain ducking.

    Defaults to the bundled project BGM (`assets/default_bgm.mp3`) when `bgm_media` is omitted,
    automatically trimming `[bgm_start_sec, bgm_start_sec + video_duration]` with smooth fade-in/out.
    Carves an optional -6 dB vocal-clarity pocket around 1650 Hz in the BGM track so background
    synths/tracks never mask human speech diction, while sidechain compression ducks the BGM bed
    around `bgm_under_voice_db` (default ~ -18 dB) under active speech.
    """
    if out_media is None:
        raise ValueError("out_media is required")
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    source_media = Path(source_media)
    bgm_media = Path(bgm_media) if bgm_media is not None else get_default_bgm_path()
    out_media = Path(out_media)
    out_media.parent.mkdir(parents=True, exist_ok=True)
    bgm_start = max(0.0, float(bgm_start_sec))

    if not source_media.exists():
        raise FileNotFoundError(f"source_media not found: {source_media}")
    if not bgm_media.exists():
        raise FileNotFoundError(f"bgm_media not found: {bgm_media}")

    if voice_only_out is not None:
        vo_path = Path(voice_only_out)
        vo_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_media, vo_path)

    dur = probe_media_duration(source_media, ffmpeg_exe=exe)
    idle_db = bgm_under_voice_db + max(0.0, bgm_breather_lift_db)
    idle_linear = 10.0 ** (idle_db / 20.0)
    fi = min(fade_in_sec, dur * 0.35)
    fo = min(fade_out_sec, dur * 0.35)
    fo_start = max(0.0, dur - fo)
    trim_end = bgm_start + dur
    eq_clause = "equalizer=f=1650:t=q:w=1.0:g=-6.0," if vocal_pocket_eq else ""

    filter_complex = (
        f"[0:a]aformat=sample_rates={sample_rate}:channel_layouts=stereo,asplit=2[vo_main][vo_sc];"
        f"[1:a]aformat=sample_rates={sample_rate}:channel_layouts=stereo,"
        f"aloop=loop=-1:size=2000000000,atrim={bgm_start:.4f}:{trim_end:.4f},asetpts=PTS-STARTPTS,"
        f"{eq_clause}volume={idle_linear:.5f},"
        f"afade=t=in:st=0:d={fi:.3f},afade=t=out:st={fo_start:.3f}:d={fo:.3f}[bgm_bed];"
        f"[bgm_bed][vo_sc]sidechaincompress="
        f"threshold=0.018:ratio=5.5:attack=25:release=500:level_sc=1.1[bgm_ducked];"
        f"[vo_main][bgm_ducked]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.94:level=false[aout]"
    )

    suffix = out_media.suffix.lower()
    is_video = source_media.suffix.lower() in {".mp4", ".mov", ".mkv"} and suffix in {
        ".mp4",
        ".mov",
        ".mkv",
    }

    cmd = [
        exe,
        "-y",
        "-i",
        str(source_media),
        "-i",
        str(bgm_media),
        "-filter_complex",
        filter_complex,
    ]
    if is_video:
        cmd.extend(
            [
                "-map",
                "0:v:0",
                "-map",
                "[aout]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                audio_bitrate,
                "-ar",
                str(sample_rate),
                "-movflags",
                "+faststart",
                str(out_media),
            ]
        )
    elif suffix == ".wav":
        cmd.extend(
            ["-map", "[aout]", "-ar", str(sample_rate), "-ac", "2", "-c:a", "pcm_s16le", str(out_media)]
        )
    else:
        cmd.extend(
            [
                "-map",
                "[aout]",
                "-ar",
                str(sample_rate),
                "-ac",
                "2",
                "-c:a",
                "aac",
                "-b:a",
                audio_bitrate,
                str(out_media),
            ]
        )

    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg sidechain mix failed ({proc.returncode}): {proc.stderr[-600:]}")

    return {
        "out_media": str(out_media),
        "bgm_media": str(bgm_media),
        "bgm_start_sec": round(bgm_start, 3),
        "duration_sec": round(dur, 3),
        "bgm_under_voice_db": bgm_under_voice_db,
        "bgm_idle_db": round(idle_db, 2),
        "vocal_pocket_eq": vocal_pocket_eq,
        "sample_rate": sample_rate,
        "voice_only_out": str(voice_only_out) if voice_only_out else None,
    }
