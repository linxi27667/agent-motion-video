"""Deterministic frame-exact Headless Edge/Chrome/Chromium + HTML5 Canvas video renderer.

Supports:
  - Sample-accurate 1:1 atomic clause TTS sync (48kHz PCM + bilingual CJK-English pause tightening)
  - Lossless RGB 4:4:4 PNG supersampling (e.g. 1.5x -> Lanczos 1080p) as well as fast JPEG pipe mode
  - Multi-process parallel per-scene chunk rendering (`workers > 1`)
  - Optional post-mux playback speed multiplier (`speed`, e.g. 1.05x brisk short-video pace)
"""

from __future__ import annotations

import concurrent.futures
import copy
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

from .authoring import SUPPORTED_LOOKS, validate_studio
from .beat_bgm import (
    DEFAULT_BEAT_OFFSET_SEC,
    DEFAULT_BEAT_SEC,
    DEFAULT_BREATHER_LIFT_DB,
    DEFAULT_UNDER_VOICE_DB,
    get_default_bgm_path,
    mix_narration_and_bgm,
    snap_scene_timeline,
    synthesize_vibe_bgm_wav,
)
from .narration import (
    DEFAULT_PLAYBACK_SPEED,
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
    write_silent_wav,
)
from .stage import build_browser_launch_args, load_stage, step_frame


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
    """Detect available CJK / editorial / mono fonts on the host machine without leaking user paths."""
    system = platform.system()
    found: list[str] = []
    if system == "Windows":
        win_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        local_dir = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts"
        font_map = {
            "Noto Sans SC": ("NotoSansSC-VF.ttf", "NotoSansSC-Regular.ttf", "NotoSansCJKsc-Regular.otf"),
            "STSong": ("STSONG.TTF",),
            "STKaiti": ("STKAITI.TTF",),
            "DengXian": ("Deng.ttf",),
            "Microsoft YaHei": ("msyh.ttc",),
            "SimHei": ("simhei.ttf",),
            "Cascadia Mono": ("CascadiaMono.ttf", "CascadiaCode.ttf"),
            "Consolas": ("consola.ttf",),
            "Segoe UI": ("segoeui.ttf",),
        }
        for label, fnames in font_map.items():
            if any((d / fname).exists() for d in (win_dir, local_dir) if d.is_dir() for fname in fnames):
                found.append(label)
    elif system == "Darwin":
        for label, path in (
            ("PingFang SC", "/System/Library/Fonts/PingFang.ttc"),
            ("Songti SC", "/System/Library/Fonts/Supplemental/Songti.ttc"),
            ("Kaiti SC", "/System/Library/Fonts/Supplemental/Kaiti.ttc"),
        ):
            if Path(path).exists():
                found.append(label)
    else:
        fc = shutil.which("fc-list")
        if fc:
            proc = subprocess.run(
                [fc, ":family"], capture_output=True, text=True, errors="replace", check=False
            )
            for target in ("Noto Sans CJK", "Noto Serif CJK", "WenQuanYi", "DejaVu Sans", "Liberation Mono"):
                if target.lower() in proc.stdout.lower():
                    found.append(target)
    return found


