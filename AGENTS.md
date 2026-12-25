# Directing with `agent-motion-video`

Start from the subject and the viewer's feeling — not a fixed act count, voice, palette, or box layout. Pick the lightest profile that fits the film.

## Pick a Mode

| Goal | Command | Default Stage |
| --- | --- | --- |
| Product launch, promo, real-footage + 3D showcase | `amv author --profile launch --dir film --title "Title"` | 100% full-bleed viewport, cinema captions, optional transitions & `scene.video` |
| Step-by-step diagram/code lesson | `amv author --profile tutorial --dir lesson --title "Title"` | Word-timed captions, source zoom/mark, music automation |
| Original fiction, shader art, or custom 3D | `amv author --blank` or `--mode explainer\|animation\|cinematic` | Unconstrained Canvas/WebGL2 + `AMV3D` |
| Edit live clips / reverse reference / 3D studio clip | `amv footage`, `amv reverse`, `amv render-3d` | Reusable media primitives feeding `manifest.json` |

Mix freely: any scene may override `window.shots[scene_key]` with bespoke Canvas 2D, WebGL2 shaders, `window.AMVRecipes` (16 recipes), or `window.AMVLaunch` operators.

## Native Real Video Track (`scene.video`)

Attach a project-local `.mp4`, `.webm`, or `.mov` to any scene. FFmpeg composites the crisp real video underneath a transparent Canvas/SVG overlay (callouts, red rings, HUD badges, subtitles) while keeping narration timing locked.

```json
"video": {
  "file": "clips/screen_60fps.mp4",
  "trim": [2.0, 14.0],
  "speed": 2.0,
  "fit": "cover",
  "crop": [0, 0, 1920, 1080],
  "loop": false,
  "audio_gain": 0.0
}
```

Short clips freeze their final frame smoothly unless `"loop": true`. Set `"audio_gain": 0.3` to blend clip audio into the mix without contaminating `--voice-only-out`.

## Launch Mode Operators (`--profile launch`)

Leave `shots.js` empty to auto-bind per scene, or invoke `window.AMVLaunch.*` inside custom shots:
- `full_bleed` — Full-viewport video/3D/image + optional `badge`, `hud` pills, pulsing `callouts` (`target: [x,y]`, leader line, red ring), and `clause.mark`.
- `split_wipe` — Full-viewport Before / After wipe (`before`, `after`, `before_label`, `after_label`, `direction: "horizontal"|"vertical"`).
- `cinema_pan` — Full-viewport pan/zoom on `figure` SVG/image with spotlight dimming around `clause.mark`.
- `hero_kpi` — Keynote impact card (`theme: "obsidian_gold"|"apple_white"|"cobalt_tech"`, `kpi` or `kpi_from`/`kpi_to`, `metrics`).

## Cross-Scene Transitions (`scene.transition`)

Set on the incoming scene: `"cut"` (default), `"crossfade"`, `"zoom_through"`, or `{"type": "wipe", "direction": "left|right|up|down", "duration_sec": 0.35}`. Overlap frames are automatically held so total duration stays locked to audio.

## Optional Blender 3D Studio (`amv render-3d`)

```powershell
amv render-3d --model board.glb --out clips/orbit.mp4 --camera turntable --material pcb_dark_gold --duration 5 --fps 30
```

Presets: `--camera turntable|macro_sweep|top_tilt`, `--material pcb_dark_gold|brushed_metal|matte_product|preserve`, `--engine cycles|eevee`. Use `--dry-run --script-out studio.py` to inspect the generated `bpy` script, or `--fallback-webgl` for a zero-Blender `AMV3D` WebGL2 render.

## Workflow & Verification

1. Preview audio & SRT first when narrated: `amv soundtrack --manifest film/manifest.json --out-dir listen` (`--tts-mode auto --tts-fallback silent` offline; optional local Voicebox via `amv tts probe`).
2. Inspect every scene's art direction fast: `amv styleframes --manifest film/manifest.json --out style.jpg --samples-per-scene 2`.
3. Check layout/JS errors: `amv audit --manifest film/manifest.json --check-layout --check-motion` (or `--check-cinema` advisory notes).
4. Render & verify streams: `amv render --manifest film/manifest.json --out final.mp4 --capture png`, then `amv audit --video final.mp4`.

Keep private footage, caches, and scratch media out of the repository. After engine changes, run `uv run ruff check .` and `uv run pytest -q`.
