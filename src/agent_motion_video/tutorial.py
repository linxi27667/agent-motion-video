"""Tutorial soundtrack: preview and final render share a sample clock and a single mix."""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import BinaryIO

import imageio_ffmpeg
import numpy as np

from .beat_bgm import get_default_bgm_path, synthesize_vibe_bgm_wav
from .narration import DEFAULT_SAMPLE_RATE as RATE
from .paragraph import build_paragraphs, soft_clip, subtitles

# Offsets are relative to the scene or clause, never the whole film.
ACCENTS = {
    "step": [(-0.03, 115, 0.36, 0.102, -125)],
    "cut": [(-0.015, 104, 0.28, 0.075, -118)],
    "confirm": [(0.13, 678, 0.117, 0.039, 0), (0.21, 1039, 0.145, 0.042, 0)],
    "ready": [(0.93, 704, 0.134, 0.041, 0), (1.02, 1048, 0.173, 0.037, 0)],
    "keys": [(s, 510 + int(330 * s) % 147, 0.05, 0.019, -1770) for s in np.arange(0.1, 1.62, 0.094)],
}


def validate_tutorial(manifest):
    if manifest.get("sync_mode") not in ("paragraph", "timeline"):
        raise ValueError("Use a tutorial/timeline manifest with sync_mode=paragraph or timeline")
    scenes = manifest.get("scenes")
    if not scenes or manifest.get("format") != "amv-studio-1":
        raise ValueError("Paragraph/timeline sync requires an authored studio with scenes")
    is_timeline = manifest.get("sync_mode") == "timeline"
    for scene in scenes:
        for field in ("lead_sec", "tail_sec", "duration_sec", "music_gain", "caption_hold_sec"):
            if field in scene and not _positive_or_zero(scene[field]):
                raise ValueError(f"{scene['key']}: invalid {field}")
        clauses = scene.get("clauses") or []
        for item in [scene, *clauses]:
            if "accent" in item and item["accent"] not in tuple(ACCENTS):
                raise ValueError(f"{scene['key']}: unknown accent, choose from {', '.join(ACCENTS)}")
        for clause in clauses:
            sub = clause.get("sub", "")
            if sub.count("*") % 2:
                raise ValueError(f"{scene['key']}: use paired * markers in sub")
        if "recording" in scene:
            rec = scene["recording"]
            if not isinstance(rec, dict) or not all(
                isinstance(rec.get(k), str) and rec[k] for k in ("file", "marks")
            ):
                raise ValueError(f"{scene['key']}: recording needs file and marks")
        if is_timeline and not clauses and not scene.get("duration_sec"):
            raise ValueError(f"{scene['key']}: visual-only timeline scene requires duration_sec")
        if "sfx" in scene and not isinstance(scene["sfx"], list):
            raise ValueError(f"{scene['key']}: sfx must be a list")
    bgm = manifest.get("bgm", {})
    for field in ("gain", "outro_gain", "start_sec", "outro_fade_sec"):
        if field in bgm and not _positive_or_zero(bgm[field]):
            raise ValueError(f"bgm: invalid {field}")
    duck = bgm.get("ducking")
    if duck is not None and not isinstance(duck, (bool, dict)):
        raise ValueError("bgm.ducking must be a boolean or object")
    if isinstance(duck, dict):
        if "depth_db" in duck and (
            type(duck["depth_db"]) not in (int, float)
            or not math.isfinite(duck["depth_db"])
            or duck["depth_db"] > 0
        ):
            raise ValueError("bgm.ducking.depth_db must be <= 0")
        for fld in ("attack_ms", "release_ms"):
            if fld in duck and (
                type(duck[fld]) not in (int, float)
                or not math.isfinite(duck[fld])
                or duck[fld] <= 0
            ):
                raise ValueError(f"bgm.ducking.{fld} must be > 0")
    if "sfx" in manifest and not isinstance(manifest["sfx"], list):
        raise ValueError("manifest.sfx must be a list")
    audio = manifest.get("audio") or {}
    if "voice_gain" in audio and not _positive_or_zero(audio["voice_gain"]):
        raise ValueError("audio.voice_gain must be >= 0")


