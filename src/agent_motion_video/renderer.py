"""Deterministic frame-exact Headless Edge/Chrome/Chromium + HTML5 Canvas video renderer.

Supports:
  - Sample-accurate 1:1 atomic clause TTS sync (48kHz PCM + bilingual CJK-English pause tightening)
  - Lossless RGB 4:4:4 PNG supersampling (e.g. 1.5x -> Lanczos 1080p) as well as fast JPEG pipe mode
  - Multi-process parallel per-scene chunk rendering (`workers > 1`)
  - Optional post-mux playback speed multiplier (`speed`, e.g. 1.05x brisk short-video pace)
"""

from __future__ import annotations

import concurrent.futures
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
    get_default_bgm_path,
    mix_narration_and_bgm,
    snap_scene_timeline,
    synthesize_vibe_bgm_wav,
)
from .narration import (
    DEFAULT_RATE,
    DEFAULT_SAMPLE_RATE,
    DEFAULT_VOICE,
    AtomicClauseSpec,
    build_atomic_scene_timeline,
    concat_wav_clips,
    estimate_speaking_duration,
    group_subtitles,
    normalize_scene_clauses,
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
    clauses: list[AtomicClauseSpec] = field(default_factory=list)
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


def _resolve_cue_at(
    cues: list[tuple[float, float, str]],
    t_sec: float,
    stage_sec: float,
) -> tuple[str, float, int, float]:
    """Return (sub_html, cue_elapsed_sec, cue_index, cue_progress) for timestamp t_sec."""
    for idx, (cs, ce, sh) in enumerate(cues):
        if cs <= t_sec < ce:
            eff_end = min(ce, stage_sec) if ce > stage_sec else ce
            span = max(0.05, eff_end - cs)
            elapsed = max(0.0, t_sec - cs)
            prog = min(1.0, elapsed / span)
            return sh, elapsed, idx, prog
    last_idx = len(cues) - 1
    last_cs, last_ce, last_sh = cues[-1]
    eff_end = min(last_ce, stage_sec) if last_ce > stage_sec else last_ce
    span = max(0.05, eff_end - last_cs)
    elapsed = max(0.0, t_sec - last_cs)
    return last_sh, elapsed, last_idx, min(1.0, elapsed / span)


def _render_stage_chunk_worker(task: dict) -> str:
    """Standalone worker process that renders a single stage chunk MP4."""
    ffmpeg_exe = task["ffmpeg_exe"]
    browser_exe = task["browser_exe"]
    studio_html = Path(task["studio_html"])
    project_dir = Path(task["project_dir"])
    manifest = task["manifest"]
    plan = task["plan"]
    total_frames = task["total_frames"]
    width = task["width"]
    height = task["height"]
    fps = task["fps"]
    capture = task["capture"]
    supersample = task["supersample"]
    jpeg_quality = task["jpeg_quality"]
    crf = task["crf"]
    chunk_mp4 = Path(task["chunk_mp4"])

    vcodec_in = "png" if capture == "png" else "mjpeg"
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        vcodec_in,
        "-r",
        str(fps),
        "-i",
        "-",
    ]
    if abs(supersample - 1.0) > 1e-3:
        cmd.extend(["-vf", f"scale={width}:{height}:flags=lanczos+accurate_rnd"])
    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            str(chunk_mp4),
        ]
    )

    launch_args = ["--hide-scrollbars", "--mute-audio"]
    if platform.system() == "Linux":
        launch_args.extend(["--no-sandbox", "--disable-dev-shm-usage"])

    film_id = manifest.get("film_id")
    sk = plan["scene_key"]
    n_frames = plan["n_frames"]
    stage_sec = float(plan.get("stage_sec", n_frames / max(1, fps)))
    start_f = plan["start_frame"]
    cues = plan["cues"]

    with sync_playwright() as pw_ctx:
        launch_kwargs: dict = {"headless": True, "args": launch_args}
        if browser_exe:
            launch_kwargs["executable_path"] = browser_exe
        browser = pw_ctx.chromium.launch(**launch_kwargs)
        page = browser.new_page(
            viewport={"width": width, "height": height},
            device_scale_factor=supersample,
        )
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
        try:
            for f_idx in range(n_frames):
                t_sec = f_idx / fps
                t_local = f_idx / max(1, n_frames - 1)
                gp = (start_f + f_idx) / max(1, total_frames - 1)
                sub_html, cue_elapsed, cue_idx, cue_prog = _resolve_cue_at(cues, t_sec, stage_sec)
                if film_id:
                    page.evaluate(
                        "([fid, sk, t, sub, gp, ce, ci, cp]) => window.renderSceneFrame(fid, sk, t, sub, gp, ce, ci, cp)",
                        [film_id, sk, t_local, sub_html, gp, cue_elapsed, cue_idx, cue_prog],
                    )
                else:
                    page.evaluate(
                        "([sk, t, sub, gp, ce, ci, cp]) => window.renderSceneFrame(sk, t, sub, gp, ce, ci, cp)",
                        [sk, t_local, sub_html, gp, cue_elapsed, cue_idx, cue_prog],
                    )
                if capture == "png":
                    frame_bytes = page.screenshot(type="png")
                else:
                    frame_bytes = page.screenshot(type="jpeg", quality=jpeg_quality)
                proc.stdin.write(frame_bytes)
        finally:
            proc.stdin.close()

        stderr_bytes = proc.stderr.read() if proc.stderr else b""
        rc = proc.wait()
        browser.close()
        if rc != 0:
            err_tail = stderr_bytes.decode("utf-8", errors="replace")[-600:]
            raise RuntimeError(f"Chunk {sk} ffmpeg exited with {rc}: {err_tail}")

    return str(chunk_mp4)


