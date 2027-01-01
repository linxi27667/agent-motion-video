# Directing with `agent-motion-video` (Open Director Base)

Read [`docs/AGENT_DIRECTOR_CHARTER.md`](docs/AGENT_DIRECTOR_CHARTER.md) for the separation of creative direction and engine infrastructure.

You own **100%** of visual direction, palette, composition, typography, motion, 3D shaders, narrative pacing, and audio design. The engine provides a clean stage, exact clock, mixing primitives, targeted probes, and technical gates.

## Default Workflow (`open` / `timeline` / `mcp`)

```powershell
amv doctor
amv mcp --schema-stats
amv spec
amv author --dir film --title "Title"
amv timeline --manifest film/manifest.json --out film/timeline.json --tts-mode silent
amv probe --manifest film/manifest.json --scene opening --samples 4 --out film/probe_open.jpg
amv probe --manifest film/manifest.json --frames "opening:0:0.5,main:1:0.8" --out film/probe.jpg
amv render --manifest film/manifest.json --scene opening --out film/opening.mp4 --tts-mode silent
amv soundtrack --manifest film/manifest.json --out-dir film/listen --tts-mode edge
amv audit --manifest film/manifest.json --check-layout --check-motion
amv render --manifest film/manifest.json --out film/final.mp4 --voice-only-out film/dry.mp4 --capture png
amv audit --video film/final.mp4
```

- **MCP Server**: Run `amv mcp` for zero-dependency stdio JSON-RPC 2.0 access to 12 curated Open Director tools (`amv_doctor`, `amv_spec`, `amv_author`, `amv_timeline`, `amv_probe`, `amv_soundtrack`, `amv_audit`, `amv_render`, `amv_recipes`, `amv_reverse_plan`, `amv_styleframes`, `amv_render_3d`).
- **26 Cinema Recipes**: Query `amv recipes categories|list|show|arc` for typed parameter schemas covering explainers, hardware teardowns, PCB/3D showcases, kinetic typography, code diffs, benchmark charts, split-screen verdicts, and launch openers.

## Stage Contract

- `profile: "open"` creates only `manifest.json`, `studio.html`, `amv_3d.js`, and `shots.js` (no forced chrome, progress bar, or post-FX).
- Every `window.shots[key](frame)` receives deterministic graphics and clock args:
  - Canvas/WebGL2: `ctx`, `canvas`, `glCanvas` (free for `AMV3D.stage` or raw WebGL2), `width`, `height`, `assets`, `figures`, `videoFrames`, `transparentBase`.
  - Clock: `t` (`0..1`), `timeSec`, `durationSec`, `globalSec`, `totalSec`, `frame`, `globalFrame`, `fps`, `cuts`, `cueIndex`, `cueProgress`, `cueElapsed`, `progress`.
- `AMV3D` provides `Mesh` (`grid`, `sphere`, `tube`, `ring`, `quad`, `box`, `disc`, `obj`), `camera`, `project(cam, pt, w, h)`, `stage(..., { vertex, fragment, alpha })`, and motion helpers (`spline`, `spring`, `follow`, `chain`).

## Hybrid Timeline & Audio

- Mix silent visual-only scenes (`duration_sec` only), spoken scenes (`clauses`), spoken lines with no caption (`sub: ""`), and caption-only beats (`tts: ""`) inside one `manifest.json`.
- Control chrome and subtitles declaratively via `chrome: { progress_bar, footer }` and `subtitle: false | { enabled, theme, style, bottom, max_width, font_size, highlight_color }`.
- Configure `tts: { rate, tighten_pauses, voice_eq }`, real RMS sidechain `bgm.ducking: { enabled, depth_db, attack_ms, release_ms }`, `bgm.outro_fade_sec`, `audio: { voice_gain, limiter: "transparent"|"soft_clip"|"none" }`, and stereo-panned `sfx` cues (`file` or `accent`).
- Scene `audit` flags (`allow_offscreen_text`, `allow_subtitle_overlap`, `allow_hold`) opt out of specific layout advisories; `ctx.clip()` is respected automatically.

## Legacy Opt-In Modes & Repo Hygiene

- Existing modes (`--profile tutorial|launch`, `--blank`, `--mode`, `--theme/--palette`) remain available for backward compatibility only — do not default to them unless requested.
- Keep private media, caches, and scratch renders outside the repo. After engine edits, run `uv run ruff check .` and `uv run pytest -q`.
