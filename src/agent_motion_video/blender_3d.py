"""Optional Blender automated 3D studio render bridge (`amv render-3d`).

Provides zero-manual-tuning dark-room 3-point lighting, PCB ENIG/matte solder-mask material
enhancement, and shallow-DoF camera rigs (`turntable`, `macro_sweep`, `top_tilt`) exporting
frame-accurate 1080p MP4 clips ready to drop into `manifest.json` `scene.video`.

When Blender is not installed, reports a clean installation hint or falls back gracefully to
built-in headless `AMV3D` WebGL2 rendering when `fallback_webgl=True`.
"""

from __future__ import annotations

import glob
import json
import math
import os
import platform
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg

SUPPORTED_3D_FORMATS = (".glb", ".gltf", ".obj", ".stl", ".step", ".stp")
SUPPORTED_CAMERA_PRESETS = ("turntable", "macro_sweep", "top_tilt")
SUPPORTED_MATERIAL_PRESETS = ("pcb_dark_gold", "brushed_metal", "matte_product", "preserve")
SUPPORTED_RENDER_ENGINES = ("cycles", "eevee")


@dataclass(frozen=True)
class BlenderProbeResult:
    """Snapshot of local Blender installation readiness."""

    available: bool
    executable: str | None = None
    version: str | None = None
    install_hint: str = ""

    def to_dict(self) -> dict:
        return {
            "available": self.available,
            "executable": self.executable,
            "version": self.version,
            "install_hint": self.install_hint,
        }


def _default_install_hint() -> str:
    sys_name = platform.system()
    if sys_name == "Windows":
        return "winget install BlenderFoundation.Blender (or https://www.blender.org/download/)"
    if sys_name == "Darwin":
        return "brew install --cask blender (or https://www.blender.org/download/)"
    return "apt/dnf install blender or download from https://www.blender.org/download/"


