"""Broadcast Chinese/English TTS pacing engine and scene audio assembly."""

from __future__ import annotations

import asyncio
import math
import re
import subprocess
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg

DEFAULT_VOICE = "zh-CN-YunyangNeural"
DEFAULT_RATE = "-2%"
DEFAULT_VOLUME = "+0%"

_SENTENCE_SPLIT_RE = re.compile(r"([。！？；：，、,!?;:\n]+)")
_ATOMIC_TOKEN_RE = re.compile(r"[A-Za-z0-9_./+\-×%Ω°]+|[\u4e00-\u9fff]|[^\s]")
_SOFT_BREAK_CHARS = frozenset("的并和与及或把将在到从为向对按让使后时中上内")
_TERMINAL_PUNCT = frozenset("。！？；：.!?;:")
_ALL_PUNCT = frozenset("。！？；：，、,!?;:")


def _effective_token_weight(token: str) -> float:
    """Estimate perceptual speaking syllable weight for a token."""
    if len(token) == 1 and "\u4e00" <= token <= "\u9fff":
        return 1.0
    if len(token) == 1 and token in _ALL_PUNCT:
        return 0.0
    if re.match(r"^[A-Za-z0-9_./+\-×%Ω°]+$", token):
        # Technical identifiers and numbers take ~1.4-3.6 Chinese syllable equivalents
        return max(1.3, min(3.8, len(token) * 0.42))
    return 0.5


def _join_tokens(tokens: list[str]) -> str:
    """Reconstruct readable text spacing ASCII words while keeping CJK compact."""
    if not tokens:
        return ""
    out: list[str] = [tokens[0]]
    ascii_re = re.compile(r"^[A-Za-z0-9_./+\-×%Ω°]+$")
    for tok in tokens[1:]:
        prev = out[-1]
        if ascii_re.match(prev) and ascii_re.match(tok):
            out.append(" ")
        out.append(tok)
    return "".join(out).strip()


def _split_long_unpunctuated(segment: str, min_chars: int, max_chars: int) -> list[str]:
    """Break a dense unpunctuated run into comfortable 10-16 effective-char breath clauses."""
    tokens = _ATOMIC_TOKEN_RE.findall(segment.strip())
    if not tokens:
        return []

    weights = [_effective_token_weight(t) for t in tokens]
    total_w = sum(weights)
    if total_w <= max_chars:
        return [_join_tokens(tokens)]

    clauses: list[str] = []
    idx = 0
    n = len(tokens)
    while idx < n:
        acc = 0.0
        best_cut: int | None = None
        hard_cut = idx
        j = idx
        while j < n:
            acc += weights[j]
            hard_cut = j + 1
            if min_chars <= acc <= max_chars and tokens[j] in _SOFT_BREAK_CHARS:
                best_cut = j + 1
            if acc >= max_chars:
                break
            j += 1

        cut = best_cut if best_cut is not None else hard_cut
        # Avoid leaving a tiny 1-3 char orphan tail at the end of a segment
        rem_weight = sum(weights[cut:])
        if 0 < rem_weight < 3.5 and (acc + rem_weight) <= (max_chars + 4.0):
            cut = n

        chunk_text = _join_tokens(tokens[idx:cut])
        if chunk_text:
            clauses.append(chunk_text)
        idx = cut

    return clauses


