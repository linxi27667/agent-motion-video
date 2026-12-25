"""Broadcast Chinese/English TTS pacing engine, CJK-English bilingual pause tightener, and sample-accurate atomic clause timeline builder."""

from __future__ import annotations

import array
import asyncio
import math
import re
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

import edge_tts
import imageio_ffmpeg

DEFAULT_VOICE = "zh-CN-YunxiNeural"
DEFAULT_RATE = "+0%"
DEFAULT_PLAYBACK_SPEED = 1.05
VIRAL_SHORT_RATE = "+8%"
DEFAULT_VOLUME = "+0%"
DEFAULT_SAMPLE_RATE = 48000

_SENTENCE_SPLIT_RE = re.compile(r"([。！？；：，、,!?;:\n]+)")
_ATOMIC_TOKEN_RE = re.compile(r"[A-Za-z0-9_./+\-×%Ω°]+|[\u4e00-\u9fff]|[^\s]")
_SOFT_BREAK_CHARS = frozenset("的并和与及或把将在到从为向对按让使后时中上内")
_TERMINAL_PUNCT = frozenset("。！？；：.!?;:")
_ALL_PUNCT = frozenset("。！？；：，、,!?;:")
_HTML_TAG_RE = re.compile(r"<[^>]+>")


@dataclass
class AtomicClauseSpec:
    """Single spoken clause paired 1:1 with its on-screen subtitle text/HTML."""

    tts_text: str
    sub_html: str


def strip_html_tags(text: str) -> str:
    """Remove HTML highlight spans (e.g. <span class='hl'>) to derive plain spoken text."""
    return re.sub(r"\s+", " ", _HTML_TAG_RE.sub("", text)).strip()


