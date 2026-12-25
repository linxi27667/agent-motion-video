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
    if manifest.get("sync_mode") != "paragraph":
        raise ValueError("Use a tutorial manifest with sync_mode=paragraph")
    scenes = manifest.get("scenes")
    if not scenes or manifest.get("format") != "amv-studio-1":
        raise ValueError("Paragraph sync requires an authored studio with scenes")
    for scene in scenes:
        for field in ("lead_sec", "tail_sec", "duration_sec", "music_gain"):
            if field in scene and not _positive_or_zero(scene[field]):
                raise ValueError(f"{scene['key']}: invalid {field}")
        for item in [scene, *scene["clauses"]]:
            if "accent" in item and item["accent"] not in tuple(ACCENTS):
                raise ValueError(f"{scene['key']}: unknown accent, choose from {', '.join(ACCENTS)}")
        for clause in scene["clauses"]:
            if clause["sub"].count("*") % 2:
                raise ValueError(f"{scene['key']}: use paired * markers in sub")
        if "recording" in scene:
            rec = scene["recording"]
            if not isinstance(rec, dict) or not all(
                isinstance(rec.get(k), str) and rec[k] for k in ("file", "marks")
            ):
                raise ValueError(f"{scene['key']}: recording needs file and marks")
    bgm = manifest.get("bgm", {})
    for field in ("gain", "outro_gain", "start_sec"):
        if field in bgm and not _positive_or_zero(bgm[field]):
            raise ValueError(f"bgm: invalid {field}")


def _positive_or_zero(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def _automation(manifest, plans, fps, length):
    frame = RATE // fps
    cfg = manifest.get("bgm", {})
    curve = {0: cfg.get("gain", 0.315)}
    events = []
    for scene, plan in zip(manifest["scenes"], plans, strict=True):
        start = plan["start_frame"] * frame
        if "music_gain" in scene:
            curve[start] = scene["music_gain"]
        for cut, item in zip([0, *plan["cuts"]], [scene, *scene["clauses"]], strict=True):
            for offset, hz, decay, amp, sweep in ACCENTS.get(item.get("accent"), ()):
                t = np.arange(round(RATE * decay)) / RATE
                signal = (
                    np.sin(2 * np.pi * (hz * t + sweep * t * t))
                    * np.minimum(1, t * 440)
                    * np.exp(-6.1 * t / decay)
                    * amp
                )
                events.append((start + cut * frame + round(offset * RATE), signal))
    fade = max(max(curve), length - RATE)
    curve.setdefault(fade, cfg.get("outro_gain", curve[max(curve)]))
    curve[max(fade + 1, length - 900)] = 0
    return list(curve), list(curve.values()), events


def mix_tutorial(reader: BinaryIO, music: Path, target: Path, manifest, plans, fps, start_sec):
    """Mix uncompressed stems one second at a time. Leave the music at its original tempo."""
    if not _positive_or_zero(start_sec):
        raise ValueError("Invalid music start")
    reader.seek(0)
    with wave.open(str(target), "wb") as writer:
        writer.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        length = sum(p["n_frames"] for p in plans) * (RATE // fps)
        points, levels, events = _automation(manifest, plans, fps, length)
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
                    block = decoder.stdout.read(8 * (end - first))
                    if len(block) != 8 * (end - first):
                        raise ValueError(f"Could not decode enough music from {music}")
                    bg = np.frombuffer(block, "<f4").reshape(-1, 2).copy()
                    bg *= np.interp(np.arange(first, end), points, levels)[:, None]
                    for pos, sound in events:
                        lo, hi = max(first, pos), min(end, pos + len(sound))
                        if hi > lo:
                            bg[lo - first : hi - first] += sound[lo - pos : hi - pos, None]
                    dry = np.frombuffer(reader.read(4 * (end - first)), "<f4")
                    mix = soft_clip(dry[:, None] * 1.18 + bg, 0.6, 0.30)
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
    with tempfile.TemporaryFile(dir=scratch) as master:
        plans = build_paragraphs(
            manifest,
            project,
            voice,
            ffmpeg=imageio_ffmpeg.get_ffmpeg_exe(),
            fps=fps,
            speed=speed,
            tts_mode=tts_mode,
            float_master=master if music else None,
            voicebox_url=voicebox_url,
            tts_fallback=tts_fallback,
        )
        frames = sum(p["n_frames"] for p in plans)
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
            )
    if any(sc.get("video") for sc in manifest.get("scenes") or []):
        from .video_track import overlay_scene_video_audio_on_wav

        mix_base = scratch / "mix.wav" if music else voice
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
    speed = float(manifest.get("render", {}).get("speed", 1.055))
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
        files = ["voice.wav", "captions.srt", "timeline.json"] + (["mix.wav"] if source else [])
        inputs = {manifest_path, source}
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
        captions=sum(len(p["cuts"]) for p in plans),
    )