def split_breath_clauses(
    text: str,
    min_chars: int = 10,
    max_chars: int = 16,
) -> list[str]:
    """Split dense technical copy into comfortable 10-16 effective-char breath clauses."""
    if min_chars < 4 or max_chars < min_chars:
        raise ValueError(f"Invalid breath clause bounds: min_chars={min_chars}, max_chars={max_chars}")

    cleaned = re.sub(r"[ \t]+", " ", text.strip())
    if not cleaned:
        return []

    parts = _SENTENCE_SPLIT_RE.split(cleaned)
    raw_segments: list[tuple[str, str]] = []
    idx = 0
    while idx < len(parts):
        body = parts[idx].strip()
        punct = ""
        if idx + 1 < len(parts) and _SENTENCE_SPLIT_RE.fullmatch(parts[idx + 1]):
            punct = parts[idx + 1].strip()
            idx += 2
        else:
            idx += 1
        if body:
            raw_segments.append((body, punct))

    clauses: list[str] = []
    for body, punct in raw_segments:
        sub_clauses = _split_long_unpunctuated(body, min_chars=min_chars, max_chars=max_chars)
        if not sub_clauses:
            continue
        for c_i, sub in enumerate(sub_clauses):
            is_last = c_i == len(sub_clauses) - 1
            suffix = punct if (is_last and punct) else ""
            clauses.append(f"{sub}{suffix}")

    # Merge ultra-short non-terminal clauses (< 5 effective chars) with neighbor when safe
    merged: list[str] = []
    for clause in clauses:
        w = sum(_effective_token_weight(t) for t in _ATOMIC_TOKEN_RE.findall(clause))
        if merged:
            prev = merged[-1]
            prev_w = sum(_effective_token_weight(t) for t in _ATOMIC_TOKEN_RE.findall(prev))
            prev_terminal = bool(prev) and prev[-1] in _TERMINAL_PUNCT
            if w < 4.5 and not prev_terminal and (prev_w + w) <= (max_chars + 4.5):
                sep = "" if prev[-1] in _ALL_PUNCT else "，"
                merged[-1] = f"{prev}{sep}{clause}"
                continue
        merged.append(clause)

    return merged


def format_paced_tts_text(
    text: str,
    min_chars: int = 10,
    max_chars: int = 16,
) -> str:
    """Insert natural broadcaster breath pauses into dense technical copy for TTS."""
    clauses = split_breath_clauses(text, min_chars=min_chars, max_chars=max_chars)
    if not clauses:
        return ""
    paced: list[str] = []
    for idx, clause in enumerate(clauses):
        is_last = idx == len(clauses) - 1
        if clause[-1] in _ALL_PUNCT:
            paced.append(clause)
        elif is_last:
            paced.append(f"{clause}。")
        else:
            paced.append(f"{clause}，")
    return "".join(paced)


def group_subtitles(
    text_or_clauses: str | list[str],
    max_line_chars: int = 28,
) -> list[str]:
    """Group breath clauses into clean lower-third broadcast subtitle lines."""
    clauses = (
        split_breath_clauses(text_or_clauses)
        if isinstance(text_or_clauses, str)
        else [c.strip() for c in text_or_clauses if c.strip()]
    )
    if not clauses:
        return []

    lines: list[str] = []
    buf = ""
    buf_w = 0.0
    for clause in clauses:
        w = sum(_effective_token_weight(t) for t in _ATOMIC_TOKEN_RE.findall(clause))
        if not buf:
            buf = clause
            buf_w = w
        elif (buf_w + w) <= max_line_chars and buf[-1] not in "。！？.!?":
            sep = "" if buf[-1] in _ALL_PUNCT else "，"
            buf = f"{buf}{sep}{clause}"
            buf_w += w
        else:
            lines.append(buf)
            buf = clause
            buf_w = w
    if buf:
        lines.append(buf)
    return lines


def estimate_speaking_duration(
    text: str,
    chars_per_sec: float = 4.0,
    lead_in_sec: float = 0.18,
    tail_pad_sec: float = 0.42,
) -> float:
    """Estimate comfortable broadcast speaking duration (~3.8-4.2 effective chars/sec)."""
    if chars_per_sec <= 0:
        raise ValueError("chars_per_sec must be positive")
    paced = format_paced_tts_text(text)
    if not paced:
        return round(lead_in_sec + tail_pad_sec, 3)

    tokens = _ATOMIC_TOKEN_RE.findall(paced)
    syllables = sum(_effective_token_weight(t) for t in tokens)
    comma_pauses = sum(1 for ch in paced if ch in "，、,") * 0.20
    sentence_pauses = sum(1 for ch in paced if ch in _TERMINAL_PUNCT) * 0.34
    speech_sec = syllables / chars_per_sec + comma_pauses + sentence_pauses
    return round(lead_in_sec + speech_sec + tail_pad_sec, 3)


async def async_synthesize_tts_mp3(
    text: str,
    out_mp3: Path,
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
    volume: str = DEFAULT_VOLUME,
    auto_pace: bool = True,
) -> Path:
    """Synthesize broadcast voiceover MP3 via Microsoft edge-tts."""
    out_mp3 = Path(out_mp3)
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    payload = format_paced_tts_text(text) if auto_pace else text.strip()
    if not payload:
        raise ValueError("Cannot synthesize empty narration text")
    comm = edge_tts.Communicate(payload, voice=voice, rate=rate, volume=volume)
    await comm.save(str(out_mp3))
    return out_mp3