def _effective_token_weight(token: str) -> float:
    """Estimate perceptual speaking syllable weight for a token."""
    if len(token) == 1 and "\u4e00" <= token <= "\u9fff":
        return 1.0
    if len(token) == 1 and token in _ALL_PUNCT:
        return 0.0
    if re.match(r"^[A-Za-z0-9_./+\-×%Ω°]+$", token):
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
    chars_per_sec: float = 4.2,
    lead_in_sec: float = 0.16,
    tail_pad_sec: float = 0.40,
) -> float:
    """Estimate comfortable broadcast speaking duration."""
    if chars_per_sec <= 0:
        raise ValueError("chars_per_sec must be positive")
    plain = strip_html_tags(text)
    paced = format_paced_tts_text(plain)
    if not paced:
        return round(lead_in_sec + tail_pad_sec, 3)

    tokens = _ATOMIC_TOKEN_RE.findall(paced)
    syllables = sum(_effective_token_weight(t) for t in tokens)
    comma_pauses = sum(1 for ch in paced if ch in "，、,") * 0.14
    sentence_pauses = sum(1 for ch in paced if ch in _TERMINAL_PUNCT) * 0.22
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
    cleaned = strip_html_tags(text)
    payload = format_paced_tts_text(cleaned) if auto_pace else cleaned.strip()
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

    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def tighten_pcm_pauses_s16le(
    pcm_bytes: bytes,
    tts_text: str,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    glitch_keep_ms: int = 40,
    comma_keep_ms: int = 140,
) -> bytes:
    """Trim outer dead air and smoothly tighten unnatural internal TTS silence gaps in stereo s16le PCM.

    Microsoft neural voices (`zh-CN-YunxiNeural`) often insert 250-300ms dead-zero gaps when switching
    from Chinese Hanzi to uppercase English acronyms (e.g. '很多|AI', '原生|DRC') and 500-600ms gaps
    after short 2-4 char commas. This function analyzes 10ms RMS windows in pure Python, distinguishes
    real internal punctuation pauses (`comma_keep_ms`) from unpunctuated bilingual model-switch glitches
    (`glitch_keep_ms`), and splices inside silent regions using a 12ms raised-cosine crossfade.
    """
    samples = array.array("h")
    samples.frombytes(pcm_bytes)
    total_stereo_frames = len(samples) // 2
    win_frames = max(1, sample_rate // 100)  # 10ms window
    n_w = total_stereo_frames // win_frames
    if n_w < 8:
        return pcm_bytes

    inv_scale = 1.0 / 32768.0
    rms_list: list[float] = []
    for w_i in range(n_w):
        base = w_i * win_frames * 2
        acc = 0.0
        for k in range(win_frames):
            idx = base + k * 2
            mono = 0.5 * (samples[idx] + samples[idx + 1]) * inv_scale
            acc += mono * mono
        rms_list.append(math.sqrt(acc / win_frames + 1e-12))

    # 1. Trim outer leading/trailing silence (threshold 0.004 ~= -48 dBFS)
    active_indices = [i for i, r in enumerate(rms_list) if r >= 0.004]
    if not active_indices:
        return pcm_bytes
    w0 = max(0, active_indices[0] - 1)
    w1 = min(n_w, active_indices[-1] + 2)
    trimmed = samples[w0 * win_frames * 2 : w1 * win_frames * 2]
    rms = rms_list[w0:w1]
    total_w = len(rms)

    # 2. Map internal punctuation relative character positions (excluding trailing sentence punctuation)
    body = strip_html_tags(tts_text).rstrip("。！？，、；：.,!?;: ")
    punct_rels = [i / max(1, len(body)) for i, ch in enumerate(body) if ch in "，、：；,:;"]

    glitch_w = max(2, round(glitch_keep_ms / 10))
    comma_w = max(glitch_w, round(comma_keep_ms / 10))
    xfade_frames = max(8, int(round(0.012 * sample_rate)))  # 12ms raised-cosine crossfade

    pieces: list[array.array] = []
    cur_frame = 0
    i = 0
    while i < total_w:
        if rms[i] < 0.0035:
            j = i
            while j < total_w and rms[j] < 0.0035:
                j += 1
            run_w = j - i
            t_rel = ((i + j) * 0.5) / max(1, total_w)
            is_punct = any(abs(t_rel - pr) <= 0.22 for pr in punct_rels)
            keep_w = comma_w if is_punct else glitch_w
            if run_w > keep_w + 2:
                left_keep = (keep_w // 2) * win_frames
                right_keep = (keep_w - keep_w // 2) * win_frames
                cut_start = i * win_frames + left_keep
                cut_end = j * win_frames - right_keep
                end_a = min(len(trimmed) // 2, cut_start + xfade_frames)
                pieces.append(trimmed[cur_frame * 2 : end_a * 2])
                cur_frame = max(0, cut_end)
            i = j
        else:
            i += 1
    pieces.append(trimmed[cur_frame * 2 :])

    if len(pieces) == 1:
        return pieces[0].tobytes()

    # 3. Stitch pieces with 12ms raised-cosine crossfade inside silence
    out = array.array("h", pieces[0])
    weights_out = [math.cos(0.5 * math.pi * k / xfade_frames) ** 2 for k in range(xfade_frames)]
    weights_in = [math.sin(0.5 * math.pi * k / xfade_frames) ** 2 for k in range(xfade_frames)]

    for nxt in pieces[1:]:
        if len(out) // 2 > xfade_frames and len(nxt) // 2 > xfade_frames:
            tail_start = len(out) - xfade_frames * 2
            for k in range(xfade_frames):
                wo = weights_out[k]
                wi = weights_in[k]
                out_l = int(round(out[tail_start + 2 * k] * wo + nxt[2 * k] * wi))
                out_r = int(round(out[tail_start + 2 * k + 1] * wo + nxt[2 * k + 1] * wi))
                out[tail_start + 2 * k] = max(-32768, min(32767, out_l))
                out[tail_start + 2 * k + 1] = max(-32768, min(32767, out_r))
            out.extend(nxt[xfade_frames * 2 :])
        else:
            out.extend(nxt)

    return out.tobytes()


def normalize_scene_clauses(
    narration: str,
    subtitles: list[str] | None = None,
    clauses: list[dict | str] | None = None,
) -> list[AtomicClauseSpec]:
    """Normalize manifest scene speech specification into 1:1 AtomicClauseSpec items."""
    if clauses:
        specs: list[AtomicClauseSpec] = []
        for item in clauses:
            if isinstance(item, dict):
                sub_h = str(item.get("sub") or item.get("subtitle") or item.get("tts") or "").strip()
                tts_t = str(item.get("tts") or strip_html_tags(sub_h)).strip()
            else:
                sub_h = str(item).strip()
                tts_t = strip_html_tags(sub_h)
            if tts_t and sub_h:
                specs.append(AtomicClauseSpec(tts_text=tts_t, sub_html=sub_h))
        if specs:
            return specs

    if subtitles:
        clean_subs = [s.strip() for s in subtitles if s and s.strip()]
        if clean_subs:
            return [AtomicClauseSpec(tts_text=strip_html_tags(s), sub_html=s) for s in clean_subs]

    grouped = group_subtitles(narration, max_line_chars=26)
    return [AtomicClauseSpec(tts_text=strip_html_tags(s), sub_html=s) for s in grouped]


def _decode_media_to_s16le(
    media_path: Path,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    ffmpeg_exe: str | None = None,
) -> bytes:
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run(
        [
            exe,
            "-i",
            str(media_path),
            "-ar",
            str(sample_rate),
            "-ac",
            "2",
            "-f",
            "s16le",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    return proc.stdout


def build_atomic_scene_timeline(
    scenes_clauses: list[tuple[str, list[AtomicClauseSpec], float | None]],
    work_dir: Path,
    fps: int = 30,
    tts_mode: str = "edge",
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    stage_pre_sec: float = 0.20,
    stage_post_sec: float = 0.46,
    mid_clause_gap_sec: float = 0.12,
    end_sentence_gap_sec: float = 0.22,
    polish_voice: bool = True,
    ffmpeg_exe: str | None = None,
    voicebox_url: str | None = None,
    voicebox_voice: str = "",
    voicebox_model: str = "tts-1",
    voicebox_instructions: str | None = None,
    tts_fallback: str = "edge",
) -> tuple[Path, list[dict], float]:
    """Synthesize atomic clauses, tighten bilingual pauses, and lock cue windows to exact frame samples.

    Returns:
      (voice_master_wav, stage_plans, total_duration_sec)
      where each stage_plan has:
        scene_key, n_frames, stage_sec, start_frame, cues=[(start_sec, end_sec, sub_html), ...]
    """
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    pre_frames = max(0, int(round(stage_pre_sec * sample_rate)))
    pre_bytes = b"\x00\x00\x00\x00" * pre_frames

    all_pcm = bytearray()
    stage_plans: list[dict] = []
    cur_total_samples = 0
    resolved_tts_mode = tts_mode
    if tts_mode in {"voicebox", "auto"} and any(specs for _, specs, _ in scenes_clauses):
        from .tts_provider import resolve_tts_backend

        resolved_tts_mode, _ = resolve_tts_backend(
            tts_mode,
            voicebox_url=voicebox_url,
            fallback=tts_fallback,
        )

    for s_idx, (scene_key, clause_specs, min_scene_dur) in enumerate(scenes_clauses):
        st_start_samples = cur_total_samples
        st_pcm = bytearray(pre_bytes)
        cur_local_samples = pre_frames
        raw_spans: list[tuple[float, float, str]] = []

        if not clause_specs:
            clause_specs = [AtomicClauseSpec(tts_text=scene_key, sub_html=scene_key)]

        for c_idx, spec in enumerate(clause_specs):
            if resolved_tts_mode == "silent":
                est_sec = max(
                    0.35,
                    estimate_speaking_duration(spec.tts_text, lead_in_sec=0.0, tail_pad_sec=0.0),
                )
                c_frames = max(1, int(round(est_sec * sample_rate)))
                pcm_bytes = b"\x00\x00\x00\x00" * c_frames
            elif resolved_tts_mode in {"edge", "voicebox"}:
                if resolved_tts_mode == "edge":
                    mp3_path = work_dir / f"atomic_s{s_idx:02d}_c{c_idx:02d}.mp3"
                    synthesize_tts_mp3(
                        text=spec.tts_text,
                        out_mp3=mp3_path,
                        voice=voice,
                        rate=rate,
                        auto_pace=False,
                    )
                    clip_path, actual_backend = mp3_path, "edge"
                else:
                    from .tts_provider import synthesize_with_provider

                    base_clip = work_dir / f"atomic_s{s_idx:02d}_c{c_idx:02d}.mp3"
                    clip_path, actual_backend = synthesize_with_provider(
                        text=spec.tts_text,
                        out_path=base_clip,
                        tts_mode=resolved_tts_mode,
                        voice=voice,
                        rate=rate,
                        auto_pace=False,
                        voicebox_url=voicebox_url,
                        voicebox_voice=voicebox_voice,
                        voicebox_model=voicebox_model,
                        voicebox_instructions=voicebox_instructions,
                        fallback=tts_fallback,
                        sample_rate=sample_rate,
                        skip_probe=True,
                    )
                if actual_backend == "silent":
                    est_sec = max(
                        0.35,
                        estimate_speaking_duration(spec.tts_text, lead_in_sec=0.0, tail_pad_sec=0.0),
                    )
                    pcm_bytes = b"\x00\x00\x00\x00" * max(1, int(round(est_sec * sample_rate)))
                else:
                    raw_pcm = _decode_media_to_s16le(clip_path, sample_rate=sample_rate, ffmpeg_exe=exe)
                    pcm_bytes = tighten_pcm_pauses_s16le(
                        raw_pcm,
                        tts_text=spec.tts_text,
                        sample_rate=sample_rate,
                    )
            else:
                raise ValueError(f"Unsupported tts_mode: {tts_mode}")

            c_samples = len(pcm_bytes) // 4
            sp_start = cur_local_samples / sample_rate
            st_pcm.extend(pcm_bytes)
            cur_local_samples += c_samples
            sp_end = cur_local_samples / sample_rate
            raw_spans.append((sp_start, sp_end, spec.sub_html))

            if c_idx < len(clause_specs) - 1:
                is_sentence_end = spec.tts_text.rstrip().endswith(("。", "！", "？", ".", "!", "?"))
                gap_s = end_sentence_gap_sec if is_sentence_end else mid_clause_gap_sec
                gap_frames = max(1, int(round(gap_s * sample_rate)))
                st_pcm.extend(b"\x00\x00\x00\x00" * gap_frames)
                cur_local_samples += gap_frames

        target_samples = cur_local_samples + int(round(stage_post_sec * sample_rate))
        if min_scene_dur is not None:
            target_samples = max(target_samples, int(round(min_scene_dur * sample_rate)))

        # Quantize stage length to exact integer video frames at `fps` -> 0.000s cumulative A/V drift
        n_frames = max(1, int(round((target_samples / sample_rate) * fps)))
        exact_stage_samples = int(round((n_frames / fps) * sample_rate))
        if exact_stage_samples < cur_local_samples:
            n_frames += 1
            exact_stage_samples = int(round((n_frames / fps) * sample_rate))

        post_pad_samples = max(0, exact_stage_samples - cur_local_samples)
        st_pcm.extend(b"\x00\x00\x00\x00" * post_pad_samples)
        all_pcm.extend(st_pcm)

        stage_sec = exact_stage_samples / sample_rate
        cue_windows: list[tuple[float, float, str]] = []
        for w_i, (sp_s, sp_e, sub_h) in enumerate(raw_spans):
            w_s = 0.0 if w_i == 0 else 0.5 * (raw_spans[w_i - 1][1] + sp_s)
            w_e = (stage_sec + 1.0) if w_i == len(raw_spans) - 1 else 0.5 * (sp_e + raw_spans[w_i + 1][0])
            cue_windows.append((round(w_s, 6), round(w_e, 6), sub_h))

        stage_plans.append(
            {
                "stage_idx": s_idx,
                "scene_key": scene_key,
                "n_frames": n_frames,
                "stage_sec": stage_sec,
                "start_frame": int(round((st_start_samples / sample_rate) * fps)),
                "cues": cue_windows,
            }
        )
        cur_total_samples += exact_stage_samples

    raw_vo_wav = work_dir / "voice_atomic_raw.wav"
    with wave.open(str(raw_vo_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(all_pcm)

    total_dur = cur_total_samples / sample_rate
    if polish_voice and tts_mode != "silent":
        vo_master = polish_voice_master_wav(
            raw_vo_wav,
            work_dir / "voice_master.wav",
            sample_rate=sample_rate,
            ffmpeg_exe=exe,
        )
    else:
        vo_master = raw_vo_wav

    return vo_master, stage_plans, total_dur


def polish_voice_master_wav(
    in_wav: Path,
    out_wav: Path,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    ffmpeg_exe: str | None = None,
) -> Path:
    """Apply broadcast vocal clarity EQ (80Hz cut, 280Hz de-mud, 3.6kHz presence) + -15.5 LUFS loudnorm."""
    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    vo_af = (
        "highpass=f=80,"
        "equalizer=f=280:t=q:w=1.4:g=-1.8,"
        "equalizer=f=3600:t=q:w=1.2:g=1.8,"
        "loudnorm=I=-15.5:TP=-1.5:LRA=9"
    )
    subprocess.run(
        [
            exe,
            "-y",
            "-i",
            str(in_wav),
            "-af",
            vo_af,
            "-ar",
            str(sample_rate),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_wav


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
    sample_rate: int = 44100,
    ffmpeg_exe: str | None = None,
) -> tuple[Path, float]:
    """Pad an audio clip with comfortable lead-in and tail breathers into stereo WAV."""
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
        str(sample_rate),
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
    """Concatenate multiple stereo PCM WAV clips cleanly into a master track."""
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
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_frames = max(1, int(round(duration_sec * sample_rate)))
    buf = array.array("h", [0]) * (n_frames * 2)
    two_pi_f = 2.0 * math.pi * freq_hz / sample_rate
    for i in range(n_frames):
        t = i / sample_rate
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
