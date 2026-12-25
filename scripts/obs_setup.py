"""OBS 录屏环境一键配置与自检（Windows · obs-websocket v5）。

用法（PowerShell，口令只走环境变量，不落盘到仓库）：
    $env:OBS_WS_PASSWORD = "<从密码簿临时读取>"
    uv run --with obsws-python python scripts/obs_setup.py seed       # OBS 关闭时：预置 websocket 与首启配置
    uv run --with obsws-python python scripts/obs_setup.py configure  # OBS 运行时：建配置文件/场景/编码参数
    uv run --with obsws-python python scripts/obs_setup.py verify     # OBS 运行时：5 秒试录并校验分辨率/帧率/掉帧

设计约定（与冲奖总方案 3.0 节一致）：
- 配置文件与场景集合统一命名 `OpenPLC-Demo`；画布与输出 2560x1440 @ 60fps；
- 场景「双窗同框」：左 38% Agent 终端（按窗口标题 `AgentEDA-Demo` 匹配）+ 右 62% 嘉立创客户端（按 `lceda-pro.exe` 匹配）；
- 采集方式 WGC（method=2），只抓指定窗口，通知与遮挡不进画面；
- 编码 NVENC H.264 CQP 16，混合 MP4，录屏阶段不录任何音频。
"""

from __future__ import annotations

import argparse
import configparser
import json
import os
import subprocess
import sys
import time
from pathlib import Path

PROFILE = "OpenPLC-Demo"
COLLECTION = "OpenPLC-Demo"
SCENE = "双窗同框"
CANVAS_W, CANVAS_H, FPS = 2560, 1440, 60
GAP = 16
LEFT_RATIO = 0.38
RECORD_DIR = Path(os.environ.get("USERPROFILE", "C:/Users/Public")) / "Desktop" / "AgentEDA_Video" / "raw"
TERMINAL_TITLE = "AgentEDA-Demo"
# 优先使用免管理员的便携版（%LOCALAPPDATA%\Programs\obs-studio + portable_mode.txt），配置随程序目录存放
_PORTABLE_ROOT = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "obs-studio"
_PORTABLE = (_PORTABLE_ROOT / "portable_mode.txt").exists()
OBS_EXE = Path(os.environ.get("OBS_EXE") or (
    _PORTABLE_ROOT / "bin" / "64bit" / "obs64.exe" if _PORTABLE else r"C:\Program Files\obs-studio\bin\64bit\obs64.exe"))
OBS_HOME = Path(os.environ.get("OBS_HOME") or (
    _PORTABLE_ROOT / "config" / "obs-studio" if _PORTABLE else Path(os.environ["APPDATA"]) / "obs-studio"))
PORT = 4455


def _password() -> str:
    pwd = os.environ.get("OBS_WS_PASSWORD", "")
    if not pwd:
        sys.exit("缺少环境变量 OBS_WS_PASSWORD（从密码簿临时读取，不要写进文件）")
    return pwd


def _obs_version() -> tuple[int, int]:
    if not OBS_EXE.exists():
        return (0, 0)
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command", f"(Get-Item '{OBS_EXE}').VersionInfo.ProductVersion"],
        capture_output=True, text=True,
    ).stdout.strip()
    parts = [int(p) for p in out.split(".")[:2] if p.isdigit()]
    return (parts + [0, 0])[0], (parts + [0, 0])[1]


def _write_ini_keys(path: Path, section: str, keys: dict[str, str]) -> None:
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    if path.exists():
        cp.read(path, encoding="utf-8-sig")
    if not cp.has_section(section):
        cp.add_section(section)
    for k, v in keys.items():
        cp.set(section, k, v)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        cp.write(f, space_around_delimiters=False)


