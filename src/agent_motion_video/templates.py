"""Anti-AI-slop Motion Studio HTML5 Canvas templates, semantic theme palettes, and AMVKit diagram primitives.

Supports:
  - 4 studio-calibrated semantic palettes (`obsidian`, `paper`, `daylight`, `blueprint`) + custom overrides
  - Zero-dependency `window.AMVKit` high-level explainer primitives (`Camera`, `drawCard`, `drawFlowArrow`,
    `drawCallout`, `drawSignalPlot`, `drawCompareBars`, `drawCrispText`)
  - Automatic screen-space Safe-Zone (`y=[152..924]`) & bounding-box overlap telemetry (`AMVKit.getDiagnostics()`)
  - Zero-box `paint-order: stroke fill` outlined floating subtitles across both dark and light backgrounds
"""

from __future__ import annotations

import json
from pathlib import Path

from .beat_bgm import DEFAULT_BEAT_OFFSET_SEC, DEFAULT_BEAT_SEC
from .narration import DEFAULT_RATE, DEFAULT_VOICE, VIRAL_SHORT_RATE

SUPPORTED_PALETTES = ("obsidian", "paper", "daylight", "blueprint")

FULLBLEED_CINEMA_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>Agent Motion Video — Full-Bleed Explainer & Cinema Studio</title>
<style>
  :root {
    --bg-solid: #080A0D;
    --text-primary: #FFFFFF;
    --text-secondary: #CBD5E1;
    --text-muted: #94A3B8;
    --topic-color: #93C5FD;
    --pill-fg: #FBBF24;
    --pill-bg: rgba(251, 191, 36, 0.14);
    --pill-border: rgba(251, 191, 36, 0.55);
    --hud-bg: rgba(14, 18, 24, 0.86);
    --hud-border: rgba(255, 255, 255, 0.14);
    --banner-bg: rgba(14, 19, 26, 0.92);
    --banner-fg: #F8FAFC;
    --banner-accent: #34D399;
    --accent-gold: #FBBF24;
    --accent-green: #34D399;
    --accent-blue: #60A5FA;
    --prog-track: rgba(255, 255, 255, 0.14);
    --prog-fill: #FBBF24;
    --vignette-top: linear-gradient(180deg, rgba(6,8,11,0.92) 0%, rgba(6,8,11,0.56) 58%, rgba(6,8,11,0) 100%);
    --vignette-bottom: linear-gradient(0deg, rgba(6,8,11,0.94) 0%, rgba(6,8,11,0.64) 60%, rgba(6,8,11,0) 100%);
    --headline-shadow: 0 4px 18px rgba(0, 0, 0, 0.78);
    --sub-fill: #FFFFFF;
    --sub-stroke: rgba(6, 8, 12, 0.96);
    --sub-stroke-w: 8.5px;
    --sub-shadow: 0 4px 16px rgba(0, 0, 0, 0.88), 0 2px 4px rgba(0, 0, 0, 0.95);
    --sub-hl: #FBBF24;
    --sub-hl-green: #34D399;
    --sub-hl-blue: #60A5FA;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px;
    height: 1080px;
    overflow: hidden;
    background: var(--bg-solid);
    font-family: "Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", "Segoe UI", sans-serif;
    -webkit-font-smoothing: antialiased;
    font-variant-numeric: tabular-nums;
    color: var(--text-primary);
  }

  #stage {
    position: relative;
    width: 1920px;
    height: 1080px;
    background: var(--bg-solid);
  }

  #hero-canvas {
    position: absolute;
    inset: 0;
    width: 1920px;
    height: 1080px;
    display: block;
  }

  .vignette-top {
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 175px;
    background: var(--vignette-top);
    pointer-events: none;
    z-index: 3;
  }
  .vignette-bottom {
    position: absolute;
    bottom: 0; left: 0; right: 0;
    height: 235px;
    background: var(--vignette-bottom);
    pointer-events: none;
    z-index: 3;
  }

  #hud-top {
    position: absolute;
    top: 22px;
    left: 56px;
    right: 56px;
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    z-index: 6;
    pointer-events: none;
  }

  .hud-title-block {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .hud-kicker-row {
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .hud-stage-pill {
    font-family: Consolas, "JetBrains Mono", monospace;
    font-size: 19px;
    font-weight: 700;
    color: var(--pill-fg);
    background: var(--pill-bg);
    border: 1.5px solid var(--pill-border);
    padding: 3px 12px;
    border-radius: 4px;
    letter-spacing: 0.04em;
  }
  .hud-topic {
    font-size: 19px;
    font-weight: 700;
    color: var(--topic-color);
    letter-spacing: 0.01em;
  }
  .hud-headline {
    font-size: 42px;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: -0.015em;
    text-shadow: var(--headline-shadow);
  }

  .hud-metrics {
    display: flex;
    align-items: center;
    gap: 28px;
    background: var(--hud-bg);
    border: 1px solid var(--hud-border);
    border-radius: 8px;
    padding: 12px 26px;
  }
  .hud-m-item {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
  }
  .hud-m-divider {
    width: 1px;
    height: 46px;
    background: var(--hud-border);
  }
  .hud-m-val {
    font-size: 40px;
    font-weight: 700;
    line-height: 1.08;
    letter-spacing: -0.02em;
    color: var(--text-primary);
  }
  .hud-m-val.gold, .hud-m-val.amber { color: var(--accent-gold); }
  .hud-m-val.green { color: var(--accent-green); }
  .hud-m-val.blue { color: var(--accent-blue); }
  .hud-m-lbl {
    font-size: 17px;
    font-weight: 600;
    color: var(--text-secondary);
    margin-top: 3px;
  }

  #mode-banner {
    position: absolute;
    top: 112px;
    left: 56px;
    z-index: 6;
    display: none;
    align-items: center;
    gap: 10px;
    background: var(--banner-bg);
    border: 1.5px solid var(--banner-accent);
    border-radius: 6px;
    padding: 5px 15px;
    font-size: 20px;
    font-weight: 700;
    color: var(--banner-fg);
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22);
  }
  .mode-dot {
    width: 10px;
    height: 10px;
    border-radius: 2px;
    background: var(--banner-accent);
  }

  /* Zero-Box Floating Outlined Subtitles (adapts cleanly to both dark & warm-paper backgrounds) */
  #sub-wrap {
    position: absolute;
    bottom: 60px;
    left: 56px;
    right: 56px;
    display: flex;
    justify-content: center;
    z-index: 10;
    pointer-events: none;
  }
  #sub-box {
    background: transparent;
    border: none;
    box-shadow: none;
    padding: 0 12px;
    font-size: 46px;
    font-weight: 700;
    line-height: 1.32;
    color: var(--sub-fill);
    text-align: center;
    letter-spacing: 0.015em;
    paint-order: stroke fill;
    -webkit-text-stroke: var(--sub-stroke-w) var(--sub-stroke);
    text-shadow: var(--sub-shadow);
    max-width: 1780px;
  }
  #sub-box .hl {
    color: var(--sub-hl);
    padding: 0 3px;
    paint-order: stroke fill;
    -webkit-text-stroke: var(--sub-stroke-w) var(--sub-stroke);
  }
  #sub-box .hl-green, #sub-box .ok {
    color: var(--sub-hl-green);
    padding: 0 3px;
    paint-order: stroke fill;
    -webkit-text-stroke: var(--sub-stroke-w) var(--sub-stroke);
  }
  #sub-box .hl-blue, #sub-box .bl {
    color: var(--sub-hl-blue);
    padding: 0 3px;
    paint-order: stroke fill;
    -webkit-text-stroke: var(--sub-stroke-w) var(--sub-stroke);
  }

  #bottom-strip {
    position: absolute;
    bottom: 22px;
    left: 56px;
    right: 56px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    z-index: 8;
    font-family: Consolas, "Microsoft YaHei UI", monospace;
    font-size: 18px;
    font-weight: 700;
    color: var(--text-muted);
  }
  .prog-outer {
    width: 420px;
    height: 5px;
    background: var(--prog-track);
    border-radius: 3px;
    overflow: hidden;
  }
  #prog-inner {
    height: 100%;
    width: 0%;
    background: var(--prog-fill);
  }