def _positive_or_zero(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def _transparent_limit(pcm: np.ndarray, knee: float = 0.88, ceiling: float = 0.95) -> np.ndarray:
    """Leave signals untouched below knee, smoothly approach ceiling above knee."""
    room = max(1e-4, ceiling - knee)
    mag = np.abs(pcm)
    return np.sign(pcm) * np.where(mag <= knee, mag, knee + room * np.tanh((mag - knee) / room))


def _resolve_ducking(manifest: dict) -> dict | None:
    bgm = manifest.get("bgm") or {}
    is_timeline = manifest.get("sync_mode") == "timeline"
    raw = bgm.get("ducking")
    if raw is False:
        return None
    if raw is None:
        if not is_timeline:
            return None
        return {"depth_db": -8.0, "attack_ms": 15.0, "release_ms": 280.0, "threshold_db": -38.0}
    if raw is True:
        return {"depth_db": -8.0, "attack_ms": 15.0, "release_ms": 280.0, "threshold_db": -38.0}
    if not raw.get("enabled", True):
        return None
    depth_db = float(raw.get("depth_db", -8.0))
    if depth_db >= 0.0:
        return None
    return {
        "depth_db": depth_db,
        "attack_ms": float(raw.get("attack_ms", 15.0)),
        "release_ms": float(raw.get("release_ms", 280.0)),
        "threshold_db": float(raw.get("threshold_db", -38.0)),
    }


def compute_voice_duck_curve(
    voice_mono: np.ndarray,
    *,
    depth_db: float = -8.0,
    attack_ms: float = 15.0,
    release_ms: float = 280.0,
    threshold_db: float = -38.0,
    sample_rate: int = RATE,
) -> np.ndarray:
    """Compute a smooth per-sample BGM gain envelope (1.0 in silence -> 10**(depth_db/20) on speech)."""
    n = len(voice_mono)
    if n == 0 or depth_db >= 0.0:
        return np.ones(n, dtype=np.float32)
    win = max(1, round(sample_rate * 0.010))
    n_blocks = math.ceil(n / win)
    pad = n_blocks * win - n
    padded = np.pad(voice_mono.astype(np.float32, copy=False), (0, pad))
    rms = np.sqrt(np.mean(padded.reshape(n_blocks, win) ** 2, axis=1))
    thr = 10.0 ** (threshold_db / 20.0)
    target_gain = 10.0 ** (depth_db / 20.0)
    att = math.exp(-10.0 / max(1.0, attack_ms))
    rel = math.exp(-10.0 / max(1.0, release_ms))

    env = np.empty(n_blocks, dtype=np.float32)
    cur = 1.0
    for i in range(n_blocks):
        goal = target_gain if rms[i] >= thr else 1.0
        coeff = att if goal < cur else rel
        cur = goal + coeff * (cur - goal)
        env[i] = cur
    centers = (np.arange(n_blocks, dtype=np.float32) + 0.5) * win
    return np.interp(np.arange(n, dtype=np.float32), centers, env).astype(np.float32)


def _decode_sfx_stereo(ffmpeg_exe: str, path: Path) -> np.ndarray:
    """Decode any audio file to (2, N) float32 at RATE Hz."""
    raw = subprocess.check_output(
        [
            ffmpeg_exe,
            "-v",
            "error",
            "-i",
            str(path),
            "-vn",
            "-ar",
            str(RATE),
            "-ac",
            "2",
            "-f",
            "f32le",
            "-",
        ]
    )
    arr = np.frombuffer(raw, "<f4")
    if arr.size == 0:
        return np.zeros((2, 0), dtype=np.float32)
    return arr.reshape(-1, 2).T.copy()


def _pan_gains(pan: float) -> tuple[float, float]:
    clamped = max(-1.0, min(1.0, float(pan)))
    theta = (clamped + 1.0) * math.pi / 4.0
    return math.cos(theta) * math.sqrt(2.0), math.sin(theta) * math.sqrt(2.0)


def _collect_sfx_specs(manifest: dict) -> list[dict]:
    items: list[dict] = []
    for raw in manifest.get("sfx") or []:
        items.append(dict(raw))
    for scene in manifest.get("scenes") or []:
        sk = scene["key"]
        for raw in scene.get("sfx") or []:
            entry = dict(raw)
            entry.setdefault("scene", sk)
            items.append(entry)
        for ci, clause in enumerate(scene.get("clauses") or []):
            for raw in clause.get("sfx") or []:
                entry = dict(raw)
                entry.setdefault("scene", sk)
                entry.setdefault("clause", ci)
                items.append(entry)
    return items


def _load_sfx_events(manifest: dict, project: Path | None, plans: list[dict], fps: int) -> list[tuple[int, np.ndarray, bool]]:
    """Return list of (start_sample, stereo_f32_2xN, duck_with_voice)."""
    specs = _collect_sfx_specs(manifest)
    if not specs:
        return []
    plan_by_key = {p["scene_key"]: p for p in plans}
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    root = project.resolve() if project is not None else None
    decoded_cache: dict[Path, np.ndarray] = {}
    out: list[tuple[int, np.ndarray, bool]] = []
    frame = RATE // fps

    for item in specs:
        gain = float(item.get("gain", 1.0))
        pan = float(item.get("pan", 0.0))
        duck = bool(item.get("duck", False))
        offset_sec = float(item.get("offset_sec", 0.0))

        # Resolve anchor sample
        sk = item.get("scene")
        if sk is not None:
            if sk not in plan_by_key:
                raise ValueError(f"sfx references unknown scene '{sk}'")
            plan = plan_by_key[sk]
            base = plan["start_frame"] * frame
            if "clause" in item and item["clause"] is not None:
                ci = int(item["clause"])
                if not 0 <= ci < len(plan["cuts"]):
                    raise ValueError(f"sfx clause index {ci} out of range for scene '{sk}'")
                base += plan["cuts"][ci] * frame
            elif "at_sec" in item and item["at_sec"] is not None:
                base += round(float(item["at_sec"]) * RATE)
            pos = base + round(offset_sec * RATE)
        else:
            pos = round((float(item.get("at_sec", 0.0)) + offset_sec) * RATE)

        if "file" in item and item["file"]:
            if root is None:
                raise ValueError("Custom SFX file requires project directory context")
            file_path = (root / str(item["file"])).resolve()
            if not file_path.is_relative_to(root) or not file_path.is_file():
                raise ValueError(f"SFX file must exist inside project: {item['file']}")
            if file_path not in decoded_cache:
                decoded_cache[file_path] = _decode_sfx_stereo(ffmpeg_exe, file_path)
            raw = decoded_cache[file_path]
            if raw.shape[1] == 0:
                continue
            lg, rg = _pan_gains(pan)
            # Apply constant-power pan while preserving centered stereo image at pan=0.
            stereo = np.empty_like(raw)
            stereo[0] = raw[0] * (gain * lg)
            stereo[1] = raw[1] * (gain * rg)
            out.append((pos, stereo, duck))
        elif "accent" in item and item["accent"]:
            name = str(item["accent"])
            if name not in ACCENTS:
                raise ValueError(f"Unknown SFX accent '{name}' (choose from {', '.join(ACCENTS)})")
            lg, rg = _pan_gains(pan)
            for off, hz, decay, amp, sweep in ACCENTS[name]:
                t = np.arange(round(RATE * decay)) / RATE
                sig = (
                    np.sin(2 * np.pi * (hz * t + sweep * t * t))
                    * np.minimum(1, t * 440)
                    * np.exp(-6.1 * t / decay)
                    * amp
                    * gain
                ).astype(np.float32)
                stereo = np.vstack([sig * lg, sig * rg])
                out.append((pos + round(off * RATE), stereo, duck))
        else:
            raise ValueError("SFX item must specify 'file' or 'accent'")
    return out


def _automation(manifest, plans, fps, length):
    frame = RATE // fps
    cfg = manifest.get("bgm", {})
    is_timeline = manifest.get("sync_mode") == "timeline"
    curve = {0: cfg.get("gain", 1.0 if is_timeline else 0.315)}
    events = []
    for scene, plan in zip(manifest["scenes"], plans, strict=True):
        start = plan["start_frame"] * frame
        if "music_gain" in scene:
            curve[start] = scene["music_gain"]
        clauses = scene.get("clauses") or []
        clause_cuts = plan["cuts"] if clauses else []
        for cut, item in zip([0, *clause_cuts], [scene, *clauses], strict=True):
            for offset, hz, decay, amp, sweep in ACCENTS.get(item.get("accent"), ()):
                t = np.arange(round(RATE * decay)) / RATE
                signal = (
                    np.sin(2 * np.pi * (hz * t + sweep * t * t))
                    * np.minimum(1, t * 440)
                    * np.exp(-6.1 * t / decay)
                    * amp
                )
                events.append((start + cut * frame + round(offset * RATE), signal))
    outro_fade_sec = float(cfg.get("outro_fade_sec", 0.0 if is_timeline else 1.0))
    if outro_fade_sec > 0:
        fade_samples = round(outro_fade_sec * RATE)
        fade = max(max(curve), length - fade_samples)
        curve.setdefault(fade, cfg.get("outro_gain", curve[max(curve)]))
        curve[max(fade + 1, length - 900)] = 0
    return list(curve), list(curve.values()), events


def mix_tutorial(
    reader: BinaryIO,
    music: Path | None,
    target: Path,
    manifest,
    plans,
    fps,
    start_sec,
    *,
    project: Path | None = None,
):
    """Mix uncompressed stems one second at a time. Supports real RMS ducking, custom SFX, and mastering controls."""
    if not _positive_or_zero(start_sec):
        raise ValueError("Invalid music start")
    length = sum(p["n_frames"] for p in plans) * (RATE // fps)
    is_timeline = manifest.get("sync_mode") == "timeline"
    audio_cfg = manifest.get("audio") or {}
    voice_gain = float(audio_cfg.get("voice_gain", 1.0 if is_timeline else 1.18))
    limiter = str(audio_cfg.get("limiter", "transparent" if is_timeline else "soft_clip"))

    duck_cfg = _resolve_ducking(manifest)
    duck_env: np.ndarray | None = None
    if duck_cfg is not None and music is not None:
        reader.seek(0)
        voice_all = np.frombuffer(reader.read(4 * length), "<f4")
        duck_env = compute_voice_duck_curve(
            voice_all,
            depth_db=duck_cfg["depth_db"],
            attack_ms=duck_cfg["attack_ms"],
            release_ms=duck_cfg["release_ms"],
            threshold_db=duck_cfg["threshold_db"],
        )

    sfx_events = _load_sfx_events(manifest, project, plans, fps)
    ducked_sfx = [(p, s) for p, s, d in sfx_events if d]
    dry_sfx = [(p, s) for p, s, d in sfx_events if not d]

    reader.seek(0)
    points, levels, events = _automation(manifest, plans, fps, length)

    def _finish_block(dry_mono: np.ndarray, bg_stereo: np.ndarray, sfx_stereo: np.ndarray) -> np.ndarray:
        summed = dry_mono[:, None] * voice_gain + bg_stereo + sfx_stereo
        if limiter == "none":
            return np.clip(summed, -1.0, 1.0)
        if limiter == "transparent":
            return _transparent_limit(summed)
        return soft_clip(summed, 0.6, 0.30)

    def _sum_sfx(block_len: int, first: int, items: list[tuple[int, np.ndarray]]) -> np.ndarray:
        acc = np.zeros((block_len, 2), dtype=np.float32)
        end = first + block_len
        for pos, stereo in items:
            lo, hi = max(first, pos), min(end, pos + stereo.shape[1])
            if hi > lo:
                acc[lo - first : hi - first, 0] += stereo[0, lo - pos : hi - pos]
                acc[lo - first : hi - first, 1] += stereo[1, lo - pos : hi - pos]
        return acc

    with wave.open(str(target), "wb") as writer:
        writer.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        if music is None:
            for first in range(0, length, RATE):
                end = min(length, first + RATE)
                n_blk = end - first
                bg = np.zeros((n_blk, 2), dtype=np.float32)
                for pos, sound in events:
                    lo, hi = max(first, pos), min(end, pos + len(sound))
                    if hi > lo:
                        bg[lo - first : hi - first] += sound[lo - pos : hi - pos, None]
                sfx_blk = _sum_sfx(n_blk, first, ducked_sfx) + _sum_sfx(n_blk, first, dry_sfx)
                dry = np.frombuffer(reader.read(4 * n_blk), "<f4")
                mix = _finish_block(dry, bg, sfx_blk)
                writer.writeframesraw((mix * 32767).astype("<i2").tobytes())
            return

        eq = (
            "equalizer=f=1900:t=q:w=0.58:g=-3.7"
            if manifest.get("bgm", {}).get("vocal_pocket_eq", True)
            else "anull"
        )
        cmd = [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-v",
            "error",
            "-stream_loop",
            "-1",
            "-ss",
            str(start_sec),
            "-i",
            str(music),
            "-t",
            str(length / RATE),
            "-vn",
            "-af",
            eq,
            "-ar",
            str(RATE),
            "-ac",
            "2",
            "-f",
            "f32le",
            "-",
        ]
        with subprocess.Popen(cmd, stdout=subprocess.PIPE) as decoder:
            try:
                for first in range(0, length, RATE):
                    end = min(length, first + RATE)
                    n_blk = end - first
                    block = decoder.stdout.read(8 * n_blk)
                    if len(block) != 8 * n_blk:
                        raise ValueError(f"Could not decode enough music from {music}")
                    bg = np.frombuffer(block, "<f4").reshape(-1, 2).copy()
                    bg *= np.interp(np.arange(first, end), points, levels)[:, None]
                    if ducked_sfx:
                        bg += _sum_sfx(n_blk, first, ducked_sfx)
                    if duck_env is not None:
                        bg *= duck_env[first:end, None]
                    for pos, sound in events:
                        lo, hi = max(first, pos), min(end, pos + len(sound))
                        if hi > lo:
                            bg[lo - first : hi - first] += sound[lo - pos : hi - pos, None]
                    sfx_dry = _sum_sfx(n_blk, first, dry_sfx) if dry_sfx else np.zeros((n_blk, 2), dtype=np.float32)
                    dry = np.frombuffer(reader.read(4 * n_blk), "<f4")
                    mix = _finish_block(dry, bg, sfx_dry)
                    writer.writeframesraw((mix * 32767).astype("<i2").tobytes())
                decoder.stdout.read()
                if decoder.wait():
                    raise RuntimeError(f"Music decoder failed for {music}")
            finally:
                if decoder.poll() is None:
                    decoder.kill()


def prepare_tutorial(
    manifest,
    project,
    scratch,
    *,
    fps,
    speed,
    tts_mode,
    no_bgm=False,
    start_sec=None,
    voicebox_url=None,
    tts_fallback="edge",
):
    """Compile the same master for a quick listen and for the video renderer."""
    validate_tutorial(manifest)
    scratch.mkdir(parents=True, exist_ok=True)
    voice = scratch / "voice.wav"
    bgm = manifest.get("bgm", {})
    source = None
    music = not no_bgm and bgm.get("enabled", True)
    has_sfx = bool(_collect_sfx_specs(manifest)) or any(
        sc.get("accent") or any(cl.get("accent") for cl in (sc.get("clauses") or []))
        for sc in manifest.get("scenes") or []
    )
    need_mix = music or (has_sfx and manifest.get("sync_mode") == "timeline")
    with tempfile.TemporaryFile(dir=scratch) as master:
        plans = build_paragraphs(
            manifest,
            project,
            voice,
            ffmpeg=imageio_ffmpeg.get_ffmpeg_exe(),
            fps=fps,
            speed=speed,
            tts_mode=tts_mode,
            float_master=master if need_mix else None,
            voicebox_url=voicebox_url,
            tts_fallback=tts_fallback,
        )
        frames = sum(p["n_frames"] for p in plans)
        if need_mix:
            if music:
                if bgm.get("file"):
                    source = (project / bgm["file"]).resolve()
                elif bgm.get("mode") == "procedural":
                    source = synthesize_vibe_bgm_wav(
                        scratch / "procedural.wav", duration_sec=frames / fps + 1.5
                    )
                else:
                    source = get_default_bgm_path()
            mix_tutorial(
                master,
                source,
                scratch / "mix.wav",
                manifest,
                plans,
                fps,
                bgm.get("start_sec", 0) if start_sec is None else start_sec,
                project=project,
            )
    if any(sc.get("video") for sc in manifest.get("scenes") or []):
        from .video_track import overlay_scene_video_audio_on_wav

        mix_base = scratch / "mix.wav" if (scratch / "mix.wav").is_file() else voice
        mix_tmp = scratch / "mix_with_video.wav"
        if overlay_scene_video_audio_on_wav(
            mix_base,
            mix_tmp,
            manifest,
            plans,
            project,
            fps=fps,
            sample_rate=RATE,
            ffmpeg_exe=imageio_ffmpeg.get_ffmpeg_exe(),
        ):
            mix_tmp.replace(scratch / "mix.wav")
    (scratch / "captions.srt").write_text(subtitles(plans, fps), "utf-8-sig")
    timeline = dict(fps=fps, frames=frames, stages=plans)
    (scratch / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), "utf-8")
    return voice, plans, frames / fps, source


def soundtrack(
    manifest_path: Path,
    out_dir: Path,
    *,
    tts_mode="edge",
    no_bgm=False,
    voicebox_url=None,
    tts_fallback="edge",
):
    """Preview audio, captions and cut timings without launching the graphics renderer."""
    from .authoring import validate_studio

    manifest_path = manifest_path.resolve()
    manifest = json.loads(manifest_path.read_text("utf-8"))
    validate_studio(manifest)
    fps = int(manifest.get("fps", 30))
    default_speed = 1.0 if manifest.get("sync_mode") == "timeline" else 1.055
    speed = float(manifest.get("render", {}).get("speed", default_speed))
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_dir) as folder:
        temp = Path(folder)
        _, plans, duration, source = prepare_tutorial(
            manifest,
            manifest_path.parent,
            temp,
            fps=fps,
            speed=speed,
            tts_mode=tts_mode,
            no_bgm=no_bgm,
            voicebox_url=voicebox_url,
            tts_fallback=tts_fallback,
        )
        has_mix = (temp / "mix.wav").is_file()
        files = ["voice.wav", "captions.srt", "timeline.json"] + (["mix.wav"] if has_mix else [])
        inputs = {manifest_path}
        if source is not None:
            inputs.add(source)
        for scene in manifest["scenes"]:
            if rec := scene.get("recording"):
                inputs.update((manifest_path.parent / rec[k]).resolve() for k in ("file", "marks"))
        if any((out_dir / f).resolve() in inputs for f in files):
            raise ValueError("Choose an output folder separate from source recordings and music")
        for f in files:
            (temp / f).replace(out_dir / f)
    return dict(
        out_dir=str(out_dir),
        files=files,
        duration_sec=duration,
        fps=fps,
        frames=sum(p["n_frames"] for p in plans),
        captions=sum(len([c for c in p["cues"] if c[2].replace("*", "").strip()]) for p in plans),
    )
