# Creating a film

For an editable film starter, select `amv author --mode explainer`, `--mode animation` or `--mode cinematic`. Use the matching `amv spec --mode` brief. Adapt each example to the requested story, including its audio. For fixed-time films keep the scene durations, event frames and score aligned. For the WebGL2 corridor example, see [SECTOR 07](examples/sector-07/README.md) for the material, lighting and motion controls. Verify the project-local score and review the event frames before export.

For step-by-step tutorials with real diagrams, recordings or screenshots, use [教程视频](README.md#教程视频--v11) and `amv author --profile tutorial`. Keep this profile's continuous Yunxi takes, original-tempo music, and cue-based gain changes unless directed otherwise. Tie each cut to a spoken clause, show the source before zooming in, and mark only the detail under discussion. Preview both audio stems with `amv soundtrack` before rendering. Keep private footage, voice caches and local paths out of examples.

For a new film, follow [Original films](README.md#原创视频--original-films). Run `amv author --look <studio_dark|editorial_paper|optical_macro|ink_gold>` and write an original script and shot sequence for the requested subject. Keep the studio's signature Yunxi voice (`1.05x`) and bundled `1.00x` music unless the user asks for an audio change.

Start with a one-sentence takeaway, a look preset (material, lighting, typography, and post-FX), and a shot list. For each cut, decide what the viewer will see change and which clause motivates it. Assign each scene key its own callback in `shots.js` using the dual-layer stage: `#gl-canvas` (WebGL2 shaders via `shader.preset(...)` or custom GLSL / 3D) under `#hero-canvas` (2D optical/material craft via `craft.fx.*`, `craft.type.*`, or 2.5D graded local artwork). Avoid flat plastic vector placeholders when shaders, refraction, lighting, or high-craft assets communicate the subject better.

Before rendering the full video, run `amv styleframes` to inspect every scene's art direction, lighting, typography, and visual hierarchy in seconds. Once styleframes pass visual review, run `amv audit --check-layout --check-motion`, render with `--capture png`, inspect the exported contact sheet, and verify the exported streams.

For changes to the engine, run `uv run ruff check .` and `uv run pytest -q`. Built-in demo HTML is in `src/agent_motion_video/assets/templates/`. Keep existing manifests and frame hooks compatible.