def synthesize_tts_mp3(
    text: str,
    out_mp3: Path,
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
    volume: str = DEFAULT_VOLUME,
    auto_pace: bool = True,
) -> Path:
    """Synchronous wrapper for Microsoft edge-tts synthesis."""
    coro = async_synthesize_tts_mp3(
        text=text,
        out_mp3=out_mp3,
        voice=voice,
        rate=rate,
        volume=volume,
        auto_pace=auto_pace,
    )
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    # Fallback if called inside an already running event loop thread
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def write_silent_wav(
    out_wav: Path,
    duration_sec: float,
    sample_rate: int = 44100,
) -> Path:
    """Write a deterministic stereo 16-bit PCM silent WAV file for offline dry-runs/tests."""
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(1, int(round(duration_sec * sample_rate)))
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        chunk = b"\x00\x00\x00\x00" * min(n_frames, 8192)
        written = 0
        while written < n_frames:
            step = min(8192, n_frames - written)
            wf.writeframesraw(chunk[: step * 4])
            written += step
    return out_wav


def probe_media_duration(media_path: Path, ffmpeg_exe: str | None = None) -> float:
    """Probe exact duration (seconds) of an audio or video file using ffmpeg."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run(
        [exe, "-i", str(media_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            raw = line.split("Duration:", 1)[1].split(",", 1)[0].strip()
            parts = raw.split(":")
            if len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    raise RuntimeError(f"Could not parse Duration from ffmpeg output for {media_path}")


def pad_audio_clip_to_wav(
    src_audio: Path,
    out_wav: Path,
    target_duration_sec: float | None = None,
    lead_in_sec: float = 0.16,
    tail_pad_sec: float = 0.44,
    ffmpeg_exe: str | None = None,
) -> tuple[Path, float]:
    """Pad an audio clip with comfortable lead-in and tail breathers into 44.1kHz stereo WAV."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    raw_dur = probe_media_duration(src_audio, ffmpeg_exe=exe)
    min_dur = lead_in_sec + raw_dur + tail_pad_sec
    final_dur = max(min_dur, target_duration_sec) if target_duration_sec is not None else min_dur
    final_dur = round(final_dur, 4)

    delay_ms = max(0, int(round(lead_in_sec * 1000)))
    af_chain = (
        f"adelay={delay_ms}|{delay_ms},apad=whole_dur={final_dur:.4f}"
        if delay_ms > 0
        else f"apad=whole_dur={final_dur:.4f}"
    )
    cmd = [
        exe,
        "-y",
        "-i",
        str(src_audio),
        "-af",
        af_chain,
        "-ar",
        "44100",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_wav, final_dur


def concat_wav_clips(
    wav_paths: list[Path],
    out_wav: Path,
    ffmpeg_exe: str | None = None,
) -> Path:
    """Concatenate multiple 44.1kHz stereo PCM WAV clips cleanly into a master track."""
    if not wav_paths:
        raise ValueError("wav_paths must not be empty")
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    concat_list = out_wav.with_suffix(".concat.txt")
    lines = [f"file '{Path(p).resolve().as_posix()}'" for p in wav_paths]
    concat_list.write_text("\n".join(lines), encoding="utf-8")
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
                str(concat_list),
                "-c",
                "copy",
                str(out_wav),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        concat_list.unlink(missing_ok=True)
    return out_wav


def write_test_voice_tone_wav(
    out_wav: Path,
    duration_sec: float = 2.0,
    freq_hz: float = 220.0,
    sample_rate: int = 44100,
) -> Path:
    """Generate a synthetic speech-envelope tone WAV for deterministic ducking tests."""
    import array

    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(1, int(round(duration_sec * sample_rate)))
    buf = array.array("h", [0]) * (n_frames * 2)
    two_pi_f = 2.0 * math.pi * freq_hz / sample_rate
    for i in range(n_frames):
        t = i / sample_rate
        # Active voice burst in middle 60%, silent breathers at start and end
        active = 0.2 * duration_sec <= t <= 0.8 * duration_sec
        amp = 14000 if active else 0
        sample = int(amp * math.sin(two_pi_f * i))
        buf[2 * i] = sample
        buf[2 * i + 1] = sample
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(buf.tobytes())
    return out_wav
