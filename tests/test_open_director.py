"""Tests for v2.0 Open Director Base: zero-template defaults, hybrid timeline, RMS ducking, SFX, probe, clip-aware audit, and AMV3D rulers."""

from __future__ import annotations

import json
import math
import wave
from pathlib import Path

import numpy as np
import pytest
from playwright.sync_api import sync_playwright

from agent_motion_video.audit import audit_html_anti_slop, audit_html_layout_headless, audit_video_file
from agent_motion_video.authoring import validate_studio
from agent_motion_video.cli import main as cli_main
from agent_motion_video.renderer import detect_browser_executable
from agent_motion_video.stage import build_browser_launch_args, load_stage
from agent_motion_video.tutorial import compute_voice_duck_curve, soundtrack


def _write_tone_wav(path: Path, *, duration_sec: float = 2.0, freq: float = 440.0, amp: float = 0.25, sr: int = 48000, channels: int = 1, active_mask=None) -> None:
    n = int(round(duration_sec * sr))
    t = np.arange(n, dtype=np.float64) / sr
    sig = amp * np.sin(2.0 * math.pi * freq * t)
    if active_mask is not None:
        sig *= active_mask(t)
    pcm = np.clip(sig * 32767.0, -32767, 32767).astype("<i2")
    if channels == 2:
        pcm = np.repeat(pcm[:, None], 2, axis=1).reshape(-1)
    with wave.open(str(path), "wb") as wf:
        wf.setparams((channels, 2, sr, 0, "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())


def test_open_director_default_author_and_spec(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli_main(["spec"]) == 0
    spec = json.loads(capsys.readouterr().out)
    assert spec["profile"] == "open"
    assert spec["sync_mode"] == "timeline"
    assert {"palette_scene_catalog", "narrative_archetypes", "amvkit_v07_signatures"}.isdisjoint(spec)

    # Legacy opt-in spec still works when explicitly requested.
    assert cli_main(["spec", "--theme", "cinema", "--palette", "auto", "--topic", "PCB"]) == 0
    legacy = json.loads(capsys.readouterr().out)
    assert "amvkit_v07_signatures" in legacy

    proj = tmp_path / "open_film"
    assert cli_main(["author", "--dir", str(proj), "--title", "Open Test"]) == 0
    capsys.readouterr()

    files = {p.name for p in proj.iterdir()}
    assert files == {"manifest.json", "studio.html", "amv_3d.js", "shots.js"}
    manifest = json.loads((proj / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["profile"] == "open"
    assert manifest["sync_mode"] == "timeline"
    assert manifest["chrome"] == {"progress_bar": False, "footer": False}
    assert manifest["render"]["speed"] == pytest.approx(1.0)
    assert manifest["tts"]["rate"] == "+0%"
    assert manifest["tts"]["tighten_pauses"] is False
    assert manifest["tts"]["voice_eq"] is False
    assert manifest["bgm"]["outro_fade_sec"] == pytest.approx(0.0)
    html_text = (proj / "studio.html").read_text(encoding="utf-8")
    assert "amv_craft.js" not in html_text
    assert "amv_recipes.js" not in html_text


def test_hybrid_timeline_ducking_sfx_and_outro_no_fade(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    proj = tmp_path / "hybrid"
    assert cli_main(["author", "--dir", str(proj), "--title", "Hybrid Audio"]) == 0
    capsys.readouterr()

    # Speech active only in [0.5s, 1.5s] of a 3.0s recording.
    _write_tone_wav(
        proj / "voice_take.wav",
        duration_sec=3.0,
        freq=220.0,
        amp=0.30,
        active_mask=lambda t: ((t >= 0.5) & (t < 1.5)).astype(np.float64),
    )
    (proj / "voice_marks.json").write_text(
        json.dumps([["第一句", 0.5, 0.4], ["第二句", 1.1, 0.4]]), encoding="utf-8"
    )
    _write_tone_wav(proj / "bed.wav", duration_sec=6.0, freq=110.0, amp=0.25, channels=2)
    _write_tone_wav(proj / "boom.wav", duration_sec=0.3, freq=880.0, amp=0.35, channels=1)

    manifest = json.loads((proj / "manifest.json").read_text(encoding="utf-8"))
    manifest["fps"] = 30
    manifest["bgm"] = {
        "enabled": True,
        "file": "bed.wav",
        "gain": 0.8,
        "start_sec": 0.0,
        "vocal_pocket_eq": False,
        "outro_fade_sec": 0.0,
        "ducking": {"enabled": True, "depth_db": -12.0, "attack_ms": 10.0, "release_ms": 80.0},
    }
    manifest["audio"] = {"voice_gain": 0.0, "limiter": "none"}  # isolate BGM + SFX for exact RMS verification
    manifest["sfx"] = [
        {"file": "boom.wav", "scene": "opening", "at_sec": 0.1, "gain": 0.6, "pan": 1.0},
    ]
    manifest["scenes"] = [
        {"key": "opening", "duration_sec": 1.0},  # visual-only scene, zero clauses
        {
            "key": "spoken",
            "recording": {"file": "voice_take.wav", "marks": "voice_marks.json"},
            "clauses": [
                {"tts": "第一句", "sub": ""},  # spoken without subtitle
                {"tts": "第二句", "sub": "高亮 *重点*"},
            ],
        },
    ]
    m_path = proj / "manifest.json"
    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    validate_studio(manifest)

    # Pure unit check for duck curve
    sr = 48000
    t_arr = np.arange(sr * 2) / sr
    v_mono = ((t_arr >= 0.5) & (t_arr < 1.2)).astype(np.float32) * 0.25
    env = compute_voice_duck_curve(v_mono, depth_db=-12.0, attack_ms=10.0, release_ms=60.0)
    assert float(env[int(0.9 * sr)]) < 0.30
    assert float(env[int(0.1 * sr)]) > 0.98

    out_dir = proj / "listen"
    res = soundtrack(m_path, out_dir, tts_mode="edge")
    assert res["captions"] == 1  # empty sub omitted from SRT
    srt = (out_dir / "captions.srt").read_text(encoding="utf-8-sig")
    assert "高亮 重点" in srt and "第一句" not in srt and "*" not in srt

    with wave.open(str(out_dir / "mix.wav"), "rb") as wf:
        assert wf.getnchannels() == 2
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), "<i2").astype(np.float32) / 32767.0
        stereo = pcm.reshape(-1, 2)

    # 1) Custom SFX panned hard right (+1.0) in opening [0.15s..0.35s]:
    # Left channel must contain only the centered BGM bed (0.25 * 0.8 / sqrt(2) ~= 0.1414);
    # Right channel must contain BGM + full SFX (significantly louder than Left).
    sfx_win = stereo[int(0.15 * sr) : int(0.35 * sr)]
    rms_l = float(np.sqrt(np.mean(sfx_win[:, 0] ** 2)))
    rms_r = float(np.sqrt(np.mean(sfx_win[:, 1] ** 2)))
    assert abs(rms_l - (0.25 * 0.8 / math.sqrt(2.0))) < 0.005
    assert rms_r > rms_l * 1.35

    # 2) RMS sidechain ducking: speech window [1.7s..2.3s] quieter than gap [3.4s..3.8s]
    speech_bg = stereo[int(1.7 * sr) : int(2.3 * sr)]
    gap_bg = stereo[int(3.4 * sr) : int(3.8 * sr)]
    rms_speech = float(np.sqrt(np.mean(speech_bg ** 2)))
    rms_gap = float(np.sqrt(np.mean(gap_bg ** 2)))
    assert rms_speech < rms_gap * 0.45

    # 3) outro_fade_sec=0.0 keeps final 0.1s audible (no forced 1s fade)
    tail_win = stereo[-int(0.1 * sr) :]
    assert float(np.sqrt(np.mean(tail_win ** 2))) > 0.08


def test_sfx_only_without_bgm_and_timeline_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    proj = tmp_path / "sfx_only"
    assert cli_main(["author", "--dir", str(proj), "--title", "SFX Only"]) == 0
    capsys.readouterr()
    _write_tone_wav(proj / "click.wav", duration_sec=0.2, freq=600.0, amp=0.4, channels=1)

    m_path = proj / "manifest.json"
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    manifest["bgm"]["enabled"] = False
    manifest["sfx"] = [{"file": "click.wav", "scene": "intro", "at_sec": 0.2, "gain": 1.0}]
    manifest["scenes"] = [
        {"key": "intro", "duration_sec": 1.0},
        {"key": "body", "clauses": [{"tts": "", "sub": "纯字幕节拍", "duration_sec": 1.2}]},
    ]
    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    tl_out = proj / "timeline.json"
    assert cli_main(["timeline", "--manifest", str(m_path), "--out", str(tl_out)]) == 0
    tl = json.loads(capsys.readouterr().out)
    assert tl_out.is_file()
    assert tl["duration_sec"] == pytest.approx(2.2)
    assert [s["scene_key"] for s in tl["stages"]] == ["intro", "body"]

    st = soundtrack(m_path, proj / "listen", tts_mode="silent")
    assert "mix.wav" in st["files"]


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_amv3d_primitives_and_projection(tmp_path: Path) -> None:
    proj = tmp_path / "amv3d_test"
    cli_main(["author", "--dir", str(proj), "--title", "3D Ruler"])
    m_path = proj / "manifest.json"
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    manifest.update(width=320, height=180, scenes=[{"key": "geo", "duration_sec": 1.0}])
    m_path.write_text(json.dumps(manifest), encoding="utf-8")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=detect_browser_executable(), args=build_browser_launch_args()
        )
        page = browser.new_page(viewport={"width": 320, "height": 180}, offline=True)
        load_stage(page, proj / "studio.html", manifest, proj)
        res = page.evaluate("""() => {
          const { Mesh, camera, project, stage } = AMV3D;
          const m = new Mesh()
            .quad([-1, 0, -1], [2, 0, 0], [0, 0, 2], 0x22cc88, "paint")
            .box([0, 0.5, 0], [0.8, 0.4, 0.6], 0xf2b94b, "brass")
            .disc([0, 0.72, 0], 0.25, 0x38e8ff, "light", 1, { segments: 12 });
          const glCanvas = document.getElementById("gl-canvas");
          const draw = stage(glCanvas, { scene: m }, { alpha: true });
          const cam = camera([0, 1.2, 4], [0, 0.2, 0], { mm: 38 });
          draw(cam, { scene: {} }, { backgroundAlpha: 0 });
          const gl = glCanvas.getContext("webgl2");
          const px = new Uint8Array(4);
          gl.readPixels(160, 90, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
          const corner = new Uint8Array(4);
          gl.readPixels(2, 2, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, corner);
          const pCenter = project(cam, [0, 0.2, 0], 320, 180);
          const pBehind = project(cam, [0, 0, 10], 320, 180);
          draw.dispose();
          return {
            tris: m.indices.length / 3,
            finite: m.vertices.every(Number.isFinite),
            pxAlpha: px[3],
            cornerAlpha: corner[3],
            centerX: pCenter.x,
            centerY: pCenter.y,
            centerVis: pCenter.visible,
            behindVis: pBehind.visible,
          };
        }""")
        browser.close()

    assert res["tris"] == 2 + 12 + 12
    assert res["finite"] is True
    assert res["pxAlpha"] == 255 and res["cornerAlpha"] == 0
    assert res["centerVis"] is True and res["behindVis"] is False
    assert abs(res["centerX"] - 160) < 2 and abs(res["centerY"] - 90) < 2


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_probe_clip_aware_audit_advisories_and_single_scene_render(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    proj = tmp_path / "open_e2e"
    assert cli_main(["author", "--dir", str(proj), "--title", "Open E2E"]) == 0
    capsys.readouterr()

    m_path = proj / "manifest.json"
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    manifest.update(
        width=480,
        height=270,
        fps=15,
        scenes=[
            {"key": "opening", "duration_sec": 1.0},
            {
                "key": "clipped_scene",
                "duration_sec": 1.0,
                "audit": {"allow_hold": True},
                "clauses": [{"tts": "", "sub": "裁切测试", "duration_sec": 1.0}],
            },
            {
                "key": "hold_scene",
                "duration_sec": 1.0,
                "clauses": [{"tts": "", "sub": "", "duration_sec": 1.0}],
            },
        ],
    )
    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # Opening draws directly on #gl-canvas and checks timingMeta; clipped_scene clips offscreen text.
    (proj / "shots.js").write_text(
        """
        let draw3d = null;
        window.shots = {
          opening(frame) {
            const { glCanvas, ctx, width, height, t, timeSec, durationSec, cuts } = frame;
            if (!Number.isFinite(timeSec) || durationSec <= 0 || !Array.isArray(cuts)) {
              throw new Error("Missing timingMeta fields");
            }
            if (!draw3d) {
              const box = new AMV3D.Mesh().box([0, 0, 0], [1.2, 0.4, 0.9], 0xf2b94b, "brass");
              draw3d = AMV3D.stage(glCanvas, { box });
            }
            const cam = AMV3D.camera([Math.sin(t * 2) * 2.5, 1.2, 3.8], [0, 0, 0]);
            draw3d(cam, { box: { rotation: [0, t * 2, 0] } });
            const p = AMV3D.project(cam, [0, 0.35, 0], width, height);
            ctx.fillStyle = "#ffffff";
            ctx.font = "600 18px sans-serif";
            ctx.fillText("T=" + timeSec.toFixed(2), Math.max(12, p.x - 24), Math.max(24, p.y));
          },
          clipped_scene({ ctx }) {
            ctx.fillStyle = "#102030";
            ctx.fillRect(0, 0, 480, 270);
            ctx.save();
            ctx.beginPath();
            ctx.rect(40, 40, 200, 120);
            ctx.clip();
            ctx.fillStyle = "#fff";
            ctx.font = "20px sans-serif";
            ctx.fillText("CLIPPED_OFFSCREEN", -300, 90);
            ctx.restore();
          },
          hold_scene({ ctx }) {
            // Static hold — must be advisory (not fail) in open mode without --strict-motion.
            ctx.fillStyle = "#18181b";
            ctx.fillRect(0, 0, 480, 270);
            ctx.fillStyle = "#e4e4e7";
            ctx.font = "24px sans-serif";
            ctx.fillText("HOLD", 200, 120);
          },
        };
        """,
        encoding="utf-8",
    )

    # 1) HTML aesthetic check is advisory in open mode (strict_style=False)
    html_adv = audit_html_anti_slop(proj / "studio.html", strict_style=False)
    assert html_adv["passed"] is True

    # 2) Headless layout + motion audit passes (clipped text ignored, static hold is advisory)
    audit_res = audit_html_layout_headless(proj / "studio.html", m_path, check_motion=True)
    assert audit_res["passed"] is True, audit_res
    assert audit_res["layout_issues"] == []
    assert any(a["scene"] == "hold_scene" and a["kind"] == "low_motion_static_slide" for a in audit_res["advisories"])

    # 3) --strict-motion turns hold into hard failure
    strict_res = audit_html_layout_headless(proj / "studio.html", m_path, check_motion=True, strict_motion=True)
    assert strict_res["passed"] is False
    assert any(i["scene"] == "hold_scene" for i in strict_res["layout_issues"])

    # 4) amv probe by --frames and --scene produces stamped contact grid & PNGs
    probe_dir = tmp_path / "probes"
    grid_jpg = tmp_path / "probe_grid.jpg"
    assert (
        cli_main(
            [
                "probe",
                "--manifest",
                str(m_path),
                "--out",
                str(probe_dir),
                "--frames",
                "opening:0:0.1,opening:0:0.8",
                "--grid",
                str(grid_jpg),
            ]
        )
        == 0
    )
    p_info = json.loads(capsys.readouterr().out)
    assert p_info["passed"] is True and p_info["frame_count"] == 2
    assert grid_jpg.is_file() and len(list(probe_dir.glob("*.png"))) == 2

    assert (
        cli_main(
            [
                "probe",
                "--manifest",
                str(m_path),
                "--scene",
                "opening",
                "--samples",
                "3",
                "--at",
                "1.5",
                "--out",
                str(tmp_path / "probe_at.jpg"),
            ]
        )
        == 0
    )
    p2 = json.loads(capsys.readouterr().out)
    assert p2["passed"] is True and p2["frame_count"] == 4

    # 5) Single-scene fast render (`--scene opening`) exports exactly 1.0s
    scene_mp4 = tmp_path / "opening_only.mp4"
    assert (
        cli_main(
            [
                "render",
                "--manifest",
                str(m_path),
                "--scene",
                "opening",
                "--out",
                str(scene_mp4),
                "--tts-mode",
                "silent",
            ]
        )
        == 0
    )
    r_info = json.loads(capsys.readouterr().out)
    assert r_info["scene"] == "opening" and r_info["frames"] == 15
    v_audit = audit_video_file(scene_mp4, sample_count=2, expected_width=480, expected_height=270)
    assert v_audit["passed"] is True, v_audit
    assert abs(v_audit["duration_sec"] - 1.0) <= 0.15


@pytest.mark.skipif(not detect_browser_executable(), reason="Local Chromium/Edge unavailable")
def test_unclipped_offscreen_text_fails_and_optout_passes(tmp_path: Path) -> None:
    proj = tmp_path / "unclipped"
    cli_main(["author", "--dir", str(proj), "--title", "Clip Fail"])
    m_path = proj / "manifest.json"
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    manifest.update(width=320, height=180, scenes=[{"key": "s1", "duration_sec": 0.5}])
    m_path.write_text(json.dumps(manifest), encoding="utf-8")
    (proj / "shots.js").write_text(
        'window.shots = { s1({ctx}) { ctx.fillStyle="#fff"; ctx.font="20px sans-serif"; ctx.fillText("OUTSIDE", -200, 50); } };',
        encoding="utf-8",
    )
    bad = audit_html_layout_headless(proj / "studio.html", m_path)
    assert bad["passed"] is False
    assert any(i["kind"] == "canvas_text_out_of_frame" for i in bad["layout_issues"])

    manifest["scenes"][0]["audit"] = {"allow_offscreen_text": True}
    m_path.write_text(json.dumps(manifest), encoding="utf-8")
    ok = audit_html_layout_headless(proj / "studio.html", m_path)
    assert ok["passed"] is True
