import io
import json
import wave

import pytest
from playwright.sync_api import sync_playwright

from agent_motion_video.agent_spec import build_agent_authoring_spec
from agent_motion_video.audit import cinema_notes
from agent_motion_video.authoring import scaffold_studio, validate_studio
from agent_motion_video.cli import main
from agent_motion_video.ocean import export_ocean
from agent_motion_video.renderer import detect_browser_executable
from agent_motion_video.stage import build_browser_launch_args, load_stage, project_assets


def test_blank_film_and_local_inputs(tmp_path, capsys):
    assert main(["spec", "--blank", "--topic", "Orbital"]) == 0
    brief = json.loads(capsys.readouterr().out)
    assert brief["topic"] == "Orbital" and "--blank" in brief["create"]
    assert {"example_manifest", "video_modes", "reference", "palette"}.isdisjoint(brief)
    folder = tmp_path / "film"
    scaffold_studio(folder, "Orbital", "16:9", blank=True)
    m = json.loads((folder / "manifest.json").read_text("utf8"))
    assert "mode" not in m and "tts" not in m
    assert m["sync_mode"] == "fixed" and m["scenes"] == [] and not m["bgm"]["enabled"]
    assert "--blank" in build_agent_authoring_spec(mode="cinematic")["creative_tools"]["blank"]
    m.update(mode="cinematic", scenes=[{"key": "orbit", "duration_sec": 3, "cinema": {"haze": [1, 9, 5]}}])
    validate_studio(m)
    assert (folder / "amv_3d.js").is_file() and not (folder / "score.wav").exists()
    with pytest.raises(ValueError):
        scaffold_studio(folder, "Conflict", "16:9", blank=True, mode="cinematic")
    (tmp_path / "private.obj").write_text("private")
    for path in ("../private.obj", "missing", str(tmp_path / "private.obj"), 1):
        with pytest.raises(ValueError):
            list(project_assets(folder, {"studio_assets": {"mesh": path}}))


def test_custom_model_without_example(tmp_path):
    scaffold_studio(tmp_path, "Orbital", "16:9", blank=True)
    m = json.loads((tmp_path / "manifest.json").read_text("utf8"))
    m.update(
        width=320,
        height=180,
        studio_assets={"ship": "ship.obj", "custom": "raw.dat"},
        scenes=[{"key": "orbit", "duration_sec": 4}],
    )
    validate_studio(m)
    (tmp_path / "ship.obj").write_text("v -1 0 0\nv 0 1 0\nv 1 0 0\nv 0 -1 0\nf -1 -2 -3 -4")
    (tmp_path / "raw.dat").write_bytes(bytes([0, 255]))
    (tmp_path / "shots.js").write_text("window.prepareStudio=()=>window.ship=amvAssets.get('ship').text();")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=detect_browser_executable(), args=build_browser_launch_args()
        )
        page = browser.new_page(offline=True)
        load_stage(page, tmp_path / "studio.html", m, tmp_path)
        data = page.evaluate("""() => {
          const {Mesh,camera,stage,spring,chain,follow}=AMV3D;
          const mesh=new Mesh().obj(ship,{material:[.21,.37,.2],color:0xee7022});
          const cv=document.createElement("canvas");cv.width=160;cv.height=90;
          const draw=stage(cv,{custom:mesh});
          const lens=camera([0,0,4],[0,0,0]);
          const frame=t=>{
            draw(lens,{custom:{rotation:[0,t,0]}});
            const gl=cv.getContext('webgl2'),pixel=new Uint8Array(4);
            gl.readPixels(80,45,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
            return [...pixel];
          };
          const first=frame(.15),next=frame(1.1),again=frame(.15);
          draw.dispose();
          let bad=0;
          for(const text of ['f 0 2 3','v NaN 5 5','f 1 2','f /1 2 3']){
            try{new Mesh().obj(text)}catch(e){bad++}
          }
          const links=chain(s=>[s,0,0],2,3,.3,.1);
          return [mesh.indices.length,mesh.vertices.every(Number.isFinite),bad,links.at(-1)[0],
            spring(0),spring(3),follow(t=>[t],2)[0],amvAssets.get('custom').bytes[1],first,next,again]
        }""")
        browser.close()
    assert data[:3] == [6, True, 4]
    assert data[3:6] == pytest.approx([1.1, 0, 1])
    assert 1 < data[6] < 2 and data[7] == 255
    assert data[8] == data[10] and data[8][0] > data[8][2] and data[8] != data[9]


def test_advisory_does_not_reject_intentional_hold(tmp_path, capsys):
    info = cinema_notes("flash", [(0, [0] * 20), (0.5, [255] * 20), (1, [253] * 20)])
    assert {"near_black", "large_change", "near_white"} <= {note["hint"] for note in info["notes"]}
    scaffold_studio(tmp_path, "Hold", "16:9", blank=True)
    file = tmp_path / "manifest.json"
    manifest = json.loads(file.read_text("utf8"))
    manifest.update(width=320, height=180, scenes=[{"key": "hold", "duration_sec": 2}])
    file.write_text(json.dumps(manifest))
    (tmp_path / "shots.js").write_text(
        "window.shots={hold({ctx}){ctx.fillStyle='black';ctx.fillRect(0,0,320,180)}}"
    )
    assert main(["audit", "--manifest", str(file), "--check-cinema"]) == 0
    report = json.loads(capsys.readouterr().out)
    notes = report["layout_audit"]["cinema_advisory"][0]["notes"]
    assert report["passed"] and any(n["hint"] == "possible_hold" for n in notes)


def test_ocean_source_and_offline_viewer(tmp_path):
    scaffold_studio(tmp_path, "Soundings", "16:9", example="ocean")
    m = json.loads((tmp_path / "manifest.json").read_text("utf8"))
    validate_studio(m)
    with wave.open(io.BytesIO((tmp_path / "score.wav").read_bytes())) as audio:
        assert audio.getnchannels() == 2
        assert audio.getnframes() / audio.getframerate() == sum(s["duration_sec"] for s in m["scenes"])
    html = tmp_path / "soundings.html"
    export_ocean(html)
    with pytest.raises(FileExistsError):
        export_ocean(html)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=detect_browser_executable(), args=build_browser_launch_args()
        )
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        # Small render target for software GL on CI.
        page.set_content(
            html.read_text("utf8").replace('width="1600" height="900"', 'width="320" height="180"')
        )
        assert not errors
        assert page.evaluate("""() => {
          const snaps = [7,10,7].map(t=>{
            const input=document.querySelector("input");
            input.value=t;input.oninput();
            return document.querySelector("canvas").toDataURL()
          });
          return snaps[0]!==snaps[1] && snaps[0]===snaps[2]
        }""")
        assert not errors
        browser.close()
