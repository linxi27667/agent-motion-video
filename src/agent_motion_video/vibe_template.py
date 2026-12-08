"""Borderless 'Vibe Knowledge Cinema' (`--theme vibe`) HTML5 Canvas template & generative art operators.

Distills the visual and narrative grammar of viral 'Vibe知识大赏' & kinetic-typography knowledge films:
  1. Zero dashboard HUD chrome — 100% pure edge-to-edge story stage (`16:9` 1920x1080 or `9:16` 1080x1920)
     with optional whisper-subtle monospace formula watermark and literary serif subtitles (`top` or `bottom`).
  2. 4 dedicated Vibe art atmospheres (`theater`, `cosmos`, `reticle`, `warmnet`) + 4 classic palettes.
  3. 10 generative & theatrical visual operators on `window.AMVKit` (`window.K`):
     - `beginVibeStage` (45° warm volumetric spotlight + dust motes / rotating precision radar reticle / deep cosmos)
     - `scrambleText` & `drawHeroTitle` (giant kinetic title + crimson/gold neon bloom + monospace cipher decode)
     - `drawSplitStatement` (upper premise + negative-space focal metaphor + delayed lower punchline)
     - `drawGlowOrb` (additive-blend `lighter` multi-pass radial bloom star/entity nodes)
     - `drawEpicycles` (nested hairline Fourier harmonic circles + additive-bloom golden comet trail)
     - `drawBranchingNet` (luminous timeline trunk + fracture spark + giant serif background stamp + branching star net)
     - `drawStickActor`, `drawTactileSheet`, `drawSpiralStair` (minimalist chalk line-art actor, tilted sheet, 3D spiral)
     - `drawAbyssCoils` (borderless floating copper coils + dielectric dust chasm blocking HV arcs + glowing flux waves)
"""

from __future__ import annotations

VIBE_CINEMA_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>Agent Motion Video — Vibe Knowledge Cinema</title>
<style>
  :root {
    --stage-w: 1920px;
    --stage-h: 1080px;
    --bg-solid: #06070B;
    --watermark-fg: rgba(244, 239, 230, 0.30);
    --sub-fill: #F5F1E8;
    --sub-stroke: rgba(6, 7, 10, 0.82);
    --sub-stroke-w: 3.2px;
    --sub-shadow: 0 3px 16px rgba(0, 0, 0, 0.90), 0 1px 4px rgba(0, 0, 0, 0.95);
    --sub-hl: #EBC472;
    --sub-hl-green: #6EE7B7;
    --sub-hl-blue: #93C5DF;
    --sub-hl-red: #FF3B52;
    --sub-font: "Source Han Serif SC", "Noto Serif CJK SC", "STZhongsong", "Songti SC", "SimSun", Georgia, serif;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: var(--stage-w);
    height: var(--stage-h);
    overflow: hidden;
    background: var(--bg-solid);
    font-family: var(--sub-font);
    -webkit-font-smoothing: antialiased;
    font-variant-numeric: tabular-nums;
    color: var(--sub-fill);
  }

  #stage {
    position: relative;
    width: var(--stage-w);
    height: var(--stage-h);
    background: var(--bg-solid);
    overflow: hidden;
  }

  #hero-canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }

  /* Optional whisper-thin formula / chapter watermark (e.g. FOURIER SERIES · f(t) = ...) */
  #vibe-watermark {
    position: absolute;
    top: 36px;
    left: 52px;
    z-index: 5;
    pointer-events: none;
    font-family: "JetBrains Mono", Consolas, "Courier New", monospace;
    font-size: 15px;
    font-weight: 500;
    letter-spacing: 0.12em;
    color: var(--watermark-fg);
  }

  /* Pure Literary Serif Subtitles — zero box, gentle film shadow, supports bottom or top placement */
  #sub-wrap {
    position: absolute;
    bottom: 64px;
    left: 64px;
    right: 64px;
    display: flex;
    justify-content: center;
    z-index: 10;
    pointer-events: none;
  }
  #sub-wrap.pos-top {
    bottom: auto;
    top: 108px;
  }

  #sub-box {
    background: transparent;
    border: none;
    box-shadow: none;
    padding: 0 12px;
    font-family: var(--sub-font);
    font-size: 40px;
    font-weight: 600;
    line-height: 1.42;
    letter-spacing: 0.045em;
    color: var(--sub-fill);
    text-align: center;
    paint-order: stroke fill;
    -webkit-text-stroke: var(--sub-stroke-w) var(--sub-stroke);
    text-shadow: var(--sub-shadow);
    max-width: 1640px;
  }
  #sub-box .hl {
    color: var(--sub-hl);
    padding: 0 2px;
  }
  #sub-box .hl-green, #sub-box .ok {
    color: var(--sub-hl-green);
    padding: 0 2px;
  }
  #sub-box .hl-blue, #sub-box .bl {
    color: var(--sub-hl-blue);
    padding: 0 2px;
  }
  #sub-box .hl-red, #sub-box .danger {
    color: var(--sub-hl-red);
    padding: 0 3px;
    text-shadow: 0 0 18px rgba(255, 59, 82, 0.55), var(--sub-shadow);
  }
</style>
</head>
<body>
<div id="stage">
  <canvas id="hero-canvas" width="1920" height="1080"></canvas>
  <div id="vibe-watermark"></div>
  <div id="sub-wrap"><div id="sub-box"></div></div>
</div>