</style>
</head>
<body>
<div id="stage">
  <canvas id="hero-canvas" width="1920" height="1080"></canvas>
  <div class="vignette-top"></div>
  <div class="vignette-bottom"></div>

  <div id="hud-top">
    <div class="hud-title-block">
      <div class="hud-kicker-row">
        <span class="hud-stage-pill" id="stage-pill">STAGE 01 / 03</span>
        <span class="hud-topic" id="topic-label">agent-motion-video · Multi-Palette Explainer Engine</span>
      </div>
      <div class="hud-headline" id="headline">满幅动态图解与无框描边字幕</div>
    </div>

    <div class="hud-metrics">
      <div class="hud-m-item">
        <div class="hud-m-val gold" id="m1-val">0.00 ms</div>
        <div class="hud-m-lbl" id="m1-lbl">采样级音画误差</div>
      </div>
      <div class="hud-m-divider"></div>
      <div class="hud-m-item">
        <div class="hud-m-val green" id="m2-val">4 套色板</div>
        <div class="hud-m-lbl" id="m2-lbl">按题材自由定制</div>
      </div>
    </div>
  </div>

  <div id="mode-banner">
    <span class="mode-dot" id="mode-dot"></span>
    <span id="mode-text">DETERMINISTIC EXPLAINER STAGE</span>
  </div>

  <div id="sub-wrap">
    <div id="sub-box">Ready</div>
  </div>

  <div id="bottom-strip">
    <span id="footer-left">MIT 开源：github.com/linxi27667/agent-motion-video</span>
    <div class="prog-outer"><div id="prog-inner"></div></div>
    <span id="zoom-readout">SAFE STAGE · 1.00x</span>
  </div>
</div>

