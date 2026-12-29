"""One continuous take per scene. Keep word times through trimming and retiming."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import subprocess
import tempfile
import unicodedata
import wave
from pathlib import Path
from typing import BinaryIO

import edge_tts
import numpy as np

from .narration import DEFAULT_SAMPLE_RATE as RATE
from .narration import DEFAULT_VOICE, estimate_speaking_duration

VOICE_EQ = "highpass=f=62,equalizer=f=165:t=q:w=0.85:g=1.0,equalizer=f=3500:t=q:w=1.0:g=1.1"


async def _speak(text, voice, rate, path):
    stream = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    marks = []
    with path.open("wb") as audio:
        async for part in stream.stream():
            if part["type"] == "audio":
                audio.write(part["data"])
            elif part["type"] == "WordBoundary":
                marks.append([part["text"], part["offset"] / 1e7, part["duration"] / 1e7])
    if not marks or not path.stat().st_size:
        raise ValueError("No audio or word boundaries returned by the speech service")
    return marks


def _take(scene, project, voice, rate):
    if rec := scene.get("recording"):
        return project / rec["file"], json.loads((project / rec["marks"]).read_text("utf-8-sig"))
    text = "".join(c["tts"] for c in scene["clauses"])
    cache = project / ".amv_cache" / "paragraph"
    cache.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(json.dumps([voice, rate, text]).encode()).hexdigest()
    audio = cache / f"{key}.mp3"
    meta = cache / f"{key}.json"
    if audio.exists() and audio.stat().st_size and meta.exists():
        return audio, json.loads(meta.read_text("utf-8"))
    with tempfile.TemporaryDirectory(dir=cache) as folder:
        tmp = Path(folder) / "take.mp3"
        for attempt in range(3):
            try:
                marks = asyncio.run(_speak(text, voice, rate, tmp))
                break
            except Exception as exc:
                if attempt == 2:
                    raise RuntimeError(f"{scene['key']}: speech synthesis failed") from exc
        tmp.with_suffix(".json").write_text(json.dumps(marks, ensure_ascii=False), "utf-8")
        os.replace(tmp, audio)
        os.replace(tmp.with_suffix(".json"), meta)
    return audio, marks


def _letters(text):
    return "".join(ch for ch in unicodedata.normalize("NFKC", text).casefold() if ch.isalnum())


def word_indices(scene, marks):
    """Map speech (not display text) to word starts. Refuse guesses through a number or a merged word."""
    key, clauses = scene["key"], scene["clauses"]
    if not isinstance(marks, list) or not marks:
        raise ValueError(f"{key}: missing word marks")
    words = []
    starts = {}
    offset, previous = 0, -1
    for i, mark in enumerate(marks):
        if not (
            isinstance(mark, list)
            and len(mark) >= 2
            and isinstance(mark[0], str)
            and isinstance(mark[1], (float, int))
            and math.isfinite(mark[1])
            and mark[1] >= max(0, previous)
        ):
            raise ValueError(f"{key}: invalid word mark {i}")
        previous = mark[1]
        word = _letters(mark[0])
        if word:
            starts[offset] = i
            words.append(word)
            offset += len(word)
    spoken = "".join(words)
    indices, offset = [0], 0
    matched = True
    boundaries = {mark: pos for pos, mark in starts.items()}
    for i, clause in enumerate(clauses):
        text = _letters(clause["tts"])
        if i == 0 and clause.get("word_index", 0) != 0:
            raise ValueError(f"{key}: first clause must start at word_index 0")
        if i:
            index = clause.get("word_index")
            if index is None and matched and spoken.startswith(text, offset) and text:
                index = starts.get(offset)
            if type(index) is not int or not indices[-1] < index < len(marks):
                raise ValueError(
                    f"{key}.clauses[{i}]: cannot align speech, set word_index to a valid word start"
                )
            indices.append(index)
            # A manually chosen word re-anchors later automatic cuts.
            offset = boundaries.get(index, len(spoken))
        matched = bool(text) and spoken.startswith(text, offset)
        offset += len(text)
    return indices


def soft_clip(pcm, knee, room):
    magnitude = np.abs(pcm)
    return np.sign(pcm) * np.where(
        magnitude < knee, magnitude, knee + room * np.tanh((magnitude - knee) / room)
    )


def tighten(samples, tight=False):
    """Return the edited speech AND the sample-selection map used by the subtitle clock."""
    step = RATE // 200
    blocks = samples[: samples.size // step * step].reshape(-1, step)
    active = np.flatnonzero(np.mean(blocks**2, axis=1) > 0.003**2)
    if not active.size:
        raise ValueError("no audible speech in recording")
    mask = np.zeros(samples.size, bool)
    mask[max(0, active[0] * step - 1100) : (active[-1] + 1) * step + 2100] = True
    for x, y in zip(active[:-1], active[1:], strict=True):
        keep = 24 if tight else (39 if y - x > 71 else 26)
        if y - x > keep + 3:
            mask[(x + 1 + keep // 2) * step : (y - keep // 2) * step] = False
    a = samples[mask]
    if len(a) < 480:
        raise ValueError("recording is too short")
    a[:210] *= np.linspace(0, 1, 210)
    a[-260:] *= np.linspace(1, 0, 260)
    a *= 0.100 / np.sqrt(np.mean(a * a))
    return soft_clip(a, 0.54, 0.395), mask


def _normalize_natural(samples: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Preserve original speech pauses and rhythm with gentle edge fades and safe peak level."""
    mask = np.ones(samples.size, dtype=bool)
    a = samples.astype(np.float32, copy=True)
    if len(a) < 48:
        return a, mask
    rms = float(np.sqrt(np.mean(a * a)))
    if rms > 1e-6:
        a *= min(4.0, 0.100 / rms)
    fade_in = min(210, len(a) // 4)
    fade_out = min(260, len(a) // 4)
    if fade_in > 0:
        a[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
    if fade_out > 0:
        a[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)
    return soft_clip(a, 0.72, 0.25), mask


def _resolve_bool_setting(scene: dict, tts: dict, key: str, default: bool) -> bool:
    if key in scene and scene[key] is not None:
        return bool(scene[key])
    if key in tts and tts[key] is not None:
        return bool(tts[key])
    return default


def _decode_audio_to_f32(ffmpeg: str, audio: Path, speed: float, use_eq: bool) -> np.ndarray:
    filters: list[str] = []
    if use_eq:
        filters.append(VOICE_EQ)
    if abs(speed - 1.0) > 1e-4:
        filters.append(f"atempo={speed}")
    cmd = [ffmpeg, "-v", "error", "-i", str(audio), "-vn"]
    if filters:
        cmd.extend(["-af", ",".join(filters)])
    cmd.extend(["-ar", str(RATE), "-ac", "1", "-f", "f32le", "-"])
    return np.frombuffer(subprocess.check_output(cmd), "<f4")


def _synthesize_single_take(
    take_scene: dict,
    project: Path,
    ffmpeg: str,
    tts: dict,
    speed: float,
    silent: bool,
    *,
    tts_mode: str = "edge",
    voicebox_url: str | None = None,
    tts_fallback: str = "edge",
    skip_probe: bool = False,
) -> tuple[Path, list]:
    voice = tts.get("voice", DEFAULT_VOICE)
    rate = tts.get("rate", "+5%")
    if rec := take_scene.get("recording"):
        return project / rec["file"], json.loads((project / rec["marks"]).read_text("utf-8-sig"))
    if tts_mode in ("voicebox", "auto"):
        from .narration import probe_media_duration
        from .tts_provider import (
            _parse_rate_multiplier,
            estimate_word_marks,
            resolve_tts_backend,
            synthesize_voicebox_audio,
        )

        vb_cfg = tts.get("voicebox") or {}
        eff_url = voicebox_url or vb_cfg.get("url")
        backend = tts_mode if skip_probe else resolve_tts_backend(tts_mode, voicebox_url=eff_url, fallback=tts_fallback)[0]
        if backend == "voicebox":
            text = "".join(c.get("tts", "") for c in take_scene["clauses"])
            vb_voice = vb_cfg.get("voice", "")
            vb_model = vb_cfg.get("model", "tts-1")
            vb_instructions = vb_cfg.get("instructions")
            vb_speed = _parse_rate_multiplier(rate)
            cache = project / ".amv_cache" / "paragraph_voicebox"
            cache.mkdir(parents=True, exist_ok=True)
            key = hashlib.sha256(
                json.dumps([eff_url, vb_voice, vb_model, rate, vb_instructions or "", text]).encode()
            ).hexdigest()
            audio = cache / f"{key}.wav"
            meta = cache / f"{key}.json"
            if not (audio.exists() and audio.stat().st_size and meta.exists()):
                try:
                    synthesize_voicebox_audio(
                        text,
                        audio,
                        base_url=eff_url,
                        voice=vb_voice,
                        model=vb_model,
                        speed=vb_speed,
                        instructions=vb_instructions,
                        response_format="wav",
                        auto_pace=False,
                    )
                    dur = probe_media_duration(audio, ffmpeg_exe=ffmpeg)
                    marks = estimate_word_marks(text, dur)
                    meta.write_text(json.dumps(marks, ensure_ascii=False), "utf-8")
                except Exception as exc:
                    if tts_fallback == "none":
                        raise
                    import sys

                    print(
                        f"[amv] Voicebox synthesis failed ({exc}); falling back to '{tts_fallback}'.",
                        file=sys.stderr,
                    )
                    if tts_fallback == "silent":
                        return Path(""), []
                    return _take(take_scene, project, voice, rate)
            else:
                marks = json.loads(meta.read_text("utf-8"))
            return audio, marks
        if backend == "silent":
            return Path(""), []
    return _take(take_scene, project, voice, rate)


def _scene_audio_mixed(
    scene: dict,
    project: Path,
    ffmpeg: str,
    tts: dict,
    speed: float,
    fps: int,
    lead: int,
    silent: bool,
    *,
    tts_mode: str = "edge",
    voicebox_url: str | None = None,
    tts_fallback: str = "edge",
    skip_probe: bool = False,
    tighten_pauses: bool = False,
    use_voice_eq: bool = False,
) -> tuple[np.ndarray, list[int]]:
    """Assemble a scene containing a mix of spoken and silent visual/caption-only clauses."""
    frame = RATE // fps
    chunks: list[np.ndarray] = []
    cuts: list[int] = []
    cursor_frames = 0
    for idx, clause in enumerate(scene["clauses"]):
        cuts.append(0 if idx == 0 else lead + cursor_frames)
        text = clause.get("tts", "").strip()
        if not text:
            c_dur = float(clause.get("duration_sec") or 0.0)
            if c_dur <= 0:
                c_dur = estimate_speaking_duration(clause.get("sub", ""), lead_in_sec=0, tail_pad_sec=0)
            c_frames = max(1, round(max(0.1, c_dur) * fps))
            chunks.append(np.zeros(c_frames * frame, np.float32))
            cursor_frames += c_frames
            continue
        if silent:
            c_dur = float(clause.get("duration_sec") or 0.0)
            if c_dur <= 0:
                c_dur = estimate_speaking_duration(text, lead_in_sec=0, tail_pad_sec=0) / speed
            c_frames = max(1, round(max(0.1, c_dur) * fps))
            chunks.append(np.zeros(c_frames * frame, np.float32))
            cursor_frames += c_frames
            continue
        sub_scene = {"key": f"{scene['key']}_c{idx}", "clauses": [clause]}
        audio_path, _ = _synthesize_single_take(
            sub_scene,
            project,
            ffmpeg,
            tts,
            speed,
            silent,
            tts_mode=tts_mode,
            voicebox_url=voicebox_url,
            tts_fallback=tts_fallback,
            skip_probe=skip_probe,
        )
        if not str(audio_path):
            c_dur = float(clause.get("duration_sec") or estimate_speaking_duration(text, lead_in_sec=0, tail_pad_sec=0))
            c_frames = max(1, round(max(0.1, c_dur) * fps))
            chunks.append(np.zeros(c_frames * frame, np.float32))
            cursor_frames += c_frames
            continue
        raw = _decode_audio_to_f32(ffmpeg, audio_path, speed, use_voice_eq)
        if tighten_pauses:
            seg, _ = tighten(raw, scene.get("tight", False))
        else:
            seg, _ = _normalize_natural(raw)
        c_frames = max(1, math.ceil(len(seg) / frame))
        padded = np.pad(seg, (0, c_frames * frame - len(seg)))
        chunks.append(padded)
        cursor_frames += c_frames
    return np.concatenate(chunks) if chunks else np.zeros(0, np.float32), cuts


def _scene_audio(
    scene,
    project,
    ffmpeg,
    tts,
    speed,
    fps,
    lead,
    silent,
    *,
    tts_mode="edge",
    voicebox_url=None,
    tts_fallback="edge",
    skip_probe=False,
    tighten_pauses=True,
    use_voice_eq=True,
):
    clauses = scene.get("clauses") or []
    if not clauses:
        dur = float(scene.get("duration_sec") or 0.0)
        if dur <= 0:
            raise ValueError(f"{scene['key']}: visual-only scene requires a positive duration_sec")
        return np.zeros(0, np.float32), [0]
    if any(not c.get("tts", "").strip() for c in clauses):
        return _scene_audio_mixed(
            scene,
            project,
            ffmpeg,
            tts,
            speed,
            fps,
            lead,
            silent,
            tts_mode=tts_mode,
            voicebox_url=voicebox_url,
            tts_fallback=tts_fallback,
            skip_probe=skip_probe,
            tighten_pauses=tighten_pauses,
            use_voice_eq=use_voice_eq,
        )
    if silent:
        lengths = [
            max(
                1,
                round(
                    (
                        float(c["duration_sec"])
                        if c.get("duration_sec")
                        else estimate_speaking_duration(c["tts"], lead_in_sec=0, tail_pad_sec=0) / speed
                    )
                    * fps
                ),
            )
            for c in clauses
        ]
        return np.zeros(sum(lengths) * (RATE // fps), np.float32), [0] + [
            lead + int(i) for i in np.cumsum(lengths[:-1])
        ]
    audio, marks = _synthesize_single_take(
        scene,
        project,
        ffmpeg,
        tts,
        speed,
        silent,
        tts_mode=tts_mode,
        voicebox_url=voicebox_url,
        tts_fallback=tts_fallback,
        skip_probe=skip_probe,
    )
    if not str(audio):
        return _scene_audio(
            scene,
            project,
            ffmpeg,
            tts,
            speed,
            fps,
            lead,
            True,
            tighten_pauses=tighten_pauses,
            use_voice_eq=use_voice_eq,
        )
    indices = word_indices(scene, marks)
    raw = _decode_audio_to_f32(ffmpeg, audio, speed, use_voice_eq)
    if tighten_pauses:
        samples, mask = tighten(raw, scene.get("tight", False))
    else:
        samples, mask = _normalize_natural(raw)
    cuts = [0]
    previous, kept = 0, 0
    for index in indices[1:]:
        end = int(marks[index][1] / speed * RATE)
        kept += int(mask[previous:end].sum())
        previous = end
        cue = lead + round(kept / (RATE // fps)) - 1
        if end >= len(mask) or not cuts[-1] < cue < lead + math.ceil(len(samples) / (RATE // fps)):
            raise ValueError(f"{scene['key']}: word {index} cuts outside speech or collapses at {fps} fps")
        cuts.append(cue)
    return samples, cuts


def build_paragraphs(
    manifest: dict,
    project: Path,
    wav_path: Path,
    *,
    ffmpeg: str,
    fps: int,
    speed: float,
    tts_mode: str,
    float_master: BinaryIO | None = None,
    voicebox_url: str | None = None,
    tts_fallback: str = "edge",
) -> list[dict]:
    """Compile final frame windows before rendering. All three clocks use these same integer cuts."""
    if fps <= 0 or RATE % fps or not 0.5 <= speed <= 2 or tts_mode not in ("edge", "voicebox", "auto", "silent"):
        raise ValueError("Paragraphs require fps dividing 48000, speed 0.5..2 and edge/voicebox/auto/silent TTS")
    is_timeline = manifest.get("sync_mode") == "timeline"
    plans = []
    frame = RATE // fps
    start = 0
    tts_cfg = manifest.get("tts", {})
    default_tighten = not is_timeline
    default_eq = not is_timeline
    effective_tts_mode = tts_mode
    has_spoken = any(
        not s.get("recording") and any(c.get("tts", "").strip() for c in (s.get("clauses") or []))
        for s in manifest["scenes"]
    )
    if tts_mode in ("voicebox", "auto") and has_spoken:
        from .tts_provider import resolve_tts_backend

        vb_cfg = tts_cfg.get("voicebox") or {}
        eff_url = voicebox_url or vb_cfg.get("url")
        effective_tts_mode, _ = resolve_tts_backend(tts_mode, voicebox_url=eff_url, fallback=tts_fallback)
    with wave.open(str(wav_path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        for i, scene in enumerate(manifest["scenes"]):
            clauses = scene.get("clauses") or []
            last = i == len(manifest["scenes"]) - 1
            if not clauses:
                dur = float(scene.get("duration_sec") or 0.0)
                if dur <= 0:
                    raise ValueError(f"{scene['key']}: timeline scene without clauses requires duration_sec > 0")
                n = max(1, round(dur * fps))
                take = np.zeros(n * frame, np.float32)
                wav.writeframesraw((take * 32767).astype("<i2").tobytes())
                if float_master is not None:
                    float_master.write(take.astype("<f4", copy=False).tobytes())
                plans.append(
                    dict(
                        stage_idx=i,
                        scene_key=scene["key"],
                        start_frame=start,
                        start_sec=round(start / fps, 6),
                        n_frames=n,
                        stage_sec=n / fps,
                        cues=[(0.0, n / fps, "")],
                        cuts=[0],
                        cut_secs=[0.0],
                        caption_end=n,
                    )
                )
                start += n
                continue
            default_lead = 0.0 if is_timeline else (0.1 if i == 0 else 1 / 30)
            default_tail = 0.0 if is_timeline else (1.1 if last else 2 / 30)
            lead = round(scene.get("lead_sec", default_lead) * fps)
            tail = round(scene.get("tail_sec", default_tail) * fps)
            default_hold = 0.0 if is_timeline else (0.6 if last else 0.0)
            hold = min(tail, round(scene.get("caption_hold_sec", default_hold) * fps))
            tighten_pauses = _resolve_bool_setting(scene, tts_cfg, "tighten_pauses", default_tighten)
            use_voice_eq = _resolve_bool_setting(scene, tts_cfg, "voice_eq", default_eq)
            audio, cuts = _scene_audio(
                scene,
                project,
                ffmpeg,
                tts_cfg,
                speed,
                fps,
                lead,
                effective_tts_mode == "silent",
                tts_mode=effective_tts_mode,
                voicebox_url=voicebox_url,
                tts_fallback=tts_fallback,
                skip_probe=True,
                tighten_pauses=tighten_pauses,
                use_voice_eq=use_voice_eq,
            )
            n = max(
                lead + math.ceil(len(audio) / frame) + tail,
                round(float(scene.get("duration_sec", 0)) * fps),
            )
            take = np.pad(audio, (lead * frame, (n - lead) * frame - len(audio)))
            wav.writeframesraw((take * 32767).astype("<i2").tobytes())
            if float_master is not None:
                # Do not quantize the voice before summing it with the music.
                float_master.write(take.astype("<f4", copy=False).tobytes())
            ends = cuts[1:] + [n - hold]
            cues = [
                (a / fps, b / fps, c.get("sub", "")) for a, b, c in zip(cuts, ends, clauses, strict=True)
            ]
            plans.append(
                dict(
                    stage_idx=i,
                    scene_key=scene["key"],
                    start_frame=start,
                    start_sec=round(start / fps, 6),
                    n_frames=n,
                    stage_sec=n / fps,
                    cues=cues,
                    cuts=cuts,
                    cut_secs=[round(c / fps, 6) for c in cuts],
                    caption_end=n - hold,
                )
            )
            start += n
    return plans


def subtitles(plans, fps):
    def stamp(frame):
        seconds, ms = divmod(round(frame * 1000 / fps), 1000)
        h, rest = divmod(seconds, 3600)
        return f"{h:02}:{rest // 60:02}:{rest % 60:02},{ms:03}"

    entries = []
    for p in plans:
        bounds = [*p["cuts"], p["caption_end"]]
        for j, (_, _, text) in enumerate(p["cues"]):
            clean = text.replace("*", "").strip()
            if not clean:
                continue
            start = p["start_frame"] + bounds[j]
            end = p["start_frame"] + bounds[j + 1]
            entries.append(f"{len(entries) + 1}\n{stamp(start)} --> {stamp(end)}\n{clean}\n\n")
    return "".join(entries)