def detect_blender(explicit_exe: str | None = None) -> BlenderProbeResult:
    """Locate a local Blender binary and probe its version without raising."""
    candidates: list[str] = []
    if explicit_exe:
        candidates.append(explicit_exe)
    env_exe = os.environ.get("AMV_BLENDER_EXE", "").strip()
    if env_exe:
        candidates.append(env_exe)
    which_exe = shutil.which("blender")
    if which_exe:
        candidates.append(which_exe)

    sys_name = platform.system()
    if sys_name == "Windows":
        candidates.extend(sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe"), reverse=True))
    elif sys_name == "Darwin":
        candidates.append("/Applications/Blender.app/Contents/MacOS/Blender")
    else:
        candidates.extend(["/usr/bin/blender", "/usr/local/bin/blender"])

    exe = next((p for p in candidates if p and Path(p).is_file()), None)
    if not exe:
        return BlenderProbeResult(available=False, install_hint=_default_install_hint())

    version: str | None = None
    try:
        proc = subprocess.run(
            [exe, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5.0,
            check=False,
        )
        first = (proc.stdout or "").splitlines()
        if first:
            version = first[0].strip()
    except (OSError, subprocess.TimeoutExpired):
        version = None
    return BlenderProbeResult(available=True, executable=str(Path(exe).resolve()), version=version)


def generate_studio_bpy_script(
    model_path: Path,
    frames_dir: Path,
    *,
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    duration_sec: float = 5.0,
    camera: str = "turntable",
    material: str = "pcb_dark_gold",
    engine: str = "cycles",
    samples: int = 48,
    dof_fstop: float = 2.8,
) -> str:
    """Generate a self-contained Blender Python (`bpy`) studio rendering script."""
    if camera not in SUPPORTED_CAMERA_PRESETS:
        raise ValueError(f"Unsupported camera preset '{camera}' (expected {SUPPORTED_CAMERA_PRESETS}).")
    if material not in SUPPORTED_MATERIAL_PRESETS:
        raise ValueError(f"Unsupported material preset '{material}' (expected {SUPPORTED_MATERIAL_PRESETS}).")
    if engine not in SUPPORTED_RENDER_ENGINES:
        raise ValueError(f"Unsupported render engine '{engine}' (expected {SUPPORTED_RENDER_ENGINES}).")
    if duration_sec <= 0 or fps <= 0:
        raise ValueError("duration_sec and fps must be positive.")

    n_frames = max(1, int(round(duration_sec * fps)))
    model_posix = Path(model_path).resolve().as_posix()
    frames_prefix = (Path(frames_dir).resolve() / "frame_").as_posix()

    return f'''"""Auto-generated Blender studio render script from `agent-motion-video` (`amv render-3d`)."""
import math
import os
import bpy
from mathutils import Vector

MODEL_PATH = {json.dumps(model_posix)}
FRAMES_PREFIX = {json.dumps(frames_prefix)}
WIDTH = {int(width)}
HEIGHT = {int(height)}
FPS = {int(fps)}
N_FRAMES = {n_frames}
CAMERA_PRESET = {json.dumps(camera)}
MATERIAL_PRESET = {json.dumps(material)}
ENGINE = {json.dumps(engine)}
SAMPLES = {int(samples)}
DOF_FSTOP = {float(dof_fstop)}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def import_model(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(filepath=path)
        else:
            bpy.ops.import_scene.obj(filepath=path)
    elif ext == ".stl":
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=path)
        else:
            bpy.ops.import_mesh.stl(filepath=path)
    else:
        raise RuntimeError(f"Unsupported direct Blender import format: {{ext}}")


def normalize_meshes(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in objs:
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    center = (mins + maxs) * 0.5
    diag = max(1e-5, (maxs - mins).length)
    scale = 2.0 / diag

    pivot = bpy.data.objects.new("AMV_Pivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    for obj in objs:
        if obj.parent is None:
            obj.parent = pivot
    pivot.location = (-center.x * scale, -center.y * scale, -mins.z * scale)
    pivot.scale = (scale, scale, scale)
    bpy.context.view_layer.update()
    return pivot


def enhance_materials(objs):
    if MATERIAL_PRESET == "preserve":
        return
    for obj in objs:
        if not obj.data.materials:
            mat = bpy.data.materials.new(name=f"AMV_{{MATERIAL_PRESET}}")
            mat.use_nodes = True
            obj.data.materials.append(mat)
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            name_l = mat.name.lower()
            if MATERIAL_PRESET == "pcb_dark_gold":
                if any(k in name_l for k in ("gold", "pad", "pin", "copper", "metal", "enig", "contact")):
                    bsdf.inputs["Base Color"].default_value = (0.94, 0.74, 0.30, 1.0)
                    bsdf.inputs["Metallic"].default_value = 0.96
                    bsdf.inputs["Roughness"].default_value = 0.22
                elif any(k in name_l for k in ("solder", "mask", "board", "pcb", "fr4")):
                    bsdf.inputs["Base Color"].default_value = (0.04, 0.09, 0.08, 1.0)
                    bsdf.inputs["Metallic"].default_value = 0.08
                    bsdf.inputs["Roughness"].default_value = 0.40
                else:
                    bsdf.inputs["Roughness"].default_value = min(0.42, float(bsdf.inputs["Roughness"].default_value))
            elif MATERIAL_PRESET == "brushed_metal":
                bsdf.inputs["Metallic"].default_value = 0.92
                bsdf.inputs["Roughness"].default_value = 0.28
            elif MATERIAL_PRESET == "matte_product":
                bsdf.inputs["Metallic"].default_value = 0.05
                bsdf.inputs["Roughness"].default_value = 0.56


def add_area_light(name, location, energy, color, size, target):
    data = bpy.data.lights.new(name=name, type="AREA")
    data.energy = energy
    data.color = color
    data.size = size
    obj = bpy.data.objects.new(name=name, object_data=data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    track = obj.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    return obj


def setup_studio(scene):
    world = bpy.data.worlds.new("AMV_DarkStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.014, 0.020, 0.030, 1.0)
        bg.inputs["Strength"].default_value = 0.65

    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "AMV_StudioFloor"
    fmat = bpy.data.materials.new("AMV_FloorMat")
    fmat.use_nodes = True
    fbsdf = next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    fbsdf.inputs["Base Color"].default_value = (0.025, 0.030, 0.040, 1.0)
    fbsdf.inputs["Metallic"].default_value = 0.15
    fbsdf.inputs["Roughness"].default_value = 0.34
    floor.data.materials.append(fmat)

    target = bpy.data.objects.new("AMV_Target", None)
    bpy.context.scene.collection.objects.link(target)
    target.location = (0.0, 0.0, 0.22)

    add_area_light("AMV_Key", (2.6, -2.2, 2.8), 160.0, (1.0, 0.96, 0.90), 2.4, target)
    add_area_light("AMV_Rim", (-2.8, 2.4, 2.2), 140.0, (0.55, 0.82, 1.0), 2.0, target)
    add_area_light("AMV_Fill", (-2.2, -2.6, 1.2), 55.0, (0.82, 0.90, 1.0), 3.2, target)
    return target


def setup_camera(scene, target):
    cam_data = bpy.data.cameras.new("AMV_Camera")
    cam_data.lens = 52.0 if CAMERA_PRESET == "turntable" else 78.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = target
    cam_data.dof.aperture_fstop = DOF_FSTOP
    cam = bpy.data.objects.new("AMV_Camera", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    track = cam.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    scene.camera = cam

    for f in range(1, N_FRAMES + 1):
        u = (f - 1) / max(1, N_FRAMES - 1)
        if CAMERA_PRESET == "turntable":
            ang = u * math.tau
            dist = 2.65
            z = 1.15
        elif CAMERA_PRESET == "macro_sweep":
            ang = -0.85 + u * 1.45
            dist = 1.95 - 0.35 * math.sin(u * math.pi)
            z = 0.58 + 0.18 * math.sin(u * math.pi)
        else:  # top_tilt
            ang = -0.45 + u * 0.70
            pitch = math.radians(78.0 - u * 52.0)
            dist = 2.75 * math.cos(pitch)
            z = 0.22 + 2.75 * math.sin(pitch)
        cam.location = (math.cos(ang) * dist, math.sin(ang) * dist, z)
        cam.keyframe_insert(data_path="location", frame=f)


def configure_render(scene):
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = N_FRAMES
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = FRAMES_PREFIX
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"

    if ENGINE == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = SAMPLES
        scene.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.get_devices()
            if any(d.type != "CPU" for d in prefs.devices):
                scene.cycles.device = "GPU"
            else:
                scene.cycles.device = "CPU"
        except Exception:
            scene.cycles.device = "CPU"
    else:
        available = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available else "BLENDER_EEVEE"


def main():
    scene = reset_scene()
    import_model(MODEL_PATH)
    meshes = [o for o in scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No mesh geometry found in {{MODEL_PATH}}")
    normalize_meshes(meshes)
    enhance_materials(meshes)
    target = setup_studio(scene)
    setup_camera(scene, target)
    configure_render(scene)
    os.makedirs(os.path.dirname(FRAMES_PREFIX), exist_ok=True)
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
'''


def _try_convert_step_to_stl(step_path: Path, stl_out: Path) -> bool:
    """Best-effort STEP/STP tessellation using optional cadquery/OCP if installed."""
    try:
        import cadquery as cq  # type: ignore[import-not-found]

        result = cq.importers.importStep(str(step_path))
        cq.exporters.export(result, str(stl_out))
        return stl_out.is_file() and stl_out.stat().st_size > 0
    except Exception:
        return False


def _parse_mtl_materials(mtl_path: Path) -> dict[str, dict]:
    """Parse Wavefront `.mtl` diffuse/specular values into AMV3D material entries."""
    if not mtl_path.is_file():
        return {}
    out: dict[str, dict] = {}
    cur: str | None = None
    kd_map: dict[str, tuple[float, float, float]] = {}
    ks_map: dict[str, float] = {}
    for raw_line in mtl_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        cmd = parts[0]
        if cmd == "newmtl" and len(parts) >= 2:
            cur = parts[1]
        elif cur and cmd == "Kd" and len(parts) >= 4:
            try:
                kd_map[cur] = (
                    max(0.0, min(1.0, float(parts[1]))),
                    max(0.0, min(1.0, float(parts[2]))),
                    max(0.0, min(1.0, float(parts[3]))),
                )
            except ValueError:
                pass
        elif cur and cmd == "Ks" and len(parts) >= 4:
            try:
                ks_map[cur] = (float(parts[1]) + float(parts[2]) + float(parts[3])) / 3.0
            except ValueError:
                pass
    for name, (r, g, b) in kd_map.items():
        ri, gi, bi = int(round(r * 255)), int(round(g * 255)), int(round(b * 255))
        hex_col = (ri << 16) | (gi << 8) | bi
        ks = ks_map.get(name, 0.15)
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
        # Gold/silver metallic pads & connectors vs matte IC bodies / solder mask
        is_warm_metal = r > 0.65 and g > 0.45 and b < 0.35
        is_silver = lum > 0.62 and max(abs(r - g), abs(g - b)) < 0.10
        if is_warm_metal or (is_silver and ks > 0.28):
            mat = [0.22, 0.85, 0.0]
        elif lum < 0.16:
            mat = [0.46, 0.08, 0.0]
        else:
            mat = [0.38, 0.18 if ks > 0.3 else 0.06, 0.0]
        out[name] = {"color": hex_col, "material": mat}
    return out


def _prepare_webgl_obj_and_mtl(model_path: Path, dst_obj: Path, target_span: float = 2.8) -> dict[str, dict]:
    """Center, normalize to unit framing, flip Z-up PCBs flat onto XZ (Y-up), and parse sibling MTL."""
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    mtl_name: str | None = None
    with model_path.open("r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if line.startswith("v "):
                parts = line.split()
                if len(parts) >= 4:
                    vx, vy, vz = float(parts[1]), float(parts[2]), float(parts[3])
                    if vx < min_x:
                        min_x = vx
                    if vx > max_x:
                        max_x = vx
                    if vy < min_y:
                        min_y = vy
                    if vy > max_y:
                        max_y = vy
                    if vz < min_z:
                        min_z = vz
                    if vz > max_z:
                        max_z = vz
            elif line.startswith("mtllib ") and mtl_name is None:
                mtl_name = line[7:].strip()

    if not math.isfinite(min_x):
        dst_obj.write_bytes(model_path.read_bytes())
        return {}

    dx, dy, dz = max(1e-6, max_x - min_x), max(1e-6, max_y - min_y), max(1e-6, max_z - min_z)
    cx, cy, cz = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y), 0.5 * (min_z + max_z)
    span = max(dx, dy, dz)
    scale = target_span / span
    z_up_flat = dz < 0.6 * max(dx, dy)

    with (
        model_path.open("r", encoding="utf-8", errors="ignore") as fin,
        dst_obj.open("w", encoding="utf-8") as fout,
    ):
        for line in fin:
            if line.startswith("v "):
                parts = line.split()
                if len(parts) >= 4:
                    vx, vy, vz = float(parts[1]), float(parts[2]), float(parts[3])
                    if z_up_flat:
                        nx, ny, nz = (vx - cx) * scale, (vz - min_z) * scale, -(vy - cy) * scale
                    else:
                        nx, ny, nz = (vx - cx) * scale, (vy - cy) * scale, (vz - cz) * scale
                    fout.write(f"v {nx:.5f} {ny:.5f} {nz:.5f}\n")
                    continue
            elif line.startswith("vn "):
                parts = line.split()
                if len(parts) >= 4:
                    vx, vy, vz = float(parts[1]), float(parts[2]), float(parts[3])
                    if z_up_flat:
                        fout.write(f"vn {vx:.5f} {vz:.5f} {-vy:.5f}\n")
                    else:
                        fout.write(line)
                    continue
            elif line.startswith("mtllib "):
                continue
            fout.write(line)

    candidates: list[Path] = []
    if mtl_name:
        candidates.append(model_path.parent / mtl_name)
    candidates.append(model_path.with_suffix(".mtl"))
    for mp in candidates:
        if mp.is_file():
            return _parse_mtl_materials(mp)
    return {}


def _render_webgl_fallback(
    model_path: Path,
    out_mp4: Path,
    *,
    width: int,
    height: int,
    fps: int,
    duration_sec: float,
    camera: str,
) -> dict:
    """Zero-Blender WebGL2 studio turntable fallback built on existing AMV3D engine."""
    from .authoring import scaffold_studio
    from .renderer import render_project

    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    is_obj = model_path.suffix.lower() == ".obj"

    with tempfile.TemporaryDirectory(prefix="amv_3d_webgl_") as tmp_dir:
        proj = Path(tmp_dir) / "studio3d"
        scaffold_studio(proj, model_path.stem, "16:9" if width >= height else "9:16", blank=True)
        studio_assets: dict[str, str] = {}
        mtl_materials: dict[str, dict] = {}
        if is_obj:
            dst = proj / "model.obj"
            mtl_materials = _prepare_webgl_obj_and_mtl(model_path, dst, target_span=2.8)
            studio_assets["model"] = "model.obj"

        manifest_path = proj / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest.update(
            width=width,
            height=height,
            fps=fps,
            studio_assets=studio_assets,
            scenes=[{"key": "studio_hero", "duration_sec": duration_sec}],
        )
        manifest["render"].update(capture="png", speed=1.0, crf=16)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        cam_expr = (
            "const ang = t * Math.PI * 2; const eye = [Math.cos(ang)*3.55, 1.95, Math.sin(ang)*3.55];"
            if camera == "turntable"
            else "const ang = -0.85 + t * 1.45; const eye = [Math.cos(ang)*2.65, 1.05 + 0.40*Math.sin(t*Math.PI), Math.sin(ang)*2.65];"
            if camera == "macro_sweep"
            else "const ang = -0.45 + t * 0.7; const pitch = (76 - t*48)*Math.PI/180; const d = 3.85; const eye = [Math.cos(ang)*Math.cos(pitch)*d, Math.sin(pitch)*d, Math.sin(ang)*Math.cos(pitch)*d];"
        )
        mat_json = json.dumps(mtl_materials)
        shots_js = f"""
const MATERIALS_MAP = {mat_json};
let drawScene;
window.prepareStudio = m => {{
  const mesh = new AMV3D.Mesh();
  const asset = window.amvAssets && window.amvAssets.get("model");
  if (asset) {{
    mesh.obj(asset.text(), {{ material: [.42, .10, 0], color: 0x164a38, materials: MATERIALS_MAP }});
  }} else {{
    // Stylized dark-solder-mask + gold ring PCB studio stand-in when Blender is unavailable.
    mesh.ring([0, -0.05, 0], [0, 1, 0], 1.18, 0.14, 0x0e2a24, "rubber");
    mesh.ring([0, 0.08, 0], [0, 1, 0], 0.92, 0.06, 0xe6be6a, "brass");
    mesh.sphere([0, 0.22, 0], 0.36, 0x162230, "steel");
    mesh.ring([0, 0.22, 0], [0.2, 1, 0.1], 0.56, 0.035, 0x58d8ff, "brass");
  }}
  const surface = document.createElement("canvas");
  surface.width = m.width;
  surface.height = m.height;
  const render = AMV3D.stage(surface, {{ hero: mesh }});
  drawScene = (ctx, t) => {{
    {cam_expr}
    const lens = AMV3D.camera(eye, [0, 0.08, 0], {{ mm: 45 }});
    render(lens, {{ hero: {{ rotation: [0, 0, 0] }} }}, {{
      key: [0.58, 0.78, 0.50],
      flux: [2.4, 2.25, 2.05],
      sky: [0.24, 0.34, 0.46],
      ground: [0.06, 0.07, 0.09],
      haze: [0.04, 0.055, 0.085],
      background: [0.025, 0.035, 0.058],
      exposure: 1.35,
    }});
    ctx.drawImage(surface, 0, 0);
  }};
}};
window.shots = {{ studio_hero({{ ctx, t }}) {{ drawScene(ctx, t); }} }};
"""
        (proj / "shots.js").write_text(shots_js, encoding="utf-8")
        res = render_project(manifest_path, out_mp4, tts_mode="silent", no_bgm=True, capture="png")
    return {
        "status": "webgl_fallback",
        "model": str(model_path),
        "output": str(out_mp4),
        "camera": camera,
        "width": width,
        "height": height,
        "fps": fps,
        "duration_sec": res["duration_sec"],
        "frames": res["frames"],
        "manifest_snippet": {"video": {"file": out_mp4.name, "fit": "cover", "speed": 1.0, "audio_gain": 0.0}},
    }


def render_3d_studio(
    model_path: Path,
    out_mp4: Path,
    *,
    camera: str = "turntable",
    duration_sec: float = 5.0,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
    material: str = "pcb_dark_gold",
    engine: str = "cycles",
    samples: int = 48,
    dof_fstop: float = 2.8,
    script_out: Path | None = None,
    blender_exe: str | None = None,
    dry_run: bool = False,
    fallback_webgl: bool = False,
    ffmpeg_exe: str | None = None,
) -> dict:
    """Render a 3D model into a cinema-grade MP4 clip via Blender (or optional WebGL2 fallback)."""
    model_path = Path(model_path).resolve()
    out_mp4 = Path(out_mp4).resolve()
    if not dry_run and not model_path.is_file():
        raise FileNotFoundError(f"3D model not found: {model_path}")
    ext = model_path.suffix.lower()
    if ext not in SUPPORTED_3D_FORMATS:
        raise ValueError(f"Unsupported 3D format '{ext}' (expected one of {SUPPORTED_3D_FORMATS}).")

    probe = detect_blender(blender_exe)
    frames_preview = Path(tempfile.gettempdir()) / "amv_3d_frames"
    script_text = generate_studio_bpy_script(
        model_path,
        frames_preview,
        width=width,
        height=height,
        fps=fps,
        duration_sec=duration_sec,
        camera=camera,
        material=material,
        engine=engine,
        samples=samples,
        dof_fstop=dof_fstop,
    )
    if script_out is not None:
        so = Path(script_out).resolve()
        so.parent.mkdir(parents=True, exist_ok=True)
        so.write_text(script_text, encoding="utf-8")

    manifest_snippet = {
        "video": {
            "file": out_mp4.name,
            "fit": "cover",
            "speed": 1.0,
            "audio_gain": 0.0,
        }
    }

    if dry_run:
        return {
            "status": "dry_run",
            "blender_available": probe.available,
            "blender": probe.to_dict(),
            "model": str(model_path),
            "output": str(out_mp4),
            "camera": camera,
            "material": material,
            "engine": engine,
            "samples": samples,
            "width": width,
            "height": height,
            "fps": fps,
            "duration_sec": duration_sec,
            "frames": max(1, int(round(duration_sec * fps))),
            "script_out": str(Path(script_out).resolve()) if script_out else None,
            "manifest_snippet": manifest_snippet,
        }

    if not probe.available:
        if fallback_webgl:
            return _render_webgl_fallback(
                model_path,
                out_mp4,
                width=width,
                height=height,
                fps=fps,
                duration_sec=duration_sec,
                camera=camera,
            )
        return {
            "status": "blender_missing",
            "available": False,
            "model": str(model_path),
            "install_hint": probe.install_hint,
            "fallback_hint": "Re-run with --fallback-webgl for a zero-Blender AMV3D WebGL2 preview clip.",
            "script_out": str(Path(script_out).resolve()) if script_out else None,
            "manifest_snippet": manifest_snippet,
        }

    exe = ffmpeg_exe or imageio_ffmpeg.get_ffmpeg_exe()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="amv_blender_") as tmp_dir:
        tmp = Path(tmp_dir)
        actual_model = model_path
        if ext in (".step", ".stp"):
            conv_stl = tmp / f"{model_path.stem}.stl"
            if not _try_convert_step_to_stl(model_path, conv_stl):
                return {
                    "status": "step_converter_missing",
                    "model": str(model_path),
                    "hint": "Export .glb/.obj/.stl from CAD/KiCad/EasyEDA, or install `cadquery` for automatic STEP tessellation.",
                }
            actual_model = conv_stl

        frames_dir = tmp / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        run_script = tmp / "studio_render.py"
        run_script.write_text(
            generate_studio_bpy_script(
                actual_model,
                frames_dir,
                width=width,
                height=height,
                fps=fps,
                duration_sec=duration_sec,
                camera=camera,
                material=material,
                engine=engine,
                samples=samples,
                dof_fstop=dof_fstop,
            ),
            encoding="utf-8",
        )
        subprocess.run(
            [
                probe.executable or "blender",
                "--background",
                "--factory-startup",
                "--python",
                str(run_script),
            ],
            check=True,
        )
        subprocess.run(
            [
                exe,
                "-v",
                "error",
                "-y",
                "-framerate",
                str(fps),
                "-start_number",
                "1",
                "-i",
                str(frames_dir / "frame_%04d.png"),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "16",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(out_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )

    return {
        "status": "ok",
        "blender": probe.to_dict(),
        "model": str(model_path),
        "output": str(out_mp4),
        "camera": camera,
        "material": material,
        "engine": engine,
        "width": width,
        "height": height,
        "fps": fps,
        "duration_sec": duration_sec,
        "frames": max(1, int(round(duration_sec * fps))),
        "manifest_snippet": manifest_snippet,
    }
