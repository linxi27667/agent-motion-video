# Creating a film

For original fiction or game cinematics, start from the brief. Use `amv spec --blank` to see only the authoring interfaces. You can use `amv author --blank --dir film --title "Film"` for a silent fixed timeline. Invent any world, assets, shot count, score, renderer and visual language. The three mode starters and the ocean example are optional references. Reuse individual AMV3D tools where helpful or replace them entirely. Review actual frames, including the hardest action. Use `amv audit --manifest film/manifest.json --check-cinema` for advisory notes. Deliberate stillness, darkness and stylization are valid. The narration and look recommendations below apply to narrated films.

For an editable film starter, select `amv author --mode explainer`, `--mode animation` or `--mode cinematic`. Use the matching `amv spec --mode` brief. Adapt each example to the requested story, including its audio. For fixed-time films keep the scene durations, event frames and score aligned. For the WebGL2 corridor example, see [SECTOR 07](examples/sector-07/README.md) for the material, lighting and motion controls. Verify the project-local score and review the event frames before export.

For step-by-step tutorials with real diagrams, recordings or screenshots, use [教程视频](README.md#教程视频--v11) and `amv author --profile tutorial`. Keep this profile's continuous Yunxi takes, original-tempo music, and cue-based gain changes unless directed otherwise. Tie each cut to a spoken clause, show the source before zooming in, and mark only the detail under discussion. Preview both audio stems with `amv soundtrack` before rendering. Keep private footage, voice caches and local paths out of examples.

For a new film, follow [Original films](README.md#原创视频--original-films). Run `amv author --look <studio_dark|editorial_paper|optical_macro|ink_gold>` and write an original script and shot sequence for the requested subject. Keep the studio's signature Yunxi voice (`1.05x`) and bundled `1.00x` music unless the user asks for an audio change.

Start with a one-sentence takeaway, a look preset (material, lighting, typography, and post-FX), and a shot list. For each cut, decide what the viewer will see change and which clause motivates it. Assign each scene key its own callback in `shots.js` using the dual-layer stage: `#gl-canvas` (WebGL2 shaders via `shader.preset(...)` or custom GLSL / 3D) under `#hero-canvas` (2D optical/material craft via `craft.fx.*`, `craft.type.*`, or 2.5D graded local artwork). Avoid flat plastic vector placeholders when shaders, refraction, lighting, or high-craft assets communicate the subject better.

Before rendering the full video, run `amv styleframes` to inspect every scene's art direction, lighting, typography, and visual hierarchy in seconds. For narrated explainers, also check layout and motion with `amv audit --check-layout --check-motion`. After visual review, render with `--capture png`, inspect the exported contact sheet, and verify the exported streams.

For fused production workflows, use:
- `amv footage {probe|trim|concat|grade|align-audio|compose|render-edl}` to trim, retime, auto-grade, align audio, and composite motion overlays onto live-action footage (adapted from `video-use`, MIT).
- `amv reverse --video ref.mp4 --out manifest.json --write-shots` to decompose reference footage into editable `amv-studio-1` scenes with transition and pacing metadata (adapted from `rea-video`, Apache-2.0, zero OpenCV).
- `window.AMVRecipes` (`amv_recipes.js`) and `amv recipes {list|show|arc}` for 16 curated zero-dependency Canvas 2D shot recipes and the 4-stage promo energy arc (adapted from `video-shotcraft`, Apache-2.0).
- `amv tts {probe|voices}` and `--tts-mode {edge|voicebox|auto|silent}` (`--voicebox-url`, `--tts-fallback edge|silent|none`) for optional local Voicebox speech synthesis with graceful offline fallback (MIT).

For changes to the engine, run `uv run ruff check .` and `uv run pytest -q`. Built-in demo HTML is in `src/agent_motion_video/assets/templates/`. Keep existing manifests and frame hooks compatible.