<script>
  /* =========================================================================
   * 1. Semantic Theme Palettes (Motion Canvas / Remotion token architecture)
   * ========================================================================= */
  window.AMV_PALETTES = {
    obsidian: {
      name: "obsidian",
      isDark: true,
      bgSolid: "#080A0D",
      bgCenter: "#10161D",
      bgEdge: "#07090C",
      grid: "rgba(255, 255, 255, 0.035)",
      cardBg: "rgba(16, 23, 32, 0.94)",
      cardMutedBg: "rgba(11, 16, 22, 0.84)",
      cardBorder: "rgba(148, 163, 184, 0.34)",
      stageBg: "#0D161D",
      stageBorder: "#34D399",
      textPrimary: "#FFFFFF",
      textSecondary: "#CBD5E1",
      textMuted: "#94A3B8",
      textHalo: "rgba(7, 9, 12, 0.94)",
      topicColor: "#93C5FD",
      pillFg: "#FBBF24",
      pillBg: "rgba(251, 191, 36, 0.14)",
      pillBorder: "rgba(251, 191, 36, 0.55)",
      hudBg: "rgba(14, 18, 24, 0.86)",
      hudBorder: "rgba(255, 255, 255, 0.14)",
      bannerBg: "rgba(14, 19, 26, 0.92)",
      bannerFg: "#F8FAFC",
      accentBlue: "#60A5FA",
      accentGold: "#FBBF24",
      accentGreen: "#34D399",
      accentRed: "#F87171",
      lineNeutral: "#475569",
      progTrack: "rgba(255, 255, 255, 0.14)",
      progFill: "#FBBF24",
      vignetteTop: "linear-gradient(180deg, rgba(6,8,11,0.92) 0%, rgba(6,8,11,0.56) 58%, rgba(6,8,11,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(6,8,11,0.94) 0%, rgba(6,8,11,0.64) 60%, rgba(6,8,11,0) 100%)",
      headlineShadow: "0 4px 18px rgba(0, 0, 0, 0.78)",
      subFill: "#FFFFFF",
      subStroke: "rgba(6, 8, 12, 0.96)",
      subStrokeW: "8.5px",
      subShadow: "0 4px 16px rgba(0, 0, 0, 0.88), 0 2px 4px rgba(0, 0, 0, 0.95)",
      subHl: "#FBBF24",
      subHlGreen: "#34D399",
      subHlBlue: "#60A5FA"
    },
    paper: {
      name: "paper",
      isDark: false,
      bgSolid: "#FAF8F5",
      bgCenter: "#FDFCFA",
      bgEdge: "#EFECE4",
      grid: "rgba(17, 24, 39, 0.048)",
      cardBg: "#FFFFFF",
      cardMutedBg: "#F5F3EE",
      cardBorder: "#CBD5E1",
      stageBg: "#FFFFFF",
      stageBorder: "#94A3B8",
      textPrimary: "#111827",
      textSecondary: "#334155",
      textMuted: "#64748B",
      textHalo: "rgba(253, 252, 250, 0.96)",
      topicColor: "#1D4ED8",
      pillFg: "#B45309",
      pillBg: "rgba(217, 119, 6, 0.12)",
      pillBorder: "rgba(217, 119, 6, 0.45)",
      hudBg: "rgba(255, 255, 255, 0.92)",
      hudBorder: "#CBD5E1",
      bannerBg: "rgba(255, 255, 255, 0.95)",
      bannerFg: "#111827",
      accentBlue: "#1677FF",
      accentGold: "#D97706",
      accentGreen: "#059669",
      accentRed: "#DC2626",
      lineNeutral: "#94A3B8",
      progTrack: "rgba(17, 24, 39, 0.14)",
      progFill: "#1677FF",
      vignetteTop: "linear-gradient(180deg, rgba(250,248,245,0.95) 0%, rgba(250,248,245,0.68) 60%, rgba(250,248,245,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(244,241,234,0.96) 0%, rgba(244,241,234,0.72) 60%, rgba(244,241,234,0) 100%)",
      headlineShadow: "0 2px 8px rgba(255, 255, 255, 0.85)",
      subFill: "#111827",
      subStroke: "rgba(255, 255, 255, 0.98)",
      subStrokeW: "9.5px",
      subShadow: "0 3px 12px rgba(15, 23, 42, 0.16)",
      subHl: "#C2410C",
      subHlGreen: "#047857",
      subHlBlue: "#1D4ED8"
    },
    daylight: {
      name: "daylight",
      isDark: false,
      bgSolid: "#F3F6FA",
      bgCenter: "#F9FBFE",
      bgEdge: "#E5ECF4",
      grid: "rgba(15, 23, 42, 0.045)",
      cardBg: "#FFFFFF",
      cardMutedBg: "#F1F5F9",
      cardBorder: "#CBD5E1",
      stageBg: "#FFFFFF",
      stageBorder: "#94A3B8",
      textPrimary: "#111827",
      textSecondary: "#334155",
      textMuted: "#64748B",
      textHalo: "rgba(249, 251, 254, 0.96)",
      topicColor: "#1677FF",
      pillFg: "#1D4ED8",
      pillBg: "rgba(22, 119, 255, 0.10)",
      pillBorder: "rgba(22, 119, 255, 0.38)",
      hudBg: "rgba(255, 255, 255, 0.92)",
      hudBorder: "#CBD5E1",
      bannerBg: "rgba(255, 255, 255, 0.95)",
      bannerFg: "#111827",
      accentBlue: "#1677FF",
      accentGold: "#D97706",
      accentGreen: "#059669",
      accentRed: "#DC2626",
      lineNeutral: "#94A3B8",
      progTrack: "rgba(15, 23, 42, 0.14)",
      progFill: "#1677FF",
      vignetteTop: "linear-gradient(180deg, rgba(243,246,250,0.95) 0%, rgba(243,246,250,0.68) 60%, rgba(243,246,250,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(232,238,246,0.96) 0%, rgba(232,238,246,0.72) 60%, rgba(232,238,246,0) 100%)",
      headlineShadow: "0 2px 8px rgba(255, 255, 255, 0.85)",
      subFill: "#111827",
      subStroke: "rgba(255, 255, 255, 0.98)",
      subStrokeW: "9.5px",
      subShadow: "0 3px 12px rgba(15, 23, 42, 0.16)",
      subHl: "#C2410C",
      subHlGreen: "#047857",
      subHlBlue: "#1D4ED8"
    },
    blueprint: {
      name: "blueprint",
      isDark: true,
      bgSolid: "#0B192C",
      bgCenter: "#112744",
      bgEdge: "#07111E",
      grid: "rgba(125, 211, 252, 0.075)",
      cardBg: "rgba(12, 28, 48, 0.94)",
      cardMutedBg: "rgba(9, 20, 36, 0.84)",
      cardBorder: "rgba(125, 211, 252, 0.34)",
      stageBg: "#0D2038",
      stageBorder: "#38BDF8",
      textPrimary: "#F8FAFC",
      textSecondary: "#BAE6FD",
      textMuted: "#7DD3FC",
      textHalo: "rgba(7, 17, 30, 0.95)",
      topicColor: "#38BDF8",
      pillFg: "#FBBF24",
      pillBg: "rgba(251, 191, 36, 0.14)",
      pillBorder: "rgba(251, 191, 36, 0.55)",
      hudBg: "rgba(10, 22, 38, 0.88)",
      hudBorder: "rgba(125, 211, 252, 0.24)",
      bannerBg: "rgba(10, 24, 42, 0.94)",
      bannerFg: "#F8FAFC",
      accentBlue: "#38BDF8",
      accentGold: "#FBBF24",
      accentGreen: "#34D399",
      accentRed: "#FB7185",
      lineNeutral: "#3B6998",
      progTrack: "rgba(125, 211, 252, 0.18)",
      progFill: "#38BDF8",
      vignetteTop: "linear-gradient(180deg, rgba(7,17,30,0.92) 0%, rgba(7,17,30,0.56) 58%, rgba(7,17,30,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(7,17,30,0.94) 0%, rgba(7,17,30,0.64) 60%, rgba(7,17,30,0) 100%)",
      headlineShadow: "0 4px 18px rgba(0, 0, 0, 0.78)",
      subFill: "#FFFFFF",
      subStroke: "rgba(5, 11, 20, 0.96)",
      subStrokeW: "8.5px",
      subShadow: "0 4px 16px rgba(0, 0, 0, 0.88), 0 2px 4px rgba(0, 0, 0, 0.95)",
      subHl: "#FBBF24",
      subHlGreen: "#34D399",
      subHlBlue: "#38BDF8"
    }
  };

  let ACTIVE_PALETTE = window.AMV_PALETTES.obsidian;

  function applyPaletteToDom(pal) {
    ACTIVE_PALETTE = pal;
    const r = document.documentElement.style;
    r.setProperty("--bg-solid", pal.bgSolid);
    r.setProperty("--text-primary", pal.textPrimary);
    r.setProperty("--text-secondary", pal.textSecondary);
    r.setProperty("--text-muted", pal.textMuted);
    r.setProperty("--topic-color", pal.topicColor);
    r.setProperty("--pill-fg", pal.pillFg);
    r.setProperty("--pill-bg", pal.pillBg);
    r.setProperty("--pill-border", pal.pillBorder);
    r.setProperty("--hud-bg", pal.hudBg);
    r.setProperty("--hud-border", pal.hudBorder);
    r.setProperty("--banner-bg", pal.bannerBg);
    r.setProperty("--banner-fg", pal.bannerFg);
    r.setProperty("--banner-accent", pal.accentGreen);
    r.setProperty("--accent-gold", pal.accentGold);
    r.setProperty("--accent-green", pal.accentGreen);
    r.setProperty("--accent-blue", pal.accentBlue);
    r.setProperty("--prog-track", pal.progTrack);
    r.setProperty("--prog-fill", pal.progFill);
    r.setProperty("--vignette-top", pal.vignetteTop);
    r.setProperty("--vignette-bottom", pal.vignetteBottom);
    r.setProperty("--headline-shadow", pal.headlineShadow);
    r.setProperty("--sub-fill", pal.subFill);
    r.setProperty("--sub-stroke", pal.subStroke);
    r.setProperty("--sub-stroke-w", pal.subStrokeW);
    r.setProperty("--sub-shadow", pal.subShadow);
    r.setProperty("--sub-hl", pal.subHl);
    r.setProperty("--sub-hl-green", pal.subHlGreen);
    r.setProperty("--sub-hl-blue", pal.subHlBlue);
  }

  /* =========================================================================
   * 2. AMVKit: High-Level Explainer Primitives + Safe-Zone & Overlap Guard
   * ========================================================================= */
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const easeOutCubic = t => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
  const easeInOutCubic = t => {
    t = clamp(t, 0, 1);
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  };
  const easeOutBack = t => {
    t = clamp(t, 0, 1);
    const c1 = 1.70158, c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  };
  const subProgress = (t, t0, t1) => clamp((t - t0) / Math.max(1e-6, t1 - t0), 0, 1);

  window.AMVKit = {
    W: 1920,
    H: 1080,
    // Safe stage guaranteed clear of top HUD (0..145) and bottom floating subtitles (935..1080)
    SAFE: { x: 96, y: 154, w: 1728, h: 770, left: 96, top: 154, right: 1824, bottom: 924, cx: 960, cy: 539 },
    clamp, lerp, easeOutCubic, easeInOutCubic, easeOutBack, subProgress,
    _boxes: [],
    _camZoom: 1.0,

    palette() { return ACTIVE_PALETTE; },

    setPalette(nameOrObj, overrides) {
      const base = typeof nameOrObj === "string"
        ? (window.AMV_PALETTES[nameOrObj] || window.AMV_PALETTES.obsidian)
        : Object.assign({}, window.AMV_PALETTES.obsidian, nameOrObj || {});
      const merged = Object.assign({}, base, overrides || {});
      applyPaletteToDom(merged);
      return merged;
    },

    beginFrame(ctx, opts) {
      opts = opts || {};
      const pal = opts.palette || ACTIVE_PALETTE;
      this._boxes = [];
      this._camZoom = opts.zoom || 1.0;

      const grad = ctx.createRadialGradient(960, 540, 80, 960, 540, 1060);
      grad.addColorStop(0, pal.bgCenter);
      grad.addColorStop(1, pal.bgEdge);
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 1920, 1080);

      const stepPx = Math.max(24, Math.round((opts.gridStep || 48) * this._camZoom));
      ctx.strokeStyle = pal.grid;
      ctx.lineWidth = 1;
      const ox = (960 - (opts.camX || 960) * this._camZoom) % stepPx;
      const oy = (540 - (opts.camY || 540) * this._camZoom) % stepPx;
      ctx.beginPath();
      for (let x = ox; x < 1920; x += stepPx) { ctx.moveTo(x, 0); ctx.lineTo(x, 1080); }
      for (let y = oy; y < 1080; y += stepPx) { ctx.moveTo(0, y); ctx.lineTo(1920, y); }
      ctx.stroke();
    },

    _registerBox(id, kind, x1, y1, x2, y2, checkSafe) {
      if (checkSafe === false) return;
      this._boxes.push({
        id: id || (kind + "_" + this._boxes.length),
        kind,
        x1: Math.round(x1),
        y1: Math.round(y1),
        x2: Math.round(x2),
        y2: Math.round(y2),
        zoom: this._camZoom
      });
    },

    getDiagnostics() {
      const overlaps = [];
      const outOfSafe = [];
      for (let i = 0; i < this._boxes.length; i++) {
        const a = this._boxes[i];
        if (a.zoom <= 1.12) {
          if (a.y1 < 130 || a.y2 > 952 || a.x1 < 20 || a.x2 > 1900) {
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
        overlap_count: overlaps.length,
        out_of_safe_count: outOfSafe.length,
        overlaps,
        out_of_safe: outOfSafe
      };
    },

    withCamera(ctx, cam, fn) {
      const zoom = (cam && cam.zoom) || 1.0;
      const fx = (cam && cam.focusX !== undefined) ? cam.focusX : 960;
      const fy = (cam && cam.focusY !== undefined) ? cam.focusY : 539;
      const prevZoom = this._camZoom;
      this._camZoom = zoom;
      document.getElementById("zoom-readout").textContent =
        (ACTIVE_PALETTE.name.toUpperCase()) + " STAGE · " + zoom.toFixed(2) + "x";
      ctx.save();
      ctx.translate(960, 539);
      ctx.scale(zoom, zoom);
      ctx.translate(-fx, -fy);
      try { fn(); } finally {
        ctx.restore();
        this._camZoom = prevZoom;
      }
    },

    roundRectPath(ctx, x, y, w, h, r) {
      const rr = Math.min(r || 10, w / 2, h / 2);
      ctx.beginPath();
      ctx.moveTo(x + rr, y);
      ctx.arcTo(x + w, y, x + w, y + h, rr);
      ctx.arcTo(x + w, y + h, x, y + h, rr);
      ctx.arcTo(x, y + h, x, y, rr);
      ctx.arcTo(x, y, x + w, y, rr);
      ctx.closePath();
    },

    drawCrispText(ctx, text, x, y, opts) {
      opts = opts || {};
      const pal = ACTIVE_PALETTE;
      const size = opts.size || 22;
      const weight = opts.weight || "700";
      ctx.save();
      ctx.font = weight + " " + size + "px " + (opts.font || '"Microsoft YaHei UI", Consolas, sans-serif');
      ctx.textAlign = opts.align || "center";
      ctx.textBaseline = opts.baseline || "middle";
      if (opts.halo !== false) {
        ctx.lineWidth = opts.strokeWidth || Math.max(3.5, size * 0.22);
        ctx.strokeStyle = opts.stroke || pal.textHalo;
        ctx.lineJoin = "round";
        ctx.strokeText(text, x, y);
      }
      ctx.fillStyle = opts.color || pal.textPrimary;
      ctx.fillText(text, x, y);
      ctx.restore();
    },

    drawCard(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const appear = cfg.appear !== undefined ? clamp(cfg.appear, 0, 1) : 1.0;
      if (appear <= 0.01) return;

      const w = cfg.w || 320, h = cfg.h || 168;
      const liftY = (1 - easeOutCubic(appear)) * 16;
      const x1 = cfg.x - w / 2, y1 = cfg.y - h / 2 + liftY;
      const accent = cfg.accent || pal.accentBlue;

      this._registerBox(cfg.id || cfg.title, "card", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      ctx.save();
      ctx.globalAlpha = appear * (cfg.alpha !== undefined ? cfg.alpha : 1.0);
      ctx.shadowColor = pal.isDark ? "rgba(0,0,0,0.45)" : "rgba(15,23,42,0.08)";
      ctx.shadowBlur = 20;
      ctx.shadowOffsetY = 6;
      this.roundRectPath(ctx, x1, y1, w, h, cfg.radius || 12);
      ctx.fillStyle = cfg.fill || (cfg.active === false ? pal.cardMutedBg : pal.cardBg);
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;

      ctx.lineWidth = cfg.active === false ? 1.2 : 2.4;
      ctx.strokeStyle = cfg.active === false ? pal.cardBorder : accent;
      ctx.stroke();

      let curY = y1 + 28;
      if (cfg.tag) {
        ctx.fillStyle = accent;
        ctx.font = '700 15px Consolas, "Microsoft YaHei UI", monospace';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(cfg.tag, cfg.x, curY);
        curY += 32;
      } else {
        curY += 12;
      }

      if (cfg.title) {
        ctx.fillStyle = pal.textPrimary;
        ctx.font = '700 ' + (cfg.titleSize || 24) + 'px "Microsoft YaHei UI", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(cfg.title, cfg.x, curY);
        curY += 34;
      }

      if (cfg.subtitle) {
        ctx.fillStyle = pal.textSecondary;
        ctx.font = '600 ' + (cfg.subtitleSize || 17) + 'px "Microsoft YaHei UI", sans-serif';
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        const lines = String(cfg.subtitle).split("\\n");
        lines.forEach((ln, li) => {
          ctx.fillText(ln, cfg.x, curY + li * 24);
        });
      }

      if (typeof cfg.progress === "number") {
        const barW = w - 44;
        const bx = x1 + 22, by = y1 + h - 18;
        ctx.fillStyle = pal.progTrack;
        ctx.fillRect(bx, by, barW, 5);
        ctx.fillStyle = accent;
        ctx.fillRect(bx, by, barW * clamp(cfg.progress, 0, 1), 5);
      }
      ctx.restore();
    },

    drawFlowArrow(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const prog = cfg.progress !== undefined ? clamp(cfg.progress, 0, 1) : 1.0;
      if (prog <= 0.01) return;

      const x1 = cfg.x1, y1 = cfg.y1;
      const x2 = lerp(x1, cfg.x2, prog), y2 = lerp(y1, cfg.y2, prog);
      const col = cfg.color || pal.accentBlue;
      const lw = cfg.width || 3.4;

      ctx.save();
      ctx.strokeStyle = col;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      if (cfg.dashed) ctx.setLineDash([8, 6]);
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
      ctx.setLineDash([]);

      // Arrowhead
      const ang = Math.atan2(cfg.y2 - y1, cfg.x2 - x1);
      const head = cfg.headSize || 12;
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.moveTo(x2, y2);
      ctx.lineTo(x2 - head * Math.cos(ang - 0.42), y2 - head * Math.sin(ang - 0.42));
      ctx.lineTo(x2 - head * Math.cos(ang + 0.42), y2 - head * Math.sin(ang + 0.42));
      ctx.closePath();
      ctx.fill();

      // Animated traveling signal/energy particles
      if (typeof cfg.pulseT === "number" && prog > 0.25) {
        const count = cfg.particles || 2;
        for (let k = 0; k < count; k++) {
          const u = ((cfg.pulseT + k / count) % 1.0) * prog;
          const px = lerp(x1, cfg.x2, u), py = lerp(y1, cfg.y2, u);
          ctx.fillStyle = pal.accentGold;
          ctx.beginPath();
          ctx.arc(px, py, lw * 1.45, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      if (cfg.label && prog > 0.55) {
        const mx = lerp(x1, cfg.x2, 0.5), my = lerp(y1, cfg.y2, 0.5) + (cfg.labelDy || -18);
        this.drawCrispText(ctx, cfg.label, mx, my, { size: cfg.labelSize || 18, color: col });
      }
      ctx.restore();
    },

    drawCallout(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const appear = cfg.appear !== undefined ? easeOutCubic(cfg.appear) : 1.0;
      if (appear <= 0.01) return;

      const tx = cfg.targetX, ty = cfg.targetY;
      const col = cfg.color || pal.accentGold;
      const pulse = 1 + 0.08 * Math.sin((cfg.pulseT || 0) * Math.PI * 4);
      const r = (cfg.r || 34) * pulse;

      ctx.save();
      ctx.globalAlpha = appear;
      ctx.font = '700 22px "Microsoft YaHei UI", Consolas, sans-serif';
      const tw = ctx.measureText(cfg.label || "").width + 34;
      const th = 46;
      const lx = clamp(tx + (cfg.dx || 64), this.SAFE.left, this.SAFE.right - tw);
      const ly = clamp(ty + (cfg.dy || -68), this.SAFE.top, this.SAFE.bottom - th);

      this._registerBox(cfg.id || cfg.label, "callout", lx, ly, lx + tw, ly + th, cfg.checkSafe);

      ctx.strokeStyle = col;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.arc(tx, ty, r, 0, Math.PI * 2);
      ctx.stroke();

      const anchorX = lx + (lx > tx ? 0 : tw);
      ctx.beginPath();
      ctx.moveTo(tx + (lx > tx ? r * 0.7 : -r * 0.7), ty + (ly > ty ? r * 0.7 : -r * 0.7));
      ctx.lineTo(anchorX, ly + th / 2);
      ctx.stroke();

      this.roundRectPath(ctx, lx, ly, tw, th, 8);
      ctx.fillStyle = pal.cardBg;
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = pal.textPrimary;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(cfg.label || "", lx + 17, ly + th / 2 + 1);
      ctx.restore();
    },

    drawSignalPlot(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 760, h = cfg.h || 260;
      const x1 = cfg.x - w / 2, y1 = cfg.y - h / 2;
      this._registerBox(cfg.id || cfg.title || "plot", "plot", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      ctx.save();
      this.roundRectPath(ctx, x1, y1, w, h, 12);
      ctx.fillStyle = pal.cardBg;
      ctx.fill();
      ctx.lineWidth = 1.6;
      ctx.strokeStyle = pal.cardBorder;
      ctx.stroke();

      if (cfg.title) {
        ctx.fillStyle = pal.textSecondary;
        ctx.font = '700 17px "Microsoft YaHei UI", Consolas, sans-serif';
        ctx.textAlign = "left";
        ctx.fillText(cfg.title, x1 + 22, y1 + 30);
      }

      const px = x1 + 26, py = y1 + 52, pw = w - 52, ph = h - 74;
      ctx.strokeStyle = pal.grid;
      ctx.lineWidth = 1;
      for (let g = 1; g <= 3; g++) {
        const gy = py + (ph * g) / 4;
        ctx.beginPath();
        ctx.moveTo(px, gy);
        ctx.lineTo(px + pw, gy);
        ctx.stroke();
      }

      const maxU = cfg.reveal !== undefined ? clamp(cfg.reveal, 0, 1) : 1.0;
      const steps = Math.max(12, Math.round(180 * maxU));
      (cfg.series || []).forEach((s) => {
        ctx.strokeStyle = s.color || pal.accentBlue;
        ctx.lineWidth = s.width || 3.0;
        ctx.beginPath();
        for (let i = 0; i <= steps; i++) {
          const u = (i / 180);
          const val = typeof s.fn === "function" ? clamp(s.fn(u), -1, 1) : 0;
          const sx = px + u * pw;
          const sy = py + ph * 0.5 - val * (ph * 0.40);
          if (i === 0) ctx.moveTo(sx, sy);
          else ctx.lineTo(sx, sy);
        }
        ctx.stroke();
      });

      if (typeof cfg.playhead === "number") {
        const cx = px + clamp(cfg.playhead, 0, 1) * pw;
        ctx.strokeStyle = pal.accentGold;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(cx, py);
        ctx.lineTo(cx, py + ph);
        ctx.stroke();
      }
      ctx.restore();
    },

    drawCompareBars(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 760, h = cfg.h || 260;
      const x1 = cfg.x - w / 2, y1 = cfg.y - h / 2;
      const prog = cfg.progress !== undefined ? easeOutCubic(cfg.progress) : 1.0;
      this._registerBox(cfg.id || cfg.title || "bars", "bars", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      ctx.save();
      this.roundRectPath(ctx, x1, y1, w, h, 12);
      ctx.fillStyle = pal.cardBg;
      ctx.fill();
      ctx.lineWidth = 1.6;
      ctx.strokeStyle = pal.cardBorder;
      ctx.stroke();

      if (cfg.title) {
        ctx.fillStyle = pal.textPrimary;
        ctx.font = '700 20px "Microsoft YaHei UI", sans-serif';
        ctx.textAlign = "left";
        ctx.fillText(cfg.title, x1 + 26, y1 + 36);
      }

      const items = cfg.items || [];
      const topY = y1 + 68;
      const rowH = Math.min(58, (h - 82) / Math.max(1, items.length));
      const barLeft = x1 + 210;
      const barMaxW = w - 340;

      items.forEach((it, idx) => {
        const cy = topY + idx * rowH + rowH * 0.5;
        ctx.fillStyle = pal.textSecondary;
        ctx.font = '700 18px "Microsoft YaHei UI", sans-serif';
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(it.label || "", x1 + 26, cy);

        ctx.fillStyle = pal.progTrack;
        this.roundRectPath(ctx, barLeft, cy - 12, barMaxW, 24, 6);
        ctx.fill();

        const frac = clamp((it.value || 0) / Math.max(1e-6, it.max || 100), 0, 1) * prog;
        ctx.fillStyle = it.color || pal.accentBlue;
        this.roundRectPath(ctx, barLeft, cy - 12, Math.max(8, barMaxW * frac), 24, 6);
        ctx.fill();

        ctx.fillStyle = pal.textPrimary;
        ctx.font = '700 18px Consolas, "Microsoft YaHei UI", monospace';
        ctx.textAlign = "right";
        ctx.fillText(it.displayValue || String(it.value || ""), x1 + w - 26, cy);
      });
      ctx.restore();
    }
  };

  /* =========================================================================
   * 3. Manifest Lifecycle & Default Bookmark-Driven Explainer Stage
   * ========================================================================= */
  const SCENE_MAP = {};
  let SUBTITLE_MOTION = "crisp";

  window.initStudioManifest = function(manifest) {
    if (!manifest) return;
    window.AMVKit.setPalette(manifest.palette || "obsidian", manifest.palette_overrides);

    const topic = [manifest.brand, manifest.tag].filter(Boolean).join(" · ");
    if (topic) document.getElementById("topic-label").textContent = topic;
    if (manifest.footer) document.getElementById("footer-left").textContent = manifest.footer;
    if (manifest.viewport_title) document.getElementById("zoom-readout").textContent = manifest.viewport_title;
    if (manifest.subtitle_motion) SUBTITLE_MOTION = manifest.subtitle_motion;

    (manifest.scenes || []).forEach((sc, idx, arr) => {
      SCENE_MAP[sc.key] = Object.assign({ index: idx + 1, total: arr.length }, sc);
    });
  };

  function drawDefaultExplainerScene(ctx, sc, tLocal, cueIndex, cueProgress) {
    const K = window.AMVKit;
    const pal = K.palette();
    const zoom = sc.index === 1 ? K.lerp(1.16, 1.00, K.easeOutCubic(K.subProgress(tLocal, 0, 0.26))) : 1.00;

    K.beginFrame(ctx, { zoom });
    K.withCamera(ctx, { zoom, focusX: 960, focusY: 539 }, () => {
      if (sc.index === 1) {
        K.drawCard(ctx, {
          id: "c_in", x: 390, y: 410, w: 340, h: 175,
          tag: "STAGE 01 · INPUT", title: "语义主题色板",
          subtitle: "obsidian / paper\\ndaylight / blueprint",
          accent: pal.accentBlue, progress: tLocal
        });
        K.drawCard(ctx, {
          id: "c_mid", x: 960, y: 410, w: 360, h: 175,
          tag: "STAGE 02 · AMVKIT", title: "安全舞台与图元库",
          subtitle: "自动避让顶栏与底部字幕\\n零重叠框体碰撞自检",
          accent: pal.accentGreen, active: cueIndex >= 0, progress: tLocal
        });
        K.drawCard(ctx, {
          id: "c_out", x: 1530, y: 410, w: 340, h: 175,
          tag: "STAGE 03 · OUTPUT", title: "无框描边超清成片",
          subtitle: "8.5px 后置描边悬浮字幕\\n48kHz 逐句零漂移锁死",
          accent: pal.accentGold, active: cueIndex >= 1,
          appear: cueIndex >= 1 ? K.lerp(0.55, 1.0, K.easeOutCubic(cueProgress)) : 0.75
        });
        K.drawFlowArrow(ctx, { x1: 565, y1: 410, x2: 775, y2: 410, label: "主题令牌", color: pal.accentBlue, pulseT: tLocal * 2 });
        K.drawFlowArrow(ctx, { x1: 1145, y1: 410, x2: 1355, y2: 410, label: "cueIndex 卡点", color: pal.accentGreen, pulseT: tLocal * 2 });
        K.drawCompareBars(ctx, {
          id: "b_rate", x: 960, y: 725, w: 1120, h: 210,
          title: "AI 自动生成科普视频 · 排版一次通过率对比",
          progress: K.subProgress(tLocal, 0.08, 0.72),
          items: [
            { label: "裸写 Canvas 像素", value: 42, max: 100, displayValue: "42% (易重叠越界)", color: pal.lineNeutral },
            { label: "AMVKit + SafeZone", value: 96, max: 100, displayValue: "96% (零重叠防撞)", color: pal.accentGreen }
          ]
        });
      } else if (sc.index === 2) {
        K.drawSignalPlot(ctx, {
          id: "p_sync", x: 960, y: 415, w: 1260, h: 310,
          title: "48kHz 原子级语音包络 vs 中英切换死区消除 (280ms -> 40ms)",
          playhead: tLocal,
          series: [
            { color: pal.accentBlue, width: 3.2, fn: u => Math.sin(u * 26) * Math.exp(-((u * 5) % 1) * 1.4) * 0.82 },
            { color: pal.accentGreen, width: 2.6, fn: u => 0.45 * Math.cos(u * 18 - tLocal * 6) }
          ]
        });
        K.drawCallout(ctx, {
          id: "co_gap", targetX: 690, targetY: 380, dx: -360, dy: 245,
          label: "中英断口自动收紧至 40ms 自然连读", color: pal.accentBlue,
          appear: K.subProgress(tLocal, 0.05, 0.35), pulseT: tLocal
        });
        K.drawCallout(ctx, {
          id: "co_cue", targetX: 1230, targetY: 380, dx: 40, dy: 245,
          label: "呼吸气口中点帧级同步切词 (0.00ms)", color: pal.accentGreen,
          appear: cueIndex >= 1 ? K.easeOutCubic(cueProgress) : K.subProgress(tLocal, 0.45, 0.75), pulseT: tLocal
        });
      } else {
        K.drawCard(ctx, {
          id: "s_eq", x: 560, y: 430, w: 520, h: 210,
          tag: "AUDIO MASTERING", title: "1.65kHz -6dB 人声凹槽",
          subtitle: "配乐自动避让人声齿音区 + 动态侧链闪避\\n输出 48kHz / 320kbps 清澈母带",
          accent: pal.accentBlue, progress: tLocal
        });
        K.drawCard(ctx, {
          id: "s_qa", x: 1360, y: 430, w: 520, h: 210,
          tag: "CONTACT SHEET & AUDIT", title: "4x4 关键帧拼图与碰撞门禁",
          subtitle: "一键直出 16 宫格全局缩略图\\n自动拦截黑帧、AI 腔配色与框体重叠",
          accent: pal.accentGreen, active: cueIndex >= 1 || tLocal > 0.4, progress: tLocal
        });
        K.drawFlowArrow(ctx, { x1: 825, y1: 430, x2: 1095, y2: 430, label: "amv audit --check-layout", color: pal.accentGold, pulseT: tLocal * 2 });
      }
    });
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

    const sc = SCENE_MAP[sceneKey] || {
      index: 1,
      total: 1,
      title: sceneKey || "Full-Bleed Explainer Stage",
      metrics: [
        { label: "采样级音画误差", value: "0.00 ms", tone: "gold" },
        { label: "排版防撞门禁", value: "SafeZone", tone: "green" }
      ]
    };

    if (sc.palette) window.AMVKit.setPalette(sc.palette, sc.palette_overrides);

    const idxStr = String(sc.index || 1).padStart(2, "0");
    const totStr = String(sc.total || 1).padStart(2, "0");
    document.getElementById("stage-pill").textContent = sc.step_label || ("STAGE " + idxStr + " / " + totStr);
    document.getElementById("headline").textContent = sc.title || sceneKey;

    const m = sc.metrics || [];
    if (m[0]) {
      document.getElementById("m1-val").textContent = m[0].value || "";
      document.getElementById("m1-lbl").textContent = m[0].label || "";
      document.getElementById("m1-val").className = "hud-m-val " + (m[0].tone || "gold");
    }
    if (m[1]) {
      document.getElementById("m2-val").textContent = m[1].value || "";
      document.getElementById("m2-lbl").textContent = m[1].label || "";
      document.getElementById("m2-val").className = "hud-m-val " + (m[1].tone || "green");
    }

    const mb = document.getElementById("mode-banner");
    if (sc.banner) {
      mb.style.display = "flex";
      document.getElementById("mode-text").textContent = sc.banner;
    } else {
      mb.style.display = "none";
    }

    const subEl = document.getElementById("sub-box");
    subEl.innerHTML = subtitle || "";
    if (SUBTITLE_MOTION === "glide" && typeof cueElapsedSec === "number") {
      const k = easeOutCubic(clamp(cueElapsedSec / 0.12, 0, 1));
      subEl.style.opacity = (0.35 + 0.65 * k).toFixed(3);
      subEl.style.transform = "translateY(" + ((1 - k) * 6).toFixed(2) + "px)";
    } else {
      subEl.style.opacity = "1";
      subEl.style.transform = "none";
    }

    document.getElementById("prog-inner").style.width = clamp(globalProgress * 100, 0, 100).toFixed(1) + "%";

    const canvas = document.getElementById("hero-canvas");
    const ctx = canvas.getContext("2d");
    if (typeof window.drawCustomScene === "function") {
      window.drawCustomScene(ctx, sc, tLocal, cueIndex, cueProgress, window.AMVKit);
    } else {
      drawDefaultExplainerScene(ctx, sc, tLocal, cueIndex, cueProgress);
    }
  };

  window.renderFullBleed = window.renderSceneFrame;
</script>
</body>
</html>
"""

STUDIO_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>Agent Motion Video Studio</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px;
    height: 1080px;
    overflow: hidden;
    font-family: "Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", "Segoe UI", sans-serif;
    -webkit-font-smoothing: antialiased;
    font-variant-numeric: tabular-nums;
    background: #0E1013;
  }

  #app {
    display: flex;
    width: 1920px;
    height: 1080px;
  }

  #left-panel {
    width: 630px;
    height: 1080px;
    background: #FFFFFF;
    border-right: 1px solid #E5E7EB;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 44px 44px 38px 44px;
    color: #111827;
    position: relative;
    z-index: 5;
  }

  .top-brand {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 18px;
    border-bottom: 1px solid #E5E7EB;
  }
  .brand-name {
    font-size: 18px;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: #111827;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .brand-dot {
    width: 8px;
    height: 8px;
    background: #1677FF;
    border-radius: 2px;
  }
  .topic-tag {
    font-size: 13px;
    font-weight: 600;
    color: #1677FF;
    background: #F0F7FF;
    border: 1px solid #BFDBFE;
    padding: 4px 10px;
    border-radius: 4px;
    white-space: nowrap;
  }

  .scene-body {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 22px;
  }
  .step-index {
    font-family: Consolas, "JetBrains Mono", monospace;
    font-size: 14px;
    font-weight: 700;
    color: #1677FF;
    letter-spacing: 0.04em;
  }
  .scene-title {
    font-size: 32px;
    font-weight: 700;
    line-height: 1.28;
    color: #111827;
    letter-spacing: -0.02em;
  }
  .scene-desc {
    font-size: 17px;
    line-height: 1.62;
    color: #4B5563;
  }

  .code-box {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
    padding: 16px 18px;
    font-family: Consolas, "JetBrains Mono", "Microsoft YaHei UI", monospace;
    font-size: 14px;
    line-height: 1.65;
    color: #1E293B;
    white-space: pre-wrap;
    overflow-wrap: break-word;
  }

  .metrics-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    border-top: 1px solid #E5E7EB;
    border-left: 1px solid #E5E7EB;
  }
  .metric-cell {
    padding: 14px 16px;
    border-right: 1px solid #E5E7EB;
    border-bottom: 1px solid #E5E7EB;
    background: #FFFFFF;
  }
  .metric-label {
    font-size: 13px;
    color: #64748B;
    margin-bottom: 4px;
  }
  .metric-val {
    font-size: 24px;
    font-weight: 700;
    color: #111827;
    letter-spacing: -0.02em;
  }
  .metric-val.blue { color: #1677FF; }
  .metric-val.green { color: #059669; }
  .metric-val.amber, .metric-val.gold { color: #D97706; }

  .left-footer {
    padding-top: 14px;
    border-top: 1px solid #E5E7EB;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
    color: #64748B;
  }
  .progress-track {
    width: 180px;
    height: 3px;
    background: #E5E7EB;
    overflow: hidden;
  }
  .progress-fill {
    height: 100%;
    background: #1677FF;
    width: 0%;
  }

  #right-stage {
    width: 1290px;
    height: 1080px;
    background: #0E1013;
    position: relative;
    display: flex;
    flex-direction: column;
  }
  .stage-topbar {
    height: 48px;
    background: #15181D;
    border-bottom: 1px solid #262B34;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 24px;
    color: #F0F2F5;
    font-size: 13px;
    font-family: Consolas, "JetBrains Mono", monospace;
    z-index: 4;
  }
  .status-group {
    display: flex;
    align-items: center;
    gap: 18px;
  }
  .status-item {
    display: flex;
    align-items: center;
    gap: 6px;
    color: #D1D5DB;
  }
  .sdot { width: 8px; height: 8px; border-radius: 1px; }

  #stage-canvas {
    width: 1290px;
    height: 1032px;
    display: block;
  }

  #subtitle-wrap {
    position: absolute;
    bottom: 36px;
    left: 48px;
    right: 48px;
    display: flex;
    justify-content: center;
    pointer-events: none;
    z-index: 10;
  }
  #subtitle-box {
    background: transparent;
    border: none;
    box-shadow: none;
    padding: 0 12px;
    color: #FFFFFF;
    font-size: 32px;
    font-weight: 700;
    line-height: 1.38;
    text-align: center;
    paint-order: stroke fill;
    -webkit-text-stroke: 7px rgba(6, 8, 12, 0.96);
    text-shadow: 0 3px 14px rgba(0, 0, 0, 0.92), 0 1px 3px rgba(0, 0, 0, 0.98);
    max-width: 1180px;
  }
  #subtitle-box .hl {
    color: #FBBF24;
    padding: 0 2px;
    paint-order: stroke fill;
    -webkit-text-stroke: 7px rgba(6, 8, 12, 0.96);
  }
  #subtitle-box .hl-green {
    color: #34D399;
    padding: 0 2px;
    paint-order: stroke fill;
    -webkit-text-stroke: 7px rgba(6, 8, 12, 0.96);
  }
</style>
</head>
<body>
<div id="app">
  <div id="left-panel">
    <div class="top-brand">
      <div class="brand-name"><span class="brand-dot"></span><span id="brand-badge">agent-motion-video</span></div>
      <div class="topic-tag" id="topic-tag">1080p 30fps Deterministic</div>
    </div>

    <div class="scene-body">
      <div class="step-index" id="step-idx">CHAPTER 01 / 03</div>
      <div class="scene-title" id="scene-title">Deterministic Canvas Engine</div>
      <div class="scene-desc" id="scene-desc">Frame-exact headless rendering without screen-recording jitter.</div>
      <div class="code-box" id="code-box">$ amv render --manifest manifest.json --out demo.mp4</div>
      <div class="metrics-grid" id="metrics-grid"></div>
    </div>

    <div class="left-footer">
      <span id="footer-text">github.com/linxi27667/agent-motion-video · MIT</span>
      <div class="progress-track"><div class="progress-fill" id="prog-fill"></div></div>
    </div>
  </div>

  <div id="right-stage">
    <div class="stage-topbar">
      <div id="stage-doc-title">MOTION TELEMETRY VIEWPORT — 1920x1080 YUV420P</div>
      <div class="status-group">
        <div class="status-item"><span class="sdot" style="background:#1677FF"></span>CANVAS</div>
        <div class="status-item"><span class="sdot" style="background:#2EB872"></span>ATOMIC-SYNC 48kHz</div>
        <div class="status-item"><span class="sdot" style="background:#E5A032"></span>VOCAL-POCKET -6dB</div>
      </div>
    </div>
    <canvas id="stage-canvas" width="1290" height="1032"></canvas>
    <div id="subtitle-wrap">
      <div id="subtitle-box">Ready</div>
    </div>
  </div>
</div>

<script>
  const SCENE_MAP = {};
  let META = {
    brand: "agent-motion-video",
    tag: "1080p 30fps Deterministic",
    footer: "github.com/linxi27667/agent-motion-video · MIT",
    viewport_title: "MOTION TELEMETRY VIEWPORT — 1920x1080 YUV420P"
  };

  window.initStudioManifest = function(manifest) {
    if (!manifest) return;
    if (manifest.brand) META.brand = manifest.brand;
    if (manifest.tag) META.tag = manifest.tag;
    if (manifest.footer) META.footer = manifest.footer;
    if (manifest.viewport_title) META.viewport_title = manifest.viewport_title;

    document.getElementById("brand-badge").textContent = META.brand;
    document.getElementById("topic-tag").textContent = META.tag;
    document.getElementById("footer-text").textContent = META.footer;
    document.getElementById("stage-doc-title").textContent = META.viewport_title;

    const scenes = manifest.scenes || [];
    scenes.forEach((sc, idx) => {
      SCENE_MAP[sc.key] = Object.assign({ index: idx + 1, total: scenes.length }, sc);
    });
  };

  function setMetrics(metrics) {
    const grid = document.getElementById("metrics-grid");
    grid.innerHTML = "";
    (metrics || []).slice(0, 4).forEach((m) => {
      const cell = document.createElement("div");
      cell.className = "metric-cell";
      const lbl = document.createElement("div");
      lbl.className = "metric-label";
      lbl.textContent = m.label || "";
      const val = document.createElement("div");
      val.className = "metric-val" + (m.tone ? " " + m.tone : "");
      val.textContent = m.value || "";
      cell.appendChild(lbl);
      cell.appendChild(val);
      grid.appendChild(cell);
    });
  }

  function drawPrecisionViewport(ctx, W, H, sceneIdx, tLocal, globalProgress) {
    ctx.fillStyle = "#0E1013";
    ctx.fillRect(0, 0, W, H);

    ctx.strokeStyle = "#181C22";
    ctx.lineWidth = 1;
    for (let x = 0; x <= W; x += 40) {
      ctx.beginPath();
      ctx.moveTo(x + 0.5, 0);
      ctx.lineTo(x + 0.5, H);
      ctx.stroke();
    }
    for (let y = 0; y <= H; y += 40) {
      ctx.beginPath();
      ctx.moveTo(0, y + 0.5);
      ctx.lineTo(W, y + 0.5);
      ctx.stroke();
    }

    const stages = [
      { id: "01", title: "ATOMIC TTS", sub: "48kHz Pause Tightener", color: "#1677FF" },
      { id: "02", title: "STROKE SUB", sub: "Zero-Box 8.5px Outline", color: "#2EB872" },
      { id: "03", title: "CANVAS STEP", sub: "Deterministic tLocal [0..1]", color: "#E5A032" },
      { id: "04", title: "VOCAL POCKET", sub: "1.65kHz -6dB + Ducking", color: "#38BDF8" }
    ];

    const boxW = 246;
    const boxH = 142;
    const gap = 46;
    const startX = Math.round((W - (stages.length * boxW + (stages.length - 1) * gap)) / 2);
    const centerY = 290;

    for (let i = 0; i < stages.length - 1; i++) {
      const x1 = startX + i * (boxW + gap) + boxW;
      const x2 = x1 + gap;
      ctx.strokeStyle = "#2A303C";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(x1, centerY);
      ctx.lineTo(x2, centerY);
      ctx.stroke();

      const pkt = (tLocal * 3.0 + i * 0.33) % 1.0;
      const px = x1 + pkt * gap;
      ctx.fillStyle = stages[i].color;
      ctx.fillRect(px - 4, centerY - 4, 8, 8);
    }

    stages.forEach((st, idx) => {
      const bx = startX + idx * (boxW + gap);
      const by = centerY - boxH / 2;
      const active = ((sceneIdx - 1) % stages.length) === idx || tLocal > (idx * 0.22);

      ctx.fillStyle = active ? "#161B22" : "#12151A";
      ctx.strokeStyle = active ? st.color : "#262B34";
      ctx.lineWidth = active ? 2 : 1;
      ctx.fillRect(bx, by, boxW, boxH);
      ctx.strokeRect(bx, by, boxW, boxH);

      ctx.fillStyle = st.color;
      ctx.font = "700 13px Consolas, monospace";
      ctx.fillText("STAGE " + st.id, bx + 18, by + 32);

      ctx.fillStyle = "#F3F4F6";
      ctx.font = "700 21px 'Segoe UI', sans-serif";
      ctx.fillText(st.title, bx + 18, by + 68);

      ctx.fillStyle = "#9CA3AF";
      ctx.font = "400 14px 'Segoe UI', sans-serif";
      ctx.fillText(st.sub, bx + 18, by + 98);

      const barW = Math.round((boxW - 36) * Math.min(1, Math.max(0.15, (tLocal * 1.25) - idx * 0.12)));
      ctx.fillStyle = "#222730";
      ctx.fillRect(bx + 18, by + 116, boxW - 36, 5);
      ctx.fillStyle = st.color;
      ctx.fillRect(bx + 18, by + 116, Math.max(0, barW), 5);
    });

    const scopeX = startX;
    const scopeY = 460;
    const scopeW = stages.length * boxW + (stages.length - 1) * gap;
    const scopeH = 380;

    ctx.fillStyle = "#13171D";
    ctx.strokeStyle = "#262B34";
    ctx.lineWidth = 1;
    ctx.fillRect(scopeX, scopeY, scopeW, scopeH);
    ctx.strokeRect(scopeX, scopeY, scopeW, scopeH);

    ctx.fillStyle = "#9CA3AF";
    ctx.font = "600 13px Consolas, monospace";
    ctx.fillText(
      "SIDECHAIN ENVELOPE & SAMPLE LOCK   tLocal=" + tLocal.toFixed(3) + "   global=" + (globalProgress * 100).toFixed(1) + "%",
      scopeX + 20,
      scopeY + 30
    );

    const nBeats = 12;
    for (let b = 0; b <= nBeats; b++) {
      const gx = scopeX + 24 + ((scopeW - 48) * b) / nBeats;
      ctx.strokeStyle = b % 4 === 0 ? "#2D3646" : "#1C212B";
      ctx.beginPath();
      ctx.moveTo(gx, scopeY + 52);
      ctx.lineTo(gx, scopeY + scopeH - 26);
      ctx.stroke();
    }

    const midVo = scopeY + 145;
    const midBgm = scopeY + 285;
    const innerW = scopeW - 48;

    ctx.strokeStyle = "#1677FF";
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (let i = 0; i <= 240; i++) {
      const u = i / 240;
      const x = scopeX + 24 + u * innerW;
      const phase = (u * 14 + tLocal * 8.0 + sceneIdx);
      const speechGate = (u > 0.08 && u < 0.88) ? 1.0 : 0.08;
      const amp = speechGate * (28 * Math.sin(phase * 2.3) * Math.cos(phase * 0.7));
      const y = midVo + amp;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();

    ctx.strokeStyle = "#2EB872";
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (let i = 0; i <= 240; i++) {
      const u = i / 240;
      const x = scopeX + 24 + u * innerW;
      const speechGate = (u > 0.08 && u < 0.88) ? 0.34 : 1.0;
      const beatPulse = Math.exp(-((u * 12) % 1.0) * 3.2);
      const amp = speechGate * (36 * beatPulse * Math.sin((u * 28 - tLocal * 6.0) * Math.PI));
      const y = midBgm + amp;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();

    const playX = scopeX + 24 + tLocal * innerW;
    ctx.strokeStyle = "#F59E0B";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(playX, scopeY + 48);
    ctx.lineTo(playX, scopeY + scopeH - 22);
    ctx.stroke();
  }

  window.renderSceneFrame = function(...args) {
    let sceneKey, tLocal, subtitle, globalProgress;
    if (args.length >= 5 && typeof args[0] === "string" && typeof args[1] === "string") {
      [, sceneKey, tLocal, subtitle, globalProgress] = args;
    } else {
      [sceneKey, tLocal, subtitle, globalProgress] = args;
    }

    const sc = SCENE_MAP[sceneKey] || {
      index: 1,
      total: 1,
      title: sceneKey || "Motion Scene",
      description: "Deterministic HTML5 Canvas frame stepped by Playwright.",
      code: "$ amv render --manifest manifest.json --out demo.mp4",
      metrics: [
        { label: "Frame Rate", value: "30.0 fps", tone: "blue" },
        { label: "Sync Drift", value: "0.00 ms", tone: "green" },
        { label: "Voice Ducking", value: "-18.0 dB", tone: "" },
        { label: "Codec", value: "H.264 / AAC", tone: "" }
      ]
    };

    const idxStr = String(sc.index || 1).padStart(2, "0");
    const totStr = String(sc.total || 1).padStart(2, "0");
    document.getElementById("step-idx").textContent = sc.step_label || ("CHAPTER " + idxStr + " / " + totStr);
    document.getElementById("scene-title").textContent = sc.title || sceneKey;
    document.getElementById("scene-desc").textContent = sc.description || "";
    document.getElementById("code-box").textContent = sc.code || "";
    setMetrics(sc.metrics);

    document.getElementById("prog-fill").style.width = Math.min(100, Math.max(0, (globalProgress || 0) * 100)).toFixed(1) + "%";
    document.getElementById("subtitle-box").innerHTML = subtitle || "";

    const canvas = document.getElementById("stage-canvas");
    const ctx = canvas.getContext("2d");
    drawPrecisionViewport(ctx, canvas.width, canvas.height, sc.index || 1, Number(tLocal || 0), Number(globalProgress || 0));
  };
</script>
</body>
</html>
"""


def build_default_manifest(
    title: str = "Code-Driven Product Demo",
    theme: str = "cinema",
    palette: str = "obsidian",
) -> dict:
    """Build a ready-to-render demo manifest.json dictionary."""
    if palette not in SUPPORTED_PALETTES:
        raise ValueError(f"Unsupported palette '{palette}' (expected one of {SUPPORTED_PALETTES})")
    is_cinema = theme == "cinema"
    return {
        "title": title,
        "brand": title,
        "theme": theme,
        "palette": palette,
        "tag": f"1080p 30fps {palette.capitalize()} Stage" if is_cinema else "1080p 30fps Code-Driven",
        "footer": "MIT 开源：github.com/linxi27667/agent-motion-video",
        "viewport_title": f"{palette.upper()} STAGE · 1.00x"
        if is_cinema
        else "PRECISION CANVAS VIEWPORT — 1920x1080 30FPS",
        "studio_html": "studio.html",
        "width": 1920,
        "height": 1080,
        "fps": 30,
        "sync_mode": "atomic",
        "subtitle_motion": "crisp",
        "render": {
            "capture": "png" if is_cinema else "jpeg",
            "supersample": 1.5 if is_cinema else 1.0,
            "crf": 15 if is_cinema else 18,
            "workers": 1,
        },
        "tts": {
            "voice": DEFAULT_VOICE,
            "rate": VIRAL_SHORT_RATE if is_cinema else DEFAULT_RATE,
            "lead_in_sec": 0.20,
            "tail_pad_sec": 0.46,
        },
        "bgm": {
            "enabled": True,
            "mode": "procedural_vibe",
            "beat_sec": DEFAULT_BEAT_SEC,
            "offset_sec": DEFAULT_BEAT_OFFSET_SEC,
            "under_voice_db": -18.0,
            "breather_lift_db": 5.5,
            "vocal_pocket_eq": True,
        },
        "scenes": [
            {
                "key": "intro_architecture",
                "step_label": "STAGE 01 / 03",
                "title": "满幅主题舞台 · AMVKit 科普图元与无框字幕",
                "description": "内置黑曜石、暖白纸感、科技浅灰与深海蓝图四套语义色板，自动避让顶栏与无框描边字幕。",
                "code": f"$ amv init --dir ./demo_video --theme {theme} --palette {palette}\n$ amv render --manifest ./demo_video/manifest.json --out ./demo.mp4",
                "metrics": [
                    {"label": "输出规格", "value": "1080p 30fps", "tone": "gold" if is_cinema else "blue"},
                    {"label": "音画累计漂移", "value": "0.00 ms", "tone": "green"},
                    {"label": "色彩采样", "value": "PNG 4:4:4", "tone": ""},
                    {"label": "排版防撞", "value": "SafeZone", "tone": "green"},
                ],
                "narration": "告别生硬侧栏与黑底方框遮挡，四套语义主题色板搭配高阶科普图元库，用纯代码稳定直出超清科普与产品大片。",
                "clauses": [
                    {
                        "tts": "告别生硬侧栏与黑底字幕方框遮挡，",
                        "sub": '告别生硬侧栏与 <span class="hl">黑底字幕方框</span> 遮挡',
                    },
                    {
                        "tts": "四套语义色板搭配高阶科普图元库，直接编译超清动态大片。",
                        "sub": '四套语义色板 + <span class="hl-green">AMVKit 科普图元库</span> 直出超清大片',
                    },
                ],
            },
            {
                "key": "tts_and_beat_grid",
                "step_label": "STAGE 02 / 03",
                "title": "原子级 48kHz 采样锁死 · 台词句号驱动动画",
                "description": "逐句独立合成并消除中英切换 280ms 空白死区，每一句台词开口瞬间自动卡点触发对应图解动画。",
                "banner": "cueIndex 语音书签卡点 + 中英切换 280ms 空白收紧至 40ms",
                "code": "$ amv render --manifest manifest.json --out film.mp4 --capture png --supersample 1.5",
                "metrics": [
                    {"label": "中英衔接气口", "value": "40 ms", "tone": "gold" if is_cinema else "blue"},
                    {"label": "采样对齐精度", "value": "48 kHz", "tone": "green"},
                    {"label": "节拍周期", "value": "1.0628 s", "tone": ""},
                    {"label": "四拍小节", "value": "4.2512 s", "tone": ""},
                ],
                "narration": "每条字幕独立合成音频并消除中英文切换停顿，通过句号索引把口播节奏与画面动作精确锁死在同一帧。",
                "clauses": [
                    {
                        "tts": "每条字幕独立合成48千赫兹音频，自动消除AI中英切换死区，",
                        "sub": '原子级 <span class="hl">48kHz</span> 逐句合成 · 消除 <span class="hl">AI 中英切换</span> 断续死区',
                    },
                    {
                        "tts": "通过台词句号书签，把口播与图解动画精确锁死在同一帧。",
                        "sub": '<span class="hl-blue">cueIndex</span> 语音书签 · 口播与图解动画 <span class="hl-green">帧级同步卡点</span>',
                    },
                ],
            },
            {
                "key": "sidechain_signoff",
                "step_label": "STAGE 03 / 03",
                "title": "1.65kHz 人声凹槽精混与 4×4 拼图防撞门禁",
                "description": "配乐自动挖出负 6 分贝人声中频凹槽，渲染前后一键执行布局碰撞检测与 16 宫格关键帧拼图终验。",
                "banner": "amv audit --check-layout 零重叠门禁 + amv contact-sheet 16 宫格速览",
                "code": "$ amv audit --html studio.html --manifest manifest.json --check-layout\n$ amv contact-sheet --video final.mp4 --out sheet.jpg",
                "metrics": [
                    {"label": "人声凹槽 EQ", "value": "-6.0 dB", "tone": "green"},
                    {"label": "框体重叠数", "value": "0 处", "tone": "gold" if is_cinema else "blue"},
                    {"label": "AI 腔违规项", "value": "0 项", "tone": "green"},
                    {"label": "流媒体快启", "value": "+faststart", "tone": ""},
                ],
                "narration": "配乐自动挖出负六分贝人声凹槽，配合无头浏览器框体碰撞门禁与十六宫格拼图自检，确保大模型一次出片即精品！",
                "clauses": [
                    {
                        "tts": "配乐自动挖出负六分贝人声中频凹槽，叠加动态侧链闪避，",
                        "sub": '配乐 <span class="hl">1.65kHz -6dB</span> 人声凹槽 + <span class="hl-green">动态侧链闪避</span>',
                    },
                    {
                        "tts": "配合框体防撞门禁与十六宫格拼图自检，一次出片即精品！",
                        "sub": '框体防撞门禁 + <span class="hl-green">4×4 关键帧拼图自检</span> · 一次出片即精品！',
                    },
                ],
            },
        ],
    }


def scaffold_project(
    target_dir: Path,
    title: str = "Code-Driven Product Demo",
    theme: str = "cinema",
    palette: str = "obsidian",
    force: bool = False,
) -> dict:
    """Scaffold a runnable manifest.json + anti-AI-slop studio.html project directory."""
    if theme not in {"cinema", "split"}:
        raise ValueError(f"Unsupported theme '{theme}' (expected 'cinema' or 'split')")
    if palette not in SUPPORTED_PALETTES:
        raise ValueError(f"Unsupported palette '{palette}' (expected one of {SUPPORTED_PALETTES})")

    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = target_dir / "manifest.json"
    html_path = target_dir / "studio.html"

    for p in (manifest_path, html_path):
        if p.exists() and not force:
            raise FileExistsError(f"Refusing to overwrite existing file without --force: {p}")

    manifest_data = build_default_manifest(title=title, theme=theme, palette=palette)
    html_template = FULLBLEED_CINEMA_HTML_TEMPLATE if theme == "cinema" else STUDIO_HTML_TEMPLATE
    manifest_path.write_text(
        json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    html_path.write_text(html_template, encoding="utf-8")

    return {
        "project_dir": str(target_dir),
        "theme": theme,
        "palette": palette,
        "manifest": str(manifest_path),
        "studio_html": str(html_path),
        "scene_count": len(manifest_data["scenes"]),
    }
