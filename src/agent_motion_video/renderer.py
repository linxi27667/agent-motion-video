"""Deterministic frame-exact Headless Edge/Chrome/Chromium + HTML5 Canvas video renderer."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

from .beat_bgm import (
    DEFAULT_BEAT_OFFSET_SEC,
    DEFAULT_BEAT_SEC,
    mix_narration_and_bgm,
    snap_scene_timeline,
    synthesize_vibe_bgm_wav,
)
from .narration import (
    DEFAULT_RATE,
    DEFAULT_VOICE,
    concat_wav_clips,
    estimate_speaking_duration,
    group_subtitles,
    pad_audio_clip_to_wav,
    probe_media_duration,
    synthesize_tts_mp3,
    write_silent_wav,
)


@dataclass
class SceneConfig:
    """Single scene specification parsed from manifest.json."""

    key: str
    narration: str
    subtitles: list[str] = field(default_factory=list)
    duration_sec: float | None = None


def detect_browser_executable() -> str | None:
    """Locate local Microsoft Edge, Google Chrome, or Chromium executable."""
    env_exe = os.environ.get("AMV_BROWSER_EXE", "").strip()
    if env_exe and Path(env_exe).is_file():
        return env_exe

    system = platform.system()
    candidates: list[str] = []
    if system == "Windows":
        candidates.extend(
            [
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            ]
        )
    elif system == "Darwin":
        candidates.extend(
            [
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            ]
        )
    else:
        for cmd in (
            "microsoft-edge",
            "microsoft-edge-stable",
            "google-chrome",
            "google-chrome-stable",
            "chromium-browser",
            "chromium",
        ):
            found = shutil.which(cmd)
            if found:
                candidates.append(found)

    for path_str in candidates:
        if Path(path_str).is_file():
            return path_str
    return None


def detect_cjk_fonts() -> list[str]:
    """Detect available CJK / UI fonts on the host machine without leaking user paths."""
    system = platform.system()
    found: list[str] = []
    if system == "Windows":
        win_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        font_map = {
            "Microsoft YaHei": "msyh.ttc",
            "SimHei": "simhei.ttf",
            "Consolas": "consola.ttf",
            "Segoe UI": "segoeui.ttf",
        }
        for label, fname in font_map.items():
            if (win_dir / fname).exists():
                found.append(label)
    elif system == "Darwin":
        if Path("/System/Library/Fonts/PingFang.ttc").exists():
            found.append("PingFang SC")
    else:
        fc = shutil.which("fc-list")
        if fc:
            proc = subprocess.run(
                [fc, ":family"], capture_output=True, text=True, errors="replace", check=False
            )
            for target in ("Noto Sans CJK", "WenQuanYi", "DejaVu Sans", "Liberation Mono"):
                if target.lower() in proc.stdout.lower():
                    found.append(target)
    return found


def detect_environment() -> dict:
    """Inspect Python, ffmpeg, browser engine, and font readiness."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    browser_exe = detect_browser_executable()
    fonts = detect_cjk_fonts()
    return {
        "python_version": sys.version.split()[0],
        "platform": platform.system(),
        "ffmpeg_available": bool(ffmpeg_exe and Path(ffmpeg_exe).exists()),
        "browser_available": browser_exe is not None,
        "browser_kind": Path(browser_exe).name if browser_exe else "playwright-managed-fallback",
        "detected_fonts": fonts,
    }


