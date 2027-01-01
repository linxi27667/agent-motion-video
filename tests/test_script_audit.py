"""Unit tests for the v2.2 zero-browser pre-render script & manifest QA auditor (`audit_manifest_script`)."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import pytest

from agent_motion_video.audit import audit_manifest_script
from agent_motion_video.cli import main as cli_main
from agent_motion_video.mcp_server import handle_rpc_request


def _write_manifest(path: Path, obj: dict) -> Path:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _make_silent_wav(path: Path, duration_sec: float, sr: int = 8000) -> None:
    n_frames = int(round(duration_sec * sr))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"\x00\x00" * n_frames)


def test_script_audit_healthy_manifest_passes(tmp_path: Path) -> None:
    m_path = _write_manifest(
        tmp_path / "manifest.json",
        {
            "format": "amv-studio/v1",
            "profile": "open",
            "sync_mode": "timeline",
            "title": "STM32 四层工业控制板发布",
            "width": 1920,
            "height": 1080,
            "fps": 30,
            "tts": {"rate": "+0%"},
            "scenes": [
                {"key": "opener", "duration_sec": 2.5},
                {
                    "key": "pcb_peel",
                    "clauses": [
                        {"tts": "四层板保持完整第二层地平面。", "sub": "四层板保持完整 L2 地平面", "duration_sec": 3.9},
                        {"tts": "高速信号实现五十欧姆精确阻抗。", "sub": "高速走线 50Ω 精确控阻", "duration_sec": 4.1},
                    ],
                },
            ],
        },
    )

    rep = audit_manifest_script(m_path, strict_script=True)
    assert rep["passed"] is True
    assert rep["issue_count"] == 0
    assert rep["warning_count"] == 0
    assert rep["summary"]["scene_count"] == 2
    assert rep["summary"]["clause_count"] == 2
    assert rep["summary"]["max_subtitle_lines_observed"] <= 2


def test_script_audit_catches_pace_overflow_av_drift_and_asset_bounds(tmp_path: Path) -> None:
    short_bgm = tmp_path / "short_bgm.wav"
    _make_silent_wav(short_bgm, duration_sec=3.0)

    # Deliberately violate:
    # - CLAUSE_DURATION_TOO_SHORT (0.30s)
    # - SUBTITLE_PACE_TOO_FAST (long sentence squeezed into 1.2s)
    # - SUBTITLE_LINE_OVERFLOW (huge subtitle exceeding 2-line portrait container)
    # - SUBTITLE_UNPUNCTUATED_RUN (>24 eff-chars without pause)
    # - SCENE_AV_DURATION_DRIFT + AV_TOTAL_DURATION_DRIFT
    # - VIDEO_TRIM_INVALID & SFX_OUT_OF_TIMELINE & BGM_SHORTER_THAN_TIMELINE
    m_path = _write_manifest(
        tmp_path / "manifest.json",
        {
            "format": "amv-studio/v1",
            "profile": "open",
            "sync_mode": "timeline",
            "title": "Ultra Long Unwrapped Engineering Keynote Title Exceeding Stage Budget By Many Pixels",
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "bgm": {"enabled": True, "file": "short_bgm.wav", "start_sec": 0.5},
            "sfx": [{"accent": "tick", "at_sec": 99.0}],
            "scenes": [
                {
                    "key": "rushed",
                    "duration_sec": 12.0,
                    "video": {"file": "clip.mp4", "trim": [5.0, 2.0]},
                    "clauses": [
                        {"tts": "极速闪屏", "sub": "极速闪屏", "duration_sec": 0.30},
                        {
                            "tts": "这是一段非常长而且塞在极短时间内的硬核芯片寄存器位域配置说明文案，观众根本来不及在一点二秒内读完所有细节内容。",
                            "sub": "这是一段非常长且没有任何断句标点符号还会强行撑爆竖屏两行字幕安全区边界上限的超级冗余硬件参数展示测试文本内容继续延长到四行以上",
                            "duration_sec": 1.2,
                        },
                    ],
                },
            ],
        },
    )

    rep = audit_manifest_script(m_path, strict_script=False)
    assert rep["passed"] is False
    issue_codes = {it["code"] for it in rep["issues"]}
    warn_codes = {w["code"] for w in rep["warnings"]}
    all_codes = issue_codes | warn_codes

    assert "CLAUSE_DURATION_TOO_SHORT" in issue_codes
    assert "SUBTITLE_PACE_TOO_FAST" in issue_codes
    assert "SUBTITLE_LINE_OVERFLOW" in issue_codes
    assert "VIDEO_TRIM_INVALID" in issue_codes
    assert "SFX_OUT_OF_TIMELINE" in issue_codes
    assert "SUBTITLE_UNPUNCTUATED_RUN" in all_codes
    assert "SCENE_AV_DURATION_DRIFT" in all_codes
    assert "AV_TOTAL_DURATION_DRIFT" in all_codes
    assert "BGM_SHORTER_THAN_TIMELINE" in all_codes


def test_script_audit_timeline_frame_drift_cli_and_mcp(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    m_path = _write_manifest(
        tmp_path / "manifest.json",
        {
            "format": "amv-studio/v1",
            "profile": "open",
            "sync_mode": "timeline",
            "title": "Timeline Drift Test",
            "width": 1920,
            "height": 1080,
            "fps": 30,
            "scenes": [
                {
                    "key": "s1",
                    "clauses": [{"tts": "核验音画总时长偏差。", "sub": "核验音画总时长偏差", "duration_sec": 2.5}],
                }
            ],
        },
    )
    tl_path = _write_manifest(
        tmp_path / "timeline.json",
        {
            "fps": 30,
            "duration_sec": 5.0,
            "stages": [
                {"scene_key": "s1", "start_frame": 0, "n_frames": 75, "cues": [[0.0, 2.5, "核验音画总时长偏差"]]}
            ],
        },
    )

    # 1. CLI `--check-script` catches TIMELINE_FRAME_DRIFT without studio.html or browser
    rc = cli_main(["audit", "--manifest", str(m_path), "--check-script", "--timeline", str(tl_path)])
    assert rc == 1
    cli_out = json.loads(capsys.readouterr().out)
    assert cli_out["passed"] is False
    codes = {i["code"] for i in cli_out["script_audit"]["issues"]}
    assert "TIMELINE_FRAME_DRIFT" in codes

    # 2. MCP `amv_audit` with `check_script=True` works cleanly without browser
    resp = handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 42,
            "method": "tools/call",
            "params": {
                "name": "amv_audit",
                "arguments": {"manifest": str(m_path), "check_script": True},
            },
        }
    )
    assert resp is not None and resp["result"]["isError"] is False
    mcp_data = json.loads(resp["result"]["content"][0]["text"])
    assert mcp_data["passed"] is True
    assert mcp_data["script_audit"]["summary"]["clause_count"] == 1
