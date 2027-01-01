"""Unit & stdio round-trip tests for the zero-dependency JSON-RPC 2.0 MCP Server (`amv mcp`)."""

from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from agent_motion_video import __version__
from agent_motion_video.cli import main as cli_main
from agent_motion_video.mcp_server import (
    MCP_PROTOCOL_VERSION,
    TOOLS,
    get_schema_stats,
    handle_rpc_request,
    schema_size_bytes,
    serve_stdio,
)
from agent_motion_video.renderer import detect_browser_executable


def test_mcp_schema_budget_and_cli_stats(capsys: pytest.CaptureFixture[str]) -> None:
    assert len(TOOLS) == 13
    sz = schema_size_bytes()
    # Keep MCP tool catalog compact and low-token (< 10 KB total).
    assert 1500 < sz < 10_000, f"Unexpected MCP schema size: {sz} bytes"

    stats = get_schema_stats()
    assert stats["server"] == "agent-motion-video"
    assert stats["version"] == __version__
    assert stats["protocol_version"] == MCP_PROTOCOL_VERSION
    assert stats["tool_count"] == 13
    assert stats["schema_bytes"] == sz

    expected_tools = {
        "amv_doctor",
        "amv_spec",
        "amv_author",
        "amv_timeline",
        "amv_probe",
        "amv_soundtrack",
        "amv_audit",
        "amv_render",
        "amv_reframe",
        "amv_recipes",
        "amv_reverse_plan",
        "amv_styleframes",
        "amv_render_3d",
    }
    assert set(stats["tools"]) == expected_tools

    assert cli_main(["mcp", "--schema-stats"]) == 0
    cli_stats = json.loads(capsys.readouterr().out)
    assert cli_stats == stats

    assert cli_main(["doctor"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["version"] == __version__
    assert doc["recipe_count"] == 32
    assert doc["mcp_tool_count"] == 13


def test_mcp_protocol_initialize_list_notifications_and_errors() -> None:
    init_resp = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_resp is not None
    assert init_resp["id"] == 1
    assert init_resp["result"]["protocolVersion"] == MCP_PROTOCOL_VERSION
    assert init_resp["result"]["serverInfo"] == {"name": "agent-motion-video", "version": __version__}
    assert "tools" in init_resp["result"]["capabilities"]

    assert handle_rpc_request({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert handle_rpc_request({"jsonrpc": "2.0", "method": "notifications/cancelled"}) is None

    ping_resp = handle_rpc_request({"jsonrpc": "2.0", "id": "p1", "method": "ping"})
    assert ping_resp == {"jsonrpc": "2.0", "id": "p1", "result": {}}

    list_resp = handle_rpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert list_resp is not None
    assert len(list_resp["result"]["tools"]) == 13

    # Unknown method returns JSON-RPC -32601
    unknown_method = handle_rpc_request({"jsonrpc": "2.0", "id": 3, "method": "resources/nonexistent"})
    assert unknown_method is not None
    assert unknown_method["error"]["code"] == -32601

    # Invalid request shape returns -32600
    invalid_req = handle_rpc_request(["not", "an", "object"])
    assert invalid_req is not None
    assert invalid_req["error"]["code"] == -32600

    # Invalid tools/call params returns -32602
    bad_params = handle_rpc_request({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": ""}})
    assert bad_params is not None
    assert bad_params["error"]["code"] == -32602

    # Unknown tool returns MCP tool error payload (isError=True)
    unknown_tool = handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "amv_does_not_exist", "arguments": {}},
        }
    )
    assert unknown_tool is not None
    assert unknown_tool["result"]["isError"] is True
    err_payload = json.loads(unknown_tool["result"]["content"][0]["text"])
    assert err_payload["error_type"] == "KeyError"
    assert err_payload["tool"] == "amv_does_not_exist"

    # Missing required argument returns clean MCP tool error (isError=True)
    missing_arg = handle_rpc_request(
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {"name": "amv_author", "arguments": {"title": "No Dir"}},
        }
    )
    assert missing_arg is not None
    assert missing_arg["result"]["isError"] is True
    missing_payload = json.loads(missing_arg["result"]["content"][0]["text"])
    assert "dir" in missing_payload["error"]


def test_mcp_tool_calls_open_director_end_to_end(tmp_path: Path) -> None:
    def _call(name: str, arguments: dict) -> dict:
        resp = handle_rpc_request(
            {
                "jsonrpc": "2.0",
                "id": 10,
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            }
        )
        assert resp is not None
        assert resp["result"]["isError"] is False, resp["result"]["content"][0]["text"]
        return json.loads(resp["result"]["content"][0]["text"])

    # 1. amv_doctor
    doc = _call("amv_doctor", {})
    assert doc["version"] == __version__
    assert doc["ffmpeg_available"] is True
    assert doc["recipe_count"] == 32

    # 2. amv_spec (Open Director default)
    spec = _call("amv_spec", {"topic": "Hardware Showcase"})
    assert spec["profile"] == "open"
    assert spec["sync_mode"] == "timeline"
    assert spec["recipe_catalog"]["count"] == 32

    # 3. amv_recipes (list, show, categories, arc)
    rec_list = _call("amv_recipes", {"action": "list", "category": "hardware"})
    assert rec_list["count"] == 6
    rec_show = _call("amv_recipes", {"action": "show", "name": "hardware_teardown_callout"})
    assert "explodeSpread" in rec_show["params"]
    rec_cats = _call("amv_recipes", {"action": "categories"})
    assert rec_cats["total_recipes"] == 32
    rec_arc = _call("amv_recipes", {"action": "arc", "duration": 40.0, "fps": 30})
    assert rec_arc["total_frames"] == 1200

    # 4. amv_author -> edit manifest -> amv_timeline -> amv_soundtrack -> amv_audit (HTML)
    proj = tmp_path / "mcp_film"
    authored = _call("amv_author", {"dir": str(proj), "title": "MCP Open Film"})
    m_path = Path(authored["manifest"])
    assert m_path.is_file()

    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    manifest.update(
        width=320,
        height=180,
        fps=15,
        scenes=[
            {"key": "intro", "duration_sec": 1.0},
            {"key": "body", "clauses": [{"tts": "", "sub": "MCP *测试*", "duration_sec": 1.2}]},
        ],
    )
    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (proj / "shots.js").write_text(
        """
        window.shots = {
          intro({ ctx, width, height, t }) {
            ctx.fillStyle = "#101820";
            ctx.fillRect(0, 0, width, height);
            ctx.fillStyle = "#58D8FF";
            ctx.fillRect(20 + t * 120, 40, 80, 80);
          },
          body({ ctx, width, height, t }) {
            ctx.fillStyle = "#141D26";
            ctx.fillRect(0, 0, width, height);
            ctx.fillStyle = "#F4C26B";
            ctx.fillRect(40 + t * 100, 50, 70, 70);
          },
        };
        """,
        encoding="utf-8",
    )

    tl_out = proj / "timeline.json"
    tl = _call("amv_timeline", {"manifest": str(m_path), "out": str(tl_out), "tts_mode": "silent"})
    assert tl_out.is_file()
    assert tl["duration_sec"] == pytest.approx(2.2)

    st = _call("amv_soundtrack", {"manifest": str(m_path), "out_dir": str(proj / "listen"), "tts_mode": "silent"})
    assert "captions.srt" in st["files"]
    assert st["captions"] == 1

    aud = _call("amv_audit", {"manifest": str(m_path)})
    assert aud["passed"] is True
    assert aud["html_audit"]["passed"] is True

    # 5. amv_reframe (list_profiles + plan_only)
    ref_list = _call("amv_reframe", {"list_profiles": True})
    assert len(ref_list["profiles"]) == 6
    ref_plan = _call(
        "amv_reframe",
        {
            "manifest": str(m_path),
            "out_dir": str(tmp_path / "mcp_reframe"),
            "profiles": "16:9,9:16,3:4",
            "plan_only": True,
        },
    )
    assert ref_plan["plan_only"] is True
    assert ref_plan["profiles"] == ["bilibili_16x9", "douyin_9x16", "cover_3x4"]

    # 6. amv_render_3d dry-run check
    obj_path = tmp_path / "board.obj"
    obj_path.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n", encoding="utf-8")
    r3d = _call(
        "amv_render_3d",
        {
            "model": str(obj_path),
            "out": str(tmp_path / "orbit.mp4"),
            "dry_run": True,
            "script_out": str(tmp_path / "orbit.py"),
        },
    )
    assert r3d["status"] == "dry_run"
    assert (tmp_path / "orbit.py").is_file()

    # 6. Browser-backed probe & styleframes if browser is available
    if detect_browser_executable():
        pr = _call(
            "amv_probe",
            {
                "manifest": str(m_path),
                "scene": "intro",
                "samples": 2,
                "out": str(tmp_path / "probe.jpg"),
            },
        )
        assert pr["passed"] is True
        assert pr["frame_count"] == 2
        assert (tmp_path / "probe.jpg").is_file()


def test_mcp_serve_stdio_in_memory_and_subprocess_roundtrip() -> None:
    # In-memory stream test including malformed JSON parse error (-32700)
    raw_in = "\n".join(
        [
            "{not valid json",
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
        ]
    ) + "\n"
    buf_out = io.StringIO()
    rc = serve_stdio(io.StringIO(raw_in), buf_out)
    assert rc == 0
    lines = [json.loads(ln) for ln in buf_out.getvalue().strip().splitlines()]
    assert len(lines) == 3  # parse error + initialize + tools/list (notification produces no output)
    assert lines[0]["error"]["code"] == -32700
    assert lines[1]["result"]["serverInfo"]["version"] == __version__
    assert len(lines[2]["result"]["tools"]) == 13

    # Real CLI subprocess stdio roundtrip (`python -m agent_motion_video.cli mcp`)
    sub_in = "\n".join(
        [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "amv_recipes", "arguments": {"action": "categories"}},
                }
            ),
        ]
    ) + "\n"
    proc = subprocess.run(
        [sys.executable, "-m", "agent_motion_video.cli", "mcp"],
        input=sub_in,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    resps = [json.loads(ln) for ln in proc.stdout.strip().splitlines()]
    assert len(resps) == 3
    assert resps[0]["result"]["serverInfo"]["name"] == "agent-motion-video"
    assert len(resps[1]["result"]["tools"]) == 13
    call_data = json.loads(resps[2]["result"]["content"][0]["text"])
    assert call_data["total_recipes"] == 32


def test_github_pages_showcase_is_zero_cdn_and_in_sync() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    docs_html = repo_root / "docs" / "index.html"
    nojekyll = repo_root / "docs" / ".nojekyll"
    assert docs_html.is_file()
    assert nojekyll.is_file()

    html = docs_html.read_text(encoding="utf-8")
    # Strict Zero-CDN & anti-AI-slop checks
    for forbidden in (
        "fonts.googleapis.com",
        "cdn.jsdelivr.net",
        "unpkg.com",
        "cdnjs.cloudflare.com",
        "#8b5cf6",
        "#a855f7",
        "#6366f1",
    ):
        assert forbidden not in html.lower(), f"Forbidden external CDN or AI-slop token found: {forbidden}"

    assert f"v{__version__}" in html
    for tool in TOOLS:
        assert tool["name"] in html, f"MCP tool {tool['name']} missing from docs/index.html"

    from agent_motion_video.recipes import SHOT_RECIPES

    for recipe in SHOT_RECIPES:
        assert recipe.name in html, f"Recipe {recipe.name} missing from docs/index.html"
