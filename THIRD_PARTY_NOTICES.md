# Third-Party Notices

`agent-motion-video` is licensed under the [MIT License](LICENSE). Selected algorithms, design contracts, and motion-choreography recipes were adapted or re-implemented from the following open-source projects:

---

## 1. video-use (MIT License)

- Source: `https://github.com/linxi27667/video-use` (upstream: Browser Use)
- License: MIT License, Copyright (c) 2026 Browser Use
- Adapted in: `src/agent_motion_video/footage.py`
  - Real-footage EDL compilation flow (per-segment extraction with grade & 30ms edge audio fades, uniform-rate lossless concat, PTS-shifted overlay compositing, subtitles-last ordering)
  - Bit-depth-normalized `signalstats` auto color-grading logic and corrective presets (`subtle`, `neutral_punch`, `warm_cinematic`, `none`)
  - Rational FPS canonicalization, rotation-aware portrait detection, HDR (`smpte2084` / `arib-std-b67`) to SDR detection, and two-pass `-14 LUFS / -1 dBTP / LRA 11` loudness normalization

---

## 2. rea-video (Apache License, Version 2.0)

- Source: `https://github.com/linxi27667/rea-video` (upstream: JuneYaooo)
- Copyright 2026 JuneYaooo
- License: Apache License, Version 2.0 (`http://www.apache.org/licenses/LICENSE-2.0`)
- Adapted in: `src/agent_motion_video/reverse.py`
  - Shot-boundary detection heuristics implemented cleanly with FFmpeg + NumPy (zero OpenCV dependency): color-histogram Bhattacharyya distance + adaptive luminance/color pixel-change score, local-median baseline, hard-cut / still-card swap / jump-cut detection, brief-flash/glitch rejection, fade-through-black/white, multi-scale dissolve residual detection, block-grid wipe heuristic, and flash-in detection
  - Container metadata provenance scanning (camera, editor, renderer, generator, screen recorder, platform signatures, and GB 45438-2025 implicit AIGC JSON label parsing), skipping compressed `mdat` boxes

Modifications: Rewritten without OpenCV (`cv2`) to run solely on `imageio-ffmpeg` and `numpy`, and extended with pacing classification plus editable `amv-studio-1` `manifest.json` skeleton generation.

---

## 3. video-shotcraft (Apache License, Version 2.0)

- Source: `https://github.com/linxi27667/video-shotcraft` (upstream: Vincentwei1021)
- License: Apache License, Version 2.0 (`http://www.apache.org/licenses/LICENSE-2.0`)
- Adapted in: `src/agent_motion_video/recipes.py` and `src/agent_motion_video/assets/amv_recipes.js`
  - Original 16 motion-choreography recipes (timing, easing, spring damping, causal sequencing, and composition notes) and the 4-stage `promo-energy-arc` pacing blueprint (expanded in v2.1.0 with 10 additional original Open Director recipes to 26 total)
  - Re-implemented from scratch in zero-dependency HTML5 Canvas 2D (no Remotion runtime, third-party screenshots, audio assets, or brand marks copied)

---

## 4. voicebox (MIT License)

- Source: `https://github.com/linxi27667/voicebox` (upstream: Voicebox Contributors)
- License: MIT License, Copyright (c) 2026 Voicebox Contributors
- Adapted in: `src/agent_motion_video/tts_provider.py`
  - HTTP client adapter targeting a locally running Voicebox server (`GET /health`, `GET /v1/audio/voices`, fallback `GET /profiles`, and OpenAI-compatible `POST /v1/audio/speech`)
  - No Voicebox model weights, desktop binaries, or GPL-3.0 runtime components are bundled in this repository