def cmd_seed() -> None:
    """OBS 未运行时执行：开启 websocket、跳过首启向导与自动更新弹窗。"""
    ws_cfg = OBS_HOME / "plugin_config" / "obs-websocket" / "config.json"
    ws_cfg.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(ws_cfg.read_text(encoding="utf-8")) if ws_cfg.exists() else {}
    data.update({
        "alerts_enabled": False,
        "auth_required": True,
        "first_load": False,
        "server_enabled": True,
        "server_password": _password(),
        "server_port": PORT,
    })
    ws_cfg.write_text(json.dumps(data, indent=2), encoding="utf-8")
    for ini in ("global.ini", "user.ini"):  # OBS 30 用 global.ini，31+ 用 user.ini
        _write_ini_keys(OBS_HOME / ini, "General", {"FirstRun": "false", "EnableAutoUpdates": "false"})
    RECORD_DIR.mkdir(parents=True, exist_ok=True)
    print(json.dumps({"seeded": True, "websocket": str(ws_cfg), "record_dir": str(RECORD_DIR)}, ensure_ascii=False))


def _client():
    import obsws_python as obs

    return obs.ReqClient(host="127.0.0.1", port=PORT, password=_password(), timeout=10)


def cmd_launch() -> None:
    """以最小化到托盘方式启动 OBS（工作目录必须是 bin\\64bit），并等待 websocket 就绪。"""
    if not OBS_EXE.exists():
        sys.exit(f"未找到 OBS：{OBS_EXE}")
    subprocess.Popen(
        [str(OBS_EXE), "--minimize-to-tray", "--disable-shutdown-check", "--disable-updater"],
        cwd=str(OBS_EXE.parent),
        creationflags=getattr(subprocess, "DETACHED_PROCESS", 0),
    )
    deadline = time.time() + 40
    last = ""
    while time.time() < deadline:
        try:
            ver = _client().get_version()
            print(json.dumps({"launched": True, "obs_version": ver.obs_version,
                              "websocket_version": ver.obs_web_socket_version}, ensure_ascii=False))
            return
        except Exception as exc:  # websocket 尚未就绪
            last = str(exc)
            time.sleep(1.0)
    sys.exit(f"OBS websocket 40 秒内未就绪：{last}")


def _encoder_ids(major: int, minor: int) -> tuple[str, dict]:
    """默认 NVENC（显卡）。2026-12-09 已升级 NVIDIA 驱动到 621.47，OBS 33 的 NVENC 13.1 可用；
    若换到驱动过旧的机器（OBS 日志报 outdated_driver），设环境变量 OBS_ENCODER=x264 改用 CPU 编码。"""
    if os.environ.get("OBS_ENCODER", "nvenc").lower() == "nvenc":
        settings = {
            "rate_control": "CQP", "cqp": 16, "preset": "p5", "preset2": "p5", "tune": "hq",
            "multipass": "qres", "profile": "high", "bf": 2, "keyint_sec": 2,
        }
        return ("obs_nvenc_h264_tex" if (major, minor) >= (30, 2) else "jim_nvenc"), settings
    return "obs_x264", {"rate_control": "CRF", "crf": 18, "preset": "veryfast", "profile": "high",
                        "tune": "", "keyint_sec": 2}