def detect_environment() -> dict:
    """Inspect Python, ffmpeg, browser engine, visual looks, and font readiness."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    browser_exe = detect_browser_executable()
    fonts = detect_cjk_fonts()
    from .blender_3d import detect_blender
    from .tts_provider import probe_voicebox

    vb = probe_voicebox(timeout_sec=0.35, include_voices=False)
    bl = detect_blender()
    return {
        "python_version": sys.version.split()[0],
        "platform": platform.system(),
        "ffmpeg_available": bool(ffmpeg_exe and Path(ffmpeg_exe).exists()),
        "browser_available": browser_exe is not None,
        "browser_kind": Path(browser_exe).name if browser_exe else "playwright-managed-fallback",
        "detected_fonts": fonts,
        "supported_looks": list(SUPPORTED_LOOKS),
        "voicebox_available": vb.available,
        "voicebox_url": vb.url,
        "blender_available": bl.available,
        "blender_version": bl.version,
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
        "-v",
        "error",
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
            *(["-movie_timescale", str(DEFAULT_SAMPLE_RATE)] if "cuts" in plan else []),
            str(chunk_mp4),
        ]
    )

    launch_args = build_browser_launch_args()

    film_id = manifest.get("film_id")
    sk = plan["scene_key"]
    scene_cfg = next((sc for sc in manifest.get("scenes") or [] if sc.get("key") == sk), {})
    video_raw = scene_cfg.get("video")
    has_video = bool(video_raw)
    if manifest.get("sync_mode") in ("paragraph", "timeline") or has_video:
        # A chunk will never display another scene. Avoid decoding the entire film's asset library per worker.
        manifest = {**manifest, "_render_scene": sk}
    if has_video:
        manifest = {**manifest, "_video_composite_scene": sk}
        capture = "png"

    n_frames = plan["n_frames"]
    tail_overlap = int(plan.get("tail_overlap_frames", 0))
    render_frames = n_frames + tail_overlap
    stage_sec = float(plan.get("stage_sec", n_frames / max(1, fps)))
    start_f = plan["start_frame"]
    total_sec = total_frames / max(1, fps)
    cut_secs = list(plan.get("cut_secs") or [round(cs, 6) for cs, _, _ in plan["cues"]])
    cues = plan["cues"]

    vcodec_in = "png" if capture == "png" else "mjpeg"
    with tempfile.TemporaryDirectory(prefix="amv_vchunk_") as vtmp_dir:
        if has_video:
            from .video_track import parse_video_spec, prepare_video_base_chunk

            base_mp4 = Path(vtmp_dir) / "base.mp4"
            prepare_video_base_chunk(
                project_dir,
                parse_video_spec(video_raw, sk),
                base_mp4,
                width=width,
                height=height,
                fps=fps,
                n_frames=render_frames,
                crf=crf,
                ffmpeg_exe=ffmpeg_exe,
            )
            ov_scale = (
                f"scale={width}:{height}:flags=lanczos+accurate_rnd,"
                if abs(supersample - 1.0) > 1e-3
                else ""
            )
            cmd = [
                ffmpeg_exe,
                "-v",
                "error",
                "-y",
                "-i",
                str(base_mp4),
                "-f",
                "image2pipe",
                "-vcodec",
                "png",
                "-r",
                str(fps),
                "-i",
                "-",
                "-filter_complex",
                f"[1:v]{ov_scale}format=rgba[ov];[0:v][ov]overlay=0:0:shortest=1:format=auto[outv]",
                "-map",
                "[outv]",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                str(crf),
                "-pix_fmt",
                "yuv420p",
                *(["-movie_timescale", str(DEFAULT_SAMPLE_RATE)] if "cuts" in plan else []),
                str(chunk_mp4),
            ]
        else:
            cmd = [
                ffmpeg_exe,
                "-v",
                "error",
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
                    *(["-movie_timescale", str(DEFAULT_SAMPLE_RATE)] if "cuts" in plan else []),
                    str(chunk_mp4),
                ]
            )

        with sync_playwright() as pw_ctx:
            launch_kwargs: dict = {"headless": True, "args": launch_args}
            if browser_exe:
                launch_kwargs["executable_path"] = browser_exe
            browser = pw_ctx.chromium.launch(**launch_kwargs)
            page = browser.new_page(
                viewport={"width": width, "height": height},
                device_scale_factor=supersample,
            )
            page_errors: list[str] = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            load_stage(page, studio_html, manifest, project_dir)
            if page_errors:
                raise RuntimeError(f"Studio setup failed: {page_errors[0]}")

            proc = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
            )
            assert proc.stdin is not None
            try:
                for f_idx in range(render_frames):
                    eff_idx = min(f_idx, n_frames - 1)
                    t_sec = eff_idx / fps
                    t_local = eff_idx / max(1, n_frames - 1)
                    gp = min(1.0, (start_f + eff_idx) / max(1, total_frames - 1))
                    sub_html, cue_elapsed, cue_idx, cue_prog = _resolve_cue_at(cues, t_sec, stage_sec)
                    if f_idx >= plan.get("caption_end", n_frames) or f_idx >= n_frames:
                        sub_html = ""
                    timing_meta = {
                        "fps": fps,
                        "timeSec": t_sec,
                        "durationSec": stage_sec,
                        "globalSec": (start_f + eff_idx) / max(1, fps),
                        "totalSec": total_sec,
                        "frame": eff_idx,
                        "globalFrame": start_f + eff_idx,
                        "cuts": cut_secs,
                    }
                    step_frame(
                        page,
                        film_id,
                        sk,
                        t_local,
                        sub_html,
                        gp,
                        cue_elapsed,
                        cue_idx,
                        cue_prog,
                        timing_meta=timing_meta,
                    )
                    if page_errors:
                        raise RuntimeError(f"Scene {sk}, frame {f_idx}: {page_errors[0]}")
                    if has_video:
                        frame_bytes = page.screenshot(type="png", omit_background=True)
                    elif capture == "png":
                        frame_bytes = page.screenshot(type="png")
                    else:
                        frame_bytes = page.screenshot(type="jpeg", quality=jpeg_quality)
                    proc.stdin.write(frame_bytes)
            except BaseException:
                proc.kill()
                proc.wait()
                raise
            finally:
                proc.stdin.close()

            stderr_bytes = proc.stderr.read() if proc.stderr else b""
            rc = proc.wait()
            browser.close()
            if rc != 0:
                err_tail = stderr_bytes.decode("utf-8", errors="replace")[-600:]
                raise RuntimeError(f"Chunk {sk} ffmpeg exited with {rc}: {err_tail}")

    return str(chunk_mp4)


def _resolve_transition_overlaps(raw_scenes: list[dict], stage_plans: list[dict], fps: int) -> bool:
    """Attach transition specs and tail overlap frames to adjacent stage plans."""
    from .video_track import parse_transition_spec

    has_transition = False
    for i in range(1, len(stage_plans)):
        raw_tr = raw_scenes[i].get("transition") if i < len(raw_scenes) else None
        spec = parse_transition_spec(raw_tr, stage_plans[i]["scene_key"])
        if spec.kind == "cut":
            continue
        max_ov = int(0.35 * min(stage_plans[i - 1]["n_frames"], stage_plans[i]["n_frames"]))
        ov_frames = max(1, min(round(spec.duration_sec * fps), max_ov)) if max_ov >= 1 else 0
        if ov_frames > 0:
            stage_plans[i - 1]["tail_overlap_frames"] = ov_frames
            stage_plans[i]["transition_in_spec"] = spec.to_dict()
            stage_plans[i]["transition_overlap_frames"] = ov_frames
            has_transition = True
    return has_transition


def _join_chunks_with_transitions(
    chunk_paths: list[str],
    stage_plans: list[dict],
    out_mp4: Path,
    *,
    fps: int,
    crf: int,
    sample_rate: int,
    paragraph: bool,
    ffmpeg_exe: str,
) -> Path:
    """Join scene chunks honoring cut/crossfade/zoom_through/wipe with exact frame-locked length."""
    from .video_track import parse_transition_spec, xfade_filter_name

    inputs: list[str] = []
    filter_parts: list[str] = []
    for idx, cp in enumerate(chunk_paths):
        inputs.extend(["-i", str(Path(cp).resolve())])
        filter_parts.append(f"[{idx}:v]fps={fps},settb=AVTB,format=yuv420p[s{idx}]")

    cur = "[s0]"
    for idx in range(1, len(chunk_paths)):
        plan = stage_plans[idx]
        nxt = f"[j{idx}]"
        ov_frames = int(plan.get("transition_overlap_frames", 0))
        tr_dict = plan.get("transition_in_spec")
        if ov_frames > 0 and tr_dict:
            xf_name = xfade_filter_name(parse_transition_spec(tr_dict, plan["scene_key"]))
            dur_s = ov_frames / fps
            offset_s = plan["start_frame"] / fps
            filter_parts.append(
                f"{cur}[s{idx}]xfade=transition={xf_name}:duration={dur_s:.6f}:offset={offset_s:.6f},settb=AVTB{nxt}"
            )
        else:
            filter_parts.append(f"{cur}[s{idx}]concat=n=2:v=1:a=0,settb=AVTB{nxt}")
        cur = nxt

    cmd = [
        ffmpeg_exe,
        "-v",
        "error",
        "-y",
        *inputs,
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        cur,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        *(["-movie_timescale", str(sample_rate)] if paragraph else []),
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out_mp4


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


def plan_fixed_timeline(
    scene_specs: list[tuple[str, float, list[str]]],
    fps: int,
) -> tuple[list[dict], float]:
    """Frame-aligned timeline for animation and cinematic projects.

    Each scene owns an explicit ``duration_sec``; frames are rebuilt at ``fps`` so the video lands
    exactly on the requested cut boundaries. Scenes without subtitles get one empty cue so the
    stage always resolves a valid cue at every frame.
    """
    stage_plans: list[dict] = []
    start_frame = 0
    for idx, (key, duration_sec, subtitles) in enumerate(scene_specs):
        if duration_sec is None or duration_sec <= 0:
            raise ValueError(f"sync_mode 'fixed' requires a positive duration_sec on scene '{key}'")
        n_frames = max(1, int(round(duration_sec * fps)))
        exact_dur = n_frames / fps
        if subtitles:
            step_s = exact_dur / max(1, len(subtitles))
            cues = [(i * step_s, (i + 1) * step_s, s) for i, s in enumerate(subtitles)]
        else:
            cues = [(0.0, exact_dur, "")]
        stage_plans.append(
            {
                "stage_idx": idx,
                "scene_key": key,
                "n_frames": n_frames,
                "stage_sec": exact_dur,
                "start_frame": start_frame,
                "cues": cues,
            }
        )
        start_frame += n_frames
    return stage_plans, start_frame / fps


def apply_quality(manifest: dict, quality: str) -> None:
    """Override only the in-memory copy. Frame count, audio and output size stay unchanged."""
    if quality not in {"draft", "fine"}:
        raise ValueError(f"Unknown render quality: {quality}")
    fine = quality == "fine"
    render = manifest.setdefault("render", {})
    render.update(capture="png" if fine else "jpeg", crf=16 if fine else 21)
    if manifest.get("mode") == "cinematic":
        render.update(scene_scale=1.35 if fine else 0.67, shutter_samples=3 if fine else 1)


def _slice_wav_window(src_wav: Path, dst_wav: Path, start_frame: int, n_frames: int, fps: int, sample_rate: int) -> Path:
    """Extract an exact integer-frame sample window from a PCM WAV file."""
    import wave

    frame_samples = sample_rate // fps
    i0 = start_frame * frame_samples
    count = n_frames * frame_samples
    with wave.open(str(src_wav), "rb") as reader:
        params = reader.getparams()
        reader.setpos(min(i0, params.nframes))
        data = reader.readframes(count)
    with wave.open(str(dst_wav), "wb") as writer:
        writer.setparams((params.nchannels, params.sampwidth, params.framerate, 0, "NONE", "not compressed"))
        writer.writeframes(data)
    return dst_wav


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
    speed: float | None = None,
    jpeg_quality: int = 94,
    voice_only_out: Path | None = None,
    work_dir: Path | None = None,
    quality: str | None = None,
    voicebox_url: str | None = None,
    tts_fallback: str = "edge",
    scene_filter: str | None = None,
    cache_dir: Path | None = None,
    use_cache: bool = True,
    manifest_override: dict | None = None,
) -> dict:
    """Render a manifest.json + studio.html project into a frame-exact H.264/AAC MP4."""
    t_start = time.time()
    manifest_path = Path(manifest_path).resolve()
    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    manifest = (
        copy.deepcopy(manifest_override)
        if manifest_override is not None
        else json.loads(manifest_path.read_text(encoding="utf-8"))
    )
    validate_studio(manifest)
    if quality is not None:
        apply_quality(manifest, quality)
    project_dir = manifest_path.parent
    studio_html = (project_dir / manifest.get("studio_html", "studio.html")).resolve()
    if not studio_html.exists():
        raise FileNotFoundError(f"Studio HTML not found: {studio_html}")

    width = int(manifest.get("width", 1920))
    height = int(manifest.get("height", 1080))
    fps = int(fps_override or manifest.get("fps", 30))

    render_cfg = manifest.get("render", {})
    effective_sync = sync_mode or manifest.get("sync_mode", "atomic")
    if effective_sync not in {"atomic", "scene", "paragraph", "timeline", "fixed"}:
        raise ValueError(f"Unsupported sync_mode: {effective_sync}")
    fixed = effective_sync == "fixed"
    if (manifest.get("sync_mode") == "fixed") != fixed:
        raise ValueError("Fixed timelines require duration_sec and sync_mode=fixed in the manifest.")
    paragraph = effective_sync in {"paragraph", "timeline"}
    if (manifest.get("sync_mode") in {"paragraph", "timeline"}) != paragraph:
        raise ValueError("Paragraph/timeline projects require matching sync_mode. Omit --sync-mode.")

    effective_capture = (capture or render_cfg.get("capture", "jpeg")).lower()
    if effective_capture not in {"png", "jpeg"}:
        raise ValueError(f"Unsupported capture format: {effective_capture}")

    effective_ss = float(supersample if supersample is not None else render_cfg.get("supersample", 1.0))
    if effective_ss < 1.0 or effective_ss > 3.0:
        raise ValueError(f"supersample must be in [1.0, 3.0], got {effective_ss}")

    crf = int(render_cfg.get("crf", 15 if effective_capture == "png" else 18))
    effective_workers = int(workers if workers is not None else render_cfg.get("workers", 1))
    if paragraph and voice_only_out and Path(voice_only_out).resolve() in {out_mp4, out_mp4.with_suffix(".srt")}:
        raise ValueError("Choose distinct paths for voice-only, subtitles and full mix")
    default_speed = 1.0 if (fixed or effective_sync == "timeline") else 1.055 if paragraph else DEFAULT_PLAYBACK_SPEED
    effective_speed = float(speed if speed is not None else render_cfg.get("speed", default_speed))

    tts_cfg = manifest.get("tts") or manifest.get("audio", {})
    vb_cfg = tts_cfg.get("voicebox") or {}
    effective_vb_url = voicebox_url or vb_cfg.get("url")
    effective_vb_voice = str(vb_cfg.get("voice") or "")
    effective_vb_model = str(vb_cfg.get("model") or "tts-1")
    effective_vb_instructions = vb_cfg.get("instructions")
    voice = tts_cfg.get("voice", DEFAULT_VOICE)
    rate = tts_cfg.get("rate", "+5%" if paragraph else DEFAULT_RATE)
    lead_in_sec = float(tts_cfg.get("lead_in_sec", 0.20))
    tail_pad_sec = float(tts_cfg.get("tail_pad_sec", 0.46))

    bgm_cfg = manifest.get("bgm", {})
    bgm_enabled = bool(bgm_cfg.get("enabled", not fixed)) and not no_bgm
    bgm_mode = str(bgm_cfg.get("mode", "bundled")).lower()
    effective_bgm_start = float(
        bgm_start_sec if bgm_start_sec is not None else bgm_cfg.get("start_sec", 0.0)
    )
    beat_sec = float(bgm_cfg.get("beat_sec", DEFAULT_BEAT_SEC))
    offset_sec = float(bgm_cfg.get("offset_sec", DEFAULT_BEAT_OFFSET_SEC))
    under_voice_db = float(bgm_cfg.get("under_voice_db", DEFAULT_UNDER_VOICE_DB))
    breather_lift_db = float(bgm_cfg.get("breather_lift_db", DEFAULT_BREATHER_LIFT_DB))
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
        if fixed:
            stage_plans, total_dur = plan_fixed_timeline(
                [(s["key"], s["duration_sec"], s.get("subtitles") or []) for s in raw_scenes], fps
            )
            voice_master_wav = scratch / "master.wav"
            track = manifest.get("audio", {}).get("voice_track")
            if track:
                source = (project_dir / track).resolve()
                if not source.is_relative_to(project_dir) or not source.is_file():
                    raise ValueError("audio.voice_track must name a project-local audio file.")
                subprocess.run(
                    [
                        ffmpeg_exe, "-v", "error", "-y", "-i", str(source), "-vn", "-af", "apad",
                        "-t", str(total_dur), "-ac", "2", "-ar", str(sample_rate), str(voice_master_wav),
                    ],
                    check=True,
                )
                tts_mode = "external"
            else:
                write_silent_wav(voice_master_wav, duration_sec=total_dur, sample_rate=sample_rate)
                tts_mode = "silent"
        elif paragraph:
            from .tutorial import prepare_tutorial

            voice_master_wav, stage_plans, total_dur, bgm_source = prepare_tutorial(
                manifest, project_dir, scratch, fps=fps, speed=effective_speed, tts_mode=tts_mode,
                no_bgm=no_bgm, start_sec=effective_bgm_start,
                voicebox_url=effective_vb_url, tts_fallback=tts_fallback,
            )
        elif effective_sync == "atomic":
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
                voicebox_url=effective_vb_url,
                voicebox_voice=effective_vb_voice,
                voicebox_model=effective_vb_model,
                voicebox_instructions=effective_vb_instructions,
                tts_fallback=tts_fallback,
            )
        else:
            # Step 1B: Legacy whole-scene TTS + beat-grid scene snapping
            from .tts_provider import resolve_tts_backend, synthesize_with_provider

            resolved_scene_tts = tts_mode
            if tts_mode in {"voicebox", "auto"} and scenes:
                resolved_scene_tts, _ = resolve_tts_backend(
                    tts_mode,
                    voicebox_url=effective_vb_url,
                    fallback=tts_fallback,
                )

            raw_clips: list[Path] = []
            speech_durs: list[float] = []
            for idx, sc in enumerate(scenes):
                if resolved_scene_tts == "silent":
                    est_dur = sc.duration_sec or estimate_speaking_duration(
                        sc.narration, lead_in_sec=0.0, tail_pad_sec=0.0
                    )
                    clip = write_silent_wav(
                        scratch / f"raw_{idx:02d}_{sc.key}.wav",
                        duration_sec=max(0.4, est_dur),
                        sample_rate=sample_rate,
                    )
                    dur = max(0.4, est_dur)
                elif resolved_scene_tts in {"edge", "voicebox"}:
                    clip, actual_backend = synthesize_with_provider(
                        text=sc.narration,
                        out_path=scratch / f"raw_{idx:02d}_{sc.key}.mp3",
                        tts_mode=resolved_scene_tts,
                        voice=voice,
                        rate=rate,
                        auto_pace=True,
                        voicebox_url=effective_vb_url,
                        voicebox_voice=effective_vb_voice,
                        voicebox_model=effective_vb_model,
                        voicebox_instructions=effective_vb_instructions,
                        fallback=tts_fallback,
                        sample_rate=sample_rate,
                        skip_probe=True,
                    )
                    dur = (
                        probe_media_duration(clip, ffmpeg_exe=ffmpeg_exe)
                        if actual_backend != "silent"
                        else max(0.4, sc.duration_sec or estimate_speaking_duration(sc.narration, lead_in_sec=0.0, tail_pad_sec=0.0))
                    )
                else:
                    raise ValueError(
                        f"Unsupported tts_mode: {tts_mode} (expected 'edge', 'voicebox', 'auto', or 'silent')"
                    )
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

        # Step 2: Render deterministic Canvas frames (single-process or multi-process per-stage workers)
        selected_plans = stage_plans
        if scene_filter is not None:
            matched = [p for p in stage_plans if p["scene_key"] == scene_filter]
            if not matched:
                known = ", ".join(p["scene_key"] for p in stage_plans)
                raise ValueError(f"Unknown scene '{scene_filter}' (available: {known})")
            selected_plans = matched
        has_transitions = (
            False if scene_filter is not None else _resolve_transition_overlaps(raw_scenes, stage_plans, fps)
        )
        browser_exe = detect_browser_executable()
        total_frames = sum(p["n_frames"] for p in stage_plans)
        if paragraph:
            manifest = {**manifest, "timeline_seconds": total_frames / fps}
        chunk_dir = scratch / "video_chunks"
        chunk_dir.mkdir(parents=True, exist_ok=True)

        from .scene_cache import (
            SceneRenderCache,
            compute_scene_cache_key,
            default_scene_cache_dir,
        )

        effective_cache_dir = (
            Path(cache_dir).resolve()
            if cache_dir is not None
            else default_scene_cache_dir(project_dir)
        )
        scene_cache = SceneRenderCache(effective_cache_dir) if use_cache else None
        hit_scenes: list[str] = []
        miss_scenes: list[str] = []
        saved_frames = 0
        rendered_miss_frames = 0
        chunk_slots: list[str | None] = [None] * len(selected_plans)
        miss_indices: list[int] = []
        miss_tasks: list[dict] = []
        miss_cache_records: list[tuple[str, str, dict]] = []

        for slot_idx, plan in enumerate(selected_plans):
            sk = plan["scene_key"]
            n_render_frames = int(plan["n_frames"]) + int(plan.get("tail_overlap_frames", 0))
            chunk_mp4 = chunk_dir / f"chunk_{plan['stage_idx']:02d}_{sk}.mp4"
            key_info: dict | None = None
            cached_mp4: Path | None = None
            if scene_cache is not None:
                key_info = compute_scene_cache_key(
                    manifest=manifest,
                    plan=plan,
                    studio_html=studio_html,
                    project_dir=project_dir,
                    width=width,
                    height=height,
                    fps=fps,
                    capture=effective_capture,
                    supersample=effective_ss,
                    crf=crf,
                    jpeg_quality=jpeg_quality,
                    total_frames=total_frames,
                )
                cached_mp4 = scene_cache.lookup(sk, key_info["digest"])

            if cached_mp4 is not None:
                shutil.copy2(cached_mp4, chunk_mp4)
                chunk_slots[slot_idx] = str(chunk_mp4)
                hit_scenes.append(sk)
                saved_frames += n_render_frames
            else:
                miss_scenes.append(sk)
                rendered_miss_frames += n_render_frames
                miss_indices.append(slot_idx)
                miss_tasks.append(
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
                        "chunk_mp4": str(chunk_mp4),
                    }
                )
                if key_info is not None:
                    miss_cache_records.append(
                        (
                            sk,
                            key_info["digest"],
                            {
                                "width": width,
                                "height": height,
                                "fps": fps,
                                "n_frames": int(plan["n_frames"]),
                                "tail_overlap_frames": int(plan.get("tail_overlap_frames", 0)),
                                "capture": effective_capture,
                                "crf": crf,
                                "supersample": effective_ss,
                                "scoped_shots": key_info["scoped_shots"],
                            },
                        )
                    )

        max_w = max(1, min(effective_workers, len(miss_tasks))) if miss_tasks else 1
        if miss_tasks:
            if max_w > 1:
                with concurrent.futures.ProcessPoolExecutor(max_workers=max_w) as pool:
                    rendered_miss_paths = list(pool.map(_render_stage_chunk_worker, miss_tasks))
            else:
                rendered_miss_paths = [_render_stage_chunk_worker(t) for t in miss_tasks]

            for miss_i, (slot_idx, rendered_path) in enumerate(
                zip(miss_indices, rendered_miss_paths, strict=True)
            ):
                chunk_slots[slot_idx] = rendered_path
                if scene_cache is not None and miss_i < len(miss_cache_records):
                    rec_sk, rec_digest, rec_meta = miss_cache_records[miss_i]
                    scene_cache.store(rec_sk, rec_digest, Path(rendered_path), rec_meta)

        chunk_paths = [cp for cp in chunk_slots if cp is not None]
        total_scene_slots = len(selected_plans)
        scene_cache_telemetry = {
            "enabled": bool(use_cache),
            "cache_dir": str(effective_cache_dir) if use_cache else None,
            "hits": len(hit_scenes),
            "misses": len(miss_scenes),
            "hit_rate": round(len(hit_scenes) / max(1, total_scene_slots), 4),
            "hit_scenes": hit_scenes,
            "miss_scenes": miss_scenes,
            "saved_frames": saved_frames,
            "rendered_frames": rendered_miss_frames,
        }

        if has_transitions:
            joined_mp4 = chunk_dir / "joined_transitions.mp4"
            _join_chunks_with_transitions(
                chunk_paths,
                stage_plans,
                joined_mp4,
                fps=fps,
                crf=crf,
                sample_rate=sample_rate,
                paragraph=paragraph,
                ffmpeg_exe=ffmpeg_exe,
            )
            video_input_args = ["-i", str(joined_mp4)]
        else:
            concat_txt = chunk_dir / "chunks.concat.txt"
            concat_txt.write_text(
                "\n".join(f"file '{Path(cp).name}'" for cp in chunk_paths),
                encoding="utf-8",
            )
            video_input_args = ["-f", "concat", "-safe", "0", "-i", str(concat_txt)]

        # Paragraph audio was paced before drawing. Mux its PCM directly, once per requested output.
        def mux(wav_path: Path, target: Path) -> None:
            subprocess.run(
                [
                    ffmpeg_exe,
                    "-y",
                    *video_input_args,
                    "-i",
                    str(wav_path),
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
                    *(["-movie_timescale", str(sample_rate)] if paragraph else ["-shortest"]),
                    "-movflags",
                    "+faststart",
                    str(target),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        # Slice exact audio window when rendering a single scene preview.
        if scene_filter is not None:
            only_plan = selected_plans[0]
            sliced_voice = _slice_wav_window(
                voice_master_wav,
                scratch / f"voice_{only_plan['scene_key']}.wav",
                only_plan["start_frame"],
                only_plan["n_frames"],
                fps,
                sample_rate,
            )
            if paragraph and (scratch / "mix.wav").is_file():
                sliced_mix = _slice_wav_window(
                    scratch / "mix.wav",
                    scratch / f"mix_{only_plan['scene_key']}.wav",
                    only_plan["start_frame"],
                    only_plan["n_frames"],
                    fps,
                    sample_rate,
                )
            else:
                sliced_mix = None
            voice_master_wav = sliced_voice
            total_dur = only_plan["n_frames"] / fps
            rendered_frame_count = only_plan["n_frames"]
        else:
            sliced_mix = None
            rendered_frame_count = total_frames

        if paragraph:
            final_dur = total_dur
            if voice_only_out is not None:
                Path(voice_only_out).parent.mkdir(parents=True, exist_ok=True)
                mux(voice_master_wav, Path(voice_only_out))
            mix_wav = sliced_mix if sliced_mix is not None else (scratch / "mix.wav")
            final_audio_wav = mix_wav if mix_wav.is_file() else voice_master_wav
            mux(final_audio_wav, out_mp4)
            srt = out_mp4.with_suffix(".srt")
            if srt.resolve() != (scratch / "captions.srt").resolve():
                shutil.copyfile(scratch / "captions.srt", srt)
        else:
            raw_vo_mp4 = scratch / "raw_voice_mux.mp4"
            mux(voice_master_wav, raw_vo_mp4)

            if abs(effective_speed - 1.0) > 1e-3:
                paced_vo_mp4 = scratch / "paced_voice_mux.mp4"
                _apply_playback_speed(
                    in_mp4=raw_vo_mp4,
                    out_mp4=paced_vo_mp4,
                    speed=effective_speed,
                    fps=fps,
                    crf=crf,
                    sample_rate=sample_rate,
                    ffmpeg_exe=ffmpeg_exe,
                )
            else:
                paced_vo_mp4 = raw_vo_mp4

            if voice_only_out is not None:
                vo_target = Path(voice_only_out).resolve()
                vo_target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(paced_vo_mp4, vo_target)

            # Mix optional scene video audio beds onto the full mix stem (never onto dry voice_only_out).
            full_stem_mp4 = paced_vo_mp4
            if any(sc.get("video") for sc in raw_scenes):
                from .video_track import overlay_scene_video_audio_on_wav

                vmix_wav = scratch / "voice_plus_video.wav"
                if overlay_scene_video_audio_on_wav(
                    voice_master_wav,
                    vmix_wav,
                    manifest,
                    stage_plans,
                    project_dir,
                    fps=fps,
                    sample_rate=sample_rate,
                    ffmpeg_exe=ffmpeg_exe,
                ):
                    raw_full_mp4 = scratch / "raw_full_mux.mp4"
                    mux(vmix_wav, raw_full_mp4)
                    if abs(effective_speed - 1.0) > 1e-3:
                        paced_full_mp4 = scratch / "paced_full_mux.mp4"
                        _apply_playback_speed(
                            in_mp4=raw_full_mp4,
                            out_mp4=paced_full_mp4,
                            speed=effective_speed,
                            fps=fps,
                            crf=crf,
                            sample_rate=sample_rate,
                            ffmpeg_exe=ffmpeg_exe,
                        )
                        full_stem_mp4 = paced_full_mp4
                    else:
                        full_stem_mp4 = raw_full_mp4

            final_dur = round(total_dur / effective_speed, 2)

            # Add the original-tempo music after playback retiming.
            if bgm_enabled:
                custom_bgm = bgm_cfg.get("file")
                if custom_bgm:
                    bgm_source = (project_dir / custom_bgm).resolve()
                elif bgm_mode == "procedural":
                    bgm_source = synthesize_vibe_bgm_wav(
                        out_wav=scratch / "procedural_vibe_bgm.wav",
                        duration_sec=final_dur + 1.5,
                        beat_sec=beat_sec,
                        offset_sec=offset_sec,
                        sample_rate=sample_rate,
                    )
                else:
                    bgm_source = get_default_bgm_path()
                mix_narration_and_bgm(
                    source_media=full_stem_mp4,
                    bgm_media=bgm_source,
                    out_media=out_mp4,
                    bgm_start_sec=effective_bgm_start,
                    bgm_under_voice_db=under_voice_db,
                    bgm_breather_lift_db=breather_lift_db,
                    vocal_pocket_eq=vocal_pocket_eq,
                    sample_rate=sample_rate,
                    ffmpeg_exe=ffmpeg_exe,
                )
            else:
                bgm_source = None
                shutil.copy2(full_stem_mp4, out_mp4)
        recordings = sum(bool(sc.get("recording")) for sc in raw_scenes) if paragraph else 0
        uses_speech_service = tts_mode == "edge" and recordings < len(raw_scenes)
        return {
            "out_mp4": str(out_mp4),
            "mode": manifest.get("mode"),
            **({"scene": scene_filter} if scene_filter is not None else {}),
            "quality": quality or "project",
            "voice_only_out": str(voice_only_out) if voice_only_out else None,
            "duration_sec": final_dur,
            "frames": rendered_frame_count if paragraph else int(round(rendered_frame_count / effective_speed)),
            **({"srt": str(srt)} if paragraph else {}),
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
            "tts_voice": voice if uses_speech_service else None,
            "tts_rate": rate if uses_speech_service else None,
            **({"recorded_scenes": recordings if tts_mode != "silent" else 0} if paragraph else {}),
            "scene_cache": scene_cache_telemetry,
            "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 3),
            "render_wall_sec": round(time.time() - t_start, 2),
        }
    finally:
        if managed_tmp is not None:
            managed_tmp.cleanup()