<script>
  const SERIF_FONT = '"Source Han Serif SC", "Noto Serif CJK SC", "STZhongsong", "Songti SC", "SimSun", Georgia, serif';
  const SANS_FONT = '"Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", "Segoe UI", sans-serif';
  const MONO_FONT = '"JetBrains Mono", Consolas, "Courier New", monospace';

  window.AMV_PALETTES = {
    theater: {
      name: "theater", isDark: true, styleMode: "theater",
      bgSolid: "#120F0C", bgCenter: "#1F1914", bgEdge: "#090806",
      grid: "rgba(244, 235, 218, 0.03)",
      cardBg: "rgba(28, 23, 18, 0.90)", cardMutedBg: "rgba(18, 15, 12, 0.78)", cardBorder: "rgba(232, 195, 116, 0.36)",
      textPrimary: "#F4EFE6", textSecondary: "#D6CEC2", textMuted: "#9E9486", textHalo: "rgba(12, 10, 8, 0.92)",
      accentGold: "#E8C374", accentGreen: "#7BC496", accentBlue: "#8FB3C9", accentRed: "#E06D53",
      lineNeutral: "#786E62", progTrack: "rgba(244, 239, 230, 0.14)",
      watermarkFg: "rgba(244, 239, 230, 0.28)",
      subFill: "#F4EFE6", subStroke: "rgba(10, 8, 6, 0.85)", subStrokeW: "3.2px",
      subShadow: "0 3px 16px rgba(0, 0, 0, 0.88)",
      subHl: "#E8C374", subHlGreen: "#7BC496", subHlBlue: "#8FB3C9", subHlRed: "#E06D53"
    },
    cosmos: {
      name: "cosmos", isDark: true, styleMode: "cosmos",
      bgSolid: "#05060A", bgCenter: "#0B0E17", bgEdge: "#030407",
      grid: "rgba(255, 255, 255, 0.025)",
      cardBg: "rgba(12, 16, 26, 0.88)", cardMutedBg: "rgba(8, 11, 18, 0.76)", cardBorder: "rgba(255, 255, 255, 0.18)",
      textPrimary: "#F6F4EF", textSecondary: "#CBD5E1", textMuted: "#7E8BA0", textHalo: "rgba(4, 5, 9, 0.94)",
      accentGold: "#FFB84D", accentGreen: "#5CE1A6", accentBlue: "#67D4FF", accentRed: "#FF5468",
      lineNeutral: "rgba(255, 255, 255, 0.18)", progTrack: "rgba(255, 255, 255, 0.12)",
      watermarkFg: "rgba(226, 232, 240, 0.30)",
      subFill: "#F6F4EF", subStroke: "rgba(3, 4, 7, 0.88)", subStrokeW: "3.2px",
      subShadow: "0 3px 18px rgba(0, 0, 0, 0.92)",
      subHl: "#FFB84D", subHlGreen: "#5CE1A6", subHlBlue: "#67D4FF", subHlRed: "#FF5468"
    },
    reticle: {
      name: "reticle", isDark: true, styleMode: "reticle",
      bgSolid: "#050609", bgCenter: "#0C0E14", bgEdge: "#030406",
      grid: "rgba(255, 255, 255, 0.028)",
      cardBg: "rgba(14, 17, 24, 0.90)", cardMutedBg: "rgba(9, 11, 16, 0.80)", cardBorder: "rgba(255, 255, 255, 0.20)",
      textPrimary: "#FFFFFF", textSecondary: "#CBD5E1", textMuted: "#8492A6", textHalo: "rgba(4, 5, 8, 0.94)",
      accentGold: "#FFB84D", accentGreen: "#34D399", accentBlue: "#60A5FA", accentRed: "#FF334B",
      lineNeutral: "rgba(255, 255, 255, 0.16)", progTrack: "rgba(255, 255, 255, 0.12)",
      watermarkFg: "rgba(203, 213, 225, 0.28)",
      subFill: "#F8FAFC", subStroke: "rgba(4, 5, 8, 0.88)", subStrokeW: "3.0px",
      subShadow: "0 3px 16px rgba(0, 0, 0, 0.92)",
      subHl: "#FFB84D", subHlGreen: "#34D399", subHlBlue: "#60A5FA", subHlRed: "#FF334B"
    },
    warmnet: {
      name: "warmnet", isDark: true, styleMode: "warmnet",
      bgSolid: "#100B09", bgCenter: "#1E1410", bgEdge: "#070504",
      grid: "rgba(255, 232, 208, 0.025)",
      cardBg: "rgba(26, 18, 15, 0.90)", cardMutedBg: "rgba(16, 11, 9, 0.80)", cardBorder: "rgba(255, 209, 128, 0.28)",
      textPrimary: "#F7F1E8", textSecondary: "#D8C8B8", textMuted: "#9A8878", textHalo: "rgba(8, 5, 4, 0.94)",
      accentGold: "#FFD180", accentGreen: "#7AD6A4", accentBlue: "#8ECAE6", accentRed: "#E63946",
      lineNeutral: "rgba(247, 241, 232, 0.22)", progTrack: "rgba(247, 241, 232, 0.14)",
      watermarkFg: "rgba(247, 241, 232, 0.26)",
      subFill: "#F7F1E8", subStroke: "rgba(8, 5, 4, 0.88)", subStrokeW: "3.2px",
      subShadow: "0 3px 16px rgba(0, 0, 0, 0.92)",
      subHl: "#FFD180", subHlGreen: "#7AD6A4", subHlBlue: "#8ECAE6", subHlRed: "#FF4D5A"
    },
    paper: {
      name: "paper", isDark: false, styleMode: "paper",
      bgSolid: "#F6F2EA", bgCenter: "#FBF8F2", bgEdge: "#EAE3D5",
      grid: "rgba(28, 25, 23, 0.042)",
      cardBg: "#FFFEFA", cardMutedBg: "#F2ECE1", cardBorder: "#D6CFC2",
      textPrimary: "#1C1917", textSecondary: "#44403C", textMuted: "#78716C", textHalo: "rgba(251, 248, 242, 0.96)",
      accentGold: "#C2591B", accentGreen: "#15803D", accentBlue: "#1D4ED8", accentRed: "#C81E1E",
      lineNeutral: "#A8A29E", progTrack: "rgba(28, 25, 23, 0.12)",
      watermarkFg: "rgba(28, 25, 23, 0.36)",
      subFill: "#1C1917", subStroke: "rgba(253, 251, 247, 0.96)", subStrokeW: "6.5px",
      subShadow: "0 2px 10px rgba(28, 25, 23, 0.12)",
      subHl: "#C2410C", subHlGreen: "#047857", subHlBlue: "#1D4ED8", subHlRed: "#DC2626"
    },
    obsidian: {
      name: "obsidian", isDark: true, styleMode: "reticle",
      bgSolid: "#080A0D", bgCenter: "#10161D", bgEdge: "#06080B",
      grid: "rgba(255, 255, 255, 0.032)",
      cardBg: "rgba(16, 23, 32, 0.92)", cardMutedBg: "rgba(11, 16, 22, 0.82)", cardBorder: "rgba(148, 163, 184, 0.30)",
      textPrimary: "#FFFFFF", textSecondary: "#CBD5E1", textMuted: "#94A3B8", textHalo: "rgba(6, 8, 11, 0.94)",
      accentGold: "#FBBF24", accentGreen: "#34D399", accentBlue: "#60A5FA", accentRed: "#F87171",
      lineNeutral: "#475569", progTrack: "rgba(255, 255, 255, 0.14)",
      watermarkFg: "rgba(203, 213, 225, 0.30)",
      subFill: "#FFFFFF", subStroke: "rgba(6, 8, 12, 0.90)", subStrokeW: "3.5px",
      subShadow: "0 3px 16px rgba(0, 0, 0, 0.90)",
      subHl: "#FBBF24", subHlGreen: "#34D399", subHlBlue: "#60A5FA", subHlRed: "#FB7185"
    },
    daylight: {
      name: "daylight", isDark: false, styleMode: "paper",
      bgSolid: "#F3F6FA", bgCenter: "#F9FBFE", bgEdge: "#E5ECF4",
      grid: "rgba(15, 23, 42, 0.042)",
      cardBg: "#FFFFFF", cardMutedBg: "#F1F5F9", cardBorder: "#CBD5E1",
      textPrimary: "#0F172A", textSecondary: "#334155", textMuted: "#64748B", textHalo: "rgba(249, 251, 254, 0.96)",
      accentGold: "#D97706", accentGreen: "#059669", accentBlue: "#1677FF", accentRed: "#DC2626",
      lineNeutral: "#94A3B8", progTrack: "rgba(15, 23, 42, 0.12)",
      watermarkFg: "rgba(15, 23, 42, 0.36)",
      subFill: "#0F172A", subStroke: "rgba(255, 255, 255, 0.96)", subStrokeW: "6.5px",
      subShadow: "0 2px 10px rgba(15, 23, 42, 0.12)",
      subHl: "#C2410C", subHlGreen: "#047857", subHlBlue: "#1D4ED8", subHlRed: "#DC2626"
    },
    blueprint: {
      name: "blueprint", isDark: true, styleMode: "reticle",
      bgSolid: "#091526", bgCenter: "#10243E", bgEdge: "#060E1A",
      grid: "rgba(125, 211, 252, 0.065)",
      cardBg: "rgba(12, 28, 48, 0.92)", cardMutedBg: "rgba(9, 20, 36, 0.82)", cardBorder: "rgba(125, 211, 252, 0.32)",
      textPrimary: "#F8FAFC", textSecondary: "#BAE6FD", textMuted: "#7DD3FC", textHalo: "rgba(6, 14, 26, 0.95)",
      accentGold: "#FBBF24", accentGreen: "#34D399", accentBlue: "#38BDF8", accentRed: "#FB7185",
      lineNeutral: "#3B6998", progTrack: "rgba(125, 211, 252, 0.18)",
      watermarkFg: "rgba(125, 211, 252, 0.36)",
      subFill: "#FFFFFF", subStroke: "rgba(5, 11, 20, 0.90)", subStrokeW: "3.5px",
      subShadow: "0 3px 16px rgba(0, 0, 0, 0.90)",
      subHl: "#FBBF24", subHlGreen: "#34D399", subHlBlue: "#38BDF8", subHlRed: "#FB7185"
    },
    studio_teal: {
      name: "studio_teal", isDark: true, styleMode: "reticle",
      bgSolid: "#07181E", bgCenter: "#0E2832", bgEdge: "#040E12",
      grid: "rgba(94, 234, 212, 0.05)",
      cardBg: "rgba(10, 30, 38, 0.92)", cardMutedBg: "rgba(6, 20, 26, 0.82)", cardBorder: "rgba(94, 234, 212, 0.30)",
      textPrimary: "#F0FDFA", textSecondary: "#CCFBF1", textMuted: "#5EEAD4", textHalo: "rgba(4, 14, 18, 0.95)",
      accentGold: "#FBBF24", accentGreen: "#2DD4BF", accentBlue: "#38BDF8", accentRed: "#FB7185",
      lineNeutral: "#2A5C6A", progTrack: "rgba(94, 234, 212, 0.16)",
      watermarkFg: "rgba(94, 234, 212, 0.34)",
      subFill: "#FFFFFF", subStroke: "rgba(4, 13, 17, 0.90)", subStrokeW: "3.5px",
      subShadow: "0 3px 16px rgba(0, 0, 0, 0.90)",
      subHl: "#FBBF24", subHlGreen: "#2DD4BF", subHlBlue: "#38BDF8", subHlRed: "#FB7185"
    },
    nordic: {
      name: "nordic", isDark: true, styleMode: "cosmos",
      bgSolid: "#131820", bgCenter: "#1B2330", bgEdge: "#0D1117",
      grid: "rgba(203, 213, 225, 0.04)",
      cardBg: "rgba(24, 31, 43, 0.92)", cardMutedBg: "rgba(17, 22, 31, 0.84)", cardBorder: "rgba(148, 163, 184, 0.28)",
      textPrimary: "#F8FAFC", textSecondary: "#CBD5E1", textMuted: "#94A3B8", textHalo: "rgba(11, 15, 21, 0.95)",
      accentGold: "#F59E0B", accentGreen: "#34D399", accentBlue: "#38BDF8", accentRed: "#FB7185",
      lineNeutral: "#475569", progTrack: "rgba(226, 232, 240, 0.14)",
      watermarkFg: "rgba(203, 213, 225, 0.32)",
      subFill: "#FFFFFF", subStroke: "rgba(10, 14, 20, 0.90)", subStrokeW: "3.5px",
      subShadow: "0 3px 16px rgba(0, 0, 0, 0.90)",
      subHl: "#FBBF24", subHlGreen: "#34D399", subHlBlue: "#7DD3FC", subHlRed: "#FB7185"
    }
  };

  function normalizePalette(pal) {
    pal.accent = pal.accent || pal.accentGold;
    pal.gold = pal.gold || pal.accentGold;
    pal.amber = pal.amber || pal.accentGold;
    pal.green = pal.green || pal.accentGreen;
    pal.blue = pal.blue || pal.accentBlue;
    pal.red = pal.red || pal.accentRed;
    pal.ink = pal.ink || pal.textPrimary;
    pal.sub = pal.sub || pal.textSecondary;
    pal.muted = pal.muted || pal.textMuted;
    pal.border = pal.border || pal.cardBorder;
    pal.bg = pal.bg || pal.cardBg;
    return pal;
  }
  Object.keys(window.AMV_PALETTES).forEach(k => normalizePalette(window.AMV_PALETTES[k]));

  let ACTIVE_PALETTE = window.AMV_PALETTES.theater;

  function applyPalette(pal) {
    normalizePalette(pal);
    ACTIVE_PALETTE = pal;
    const r = document.documentElement.style;
    r.setProperty("--bg-solid", pal.bgSolid);
    r.setProperty("--watermark-fg", pal.watermarkFg || "rgba(255,255,255,0.28)");
    r.setProperty("--sub-fill", pal.subFill);
    r.setProperty("--sub-stroke", pal.subStroke);
    r.setProperty("--sub-stroke-w", pal.subStrokeW);
    r.setProperty("--sub-shadow", pal.subShadow);
    r.setProperty("--sub-hl", pal.subHl);
    r.setProperty("--sub-hl-green", pal.subHlGreen);
    r.setProperty("--sub-hl-blue", pal.subHlBlue);
    r.setProperty("--sub-hl-red", pal.subHlRed || pal.accentRed);
  }

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const easeOutCubic = t => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
  const easeInOutCubic = t => {
    t = clamp(t, 0, 1);
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  };
  const subProgress = (t, t0, t1) => clamp((t - t0) / Math.max(1e-6, t1 - t0), 0, 1);

  function springEval(t, opts) {
    t = clamp(t, 0, 1);
    if (t <= 0) return 0;
    if (t >= 1) return 1;
    const preset = typeof opts === "string" ? opts : (opts && opts.preset);
    let stiffness = 190, damping = 16, mass = 1.0;
    if (preset === "bouncy") { stiffness = 235; damping = 11.8; }
    else if (preset === "snappy") { stiffness = 280; damping = 21.0; }
    else if (preset === "gentle") { stiffness = 128; damping = 17.5; }
    if (opts && typeof opts === "object") {
      if (opts.stiffness) stiffness = opts.stiffness;
      if (opts.damping) damping = opts.damping;
      if (opts.mass) mass = opts.mass;
    }
    const wn = Math.sqrt(stiffness / Math.max(0.05, mass));
    const zeta = damping / (2 * Math.sqrt(stiffness * Math.max(0.05, mass)));
    const horizon = 0.68;
    const evalAt = u => {
      const tau = u * horizon;
      if (zeta < 0.999) {
        const wd = wn * Math.sqrt(1 - zeta * zeta);
        return 1 - Math.exp(-zeta * wn * tau) * (Math.cos(wd * tau) + (zeta * wn / wd) * Math.sin(wd * tau));
      }
      return 1 - Math.exp(-wn * tau) * (1 + wn * tau);
    };
    const endVal = evalAt(1.0);
    return evalAt(t) / (Math.abs(endVal) > 1e-5 ? endVal : 1.0);
  }

  function staggerEval(index, progress, delayStep, span) {
    const step = delayStep !== undefined ? delayStep : 0.12;
    const dur = span !== undefined ? span : 0.46;
    return clamp((progress - index * step) / Math.max(1e-5, dur), 0, 1);
  }

  function pseudoRand(seed) {
    const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
    return x - Math.floor(x);
  }

  window.AMVKit = {
    W: 1920,
    H: 1080,
    SAFE: { x: 80, y: 72, w: 1760, h: 868, left: 80, top: 72, right: 1840, bottom: 940, cx: 960, cy: 500 },
    SERIF_FONT, SANS_FONT, MONO_FONT,
    clamp, lerp, easeOutCubic, easeInOutCubic, subProgress,
    spring: springEval,
    stagger: staggerEval,
    _boxes: [],
    _camZoom: 1.0,
    _camFocusX: 960,
    _camFocusY: 500,

    palette() { return ACTIVE_PALETTE; },

    setStageSize(w, h) {
      w = Number(w || 1920);
      h = Number(h || 1080);
      this.W = w;
      this.H = h;
      const cv = document.getElementById("hero-canvas");
      cv.width = w;
      cv.height = h;
      document.documentElement.style.setProperty("--stage-w", w + "px");
      document.documentElement.style.setProperty("--stage-h", h + "px");
      const mx = Math.round(w * 0.045);
      const topSafe = Math.round(h * 0.065);
      const botSafe = h - Math.round(h * 0.13);
      this.SAFE = {
        x: mx, y: topSafe, w: w - mx * 2, h: botSafe - topSafe,
        left: mx, top: topSafe, right: w - mx, bottom: botSafe,
        cx: w / 2, cy: Math.round(h * 0.47)
      };
      this._camFocusX = w / 2;
      this._camFocusY = this.SAFE.cy;
    },

    setPalette(nameOrObj, overrides) {
      const base = typeof nameOrObj === "string"
        ? (window.AMV_PALETTES[nameOrObj] || window.AMV_PALETTES.theater)
        : Object.assign({}, window.AMV_PALETTES.theater, nameOrObj || {});
      const merged = Object.assign({}, base, overrides || {});
      applyPalette(merged);
      return merged;
    },

    setWatermark(text) {
      document.getElementById("vibe-watermark").textContent = text || "";
    },

    setHudMetrics() { /* No-op in borderless Vibe theme to preserve pure edge-to-edge cinema */ },

    rollingNumber(from, to, progress, opts) {
      opts = opts || {};
      const p = clamp(progress, 0, 1);
      const v = (opts.log && from > 0 && to > 0)
        ? Math.exp(lerp(Math.log(from), Math.log(to), p))
        : lerp(from, to, p);
      const dec = opts.decimals !== undefined ? opts.decimals : 0;
      const numStr = dec > 0 ? v.toFixed(dec) : Math.round(v).toLocaleString("en-US");
      return (opts.prefix || "") + numStr + (opts.suffix || "");
    },

    scrambleText(target, progress, seedOffset) {
      const p = clamp(progress, 0, 1);
      const glyphs = "01#%*+=-:/\\ΔΣΩ<>";
      const chars = String(target || "").split("");
      const seedBase = seedOffset || 0;
      return chars.map((ch, idx) => {
        if (ch === " ") return " ";
        const threshold = (idx / Math.max(1, chars.length)) * 0.72 + 0.18;
        if (p >= threshold) return ch;
        if (p < idx / Math.max(1, chars.length) * 0.35) return " ";
        const gIdx = Math.floor(pseudoRand(idx * 17 + Math.floor(p * 30) + seedBase) * glyphs.length);
        return glyphs[gIdx];
      }).join("");
    },

    cueValue(cueIndex, cueProgress, values, transitionSpan) {
      if (!Array.isArray(values) || values.length === 0) return 0;
      const idx = clamp(Math.floor(cueIndex || 0), 0, values.length - 1);
      const span = transitionSpan !== undefined ? transitionSpan : 0.40;
      const u = springEval(clamp((cueProgress || 0) / Math.max(0.05, span), 0, 1), "gentle");
      const cur = values[idx];
      if (idx === 0) return (cur && typeof cur === "object") ? Object.assign({}, cur) : cur;
      const prev = values[idx - 1];
      if (typeof cur === "number" && typeof prev === "number") return lerp(prev, cur, u);
      if (cur && typeof cur === "object" && prev && typeof prev === "object") {
        const out = Object.assign({}, cur);
        Object.keys(cur).forEach(k => {
          if (typeof cur[k] === "number" && typeof prev[k] === "number") out[k] = lerp(prev[k], cur[k], u);
        });
        return out;
      }
      return cur;
    },

    /* =====================================================================
     * Atmospheric Vibe Stage Backdrops (Theater / Reticle / Cosmos / Warmnet)
     * ===================================================================== */
    beginVibeStage(ctx, clockT, opts) {
      opts = opts || {};
      const pal = opts.palette || ACTIVE_PALETTE;
      const W = this.W, H = this.H;
      const cx = W / 2, cy = H / 2;
      const t = Number(clockT || 0);
      this._boxes = [];
      this._camZoom = opts.zoom || 1.0;
      this._camFocusX = opts.camX !== undefined ? opts.camX : cx;
      this._camFocusY = opts.camY !== undefined ? opts.camY : this.SAFE.cy;

      const mode = opts.mode || pal.styleMode || "theater";

      // Base deep radial field
      const grad = ctx.createRadialGradient(cx, cy * 0.92, Math.min(W, H) * 0.06, cx, cy, Math.max(W, H) * 0.72);
      grad.addColorStop(0, pal.bgCenter);
      grad.addColorStop(1, pal.bgEdge);
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, W, H);

      if (mode === "theater") {
        // 沃壤R-W 49.7万赞同款: Soft Feathered 45° Volumetric Warm Spotlight Cone + Floating Dust Motes
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        const sway = Math.sin(t * Math.PI * 2) * 28;
        ctx.save();
        ctx.filter = "blur(46px)";
        const beamGrad = ctx.createLinearGradient(W * 0.08, -40, W * 0.68 + sway, H * 0.95);
        beamGrad.addColorStop(0, "rgba(245, 200, 125, 0.24)");
        beamGrad.addColorStop(0.55, "rgba(232, 182, 104, 0.10)");
        beamGrad.addColorStop(1, "rgba(232, 182, 104, 0.0)");
        ctx.fillStyle = beamGrad;
        ctx.beginPath();
        ctx.moveTo(-80, -80);
        ctx.lineTo(W * 0.44, -80);
        ctx.lineTo(W * 0.96 + sway, H + 60);
        ctx.lineTo(W * 0.14 + sway * 0.5, H + 60);
        ctx.closePath();
        ctx.fill();
        ctx.restore();

        // 42 Warm drifting dust motes inside the light beam
        for (let i = 0; i < 42; i++) {
          const rx = (pseudoRand(i * 3.1) * W + t * (28 + (i % 5) * 14)) % W;
          const ry = (pseudoRand(i * 7.7) * H - t * (18 + (i % 4) * 9) + H) % H;
          const rad = 1.1 + pseudoRand(i * 11.3) * 2.2;
          const blink = 0.35 + 0.65 * Math.abs(Math.sin(t * Math.PI * 2 + i));
          ctx.fillStyle = `rgba(248, 218, 158, ${(0.22 * blink).toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(rx, ry, rad, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();

        if (opts.horizon !== false) {
          const hy = Math.round(H * 0.77);
          ctx.strokeStyle = "rgba(244, 235, 218, 0.11)";
          ctx.lineWidth = 1.2;
          ctx.beginPath();
          ctx.moveTo(W * 0.06, hy);
          ctx.lineTo(W * 0.94, hy);
          ctx.stroke();
        }
      } else if (mode === "reticle") {
        // 导演Jensen 71.5万赞即梦动效同款: Precision Concentric Radar Rings + Degree Ticks + Crosshair + Faint Cipher Stream
        ctx.save();
        const baseR = Math.min(W, H) * 0.34;
        ctx.strokeStyle = "rgba(255, 255, 255, 0.065)";
        ctx.lineWidth = 1;
        [0.48, 0.78, 1.05, 1.34].forEach((m, ri) => {
          ctx.beginPath();
          if (ri % 2 === 1) ctx.setLineDash([4, 8]);
          else ctx.setLineDash([]);
          ctx.arc(cx, cy, baseR * m, 0, Math.PI * 2);
          ctx.stroke();
        });
        ctx.setLineDash([]);

        // Rotating degree ticks on main ring
        const rot = t * 0.35;
        ctx.strokeStyle = "rgba(255, 255, 255, 0.10)";
        for (let k = 0; k < 72; k++) {
          const ang = rot + (k / 72) * Math.PI * 2;
          const rIn = baseR * 1.03;
          const rOut = baseR * (k % 6 === 0 ? 1.08 : 1.05);
          ctx.beginPath();
          ctx.moveTo(cx + Math.cos(ang) * rIn, cy + Math.sin(ang) * rIn);
          ctx.lineTo(cx + Math.cos(ang) * rOut, cy + Math.sin(ang) * rOut);
          ctx.stroke();
        }

        // Whisper-thin full crosshair
        ctx.strokeStyle = "rgba(255, 255, 255, 0.045)";
        ctx.beginPath();
        ctx.moveTo(0, cy); ctx.lineTo(W, cy);
        ctx.moveTo(cx, 0); ctx.lineTo(cx, H);
        ctx.stroke();

        // Ultra-faint side matrix data columns (8% opacity)
        ctx.font = "500 12px " + MONO_FONT;
        ctx.fillStyle = "rgba(255, 255, 255, 0.048)";
        for (let row = 0; row < 20; row++) {
          const yy = 90 + row * ((H - 180) / 20);
          const hexL = Math.floor(pseudoRand(row * 13 + Math.floor(t * 8)) * 0xFFFFFF).toString(16).padStart(6, "0").toUpperCase();
          const hexR = Math.floor(pseudoRand(row * 29 + Math.floor(t * 8)) * 0xFFFFFF).toString(16).padStart(6, "0").toUpperCase();
          ctx.fillText("0x" + hexL + " · " + (row * 12).toString().padStart(3, "0"), 44, yy);
          ctx.fillText(hexR + " :: SYNC", W - 156, yy);
        }
        ctx.restore();
      } else if (mode === "cosmos" || mode === "warmnet") {
        // 半格宇宙 / Nico 同款: Deep Velvet Space + Subtle Breathing Ember/Star Particles
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        const tint = mode === "warmnet" ? "255, 196, 132" : "185, 215, 255";
        for (let i = 0; i < 34; i++) {
          const sx = (pseudoRand(i * 5.3) * W + Math.sin(t * 2 + i) * 14 + W) % W;
          const sy = (pseudoRand(i * 9.1) * H + Math.cos(t * 2 + i * 0.7) * 14 + H) % H;
          const sr = 0.9 + pseudoRand(i * 4.7) * 1.9;
          const al = 0.08 + 0.16 * Math.abs(Math.sin(t * Math.PI * 2 + i * 1.3));
          ctx.fillStyle = `rgba(${tint}, ${al.toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(sx, sy, sr, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      } else {
        // Paper / Daylight tactile ruling
        const stepPx = 56;
        ctx.strokeStyle = pal.grid;
        ctx.lineWidth = 1;
        ctx.beginPath();
        for (let x = 0; x < W; x += stepPx) { ctx.moveTo(x, 0); ctx.lineTo(x, H); }
        for (let y = 0; y < H; y += stepPx) { ctx.moveTo(0, y); ctx.lineTo(W, y); }
        ctx.stroke();
      }
    },

    beginFrame(ctx, opts) {
      return this.beginVibeStage(ctx, (opts && opts.clockT) || 0, opts);
    },

    withCamera(ctx, cam, fn) {
      const zoom = (cam && cam.zoom) || 1.0;
      const fx = (cam && cam.focusX !== undefined) ? cam.focusX : this.W / 2;
      const fy = (cam && cam.focusY !== undefined) ? cam.focusY : this.SAFE.cy;
      const prevZ = this._camZoom, prevX = this._camFocusX, prevY = this._camFocusY;
      this._camZoom = zoom;
      this._camFocusX = fx;
      this._camFocusY = fy;
      ctx.save();
      ctx.translate(this.W / 2, this.SAFE.cy);
      ctx.scale(zoom, zoom);
      ctx.translate(-fx, -fy);
      try { fn(); } finally {
        ctx.restore();
        this._camZoom = prevZ;
        this._camFocusX = prevX;
        this._camFocusY = prevY;
      }
    },

    cueCamera(ctx, cueIndex, cueProgress, stops, fn, clockT) {
      const def = { focusX: this.W / 2, focusY: this.SAFE.cy, zoom: 1.0 };
      const list = (Array.isArray(stops) && stops.length > 0) ? stops : [def];
      const interp = this.cueValue(cueIndex, cueProgress, list.map(s => ({
        focusX: s.focusX !== undefined ? s.focusX : this.W / 2,
        focusY: s.focusY !== undefined ? s.focusY : this.SAFE.cy,
        zoom: s.zoom !== undefined ? s.zoom : 1.0
      })), 0.42);

      let zoom = interp.zoom;
      if ((cueIndex || 0) === 0 && list[0] && list[0].entranceZoom) {
        zoom = lerp(list[0].entranceZoom, interp.zoom, springEval(clamp((cueProgress || 0) / 0.48, 0, 1), "gentle"));
      }
      const breathe = 1 + 0.008 * Math.sin((cueProgress || 0) * Math.PI * 2);
      const cam = {
        focusX: interp.focusX + 3.0 * Math.sin((cueProgress || 0) * Math.PI * 2),
        focusY: interp.focusY + 2.0 * Math.cos((cueProgress || 0) * Math.PI * 2),
        zoom: zoom * breathe
      };
      this.beginVibeStage(ctx, clockT !== undefined ? clockT : (cueIndex + cueProgress) * 0.33, {
        zoom: cam.zoom, camX: cam.focusX, camY: cam.focusY
      });
      this.withCamera(ctx, cam, () => fn(cam));
      return cam;
    },

    _registerBox(id, kind, x1, y1, x2, y2, checkSafe) {
      if (checkSafe === false) return;
      this._boxes.push({
        id: id || (kind + "_" + this._boxes.length),
        kind,
        x1: Math.round(x1), y1: Math.round(y1), x2: Math.round(x2), y2: Math.round(y2),
        zoom: this._camZoom
      });
    },

    getDiagnostics() {
      const overlaps = [];
      const outOfSafe = [];
      for (let i = 0; i < this._boxes.length; i++) {
        const a = this._boxes[i];
        if (a.zoom <= 1.12) {
          if (a.y1 < 36 || a.y2 > this.H - 72 || a.x1 < 16 || a.x2 > this.W - 16) {
            outOfSafe.push({ id: a.id, kind: a.kind, box: [a.x1, a.y1, a.x2, a.y2] });
          }
        }
        for (let j = i + 1; j < this._boxes.length; j++) {
          const b = this._boxes[j];
          const ix1 = Math.max(a.x1, b.x1), iy1 = Math.max(a.y1, b.y1);
          const ix2 = Math.min(a.x2, b.x2), iy2 = Math.min(a.y2, b.y2);
          if (ix2 > ix1 && iy2 > iy1) {
            const inter = (ix2 - ix1) * (iy2 - iy1);
            const minArea = Math.max(1, Math.min((a.x2 - a.x1) * (a.y2 - a.y1), (b.x2 - b.x1) * (b.y2 - b.y1)));
            if (inter / minArea > 0.16) {
              overlaps.push({ a: a.id, b: b.id, ratio: Number((inter / minArea).toFixed(3)) });
            }
          }
        }
      }
      return {
        box_count: this._boxes.length,
        cam_zoom: Number(this._camZoom.toFixed(3)),
        overlap_count: overlaps.length,
        out_of_safe_count: outOfSafe.length,
        overlaps,
        out_of_safe: outOfSafe
      };
    },

    /* =====================================================================
     * 10 Viral Vibe-Knowledge Visual Operators
     * ===================================================================== */

    drawCrispText(ctx, text, x, y, opts) {
      opts = opts || {};
      const pal = ACTIVE_PALETTE;
      const size = opts.size || 24;
      const weight = opts.weight || "600";
      const fontFam = opts.serif ? SERIF_FONT : (opts.mono ? MONO_FONT : (opts.font || SANS_FONT));
      ctx.save();
      if (opts.alpha !== undefined) ctx.globalAlpha *= clamp(opts.alpha, 0, 1);
      ctx.font = weight + " " + size + "px " + fontFam;
      ctx.textAlign = opts.align || "center";
      ctx.textBaseline = opts.baseline || "middle";
      if (opts.glow) {
        ctx.shadowColor = opts.glowColor || opts.color || pal.accentRed;
        ctx.shadowBlur = opts.glowBlur || 28;
      } else if (opts.halo !== false) {
        ctx.lineWidth = opts.strokeWidth || Math.max(2.5, size * 0.14);
        ctx.strokeStyle = opts.stroke || pal.textHalo;
        ctx.lineJoin = "round";
        ctx.strokeText(text, x, y);
      }
      ctx.fillStyle = opts.color || pal.textPrimary;
      ctx.fillText(text, x, y);
      ctx.restore();
    },

    drawHeroTitle(ctx, cfg) {
      // 导演Jensen《差 1 秒》同款: Giant Kinetic Title + Neon Accent Digit + Scramble-Decode Subtitle
      const pal = ACTIVE_PALETTE;
      const cx = cfg.x !== undefined ? cfg.x : this.W / 2;
      const cy = cfg.y !== undefined ? cfg.y : this.H * 0.43;
      const appear = cfg.appear !== undefined ? clamp(cfg.appear, 0, 1) : 1.0;
      if (appear <= 0.01) return;
      const sp = springEval(appear, "gentle");
      const size = cfg.size || 136;
      const parts = cfg.parts || [{ text: cfg.text || "", color: pal.textPrimary }];

      ctx.save();
      ctx.translate(cx, cy);
      const sc = lerp(0.90, 1.0, sp);
      ctx.scale(sc, sc);
      ctx.globalAlpha = clamp(appear * 1.4, 0, 1);

      const fontFam = cfg.serif ? SERIF_FONT : SANS_FONT;
      ctx.font = (cfg.weight || "700") + " " + size + "px " + fontFam;
      const widths = parts.map(p => ctx.measureText(p.text || "").width);
      const gap = cfg.partGap !== undefined ? cfg.partGap : 14;
      const totalW = widths.reduce((a, b) => a + b, 0) + gap * Math.max(0, parts.length - 1);

      this._registerBox(cfg.id || "hero_title", "title", cx - totalW / 2, cy - size * 0.55, cx + totalW / 2, cy + size * 0.75, cfg.checkSafe);

      let curX = -totalW / 2;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      parts.forEach((p, idx) => {
        ctx.save();
        if (p.glow) {
          ctx.shadowColor = p.glowColor || p.color || pal.accentRed;
          ctx.shadowBlur = 38;
        }
        ctx.fillStyle = p.color || pal.textPrimary;
        ctx.fillText(p.text || "", curX, 0);
        if (p.glow) ctx.fillText(p.text || "", curX, 0);
        ctx.restore();
        curX += widths[idx] + gap;
      });

      if (cfg.decodeSub) {
        const decP = cfg.decodeProgress !== undefined ? cfg.decodeProgress : clamp((appear - 0.12) / 0.88, 0, 1);
        const decoded = this.scrambleText(cfg.decodeSub, decP, cfg.seed || 7);
        ctx.font = "600 " + (cfg.subSize || 22) + "px " + MONO_FONT;
        ctx.fillStyle = cfg.subColor || pal.textSecondary;
        ctx.textAlign = "center";
        ctx.fillText(decoded.split("").join(" "), 0, size * 0.68);
      }
      ctx.restore();
    },

    drawSplitStatement(ctx, cfg) {
      // 导演Jensen《如果那天，你晚到 1 秒 / TA 就只是一个陌生人》同款上下情绪对比大字
      const pal = ACTIVE_PALETTE;
      const cx = cfg.x !== undefined ? cfg.x : this.W / 2;
      const topY = cfg.topY !== undefined ? cfg.topY : this.H * 0.23;
      const botY = cfg.bottomY !== undefined ? cfg.bottomY : this.H * 0.69;

      if (cfg.topParts || cfg.topText) {
        this.drawHeroTitle(ctx, {
          id: (cfg.id || "split") + "_top",
          x: cx, y: topY, size: cfg.topSize || 66,
          serif: cfg.serif, appear: cfg.topAppear !== undefined ? cfg.topAppear : 1,
          parts: cfg.topParts || [{ text: cfg.topText, color: pal.textPrimary }]
        });
      }
      if ((cfg.bottomParts || cfg.bottomText) && (cfg.bottomAppear === undefined || cfg.bottomAppear > 0.02)) {
        this.drawHeroTitle(ctx, {
          id: (cfg.id || "split") + "_bot",
          x: cx, y: botY, size: cfg.bottomSize || 52,
          serif: cfg.serif, appear: cfg.bottomAppear !== undefined ? cfg.bottomAppear : 1,
          parts: cfg.bottomParts || [{ text: cfg.bottomText, color: pal.accentRed, glow: true }]
        });
      }
    },

    drawGlowOrb(ctx, cfg) {
      // Multi-pass Additive-Bloom Star / Charge / Entity Node
      const pal = ACTIVE_PALETTE;
      const x = cfg.x, y = cfg.y;
      const r = cfg.r || 9;
      const haloR = cfg.haloR || r * 7.5;
      const col = cfg.color || "#FFFFFF";
      const appear = cfg.appear !== undefined ? clamp(cfg.appear, 0, 1) : 1.0;
      if (appear <= 0.01) return;
      const pulse = 1 + 0.12 * Math.sin((cfg.pulseT || 0) * Math.PI * 4);

      ctx.save();
      ctx.globalAlpha = appear;
      if (pal.isDark) ctx.globalCompositeOperation = "lighter";

      const g = ctx.createRadialGradient(x, y, r * 0.2, x, y, haloR * pulse);
      g.addColorStop(0, col);
      g.addColorStop(0.28, cfg.glowColor || col);
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g;
      ctx.globalAlpha = appear * (cfg.glowAlpha !== undefined ? cfg.glowAlpha : 0.62);
      ctx.beginPath();
      ctx.arc(x, y, haloR * pulse, 0, Math.PI * 2);
      ctx.fill();

      ctx.globalCompositeOperation = "source-over";
      ctx.globalAlpha = appear;
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();

      if (cfg.label) {
        this.drawCrispText(ctx, cfg.label, x, y + r + (cfg.labelDy || 28), {
          size: cfg.labelSize || 24,
          color: cfg.labelColor || pal.textSecondary,
          serif: cfg.serif !== false,
          weight: "500"
        });
      }
      ctx.restore();
    },

    drawEpicycles(ctx, cfg) {
      // 半格宇宙《300个圆写了一句》同款: Nested Fourier Harmonic Circles + Additive Golden Comet Trail
      const pal = ACTIVE_PALETTE;
      const cx = cfg.x !== undefined ? cfg.x : this.W / 2;
      const cy = cfg.y !== undefined ? cfg.y : this.H * 0.46;
      const progress = cfg.progress !== undefined ? cfg.progress : 0.5;
      const count = clamp(Math.round(cfg.count || 12), 1, 80);
      const baseR = cfg.baseR || 145;
      const trailCol = cfg.trailColor || pal.accentGold;
      const mode = cfg.shape || "pulse"; // "circle" | "astroid" | "pulse" | "heart"

      const harmonics = cfg.harmonics || [];
      if (harmonics.length === 0) {
        for (let k = 0; k < count; k++) {
          if (mode === "heart") {
            const freqs = [1, -1, 2, -2, 3, -3, 4, -4];
            const amps = [0.62, 0.34, 0.22, -0.14, 0.08, -0.05, 0.03, 0.02];
            const idx = k % freqs.length;
            const scale = k < freqs.length ? 1 : 0.25 / (k + 1);
            harmonics.push({ freq: freqs[idx] * (1 + Math.floor(k / 8)), amp: baseR * amps[idx] * scale, phase: -Math.PI / 2 });
          } else if (mode === "astroid") {
            const n = k === 0 ? 1 : (k === 1 ? -3 : (k * 2 + 1) * (k % 2 ? -1 : 1));
            const a = k === 0 ? baseR * 0.74 : (k === 1 ? baseR * 0.26 : baseR * 0.14 / (k + 1));
            harmonics.push({ freq: n, amp: a, phase: 0 });
          } else {
            // Square/chopper Fourier series: odd harmonics (1, 3, 5, 7...) -> visually proves how circles synthesize high-freq chopper pulses!
            const n = 2 * k + 1;
            harmonics.push({ freq: n, amp: baseR * (4 / (Math.PI * n)) * 0.78, phase: 0 });
          }
        }
      }

      const evalTip = theta => {
        let x = cx, y = cy;
        const joints = [[x, y]];
        for (let i = 0; i < harmonics.length; i++) {
          const h = harmonics[i];
          const ang = h.freq * theta + (h.phase || 0);
          x += h.amp * Math.cos(ang);
          y += h.amp * Math.sin(ang);
          joints.push([x, y, Math.abs(h.amp)]);
        }
        return { x, y, joints };
      };

      const maxTheta = progress * Math.PI * 2 * (cfg.turns || 1.15);
      const cur = evalTip(maxTheta);

      ctx.save();
      // 1. Hairline construction circles & radius arms
      for (let i = 0; i < cur.joints.length - 1; i++) {
        const x0 = cur.joints[i][0], y0 = cur.joints[i][1];
        const x1 = cur.joints[i + 1][0], y1 = cur.joints[i + 1][1];
        const rad = cur.joints[i + 1][2];
        if (rad < 0.8) continue;
        ctx.strokeStyle = pal.isDark ? "rgba(255, 255, 255, 0.15)" : "rgba(28, 25, 23, 0.16)";
        ctx.lineWidth = 1.1;
        ctx.beginPath();
        ctx.arc(x0, y0, rad, 0, Math.PI * 2);
        ctx.stroke();

        ctx.strokeStyle = pal.isDark ? "rgba(255, 255, 255, 0.28)" : "rgba(28, 25, 23, 0.30)";
        ctx.beginPath();
        ctx.moveTo(x0, y0);
        ctx.lineTo(x1, y1);
        ctx.stroke();
      }

      // 2. Additive-bloom golden comet trail (either 1D projected Fourier wave or 2D epicycle calligraphy)
      const trailSteps = 220;
      const spanTheta = Math.min(maxTheta, Math.PI * 2.4);
      const waveStartX = cx + baseR * 1.18;
      if (spanTheta > 0.02) {
        if (cfg.projectWaveX) {
          // Horizontal laser projection guide from rotating epicycle tip to waveform origin
          ctx.save();
          ctx.strokeStyle = "rgba(255, 255, 255, 0.26)";
          ctx.lineWidth = 1.3;
          ctx.setLineDash([5, 6]);
          ctx.beginPath();
          ctx.moveTo(cur.x, cur.y);
          ctx.lineTo(waveStartX, cur.y);
          ctx.stroke();
          ctx.restore();
        }

        if (pal.isDark) ctx.globalCompositeOperation = "lighter";
        for (let pass = 0; pass < 2; pass++) {
          ctx.strokeStyle = trailCol;
          ctx.globalAlpha = pass === 0 ? 0.28 : 0.95;
          ctx.lineWidth = pass === 0 ? 8.5 : 2.8;
          ctx.lineCap = "round";
          ctx.lineJoin = "round";
          ctx.beginPath();
          for (let s = 0; s <= trailSteps; s++) {
            const th = maxTheta - spanTheta + (s / trailSteps) * spanTheta;
            const pt = evalTip(th);
            const drawX = cfg.projectWaveX ? (waveStartX + (maxTheta - th) * cfg.projectWaveX) : pt.x;
            if (s === 0) ctx.moveTo(drawX, pt.y);
            else ctx.lineTo(drawX, pt.y);
          }
          ctx.stroke();
        }
      }
      ctx.restore();

      // 3. Glowing spark nib at tip (and at projected wave origin if projecting)
      this.drawGlowOrb(ctx, { x: cur.x, y: cur.y, r: 4.6, haloR: 32, color: trailCol, pulseT: progress * 3 });
      if (cfg.projectWaveX && spanTheta > 0.02) {
        this.drawGlowOrb(ctx, { x: waveStartX, y: cur.y, r: 4.0, haloR: 24, color: trailCol, pulseT: progress * 3 });
      }
      return cur;
    },

    drawBranchingNet(ctx, cfg) {
      // Nico 89.8万赞《人生是一张网》同款: Luminous Axis + Fracture Stamp + Organic Multi-Branch Star Net
      const pal = ACTIVE_PALETTE;
      const cx = cfg.x !== undefined ? cfg.x : this.W / 2;
      const yBottom = cfg.yBottom !== undefined ? cfg.yBottom : this.H * 0.78;
      const yTop = cfg.yTop !== undefined ? cfg.yTop : this.H * 0.20;
      const breakFrac = cfg.breakAt !== undefined ? cfg.breakAt : 0.32;
      const branchP = cfg.branchProgress !== undefined ? clamp(cfg.branchProgress, 0, 1) : 0.0;
      const trunkP = cfg.trunkProgress !== undefined ? clamp(cfg.trunkProgress, 0, 1) : 1.0;

      const breakY = lerp(yBottom, yTop, breakFrac);

      ctx.save();
      // Giant translucent background stamp (e.g. "击穿" / "落榜" / "死局")
      if (cfg.stampText && branchP > 0.02) {
        const stAlpha = clamp(Math.sin(clamp(branchP * 1.3, 0, 1) * Math.PI) * 0.42 + 0.16, 0, 0.46);
        ctx.save();
        ctx.font = "700 " + (cfg.stampSize || 128) + "px " + SERIF_FONT;
        ctx.fillStyle = pal.accentRed;
        ctx.globalAlpha = stAlpha;
        ctx.shadowColor = pal.accentRed;
        ctx.shadowBlur = 32;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(cfg.stampText, cx, breakY - 46);
        ctx.restore();
      }

      // Lower intact trunk + upper faded/broken ghost trunk
      const curTop = lerp(yBottom, yTop, trunkP);
      ctx.strokeStyle = pal.textPrimary;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.moveTo(cx, yBottom);
      ctx.lineTo(cx, branchP > 0.05 ? Math.max(curTop, breakY) : curTop);
      ctx.stroke();

      if (branchP > 0.05 && curTop < breakY) {
        ctx.strokeStyle = pal.textPrimary;
        ctx.globalAlpha = 0.16;
        ctx.setLineDash([5, 7]);
        ctx.beginPath();
        ctx.moveTo(cx, breakY - 14);
        ctx.lineTo(cx, curTop);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.globalAlpha = 1.0;
      }

      // Milestone nodes along trunk
      (cfg.nodes || []).forEach(nd => {
        const ny = lerp(yBottom, yTop, nd.at);
        if (ny < curTop - 4) return;
        const faded = branchP > 0.05 && nd.at > breakFrac + 0.02;
        this.drawGlowOrb(ctx, {
          x: cx, y: ny, r: faded ? 4 : 6, haloR: faded ? 14 : 32,
          color: pal.accentGold, appear: faded ? 0.25 : 1.0
        });
        if (nd.left) {
          this.drawCrispText(ctx, nd.left, cx - 26, ny, {
            align: "right", size: 21, serif: true, color: pal.textMuted, alpha: faded ? 0.28 : 0.85
          });
        }
        if (nd.right) {
          this.drawCrispText(ctx, nd.right, cx + 26, ny, {
            align: "left", size: 23, serif: true, color: pal.textPrimary, alpha: faded ? 0.28 : 1.0
          });
        }
      });

      // Organic branching constellation filaments sprouting from breakY!
      if (branchP > 0.02) {
        const branches = cfg.branches || [
          { dx: -175, dy: -125, label: "高频斩波", sub: [{ dx: -135, dy: -130, label: "微型磁芯" }, { dx: -30, dy: -155, label: "150kHz" }] },
          { dx: 185, dy: -115, label: "磁通隔空", sub: [{ dx: 45, dy: -150, label: "6mm隔离沟" }, { dx: 155, dy: -135, label: "零导线" }] },
          { dx: -280, dy: -45, label: "光耦反馈", sub: [{ dx: -120, dy: -115, label: "20.0V稳压" }] },
          { dx: 285, dy: -50, label: "物理绝缘", sub: [{ dx: 125, dy: -120, label: "安全快充" }] }
        ];

        branches.forEach((br, bi) => {
          const p1 = easeOutCubic(staggerEval(bi, branchP, 0.07, 0.45));
          if (p1 <= 0.01) return;
          const bx = cx + br.dx * p1, by = breakY + br.dy * p1;
          ctx.strokeStyle = pal.accentGold;
          ctx.globalAlpha = 0.78;
          ctx.lineWidth = 2.0;
          ctx.beginPath();
          ctx.moveTo(cx, breakY);
          ctx.quadraticCurveTo(cx + br.dx * 0.25 * p1, breakY + br.dy * 0.65 * p1, bx, by);
          ctx.stroke();
          ctx.globalAlpha = 1.0;

          this.drawGlowOrb(ctx, { x: bx, y: by, r: 4.5, haloR: 24, color: pal.accentGold, appear: p1 });
          if (br.label && p1 > 0.65) {
            this.drawCrispText(ctx, br.label, bx + (br.dx < 0 ? -16 : 16), by - 16, {
              align: br.dx < 0 ? "right" : "left", size: 20, serif: true, color: pal.textPrimary, alpha: (p1 - 0.65) / 0.35
            });
          }

          (br.sub || []).forEach((sb, si) => {
            const p2 = easeOutCubic(clamp((branchP - 0.38 - si * 0.10) / 0.48, 0, 1));
            if (p2 <= 0.01) return;
            const sx = bx + sb.dx * p2, sy = by + sb.dy * p2;
            ctx.strokeStyle = pal.accentBlue;
            ctx.globalAlpha = 0.62;
            ctx.lineWidth = 1.6;
            ctx.beginPath();
            ctx.moveTo(bx, by);
            ctx.lineTo(sx, sy);
            ctx.stroke();
            ctx.globalAlpha = 1.0;
            this.drawGlowOrb(ctx, { x: sx, y: sy, r: 3.8, haloR: 20, color: pal.accentBlue, appear: p2 });
            if (sb.label && p2 > 0.7) {
              this.drawCrispText(ctx, sb.label, sx, sy - 20, {
                size: 18, serif: true, color: pal.textSecondary, alpha: (p2 - 0.7) / 0.3
              });
            }
          });
        });
      }
      ctx.restore();
    },

    drawStickActor(ctx, cfg) {
      // 沃壤R-W 49.7万赞同款: Expressive Minimalist Chalk Line-Art Character
      const pal = ACTIVE_PALETTE;
      const x = cfg.x, y = cfg.y; // y is bottom torso/feet baseline
      const s = cfg.scale || 1.0;
      const pose = cfg.pose || "point"; // "point" | "push" | "think" | "awe"
      const t = cfg.pulseT || 0;
      const col = cfg.color || pal.textPrimary;
      const appear = cfg.appear !== undefined ? clamp(cfg.appear, 0, 1) : 1.0;
      if (appear <= 0.01) return;

      ctx.save();
      ctx.translate(x, y);
      ctx.scale(s, s);
      ctx.globalAlpha = appear;
      ctx.strokeStyle = col;
      ctx.lineWidth = 3.6;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";

      const breatheY = Math.sin(t * Math.PI * 2) * 3;

      // Minimal dome torso (signature 沃壤R-W half-dome coat silhouette)
      ctx.fillStyle = pal.isDark ? "rgba(244, 239, 230, 0.05)" : "rgba(28, 25, 23, 0.05)";
      ctx.beginPath();
      ctx.moveTo(-74, 0);
      ctx.bezierCurveTo(-70, -108 + breatheY, 70, -108 + breatheY, 74, 0);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Collar V-neck detail
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(-14, -82 + breatheY);
      ctx.lineTo(0, -60 + breatheY);
      ctx.lineTo(14, -82 + breatheY);
      ctx.stroke();

      // Round geometric head + warm hair cap
      const hx = pose === "push" ? 14 : 0;
      const hy = -138 + breatheY;
      ctx.lineWidth = 3.6;
      ctx.beginPath();
      ctx.arc(hx, hy, 40, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Hair cap crescent
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.arc(hx, hy, 40, Math.PI * 1.08, Math.PI * 1.88);
      ctx.closePath();
      ctx.fill();

      // Expressive minimalist eye + nose profile
      ctx.strokeStyle = col;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.arc(hx + 10, hy + 2, 7, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(hx + 40, hy - 2);
      ctx.lineTo(hx + 48, hy + 5);
      ctx.lineTo(hx + 39, hy + 9);
      ctx.stroke();

      // Pose arm + glowing chalk pointer!
      ctx.lineWidth = 3.2;
      if (pose === "point") {
        const px = 148, py = -92 + Math.sin(t * Math.PI * 4) * 5;
        ctx.beginPath();
        ctx.moveTo(46, -64 + breatheY);
        ctx.lineTo(98, -56 + breatheY);
        ctx.lineTo(px, py);
        ctx.stroke();
        // Glowing golden chalk wand
        ctx.strokeStyle = pal.accentGold;
        ctx.lineWidth = 4.2;
        ctx.beginPath();
        ctx.moveTo(px, py);
        ctx.lineTo(px + 22, py - 34);
        ctx.stroke();
      } else if (pose === "push") {
        const strain = Math.sin(t * Math.PI * 6) * 3;
        ctx.beginPath();
        ctx.moveTo(48, -68 + breatheY);
        ctx.lineTo(106 + strain, -74 + breatheY);
        ctx.moveTo(42, -46 + breatheY);
        ctx.lineTo(106 + strain, -50 + breatheY);
        ctx.stroke();
      }
      ctx.restore();
    },

    drawTactileSheet(ctx, cfg) {
      // 沃壤R-W《月考》同款微倾拟物纸张 / 题板
      const x = cfg.x, y = cfg.y, w = cfg.w || 310, h = cfg.h || 390;
      const tilt = cfg.tilt !== undefined ? cfg.tilt : -0.045;
      const appear = cfg.appear !== undefined ? clamp(cfg.appear, 0, 1) : 1.0;
      if (appear <= 0.01) return;
      const sp = springEval(appear, "gentle");

      this._registerBox(cfg.id || "sheet", "sheet", x - w / 2, y - h / 2, x + w / 2, y + h / 2, cfg.checkSafe);

      ctx.save();
      ctx.translate(x, y + (1 - sp) * 28);
      ctx.rotate(tilt);
      ctx.scale(0.9 + 0.1 * sp, 0.9 + 0.1 * sp);
      ctx.globalAlpha = appear;

      // Back stacked sheet
      ctx.fillStyle = "rgba(214, 206, 192, 0.45)";
      ctx.save();
      ctx.rotate(0.055);
      ctx.fillRect(-w / 2 + 18, -h / 2 + 10, w, h);
      ctx.restore();

      // Main warm ivory paper sheet
      ctx.shadowColor = "rgba(0, 0, 0, 0.52)";
      ctx.shadowBlur = 32;
      ctx.shadowOffsetY = 14;
      ctx.fillStyle = "#EAE2D3";
      ctx.fillRect(-w / 2, -h / 2, w, h);
      ctx.shadowColor = "transparent";
      ctx.shadowBlur = 0;
      ctx.shadowOffsetX = 0;
      ctx.shadowOffsetY = 0;

      // Serif heading
      ctx.fillStyle = "#1C1917";
      ctx.font = "700 36px " + SERIF_FONT;
      ctx.textAlign = "left";
      ctx.fillText(cfg.title || "50Hz 铁芯", -w / 2 + 34, -h / 2 + 58);

      ctx.strokeStyle = "rgba(28, 25, 23, 0.25)";
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.moveTo(-w / 2 + 32, -h / 2 + 80);
      ctx.lineTo(w / 2 - 32, -h / 2 + 80);
      ctx.stroke();

      const lines = cfg.lines || ["体积：砖头大小 (100%)", "损耗：笨重发热", "局限：1秒仅转 50 圈"];
      ctx.font = "600 21px " + SERIF_FONT;
      lines.forEach((ln, idx) => {
        const ly = -h / 2 + 132 + idx * 62;
        ctx.fillStyle = "#292524";
        ctx.fillText((idx + 1) + ". " + ln, -w / 2 + 34, ly);
        ctx.fillStyle = "rgba(28, 25, 23, 0.15)";
        ctx.fillRect(-w / 2 + 60, ly + 16, (w - 110) * (0.85 - idx * 0.12), 5);
      });
      ctx.restore();
    },

    drawSpiralStair(ctx, cfg) {
      // 沃壤R-W 49.7万赞收尾同款: 3D Perspective Wireframe Spiral Staircase ("螺旋上升")
      const pal = ACTIVE_PALETTE;
      const cx = cfg.x !== undefined ? cfg.x : this.W / 2;
      const cy = cfg.y !== undefined ? cfg.y : this.H * 0.50;
      const rx = cfg.rx || 210, ry = cfg.ry || 66;
      const height = cfg.h || 340;
      const turns = cfg.turns || 2.6;
      const prog = cfg.progress !== undefined ? clamp(cfg.progress, 0, 1) : 1.0;
      const rot = (cfg.pulseT || 0) * 0.7;

      ctx.save();
      const topY = cy - height / 2, botY = cy + height / 2;
      // Central column
      ctx.strokeStyle = pal.textPrimary;
      ctx.globalAlpha = 0.75;
      ctx.lineWidth = 2.4;
      ctx.strokeRect(cx - 10, topY - 16, 20, height + 32);

      const totalSteps = Math.round(44 * prog);
      let prevOuter = null, prevInner = null;
      for (let i = 0; i <= totalSteps; i++) {
        const u = i / 44;
        const ang = u * turns * Math.PI * 2 + rot;
        const y = lerp(botY, topY, u);
        const ox = cx + Math.cos(ang) * rx;
        const oy = y + Math.sin(ang) * ry;
        const ix = cx + Math.cos(ang) * 14;
        const iy = y + Math.sin(ang) * 5;

        ctx.strokeStyle = pal.accentGold;
        ctx.globalAlpha = 0.30 + 0.55 * (0.5 + 0.5 * Math.sin(ang));
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(ix, iy);
        ctx.lineTo(ox, oy);
        ctx.stroke();

        if (prevOuter) {
          ctx.strokeStyle = pal.textPrimary;
          ctx.lineWidth = 2.4;
          ctx.beginPath();
          ctx.moveTo(prevOuter[0], prevOuter[1]);
          ctx.lineTo(ox, oy);
          ctx.stroke();
        }
        prevOuter = [ox, oy];
        prevInner = [ix, iy];
      }

      if (prevOuter) {
        this.drawGlowOrb(ctx, { x: prevOuter[0], y: prevOuter[1] - 12, r: 5.5, haloR: 32, color: pal.accentGold });
      }
      ctx.restore();
    },

    drawAbyssCoils(ctx, cfg) {
      // Borderless Pure-Cinema Magnetic & Photon Chasm Metaphor (ZERO container box!)
      const pal = ACTIVE_PALETTE;
      const cx = cfg.x !== undefined ? cfg.x : this.W / 2;
      const cy = cfg.y !== undefined ? cfg.y : this.H * 0.47;
      const gapW = cfg.gapW || 170;
      const pulseT = cfg.pulseT || 0;
      const fluxP = cfg.flux !== undefined ? clamp(cfg.flux, 0, 1) : 1.0;
      const photonP = cfg.photons !== undefined ? clamp(cfg.photons, 0, 1) : 0.0;

      ctx.save();
      // 1. Central Golden Dielectric Chasm ("6.0 mm 真空物理深渊")
      const gx1 = cx - gapW / 2, gx2 = cx + gapW / 2;
      const topY = cy - 175, botY = cy + 175;
      ctx.strokeStyle = pal.accentGold;
      ctx.globalAlpha = 0.55;
      ctx.lineWidth = 1.6;
      ctx.setLineDash([5, 8]);
      ctx.beginPath();
      ctx.moveTo(gx1, topY); ctx.lineTo(gx1, botY);
      ctx.moveTo(gx2, topY); ctx.lineTo(gx2, botY);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.globalAlpha = 1.0;

      // Dimension double-arrow across the 6mm chasm
      if (cfg.gapLabel !== false) {
        this.drawCrispText(ctx, cfg.gapLabel || "6.0 mm 绝缘禁区", cx, topY - 26, {
          size: 21, serif: true, color: pal.accentGold
        });
      }

      // 2. Additive-Bloom Magnetic Flux Waves gently crossing the chasm!
      if (fluxP > 0.02) {
        ctx.save();
        if (pal.isDark) ctx.globalCompositeOperation = "lighter";
        for (let k = 0; k < 5; k++) {
          const ph = ((pulseT * 1.3 + k / 5) % 1.0 + 1.0) % 1.0;
          const rx = lerp(45, 310, ph);
          const ry = lerp(35, 148, ph);
          ctx.strokeStyle = pal.accentBlue;
          ctx.globalAlpha = (1 - ph) * 0.65 * fluxP;
          ctx.lineWidth = 2.6;
          ctx.beginPath();
          ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
          ctx.stroke();
        }
        ctx.restore();
      }

      // 3. Left High-Voltage Crimson Coil vs Right Safe Emerald Coil (floating directly in space!)
      const drawGlowingCoil = (wx, turns, col, isLeft) => {
        const ch = 220, step = ch / turns, y0 = cy - ch / 2;
        const dir = isLeft ? -1 : 1;
        ctx.save();
        if (pal.isDark) {
          ctx.shadowColor = col;
          ctx.shadowBlur = 22;
        }
        ctx.strokeStyle = col;
        ctx.lineWidth = 4.6;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(wx + dir * 130, y0);
        ctx.lineTo(wx, y0);
        ctx.moveTo(wx, y0 + ch);
        ctx.lineTo(wx + dir * 130, y0 + ch);
        ctx.stroke();

        for (let i = 0; i < turns; i++) {
          const ty = y0 + i * step;
          ctx.beginPath();
          ctx.ellipse(wx, ty + step * 0.5, 34, step * 0.56, 0,
            isLeft ? -Math.PI * 0.55 : Math.PI * 0.45,
            isLeft ? Math.PI * 0.55 : Math.PI * 1.55);
          ctx.stroke();
        }
        ctx.restore();
      };

      const lx = gx1 - 54, rx = gx2 + 54;
      drawGlowingCoil(lx, 6, pal.accentRed, true);
      drawGlowingCoil(rx, 3, pal.accentGreen, false);

      // Blocked HV lightning sparks bouncing harmlessly off the left chasm wall!
      if (cfg.blockLightning) {
        ctx.save();
        ctx.strokeStyle = pal.accentRed;
        ctx.shadowColor = pal.accentRed;
        ctx.shadowBlur = 16;
        ctx.lineWidth = 2.2;
        for (let s = 0; s < 2; s++) {
          const sy = cy + (s === 0 ? -48 : 52);
          ctx.beginPath();
          ctx.moveTo(lx + 24, sy);
          ctx.lineTo(lx + 42, sy - 9 + Math.sin(pulseT * 28 + s) * 8);
          ctx.lineTo(gx1 - 4, sy + 4);
          ctx.stroke();
        }
        ctx.restore();
      }

      // 4. Reverse Infrared Photon Stream shooting back across the chasm (feedback!)
      if (photonP > 0.02) {
        const py = cy + 128;
        this.drawGlowOrb(ctx, { x: rx + 10, y: py, r: 5, haloR: 28, color: pal.accentGreen, appear: photonP });
        this.drawGlowOrb(ctx, { x: lx - 10, y: py, r: 5, haloR: 28, color: pal.accentGold, appear: photonP });
        for (let p = 0; p < 5; p++) {
          const u = ((pulseT * 1.8 + p / 5) % 1.0 + 1.0) % 1.0;
          const px = lerp(rx, lx, u);
          this.drawGlowOrb(ctx, {
            x: px, y: py + Math.sin(u * Math.PI * 6) * 4,
            r: 3.6, haloR: 20, color: pal.accentBlue, appear: photonP
          });
        }
        this.drawCrispText(ctx, cfg.photonLabel || "红外光束逆向报信 · 实时锁死 20.00V", cx, py + 40, {
          size: 20, serif: true, color: pal.accentBlue, alpha: photonP
        });
      }

      if (cfg.leftLabel !== false) {
        this.drawCrispText(ctx, cfg.leftLabel || "220V 狂暴高压", lx - 72, cy + 152, {
          size: 23, serif: true, color: pal.accentRed
        });
      }
      if (cfg.rightLabel !== false) {
        this.drawCrispText(ctx, cfg.rightLabel || "20.0V 温柔直流", rx + 72, cy + 152, {
          size: 23, serif: true, color: pal.accentGreen
        });
      }
      ctx.restore();
    },

    drawEvolvingPath(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const pts = cfg.points || [];
      if (pts.length < 2) return;
      const prog = cfg.progress !== undefined ? clamp(cfg.progress, 0, 1) : 1.0;
      if (prog <= 0.005) return;

      const segs = [];
      let totalLen = 0;
      for (let i = 0; i < pts.length - 1; i++) {
        const len = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
        if (len > 0.01) {
          segs.push({ x1: pts[i][0], y1: pts[i][1], x2: pts[i + 1][0], y2: pts[i + 1][1], len, start: totalLen });
          totalLen += len;
        }
      }
      if (totalLen <= 0.1) return;

      const targetLen = totalLen * prog;
      const col = cfg.color || pal.accentGold;
      const lw = cfg.width || 2.8;

      const ptAt = d => {
        const cd = clamp(d, 0, totalLen);
        for (let i = 0; i < segs.length; i++) {
          const s = segs[i];
          if (cd <= s.start + s.len || i === segs.length - 1) {
            const u = clamp((cd - s.start) / s.len, 0, 1);
            return { x: lerp(s.x1, s.x2, u), y: lerp(s.y1, s.y2, u), ang: Math.atan2(s.y2 - s.y1, s.x2 - s.x1) };
          }
        }
        return { x: pts[0][0], y: pts[0][1], ang: 0 };
      };

      ctx.save();
      ctx.strokeStyle = col;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      if (cfg.glow && pal.isDark) {
        ctx.shadowColor = col;
        ctx.shadowBlur = 16;
      }
      ctx.beginPath();
      ctx.moveTo(segs[0].x1, segs[0].y1);
      for (let i = 0; i < segs.length; i++) {
        const s = segs[i];
        if (targetLen >= s.start + s.len) ctx.lineTo(s.x2, s.y2);
        else if (targetLen > s.start) {
          const u = (targetLen - s.start) / s.len;
          ctx.lineTo(lerp(s.x1, s.x2, u), lerp(s.y1, s.y2, u));
          break;
        }
      }
      ctx.stroke();

      if (typeof cfg.pulseT === "number" && (cfg.particles || 0) > 0 && prog > 0.15) {
        const n = cfg.particles;
        for (let k = 0; k < n; k++) {
          const u = ((cfg.pulseT + k / n) % 1.0 + 1.0) % 1.0;
          const p = ptAt(u * targetLen);
          this.drawGlowOrb(ctx, { x: p.x, y: p.y, r: 3.4, haloR: 18, color: cfg.particleColor || col });
        }
      }
      ctx.restore();
    }
  };

  window.K = window.AMVKit;
  window.VibeKit = window.AMVKit;

  /* =========================================================================
   * Manifest Lifecycle & Default 3-Beat Vibe Knowledge Showcase
   * ========================================================================= */
  const SCENE_MAP = {};
  let SUBTITLE_MOTION = "glide";
  let MANIFEST_DEFAULT_PALETTE = "theater";
  let MANIFEST_PALETTE_OVERRIDES = null;

  window.initStudioManifest = function(manifest) {
    if (!manifest) return;
    window.AMVKit.setStageSize(manifest.width || 1920, manifest.height || 1080);
    MANIFEST_DEFAULT_PALETTE = manifest.palette || "theater";
    MANIFEST_PALETTE_OVERRIDES = manifest.palette_overrides || null;
    window.AMVKit.setPalette(MANIFEST_DEFAULT_PALETTE, MANIFEST_PALETTE_OVERRIDES);
    if (manifest.subtitle_motion) SUBTITLE_MOTION = manifest.subtitle_motion;
    (manifest.scenes || []).forEach((sc, idx, arr) => {
      SCENE_MAP[sc.key] = Object.assign({ index: idx + 1, total: arr.length }, sc);
    });
  };

  function drawDefaultVibeScene(ctx, sc, tLocal, cueIndex, cueProgress, globalProgress) {
    const K = window.AMVKit;
    const pal = K.palette();

    if (sc.index === 1) {
      K.setPalette(sc.palette || "reticle");
      K.setWatermark("VIBE KNOWLEDGE ENGINE · KINETIC TYPOGRAPHY");
      K.beginVibeStage(ctx, globalProgress, { mode: "reticle" });
      K.drawHeroTitle(ctx, {
        y: K.H * 0.40,
        size: Math.round(K.W * 0.072),
        appear: K.subProgress(tLocal, 0.0, 0.35),
        parts: [
          { text: "差 ", color: "#F8FAFC" },
          { text: "1", color: "#FF334B", glow: true },
          { text: " 秒", color: "#F8FAFC" }
        ],
        decodeSub: "ONE SECOND · VIBE MOTION STUDIO",
        decodeProgress: K.subProgress(tLocal, 0.08, 0.72)
      });
      const sep = K.lerp(240, 96, K.easeInOutCubic(tLocal));
      K.drawGlowOrb(ctx, { x: K.W / 2 - sep, y: K.H * 0.66, r: 8, haloR: 62, color: "#FFFFFF", label: "代码", pulseT: tLocal });
      K.drawGlowOrb(ctx, { x: K.W / 2 + sep, y: K.H * 0.66, r: 6, haloR: 42, color: "#FF334B", label: "叙事", pulseT: tLocal });
    } else if (sc.index === 2) {
      K.setPalette(sc.palette || "cosmos");
      K.setWatermark("FOURIER SERIES · f(t) = Σ c_n · e^(i·n·t)");
      K.beginVibeStage(ctx, globalProgress, { mode: "cosmos" });
      K.drawEpicycles(ctx, {
        x: K.W * 0.42, y: K.H * 0.46,
        count: cueIndex === 0 ? 2 : 18,
        baseR: Math.min(K.W, K.H) * 0.16,
        shape: cueIndex === 0 ? "astroid" : "pulse",
        progress: tLocal,
        projectWaveX: K.W * 0.055
      });
    } else {
      K.setPalette(sc.palette || "theater");
      K.setWatermark("SPIRAL GROWTH · U-SHAPED COGNITION");
      K.beginVibeStage(ctx, globalProgress, { mode: "theater" });
      K.drawStickActor(ctx, { x: K.W * 0.27, y: K.H * 0.77, pose: "point", pulseT: tLocal * 2 });
      K.drawSpiralStair(ctx, { x: K.W * 0.60, y: K.H * 0.48, progress: K.subProgress(tLocal, 0.0, 0.85), pulseT: tLocal * 2 });
    }
  }

  window.renderSceneFrame = function(...args) {
    let sceneKey, tLocal, subtitle, globalProgress, cueElapsedSec, cueIndex, cueProgress;
    if (args.length >= 5 && typeof args[0] === "string" && typeof args[1] === "string") {
      [, sceneKey, tLocal, subtitle, globalProgress, cueElapsedSec, cueIndex, cueProgress] = args;
    } else {
      [sceneKey, tLocal, subtitle, globalProgress, cueElapsedSec, cueIndex, cueProgress] = args;
    }
    tLocal = Number(tLocal || 0);
    globalProgress = Number(globalProgress || 0);
    cueIndex = Number(cueIndex || 0);
    cueProgress = Number(cueProgress !== undefined ? cueProgress : tLocal);

    const sc = SCENE_MAP[sceneKey] || { index: 1, total: 1, key: sceneKey || "vibe_scene" };
    window.AMVKit.setPalette(
      sc.palette || MANIFEST_DEFAULT_PALETTE,
      sc.palette_overrides || MANIFEST_PALETTE_OVERRIDES
    );
    if (sc.watermark !== undefined) window.AMVKit.setWatermark(sc.watermark);

    const wrapEl = document.getElementById("sub-wrap");
    wrapEl.className = sc.subtitle_pos === "top" ? "pos-top" : "";

    const subEl = document.getElementById("sub-box");
    subEl.innerHTML = subtitle || "";
    if (SUBTITLE_MOTION !== "crisp" && typeof cueElapsedSec === "number") {
      const k = easeOutCubic(clamp(cueElapsedSec / 0.18, 0, 1));
      subEl.style.opacity = (0.15 + 0.85 * k).toFixed(3);
      subEl.style.transform = "translateY(" + ((1 - k) * 8).toFixed(2) + "px)";
    } else {
      subEl.style.opacity = "1";
      subEl.style.transform = "none";
    }

    const canvas = document.getElementById("hero-canvas");
    const ctx = canvas.getContext("2d");
    if (typeof window.drawCustomScene === "function") {
      window.drawCustomScene(ctx, sc, tLocal, cueIndex, cueProgress, window.AMVKit, globalProgress);
    } else {
      drawDefaultVibeScene(ctx, sc, tLocal, cueIndex, cueProgress, globalProgress);
    }
  };
</script>
</body>
</html>
"""
