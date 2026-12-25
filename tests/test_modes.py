import json
import wave
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from agent_motion_video.agent_spec import build_agent_authoring_spec
from agent_motion_video.authoring import scaffold_studio, validate_studio
from agent_motion_video.cli import main
from agent_motion_video.modes import ASSETS, MODE_GUIDES
from agent_motion_video.renderer import apply_quality, detect_browser_executable
from agent_motion_video.showcase import export_showcase
from agent_motion_video.stage import build_browser_launch_args


@pytest.mark.parametrize("mode", MODE_GUIDES)
@pytest.mark.parametrize("aspect", ["16:9", "9:16"])
def test_mode_studio(tmp_path, mode, aspect):
    scaffold_studio(tmp_path, "Test", aspect, mode=mode)
    m = json.loads((tmp_path / "manifest.json").read_text("utf8"))
    validate_studio(m)
    assert m["mode"] == mode
    assert m["sync_mode"] == MODE_GUIDES[mode]["sync_mode"]
    assert (m["width"] > m["height"]) == (aspect == "16:9")
    assert (tmp_path / "shots.js").read_text("utf8") == (ASSETS / f"{mode}.js").read_text("utf8")
    assert m == build_agent_authoring_spec(topic="Test", mode=mode, aspect=aspect)["example_manifest"]
    if mode == "explainer":
        assert m["tts"]["voice"].endswith("YunxiNeural")
        assert m["bgm"]["enabled"]
        assert len(m["scenes"]) == 2
    else:
        scene = m["scenes"][0]
        with wave.open(str(tmp_path / m["audio"]["voice_track"])) as wav:
            assert wav.getnframes() == wav.getframerate() * scene["duration_sec"]
            assert wav.getnchannels() == 2
        assert max(e["frame"] for e in scene["events"]) < scene["duration_sec"] * m["fps"]


def test_mode_cli_and_quality(tmp_path, capsys):
    assert main(["modes"]) == 0
    assert json.loads(capsys.readouterr().out) == MODE_GUIDES
    assert main(["author", "--mode", "cinematic", "--dir", str(tmp_path), "--title", "Test"]) == 0
    manifest = tmp_path / "manifest.json"
    m = json.loads(manifest.read_text("utf8"))
    assert m["width"] == 1920
    apply_quality(m, "fine")
    assert m["render"]["shutter_samples"] == 3 and m["render"]["scene_scale"] == 1.35
    apply_quality(m, "draft")
    assert m["render"]["shutter_samples"] == 1 and m["render"]["capture"] == "jpeg"
    assert json.loads(manifest.read_text("utf8"))["render"]["scene_scale"] == 1
    for k, v in [("shutter_samples", 1.2), ("scene_scale", 0)]:
        with pytest.raises(ValueError, match=k):
            validate_studio({**m, "render": {k: v}})
    with pytest.raises(ValueError, match="Unsupported mode"):
        scaffold_studio(tmp_path, "Test", "16:9", mode="unknown")


def test_mode_rollback_and_sources(tmp_path):
    (tmp_path / "score.wav").write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        scaffold_studio(tmp_path, "Test", "16:9", mode="animation")
    assert [p.name for p in tmp_path.iterdir()] == ["score.wav"]
    assert (tmp_path / "score.wav").read_bytes() == b"keep"
    example = Path(__file__).resolve().parents[1] / "examples" / "sector-07"
    assert (example / "shots.js").read_text("utf8") == (ASSETS / "cinematic.js").read_text("utf8")
    assert (example / "sound.js").read_text("utf8") == (ASSETS / "cinematic-sound.js").read_text("utf8")


@pytest.mark.skipif(not detect_browser_executable(), reason="No local browser")
def test_offline_modes_and_rotation(tmp_path):
    path = tmp_path / "showcase.html"
    export_showcase(path)
    with pytest.raises(FileExistsError):
        export_showcase(path)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=detect_browser_executable(), args=build_browser_launch_args()
        )
        page = browser.new_page(viewport={"width": 960, "height": 660}, offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(path.as_uri())

        # Sample the canvas itself after seeking. A compositor screenshot can still
        # contain the previous presentation on slow ANGLE or SwiftShader machines.
        def sample(second):
            return page.evaluate(
                """second => {
                play(false);
                seek(second);
                const surface = document.createElement("canvas");
                surface.width = 96;
                surface.height = 54;
                const g = surface.getContext("2d", {willReadFrequently: true});
                g.drawImage(document.querySelector("canvas"), 0, 0, 96, 54);
                const rgba = g.getImageData(0, 0, 96, 54).data;
                const luma = [];
                for (let i = 0; i < rgba.length; i += 4) {
                    luma.push((rgba[i] + 2 * rgba[i+1] + rgba[i+2]) >> 2);
                }
                return luma;
            }""",
                second,
            )

        def delta(a, b):
            return sum(abs(x - y) for x, y in zip(a, b, strict=True)) / len(a)

        for key in ["explainer", "animation", "cinematic"]:
            page.locator(f'[data-key="{key}"]').click()
            first = sample(1)
            assert not page.locator("#msg").inner_text(), key
            assert page.locator("canvas").is_visible()
            assert max(first) - min(first) > 30, f"{key} appears blank"
            other = sample(5.2)
            assert max(other) - min(other) > 30, f"{key} disappeared after seeking"
            assert delta(first, other) > 2, f"{key} failed to advance"
            assert delta(first, sample(1)) < 1, f"{key} failed to reproduce the opening pose"
        page.set_viewport_size({"width": 390, "height": 760})
        page.wait_for_function("canvas.width === 900 && canvas.height === 1600")
        portrait = sample(1)
        assert max(portrait) - min(portrait) > 30
        assert not page.locator("#msg").inner_text()
        assert not errors
        browser.close()


def test_fixed_cuts_and_cinema_validation():
    from agent_motion_video.modes import starter
    from agent_motion_video.renderer import plan_fixed_timeline

    plans, duration = plan_fixed_timeline([("intro", 1.2, ["a", "b"]), ("cut", 0.8, [])], 30)
    assert plans[1]["start_frame"] == 36
    assert plans[0]["cues"][0][1] == plans[0]["cues"][1][0]
    assert plans[1]["cues"][0][-1] == ""
    assert duration == 2
    m = starter("cinematic", "Film", 1920, 1080)
    for name in ("handheld", "haze", "flashlight", "wetness"):
        m["scenes"][0]["cinema"] = {name: 2.2}
        with pytest.raises(ValueError, match=name):
            validate_studio(m)
    m["scenes"][0]["cinema"] = {"flashlight": 0}
    validate_studio(m)
    m["scenes"][0]["events"] = [{"frame": 390}]
    with pytest.raises(ValueError, match="event frame"):
        validate_studio(m)


@pytest.mark.skipif(not detect_browser_executable(), reason="No local browser")
def test_cinematic_fixed_export(tmp_path):
    from agent_motion_video.renderer import render_project

    scaffold_studio(tmp_path, "Short", "16:9", mode="cinematic")
    path = tmp_path / "manifest.json"
    m = json.loads(path.read_text("utf8"))
    m.update(width=384, height=216)
    m["scenes"][0].update(duration_sec=0.4, events=[])
    path.write_text(json.dumps(m))
    result = render_project(path, tmp_path / "clip.mp4", quality="draft")
    assert (result["frames"], result["tts_mode"], result["capture"]) == (12, "external", "jpeg")
    assert result["duration_sec"] == pytest.approx(0.4, abs=0.04)
    assert (tmp_path / "clip.mp4").stat().st_size > 4096
    assert json.loads(path.read_text()) == m