def render_project(
    manifest_path: Path,
    out_mp4: Path,
    fps_override: int | None = None,
    no_bgm: bool = False,
    tts_mode: str = "edge",
    jpeg_quality: int = 93,
    voice_only_out: Path | None = None,
    work_dir: Path | None = None,
) -> dict:
    """Render a manifest.json + studio.html project into a frame-exact H.264/AAC MP4."""
    t_start = time.time()
    manifest_path = Path(manifest_path).resolve()
    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    project_dir = manifest_path.parent
    studio_html = (project_dir / manifest.get("studio_html", "studio.html")).resolve()
    if not studio_html.exists():
        raise FileNotFoundError(f"Studio HTML not found: {studio_html}")

    width = int(manifest.get("width", 1920))
    height = int(manifest.get("height", 1080))
    fps = int(fps_override or manifest.get("fps", 30))
    film_id = manifest.get("film_id")

    tts_cfg = manifest.get("tts", {})
    voice = tts_cfg.get("voice", DEFAULT_VOICE)
    rate = tts_cfg.get("rate", DEFAULT_RATE)
    lead_in_sec = float(tts_cfg.get("lead_in_sec", 0.16))
    tail_pad_sec = float(tts_cfg.get("tail_pad_sec", 0.42))

    bgm_cfg = manifest.get("bgm", {})
    bgm_enabled = bool(bgm_cfg.get("enabled", True)) and not no_bgm
    beat_sec = float(bgm_cfg.get("beat_sec", DEFAULT_BEAT_SEC))
    offset_sec = float(bgm_cfg.get("offset_sec", DEFAULT_BEAT_OFFSET_SEC))
    under_voice_db = float(bgm_cfg.get("under_voice_db", -18.0))
    breather_lift_db = float(bgm_cfg.get("breather_lift_db", 5.5))

    raw_scenes = manifest.get("scenes", [])
    if not raw_scenes:
        raise ValueError(f"Manifest contains no scenes: {manifest_path}")

    scenes: list[SceneConfig] = []
    for item in raw_scenes:
        narration_text = item.get("narration", "").strip()
        subs = item.get("subtitles") or group_subtitles(narration_text)
        scenes.append(
            SceneConfig(
                key=item["key"],
                narration=narration_text,
                subtitles=subs,
                duration_sec=float(item["duration_sec"]) if item.get("duration_sec") is not None else None,
            )
        )

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    managed_tmp = tempfile.TemporaryDirectory(prefix="amv_build_") if work_dir is None else None
    scratch = Path(work_dir) if work_dir is not None else Path(managed_tmp.name)  # type: ignore[union-attr]
    scratch.mkdir(parents=True, exist_ok=True)

    try:
        # Step 1: Synthesize per-scene raw voice clips BEFORE launching sync_playwright
        raw_clips: list[Path] = []
        speech_durs: list[float] = []
        for idx, sc in enumerate(scenes):
            if tts_mode == "silent":
                est_dur = sc.duration_sec or estimate_speaking_duration(
                    sc.narration,
                    lead_in_sec=0.0,
                    tail_pad_sec=0.0,
                )
                clip = write_silent_wav(
                    scratch / f"raw_{idx:02d}_{sc.key}.wav", duration_sec=max(0.4, est_dur)
                )
                dur = max(0.4, est_dur)
            elif tts_mode == "edge":
                clip = synthesize_tts_mp3(
                    text=sc.narration,
                    out_mp3=scratch / f"raw_{idx:02d}_{sc.key}.mp3",
                    voice=voice,
                    rate=rate,
                    auto_pace=True,
                )
                dur = probe_media_duration(clip, ffmpeg_exe=ffmpeg_exe)
            else:
                raise ValueError(f"Unsupported tts_mode: {tts_mode} (expected 'edge' or 'silent')")
            raw_clips.append(clip)
            speech_durs.append(dur)

        # Step 2: Snap scene durations onto Vibe-Coding beat grid (or natural breath padding)
        base_durs = [
            max(sc.duration_sec or 0.0, lead_in_sec + raw_d)
            for sc, raw_d in zip(scenes, speech_durs, strict=True)
        ]
        if bgm_enabled:
            snapped_info = snap_scene_timeline(
                base_durs,
                beat_sec=beat_sec,
                offset_sec=offset_sec,
                min_tail_sec=tail_pad_sec,
            )
            scene_durations = [row["snapped_duration_sec"] for row in snapped_info]
        else:
            scene_durations = [round(d + tail_pad_sec, 4) for d in base_durs]

        padded_wavs: list[Path] = []
        for idx, (clip, target_dur) in enumerate(zip(raw_clips, scene_durations, strict=True)):
            pw, _ = pad_audio_clip_to_wav(
                src_audio=clip,
                out_wav=scratch / f"padded_{idx:02d}.wav",
                target_duration_sec=target_dur,
                lead_in_sec=0.0 if tts_mode == "silent" else lead_in_sec,
                tail_pad_sec=0.0,
                ffmpeg_exe=ffmpeg_exe,
            )
            padded_wavs.append(pw)

        voice_master_wav = concat_wav_clips(
            padded_wavs, scratch / "voice_master.wav", ffmpeg_exe=ffmpeg_exe
        )
        total_dur = sum(scene_durations)

        # Step 3: Optional procedural Vibe-Coding BGM synthesis & dynamic sidechain ducking
        if bgm_enabled:
            custom_bgm = bgm_cfg.get("file")
            if custom_bgm:
                bgm_source = (project_dir / custom_bgm).resolve()
            else:
                bgm_source = synthesize_vibe_bgm_wav(
                    out_wav=scratch / "procedural_vibe_bgm.wav",
                    duration_sec=total_dur + 1.5,
                    beat_sec=beat_sec,
                    offset_sec=offset_sec,
                )
            master_audio_wav = scratch / "master_mixed.wav"
            mix_narration_and_bgm(
                source_media=voice_master_wav,
                bgm_media=bgm_source,
                out_media=master_audio_wav,
                bgm_under_voice_db=under_voice_db,
                bgm_breather_lift_db=breather_lift_db,
                ffmpeg_exe=ffmpeg_exe,
            )
        else:
            master_audio_wav = voice_master_wav

        # Step 4: Deterministic frame-exact headless browser stepping into H.264/AAC MP4
        browser_exe = detect_browser_executable()
        launch_args = ["--hide-scrollbars", "--mute-audio"]
        if platform.system() == "Linux":
            launch_args.extend(["--no-sandbox", "--disable-dev-shm-usage"])

        cmd = [
            ffmpeg_exe,
            "-y",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "-r",
            str(fps),
            "-i",
            "-",
            "-i",
            str(master_audio_wav),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]

        total_frames = 0
        with sync_playwright() as pw_ctx:
            launch_kwargs: dict = {"headless": True, "args": launch_args}
            if browser_exe:
                launch_kwargs["executable_path"] = browser_exe
            browser = pw_ctx.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(studio_html.as_uri(), wait_until="load")

            page.evaluate(
                "m => { if (typeof window.initStudioManifest === 'function') window.initStudioManifest(m); }",
                manifest,
            )
            init_json_rel = manifest.get("init_data_json")
            if init_json_rel:
                payload = json.loads((project_dir / init_json_rel).read_text(encoding="utf-8"))
                hook = manifest.get("init_hook", "initBoards")
                page.evaluate(
                    "([fn, data]) => { if (typeof window[fn] === 'function') window[fn](data); }",
                    [hook, payload],
                )

            proc = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
            )
            assert proc.stdin is not None

            elapsed = 0.0
            try:
                for sc, dur in zip(scenes, scene_durations, strict=True):
                    n_frames = max(1, int(round(dur * fps)))
                    subs = sc.subtitles or [sc.narration]
                    for f_idx in range(n_frames):
                        t_local = f_idx / max(1, n_frames - 1)
                        global_prog = (elapsed + f_idx / fps) / max(0.1, total_dur)
                        s_idx = min(len(subs) - 1, int(t_local * len(subs)))
                        if film_id:
                            page.evaluate(
                                "([fid, sk, t, sub, gp]) => window.renderSceneFrame(fid, sk, t, sub, gp)",
                                [film_id, sc.key, t_local, subs[s_idx], global_prog],
                            )
                        else:
                            page.evaluate(
                                "([sk, t, sub, gp]) => window.renderSceneFrame(sk, t, sub, gp)",
                                [sc.key, t_local, subs[s_idx], global_prog],
                            )
                        jpg = page.screenshot(type="jpeg", quality=jpeg_quality)
                        proc.stdin.write(jpg)
                        total_frames += 1
                    elapsed += dur
            finally:
                proc.stdin.close()

            stderr_bytes = proc.stderr.read() if proc.stderr else b""
            rc = proc.wait()
            browser.close()
            if rc != 0:
                err_tail = stderr_bytes.decode("utf-8", errors="replace")[-600:]
                raise RuntimeError(f"ffmpeg exited with code {rc}: {err_tail}")

        if voice_only_out is not None:
            vo_target = Path(voice_only_out).resolve()
            vo_target.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [
                    ffmpeg_exe,
                    "-y",
                    "-i",
                    str(out_mp4),
                    "-i",
                    str(voice_master_wav),
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    str(vo_target),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        return {
            "out_mp4": str(out_mp4),
            "voice_only_out": str(voice_only_out) if voice_only_out else None,
            "duration_sec": round(total_dur, 2),
            "frames": total_frames,
            "fps": fps,
            "width": width,
            "height": height,
            "bgm_enabled": bgm_enabled,
            "tts_mode": tts_mode,
            "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 3),
            "render_wall_sec": round(time.time() - t_start, 2),
        }
    finally:
        if managed_tmp is not None:
            managed_tmp.cleanup()
