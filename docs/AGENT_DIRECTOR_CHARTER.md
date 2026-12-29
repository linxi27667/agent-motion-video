# Agent-Authored Open Director Base Charter

> **Effective**: `agent-motion-video` v2.0 Open Director Base  
> **Scope**: `src/agent_motion_video/`, CLI (`amv`), `AGENTS.md`, and all collaborating AI agents.

This charter separates **creative direction** (owned 100% by the AI director) from **deterministic compilation & verification** (owned by the engine).

---

## Five Non-Negotiable Principles

### 1. Creative Sovereignty (Zero Template Steering)
- The Agent owns **100%** of concept, structure, palette, typography, camera choreography, pacing, custom shaders, sound design, and storytelling.
- Default entry points (`amv author`, `amv spec`, `AGENTS.md`) MUST present only open, unopinionated primitives — never fixed palettes, narrative archetypes, box layouts, or "leave `shots.js` empty" auto-binding guidance.
- **Explicit Non-Goal**: Do not add new opinionated slide/HUD layout engines or force AI directors through fixed JSON slot templates. Legacy modes (`cinema`/`vibe`/`split`, `director.py`, `tutorial`, `launch`, `AMVKit`) remain opt-in for backward compatibility only.

### 2. True Stage & Rich Clock (No Forced Chrome)
- `profile: "open"` ships only `manifest.json`, `studio.html`, `amv_3d.js`, and `shots.js`. No forced progress bars, footers, post-FX filters, or unused script bundles.
- `#gl-canvas` is owned directly by the shot unless `look` or `frame.shader` is explicitly requested.
- Every shot receives exact deterministic clock values (`t`, `timeSec`, `durationSec`, `globalSec`, `totalSec`, `frame`, `globalFrame`, `fps`, `cuts`). Never depend on wall-clock time or unseeded randomness.

### 3. Hybrid Timeline & Unfettered Mixing
- A single film (`sync_mode: "timeline"`) may freely mix pure-visual silent scenes (`duration_sec` only), word-synced spoken scenes (`clauses`), spoken lines with no subtitle (`sub: ""`), and caption-only beats (`tts: ""`).
- Default mastering preserves natural speech (`rate: "+0%"`, `speed: 1.0`, `tighten_pauses: false`, `voice_eq: false`, `limiter: "transparent"`, `outro_fade_sec: 0.0`).
- Real RMS sidechain ducking (`bgm.ducking`) and project-local stereo-panned `sfx` cues run inside the engine so directors do not have to hand-roll external audio-mixing scripts.

### 4. True Eye & Fast Iteration Loop
- Inspect exact moments rapidly with `amv probe` (`--frames`, `--scene`, `--at`, `--grid`) and inspect computed durations/cuts upfront with `amv timeline`.
- Iterate single scenes fast with `amv render --scene <key>` before exporting the full film.

### 5. Tiered Verification (Hard Tech Gates vs Aesthetic Advisories)
- **Hard failures** (always block): JS runtime/console errors, missing shot functions, asset path escapes, broken/missing A/V streams, severe A/V drift (`> 0.5s`), blank/corrupt interior frames, and unclipped canvas text leaving the frame or colliding with visible subtitles.
- **Advisories** (never silently kill intentional art in `open` mode): static dramatic holds, CSS aesthetic heuristics, cinema luma notes, and intentional edge fades. Clip-aware auditing respects `ctx.clip()` and per-scene `audit` flags (`allow_offscreen_text`, `allow_subtitle_overlap`, `allow_hold`).