def _apply_playback_speed(
    in_mp4: Path,
    out_mp4: Path,
    speed: float,
    fps: int,
    crf: int,
    sample_rate: int,
    ffmpeg_exe: str,
) -> None:
    """Apply exact A/V locked playback speed (e.g. 1.05x brisk short-video pace)."""
    if speed <= 0.5 or speed > 2.0:
        raise ValueError(f"speed must be between 0.5 and 2.0, got {speed}")
    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-i",
            str(in_mp4),
            "-filter_complex",
            f"[0:v]setpts=PTS/{speed:.6f},fps={fps}[v];[0:a]atempo={speed:.6f}[a]",
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-ar",
            str(sample_rate),
            "-movflags",
            "+faststart",
            str(out_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def render_project(
    manifest_path: Path,
    out_mp4: Path,
    fps_override: int | None = None,
    no_bgm: bool = False,
    bgm_start_sec: float | None = None,
    tts_mode: str = "edge",
    sync_mode: str | None = None,
    capture: str | None = None,
    supersample: float | None = None,
    workers: int | None = None,
    speed: float = 1.0,
    jpeg_quality: int = 94,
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

    render_cfg = manifest.get("render", {})
    effective_sync = sync_mode or manifest.get("sync_mode", "atomic")
    if effective_sync not in {"atomic", "scene"}:
        raise ValueError(f"Unsupported sync_mode: {effective_sync}")

    effective_capture = (capture or render_cfg.get("capture", "jpeg")).lower()
    if effective_capture not in {"png", "jpeg"}:
        raise ValueError(f"Unsupported capture format: {effective_capture}")

    effective_ss = float(supersample if supersample is not None else render_cfg.get("supersample", 1.0))
    if effective_ss < 1.0 or effective_ss > 3.0:
        raise ValueError(f"supersample must be in [1.0, 3.0], got {effective_ss}")

    crf = int(render_cfg.get("crf", 15 if effective_capture == "png" else 18))
    effective_workers = int(workers if workers is not None else render_cfg.get("workers", 1))
    effective_speed = float(speed if speed != 1.0 else render_cfg.get("speed", 1.0))

    tts_cfg = manifest.get("tts") or manifest.get("audio", {})
    voice = tts_cfg.get("voice", DEFAULT_VOICE)
    rate = tts_cfg.get("rate", DEFAULT_RATE)
    lead_in_sec = float(tts_cfg.get("lead_in_sec", 0.20))
    tail_pad_sec = float(tts_cfg.get("tail_pad_sec", 0.46))

    bgm_cfg = manifest.get("bgm", {})
    bgm_enabled = bool(bgm_cfg.get("enabled", True)) and not no_bgm
    bgm_mode = str(bgm_cfg.get("mode", "bundled")).lower()
    effective_bgm_start = float(
        bgm_start_sec if bgm_start_sec is not None else bgm_cfg.get("start_sec", 0.0)
    )
    beat_sec = float(bgm_cfg.get("beat_sec", DEFAULT_BEAT_SEC))
    offset_sec = float(bgm_cfg.get("offset_sec", DEFAULT_BEAT_OFFSET_SEC))
    under_voice_db = float(bgm_cfg.get("under_voice_db", -18.0))
    breather_lift_db = float(bgm_cfg.get("breather_lift_db", 5.5))
    vocal_pocket_eq = bool(bgm_cfg.get("vocal_pocket_eq", True))

    raw_scenes = manifest.get("scenes", [])
    if not raw_scenes:
        raise ValueError(f"Manifest contains no scenes: {manifest_path}")

    scenes: list[SceneConfig] = []
    for item in raw_scenes:
        narration_text = item.get("narration", "").strip()
        subs = item.get("subtitles") or group_subtitles(narration_text)
        clause_specs = normalize_scene_clauses(
            narration=narration_text,
            subtitles=item.get("subtitles"),
            clauses=item.get("clauses"),
        )
        scenes.append(
            SceneConfig(
                key=item["key"],
                narration=narration_text,
                subtitles=subs,
                clauses=clause_specs,
                duration_sec=float(item["duration_sec"]) if item.get("duration_sec") is not None else None,
            )
        )

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    managed_tmp = tempfile.TemporaryDirectory(prefix="amv_build_") if work_dir is None else None
    scratch = Path(work_dir) if work_dir is not None else Path(managed_tmp.name)  # type: ignore[union-attr]
    scratch.mkdir(parents=True, exist_ok=True)

    try:
        sample_rate = DEFAULT_SAMPLE_RATE
        if effective_sync == "atomic":
            # Step 1A: Sample-accurate 1:1 atomic clause synthesis + bilingual pause tightening
            voice_master_wav, stage_plans, total_dur = build_atomic_scene_timeline(
                scenes_clauses=[(sc.key, sc.clauses, sc.duration_sec) for sc in scenes],
                work_dir=scratch / "atomic_audio",
                fps=fps,
                tts_mode=tts_mode,
                voice=voice,
                rate=rate,
                sample_rate=sample_rate,
                stage_pre_sec=0.05 if tts_mode == "silent" else lead_in_sec,
                stage_post_sec=0.10 if tts_mode == "silent" else tail_pad_sec,
                ffmpeg_exe=ffmpeg_exe,
            )
        else:
            # Step 1B: Legacy whole-scene TTS + beat-grid scene snapping
            raw_clips: list[Path] = []
            speech_durs: list[float] = []
            for idx, sc in enumerate(scenes):
                if tts_mode == "silent":
                    est_dur = sc.duration_sec or estimate_speaking_duration(
                        sc.narration, lead_in_sec=0.0, tail_pad_sec=0.0
                    )
                    clip = write_silent_wav(
                        scratch / f"raw_{idx:02d}_{sc.key}.wav",
                        duration_sec=max(0.4, est_dur),
                        sample_rate=sample_rate,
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

            base_durs = [
                max(sc.duration_sec or 0.0, lead_in_sec + raw_d)
                for sc, raw_d in zip(scenes, speech_durs, strict=True)
            ]
            if bgm_enabled:
                snapped_info = snap_scene_timeline(
                    base_durs, beat_sec=beat_sec, offset_sec=offset_sec, min_tail_sec=tail_pad_sec
                )
                scene_durations = [row["snapped_duration_sec"] for row in snapped_info]
            else:
                scene_durations = [round(d + tail_pad_sec, 4) for d in base_durs]

            padded_wavs: list[Path] = []
            stage_plans = []
            start_frame = 0
            for idx, (sc, clip, target_dur) in enumerate(
                zip(scenes, raw_clips, scene_durations, strict=True)
            ):
                n_frames = max(1, int(round(target_dur * fps)))
                exact_dur = n_frames / fps
                pw, _ = pad_audio_clip_to_wav(
                    src_audio=clip,
                    out_wav=scratch / f"padded_{idx:02d}.wav",
                    target_duration_sec=exact_dur,
                    lead_in_sec=0.0 if tts_mode == "silent" else lead_in_sec,
                    tail_pad_sec=0.0,
                    sample_rate=sample_rate,
                    ffmpeg_exe=ffmpeg_exe,
                )
                padded_wavs.append(pw)
                subs = sc.subtitles or [sc.narration]
                step_s = exact_dur / max(1, len(subs))
                cues = [(i * step_s, (i + 1) * step_s + 0.1, s) for i, s in enumerate(subs)]
                stage_plans.append(
                    {
                        "stage_idx": idx,
                        "scene_key": sc.key,
                        "n_frames": n_frames,
                        "stage_sec": exact_dur,
                        "start_frame": start_frame,
                        "cues": cues,
                    }
                )
                start_frame += n_frames

            voice_master_wav = concat_wav_clips(
                padded_wavs, scratch / "voice_master.wav", ffmpeg_exe=ffmpeg_exe
            )
            total_dur = sum(p["stage_sec"] for p in stage_plans)

        # Step 2: Bundled project BGM (default, auto-trimmed to video duration), custom file, or procedural synth
        if bgm_enabled:
            custom_bgm = bgm_cfg.get("file")
            if custom_bgm:
                bgm_source = (project_dir / custom_bgm).resolve()
            elif bgm_mode == "procedural":
                bgm_source = synthesize_vibe_bgm_wav(
                    out_wav=scratch / "procedural_vibe_bgm.wav",
                    duration_sec=total_dur + 1.5,
                    beat_sec=beat_sec,
                    offset_sec=offset_sec,
                    sample_rate=sample_rate,
                )
            else:
                bgm_source = get_default_bgm_path()
            master_audio_wav = scratch / "master_mixed.wav"
            mix_narration_and_bgm(
                source_media=voice_master_wav,
                bgm_media=bgm_source,
                out_media=master_audio_wav,
                bgm_start_sec=effective_bgm_start,
                bgm_under_voice_db=under_voice_db,
                bgm_breather_lift_db=breather_lift_db,
                vocal_pocket_eq=vocal_pocket_eq,
                sample_rate=sample_rate,
                ffmpeg_exe=ffmpeg_exe,
            )
        else:
            bgm_source = None
            master_audio_wav = voice_master_wav

        # Step 3: Render deterministic Canvas frames (single-process or multi-process per-stage workers)
        browser_exe = detect_browser_executable()
        total_frames = sum(p["n_frames"] for p in stage_plans)
        chunk_dir = scratch / "video_chunks"
        chunk_dir.mkdir(parents=True, exist_ok=True)

        worker_tasks = [
            {
                "ffmpeg_exe": ffmpeg_exe,
                "browser_exe": browser_exe,
                "studio_html": str(studio_html),
                "project_dir": str(project_dir),
                "manifest": manifest,
                "plan": plan,
                "total_frames": total_frames,
                "width": width,
                "height": height,
                "fps": fps,
                "capture": effective_capture,
                "supersample": effective_ss,
                "jpeg_quality": jpeg_quality,
                "crf": crf,
                "chunk_mp4": str(chunk_dir / f"chunk_{plan['stage_idx']:02d}_{plan['scene_key']}.mp4"),
            }
            for plan in stage_plans
        ]

        max_w = max(1, min(effective_workers, len(worker_tasks)))
        if max_w > 1:
            with concurrent.futures.ProcessPoolExecutor(max_workers=max_w) as pool:
                chunk_paths = list(pool.map(_render_stage_chunk_worker, worker_tasks))
        else:
            chunk_paths = [_render_stage_chunk_worker(t) for t in worker_tasks]

        concat_txt = chunk_dir / "chunks.concat.txt"
        concat_txt.write_text(
            "\n".join(f"file '{Path(cp).resolve().as_posix()}'" for cp in chunk_paths),
            encoding="utf-8",
        )

        mux_target = scratch / "pre_speed_mux.mp4" if abs(effective_speed - 1.0) > 1e-3 else out_mp4
        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_txt),
                "-i",
                str(master_audio_wav),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "320k",
                "-ar",
                str(sample_rate),
                "-shortest",
                "-movflags",
                "+faststart",
                str(mux_target),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        if abs(effective_speed - 1.0) > 1e-3:
            _apply_playback_speed(
                in_mp4=mux_target,
                out_mp4=out_mp4,
                speed=effective_speed,
                fps=fps,
                crf=crf,
                sample_rate=sample_rate,
                ffmpeg_exe=ffmpeg_exe,
            )

        if voice_only_out is not None:
            vo_target = Path(voice_only_out).resolve()
            vo_target.parent.mkdir(parents=True, exist_ok=True)
            vo_mux = scratch / "pre_speed_vo.mp4" if abs(effective_speed - 1.0) > 1e-3 else vo_target
            subprocess.run(
                [
                    ffmpeg_exe,
                    "-y",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(concat_txt),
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
                    "320k",
                    "-ar",
                    str(sample_rate),
                    "-shortest",
                    "-movflags",
                    "+faststart",
                    str(vo_mux),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if abs(effective_speed - 1.0) > 1e-3:
                _apply_playback_speed(
                    in_mp4=vo_mux,
                    out_mp4=vo_target,
                    speed=effective_speed,
                    fps=fps,
                    crf=crf,
                    sample_rate=sample_rate,
                    ffmpeg_exe=ffmpeg_exe,
                )

        final_dur = round(total_dur / effective_speed, 2)
        return {
            "out_mp4": str(out_mp4),
            "voice_only_out": str(voice_only_out) if voice_only_out else None,
            "duration_sec": final_dur,
            "frames": int(round(total_frames / effective_speed)),
            "fps": fps,
            "width": width,
            "height": height,
            "sync_mode": effective_sync,
            "capture": effective_capture,
            "supersample": effective_ss,
            "workers": max_w,
            "speed": effective_speed,
            "bgm_enabled": bgm_enabled,
            "bgm_source": str(bgm_source) if bgm_source else None,
            "bgm_start_sec": round(effective_bgm_start, 3) if bgm_enabled else None,
            "tts_mode": tts_mode,
            "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 3),
            "render_wall_sec": round(time.time() - t_start, 2),
        }
    finally:
        if managed_tmp is not None:
            managed_tmp.cleanup()