def cmd_configure() -> None:
    cl = _client()
    major, minor = _obs_version()

    pl = cl.get_profile_list()
    if PROFILE not in pl.profiles:
        cl.create_profile(PROFILE)  # 创建即切换
        time.sleep(1.5)
    if cl.get_profile_list().current_profile_name != PROFILE:
        cl.set_current_profile(PROFILE)
        time.sleep(1.0)

    sc = cl.get_scene_collection_list()
    if COLLECTION not in sc.scene_collections:
        cl.create_scene_collection(COLLECTION)  # 创建即切换
        time.sleep(2.0)
    if cl.get_scene_collection_list().current_scene_collection_name != COLLECTION:
        cl.set_current_scene_collection(COLLECTION)
        time.sleep(2.0)

    cl.set_video_settings(numerator=FPS, denominator=1, base_width=CANVAS_W, base_height=CANVAS_H,
                          out_width=CANVAS_W, out_height=CANVAS_H)
    RECORD_DIR.mkdir(parents=True, exist_ok=True)
    cl.set_record_directory(RECORD_DIR.as_posix())

    enc_id, enc_settings = _encoder_ids(major, minor)
    rec_format = "hybrid_mp4" if (major, minor) >= (30, 2) else "mkv"
    params = [
        ("Output", "Mode", "Advanced"),
        ("Output", "FilenameFormatting", "OpenPLC_%CCYY-%MM-%DD_%hh-%mm-%ss"),
        ("AdvOut", "RecType", "Standard"),
        ("AdvOut", "RecEncoder", enc_id),
        ("AdvOut", "RecFormat2", rec_format),
        ("AdvOut", "RecFilePath", RECORD_DIR.as_posix()),
        ("AdvOut", "RecTracks", "1"),
        ("Video", "AutoRemux", "true"),
    ]
    for cat, name, val in params:
        cl.set_profile_parameter(cat, name, val)

    # OBS 会把配置文件夹名里的「-」等字符去掉（OpenPLC-Demo -> OpenPLCDemo），按 basic.ini 的 Name 查找
    profile_dir = next(
        (d for d in (OBS_HOME / "basic" / "profiles").glob("*")
         if (d / "basic.ini").exists() and f"Name={PROFILE}" in (d / "basic.ini").read_text(encoding="utf-8-sig", errors="replace")),
        OBS_HOME / "basic" / "profiles" / PROFILE,
    )
    if profile_dir.exists():
        (profile_dir / "recordEncoder.json").write_text(json.dumps(enc_settings, indent=2), encoding="utf-8")
        # 切走再切回，让 OBS 重新加载编码器参数
        others = [p for p in cl.get_profile_list().profiles if p != PROFILE]
        if others:
            cl.set_current_profile(others[0])
            time.sleep(1.0)
            cl.set_current_profile(PROFILE)
            time.sleep(1.0)

    scenes = [s["sceneName"] for s in cl.get_scene_list().scenes]
    if SCENE not in scenes:
        cl.create_scene(SCENE)
    cl.set_current_program_scene(SCENE)

    # 录屏阶段不录音：移除集合里的全局音频输入
    for inp in cl.get_input_list().inputs:
        if str(inp.get("inputKind", "")).startswith("wasapi_"):
            cl.remove_input(inp["inputName"])

    existing = {i["inputName"] for i in cl.get_input_list().inputs}
    left_w = int(CANVAS_W * LEFT_RATIO) - GAP - GAP // 2
    right_x = GAP + left_w + GAP
    right_w = CANVAS_W - right_x - GAP
    box_h = CANVAS_H - 2 * GAP
    sources = [
        ("背景", "color_source_v3", {"color": 0xFF130E0B, "width": CANVAS_W, "height": CANVAS_H},
         {"positionX": 0, "positionY": 0}),
        ("Agent终端", "window_capture",
         {"method": 2, "window": f"{TERMINAL_TITLE}:CASCADIA_HOSTING_WINDOW_CLASS:WindowsTerminal.exe",
          "priority": 0, "cursor": False, "client_area": True},
         {"positionX": GAP, "positionY": GAP, "boundsType": "OBS_BOUNDS_SCALE_INNER",
          "boundsWidth": left_w, "boundsHeight": box_h, "alignment": 5, "boundsAlignment": 0}),
        ("嘉立创EDA", "window_capture",
         {"method": 2, "window": "嘉立创EDA:Chrome_WidgetWin_1:lceda-pro.exe",
          "priority": 2, "cursor": True, "client_area": True},
         {"positionX": right_x, "positionY": GAP, "boundsType": "OBS_BOUNDS_SCALE_INNER",
          "boundsWidth": right_w, "boundsHeight": box_h, "alignment": 5, "boundsAlignment": 0}),
    ]
    for name, kind, settings, transform in sources:
        if name not in existing:
            cl.create_input(SCENE, name, kind, settings, True)
        else:
            cl.set_input_settings(name, settings, True)
        item_id = cl.get_scene_item_id(SCENE, name).scene_item_id
        cl.set_scene_item_transform(SCENE, item_id, transform)

    print(json.dumps({
        "configured": True, "obs_version": f"{major}.{minor}", "profile": PROFILE,
        "collection": COLLECTION, "scene": SCENE, "canvas": f"{CANVAS_W}x{CANVAS_H}@{FPS}",
        "encoder": enc_id, "format": rec_format, "record_dir": str(RECORD_DIR),
        "layout": {"left": [GAP, GAP, left_w, box_h], "right": [right_x, GAP, right_w, box_h]},
    }, ensure_ascii=False, indent=2))


def cmd_verify(seconds: float) -> None:
    cl = _client()
    ver = cl.get_version()
    vs = cl.get_video_settings()
    enc = cl.get_profile_parameter("AdvOut", "RecEncoder").parameter_value
    stats0 = cl.get_stats()
    cl.start_record()
    time.sleep(seconds)
    status = cl.get_record_status()
    stats1 = cl.get_stats()
    out = cl.stop_record().output_path
    time.sleep(2.0)
    skipped = stats1.output_skipped_frames - stats0.output_skipped_frames
    total = max(1, stats1.output_total_frames - stats0.output_total_frames)
    # 以 OBS 日志为准核对实际使用的编码器（配置值可能因插件未加载而被静默回退）
    actual_encoder, missing = "unknown", []
    logs = sorted((OBS_HOME / "logs").glob("*.txt"), key=lambda p: p.stat().st_mtime)
    if logs:
        text = logs[-1].read_text(encoding="utf-8", errors="replace")
        markers = {"[obs-nvenc:": "nvenc", "[jim-nvenc:": "nvenc", "[x264 encoder:": "x264",
                   "[qsv": "qsv", "[AMF": "amf", "[texture-amf": "amf"}
        last_pos = -1
        for ln_marker, name in markers.items():
            pos = text.rfind(ln_marker)
            if pos > last_pos:
                last_pos, actual_encoder = pos, name
        missing = [ln.strip() for ln in text.splitlines() if "not found" in ln and "Encoder" in ln]
    probe = {}
    try:
        import imageio_ffmpeg  # noqa: F401
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        txt = subprocess.run([ff, "-i", out], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        probe = {"streams": [ln.strip() for ln in txt.splitlines() if "Stream #" in ln or "Duration" in ln]}
    except Exception as exc:  # 探测失败不影响主结论
        probe = {"probe_error": str(exc)}
    result = {
        "obs_version": ver.obs_version, "websocket_version": ver.obs_web_socket_version,
        "canvas": f"{vs.base_width}x{vs.base_height}", "output": f"{vs.output_width}x{vs.output_height}",
        "fps": vs.fps_numerator / max(1, vs.fps_denominator), "encoder_configured": enc,
        "encoder_actual_from_log": actual_encoder, "encoder_missing_warnings": missing[-3:],
        "recorded_seconds": round(status.output_duration / 1000, 2), "output_path": out,
        "skipped_frames": skipped, "skipped_ratio": round(skipped / total, 4),
        "passed": skipped / total <= 0.005 and os.path.exists(out),
        **probe,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description="OBS 录屏环境配置与自检")
    ap.add_argument("action", choices=["seed", "launch", "configure", "verify"])
    ap.add_argument("--seconds", type=float, default=5.0)
    a = ap.parse_args()
    actions = {"seed": cmd_seed, "launch": cmd_launch, "configure": cmd_configure}
    actions.get(a.action, lambda: cmd_verify(a.seconds))()


if __name__ == "__main__":
    main()

