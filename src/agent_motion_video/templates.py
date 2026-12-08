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

from .beat_bgm import (
    DEFAULT_BEAT_OFFSET_SEC,
    DEFAULT_BEAT_SEC,
    DEFAULT_BREATHER_LIFT_DB,
    DEFAULT_UNDER_VOICE_DB,
)
from .narration import DEFAULT_RATE, DEFAULT_VOICE
from .vibe_template import VIBE_CINEMA_HTML_TEMPLATE

SUPPORTED_PALETTES = (
    "obsidian",
    "paper",
    "daylight",
    "blueprint",
    "studio_teal",
    "nordic",
    "theater",
    "cosmos",
    "reticle",
    "warmnet",
)
SUPPORTED_THEMES = ("vibe", "cinema", "split")
SUPPORTED_ASPECTS = ("16:9", "9:16")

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
    height: 192px;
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
      vignetteTop: "linear-gradient(180deg, rgba(8,10,13,0.97) 0%, rgba(8,10,13,0.93) 68%, rgba(8,10,13,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(8,10,13,0.96) 0%, rgba(8,10,13,0.72) 58%, rgba(8,10,13,0) 100%)",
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
      vignetteTop: "linear-gradient(180deg, rgba(250,248,245,0.98) 0%, rgba(250,248,245,0.94) 68%, rgba(250,248,245,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(244,241,234,0.97) 0%, rgba(244,241,234,0.76) 58%, rgba(244,241,234,0) 100%)",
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
      vignetteTop: "linear-gradient(180deg, rgba(243,246,250,0.98) 0%, rgba(243,246,250,0.94) 68%, rgba(243,246,250,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(232,238,246,0.97) 0%, rgba(232,238,246,0.76) 58%, rgba(232,238,246,0) 100%)",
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
      vignetteTop: "linear-gradient(180deg, rgba(7,17,30,0.97) 0%, rgba(7,17,30,0.93) 68%, rgba(7,17,30,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(7,17,30,0.96) 0%, rgba(7,17,30,0.72) 58%, rgba(7,17,30,0) 100%)",
      headlineShadow: "0 4px 18px rgba(0, 0, 0, 0.78)",
      subFill: "#FFFFFF",
      subStroke: "rgba(5, 11, 20, 0.96)",
      subStrokeW: "8.5px",
      subShadow: "0 4px 16px rgba(0, 0, 0, 0.88), 0 2px 4px rgba(0, 0, 0, 0.95)",
      subHl: "#FBBF24",
      subHlGreen: "#34D399",
      subHlBlue: "#38BDF8"
    },
    theater: {
      name: "theater",
      isDark: true,
      bgSolid: "#120F0C",
      bgCenter: "#1F1914",
      bgEdge: "#090806",
      grid: "rgba(244, 235, 218, 0.035)",
      cardBg: "rgba(28, 23, 18, 0.92)",
      cardMutedBg: "rgba(18, 15, 12, 0.82)",
      cardBorder: "rgba(232, 195, 116, 0.36)",
      stageBg: "#17130F",
      stageBorder: "#E8C374",
      textPrimary: "#F4EFE6",
      textSecondary: "#D6CEC2",
      textMuted: "#9E9486",
      textHalo: "rgba(12, 10, 8, 0.94)",
      topicColor: "#8FB3C9",
      pillFg: "#E8C374",
      pillBg: "rgba(232, 195, 116, 0.14)",
      pillBorder: "rgba(232, 195, 116, 0.50)",
      hudBg: "rgba(22, 18, 14, 0.88)",
      hudBorder: "rgba(244, 239, 230, 0.16)",
      bannerBg: "rgba(22, 18, 14, 0.94)",
      bannerFg: "#F4EFE6",
      accentBlue: "#8FB3C9",
      accentGold: "#E8C374",
      accentGreen: "#7BC496",
      accentRed: "#E06D53",
      lineNeutral: "#786E62",
      progTrack: "rgba(244, 239, 230, 0.14)",
      progFill: "#E8C374",
      vignetteTop: "linear-gradient(180deg, rgba(14,11,9,0.97) 0%, rgba(14,11,9,0.92) 68%, rgba(14,11,9,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(14,11,9,0.96) 0%, rgba(14,11,9,0.72) 58%, rgba(14,11,9,0) 100%)",
      headlineShadow: "0 4px 18px rgba(0, 0, 0, 0.78)",
      subFill: "#F4EFE6",
      subStroke: "rgba(10, 8, 6, 0.95)",
      subStrokeW: "8.0px",
      subShadow: "0 4px 16px rgba(0, 0, 0, 0.88)",
      subHl: "#E8C374",
      subHlGreen: "#7BC496",
      subHlBlue: "#8FB3C9"
    },
    cosmos: {
      name: "cosmos",
      isDark: true,
      bgSolid: "#05060A",
      bgCenter: "#0B0E17",
      bgEdge: "#030407",
      grid: "rgba(255, 255, 255, 0.028)",
      cardBg: "rgba(12, 16, 26, 0.92)",
      cardMutedBg: "rgba(8, 11, 18, 0.82)",
      cardBorder: "rgba(255, 255, 255, 0.22)",
      stageBg: "#0A0E17",
      stageBorder: "#FFB84D",
      textPrimary: "#F6F4EF",
      textSecondary: "#CBD5E1",
      textMuted: "#7E8BA0",
      textHalo: "rgba(4, 5, 9, 0.95)",
      topicColor: "#67D4FF",
      pillFg: "#FFB84D",
      pillBg: "rgba(255, 184, 77, 0.14)",
      pillBorder: "rgba(255, 184, 77, 0.52)",
      hudBg: "rgba(10, 14, 22, 0.88)",
      hudBorder: "rgba(255, 255, 255, 0.14)",
      bannerBg: "rgba(10, 14, 22, 0.94)",
      bannerFg: "#F6F4EF",
      accentBlue: "#67D4FF",
      accentGold: "#FFB84D",
      accentGreen: "#5CE1A6",
      accentRed: "#FF5468",
      lineNeutral: "#475569",
      progTrack: "rgba(255, 255, 255, 0.14)",
      progFill: "#FFB84D",
      vignetteTop: "linear-gradient(180deg, rgba(4,5,9,0.97) 0%, rgba(4,5,9,0.92) 68%, rgba(4,5,9,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(4,5,9,0.96) 0%, rgba(4,5,9,0.72) 58%, rgba(4,5,9,0) 100%)",
      headlineShadow: "0 4px 18px rgba(0, 0, 0, 0.82)",
      subFill: "#F6F4EF",
      subStroke: "rgba(4, 5, 9, 0.95)",
      subStrokeW: "8.0px",
      subShadow: "0 4px 16px rgba(0, 0, 0, 0.90)",
      subHl: "#FFB84D",
      subHlGreen: "#5CE1A6",
      subHlBlue: "#67D4FF"
    },
    reticle: {
      name: "reticle",
      isDark: true,
      bgSolid: "#050609",
      bgCenter: "#0C0E14",
      bgEdge: "#030406",
      grid: "rgba(255, 255, 255, 0.03)",
      cardBg: "rgba(14, 17, 24, 0.92)",
      cardMutedBg: "rgba(9, 11, 16, 0.82)",
      cardBorder: "rgba(255, 255, 255, 0.22)",
      stageBg: "#0B0D13",
      stageBorder: "#FF334B",
      textPrimary: "#FFFFFF",
      textSecondary: "#CBD5E1",
      textMuted: "#8492A6",
      textHalo: "rgba(4, 5, 8, 0.95)",
      topicColor: "#60A5FA",
      pillFg: "#FF334B",
      pillBg: "rgba(255, 51, 75, 0.14)",
      pillBorder: "rgba(255, 51, 75, 0.52)",
      hudBg: "rgba(11, 13, 19, 0.88)",
      hudBorder: "rgba(255, 255, 255, 0.14)",
      bannerBg: "rgba(11, 13, 19, 0.94)",
      bannerFg: "#FFFFFF",
      accentBlue: "#60A5FA",
      accentGold: "#FFB84D",
      accentGreen: "#34D399",
      accentRed: "#FF334B",
      lineNeutral: "#475569",
      progTrack: "rgba(255, 255, 255, 0.14)",
      progFill: "#FF334B",
      vignetteTop: "linear-gradient(180deg, rgba(4,5,8,0.97) 0%, rgba(4,5,8,0.92) 68%, rgba(4,5,8,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(4,5,8,0.96) 0%, rgba(4,5,8,0.72) 58%, rgba(4,5,8,0) 100%)",
      headlineShadow: "0 4px 18px rgba(0, 0, 0, 0.82)",
      subFill: "#FFFFFF",
      subStroke: "rgba(4, 5, 8, 0.96)",
      subStrokeW: "8.0px",
      subShadow: "0 4px 16px rgba(0, 0, 0, 0.90)",
      subHl: "#FFB84D",
      subHlGreen: "#34D399",
      subHlBlue: "#60A5FA"
    },
    warmnet: {
      name: "warmnet",
      isDark: true,
      bgSolid: "#100B09",
      bgCenter: "#1E1410",
      bgEdge: "#070504",
      grid: "rgba(255, 232, 208, 0.03)",
      cardBg: "rgba(26, 18, 15, 0.92)",
      cardMutedBg: "rgba(16, 11, 9, 0.82)",
      cardBorder: "rgba(255, 209, 128, 0.30)",
      stageBg: "#160F0C",
      stageBorder: "#FFD180",
      textPrimary: "#F7F1E8",
      textSecondary: "#D8C8B8",
      textMuted: "#9A8878",
      textHalo: "rgba(8, 5, 4, 0.95)",
      topicColor: "#8ECAE6",
      pillFg: "#FFD180",
      pillBg: "rgba(255, 209, 128, 0.14)",
      pillBorder: "rgba(255, 209, 128, 0.50)",
      hudBg: "rgba(20, 14, 11, 0.88)",
      hudBorder: "rgba(247, 241, 232, 0.16)",
      bannerBg: "rgba(20, 14, 11, 0.94)",
      bannerFg: "#F7F1E8",
      accentBlue: "#8ECAE6",
      accentGold: "#FFD180",
      accentGreen: "#7AD6A4",
      accentRed: "#E63946",
      lineNeutral: "#78685E",
      progTrack: "rgba(247, 241, 232, 0.14)",
      progFill: "#FFD180",
      vignetteTop: "linear-gradient(180deg, rgba(10,6,5,0.97) 0%, rgba(10,6,5,0.92) 68%, rgba(10,6,5,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(10,6,5,0.96) 0%, rgba(10,6,5,0.72) 58%, rgba(10,6,5,0) 100%)",
      headlineShadow: "0 4px 18px rgba(0, 0, 0, 0.82)",
      subFill: "#F7F1E8",
      subStroke: "rgba(8, 5, 4, 0.95)",
      subStrokeW: "8.0px",
      subShadow: "0 4px 16px rgba(0, 0, 0, 0.90)",
      subHl: "#FFD180",
      subHlGreen: "#7AD6A4",
      subHlBlue: "#8ECAE6"
    },
    studio_teal: {
      name: "studio_teal",
      isDark: true,
      bgSolid: "#07181E",
      bgCenter: "#0E2832",
      bgEdge: "#040E12",
      grid: "rgba(94, 234, 212, 0.055)",
      cardBg: "rgba(10, 30, 38, 0.92)",
      cardMutedBg: "rgba(6, 20, 26, 0.82)",
      cardBorder: "rgba(94, 234, 212, 0.30)",
      stageBg: "#081C23",
      stageBorder: "#2DD4BF",
      textPrimary: "#F0FDFA",
      textSecondary: "#CCFBF1",
      textMuted: "#5EEAD4",
      textHalo: "rgba(4, 14, 18, 0.95)",
      topicColor: "#5EEAD4",
      pillFg: "#2DD4BF",
      pillBg: "rgba(45, 212, 191, 0.14)",
      pillBorder: "rgba(45, 212, 191, 0.50)",
      hudBg: "rgba(8, 25, 32, 0.88)",
      hudBorder: "rgba(94, 234, 212, 0.18)",
      bannerBg: "rgba(8, 26, 33, 0.94)",
      bannerFg: "#F0FDFA",
      accentBlue: "#38BDF8",
      accentGold: "#FBBF24",
      accentGreen: "#2DD4BF",
      accentRed: "#FB7185",
      lineNeutral: "#2A5C6A",
      progTrack: "rgba(94, 234, 212, 0.16)",
      progFill: "#2DD4BF",
      vignetteTop: "linear-gradient(180deg, rgba(4,14,18,0.96) 0%, rgba(4,14,18,0.86) 66%, rgba(4,14,18,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(4,14,18,0.96) 0%, rgba(4,14,18,0.70) 58%, rgba(4,14,18,0) 100%)",
      headlineShadow: "0 4px 18px rgba(0, 0, 0, 0.80)",
      subFill: "#FFFFFF",
      subStroke: "rgba(4, 13, 17, 0.96)",
      subStrokeW: "8.2px",
      subShadow: "0 4px 16px rgba(0, 0, 0, 0.90)",
      subHl: "#FBBF24",
      subHlGreen: "#2DD4BF",
      subHlBlue: "#38BDF8"
    },
    nordic: {
      name: "nordic",
      isDark: true,
      bgSolid: "#131820",
      bgCenter: "#1B2330",
      bgEdge: "#0D1117",
      grid: "rgba(203, 213, 225, 0.042)",
      cardBg: "rgba(24, 31, 43, 0.93)",
      cardMutedBg: "rgba(17, 22, 31, 0.84)",
      cardBorder: "rgba(148, 163, 184, 0.28)",
      stageBg: "#151B24",
      stageBorder: "#38BDF8",
      textPrimary: "#F8FAFC",
      textSecondary: "#CBD5E1",
      textMuted: "#94A3B8",
      textHalo: "rgba(11, 15, 21, 0.95)",
      topicColor: "#7DD3FC",
      pillFg: "#38BDF8",
      pillBg: "rgba(56, 189, 248, 0.14)",
      pillBorder: "rgba(56, 189, 248, 0.48)",
      hudBg: "rgba(19, 24, 33, 0.88)",
      hudBorder: "rgba(226, 232, 240, 0.14)",
      bannerBg: "rgba(19, 25, 35, 0.94)",
      bannerFg: "#F8FAFC",
      accentBlue: "#38BDF8",
      accentGold: "#F59E0B",
      accentGreen: "#34D399",
      accentRed: "#FB7185",
      lineNeutral: "#475569",
      progTrack: "rgba(226, 232, 240, 0.14)",
      progFill: "#38BDF8",
      vignetteTop: "linear-gradient(180deg, rgba(11,15,21,0.96) 0%, rgba(11,15,21,0.86) 66%, rgba(11,15,21,0) 100%)",
      vignetteBottom: "linear-gradient(0deg, rgba(11,15,21,0.96) 0%, rgba(11,15,21,0.70) 58%, rgba(11,15,21,0) 100%)",
      headlineShadow: "0 4px 18px rgba(0, 0, 0, 0.80)",
      subFill: "#FFFFFF",
      subStroke: "rgba(10, 14, 20, 0.96)",
      subStrokeW: "8.2px",
      subShadow: "0 4px 16px rgba(0, 0, 0, 0.90)",
      subHl: "#FBBF24",
      subHlGreen: "#34D399",
      subHlBlue: "#7DD3FC"
    }
  };

  let ACTIVE_PALETTE = window.AMV_PALETTES.obsidian;

  function normalizePaletteAliases(pal) {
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

  Object.keys(window.AMV_PALETTES).forEach(k => normalizePaletteAliases(window.AMV_PALETTES[k]));

  function applyPaletteToDom(pal) {
    normalizePaletteAliases(pal);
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
   * 2. AMVKit v0.4.0: Spring Physics, VirtualCamera, Manim Operators & Actors
   *    (Fuses Motion Canvas Camera/Signals + Remotion Spring/Paths + Manim)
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

  function springEval(t, opts) {
    t = clamp(t, 0, 1);
    if (t <= 0) return 0;
    if (t >= 1) return 1;
    const preset = typeof opts === "string" ? opts : (opts && opts.preset);
    let stiffness = 195, damping = 15.5, mass = 1.0;
    if (preset === "bouncy") { stiffness = 240; damping = 11.5; }
    else if (preset === "snappy") { stiffness = 285; damping = 21.0; }
    else if (preset === "gentle") { stiffness = 135; damping = 17.5; }
    if (opts && typeof opts === "object") {
      if (opts.stiffness) stiffness = opts.stiffness;
      if (opts.damping) damping = opts.damping;
      if (opts.mass) mass = opts.mass;
    }
    const wn = Math.sqrt(stiffness / Math.max(0.05, mass));
    const zeta = damping / (2 * Math.sqrt(stiffness * Math.max(0.05, mass)));
    const horizon = 0.68;
    const evalAt = (u) => {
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
    const step = delayStep !== undefined ? delayStep : 0.13;
    const dur = span !== undefined ? span : 0.48;
    return clamp((progress - index * step) / Math.max(1e-5, dur), 0, 1);
  }

  window.AMVKit = {
    W: 1920,
    H: 1080,
    // Safe stage guaranteed clear of top HUD (0..145) and bottom floating subtitles (935..1080)
    SAFE: { x: 96, y: 154, w: 1728, h: 770, left: 96, top: 154, right: 1824, bottom: 924, cx: 960, cy: 539 },
    clamp, lerp, easeOutCubic, easeInOutCubic, easeOutBack, subProgress,
    spring: springEval,
    stagger: staggerEval,
    _boxes: [],
    _camZoom: 1.0,
    _camFocusX: 960,
    _camFocusY: 539,

    palette() { return ACTIVE_PALETTE; },

    setPalette(nameOrObj, overrides) {
      const base = typeof nameOrObj === "string"
        ? (window.AMV_PALETTES[nameOrObj] || window.AMV_PALETTES.obsidian)
        : Object.assign({}, window.AMV_PALETTES.obsidian, nameOrObj || {});
      const merged = Object.assign({}, base, overrides || {});
      applyPaletteToDom(merged);
      return merged;
    },

    setHudMetrics(val1, val2) {
      if (val1 !== undefined && val1 !== null) {
        document.getElementById("m1-val").textContent = String(val1);
      }
      if (val2 !== undefined && val2 !== null) {
        document.getElementById("m2-val").textContent = String(val2);
      }
    },

    rollingNumber(from, to, progress, opts) {
      opts = opts || {};
      const p = clamp(progress, 0, 1);
      let v;
      if (opts.log && from > 0 && to > 0) {
        v = Math.exp(lerp(Math.log(from), Math.log(to), p));
      } else {
        v = lerp(from, to, p);
      }
      const dec = opts.decimals !== undefined ? opts.decimals : 0;
      const numStr = dec > 0 ? v.toFixed(dec) : Math.round(v).toLocaleString("en-US");
      return (opts.prefix || "") + numStr + (opts.suffix || "");
    },

    cueValue(cueIndex, cueProgress, values, transitionSpan) {
      if (!Array.isArray(values) || values.length === 0) return 0;
      const idx = clamp(Math.floor(cueIndex || 0), 0, values.length - 1);
      const span = transitionSpan !== undefined ? transitionSpan : 0.38;
      const u = springEval(clamp((cueProgress || 0) / Math.max(0.05, span), 0, 1), "gentle");
      const cur = values[idx];
      if (idx === 0) {
        if (typeof cur === "number") return cur;
        return Object.assign({}, cur);
      }
      const prev = values[idx - 1];
      if (typeof cur === "number" && typeof prev === "number") {
        return lerp(prev, cur, u);
      }
      if (cur && typeof cur === "object" && prev && typeof prev === "object") {
        const out = Object.assign({}, cur);
        Object.keys(cur).forEach(k => {
          if (typeof cur[k] === "number" && typeof prev[k] === "number") {
            out[k] = lerp(prev[k], cur[k], u);
          }
        });
        return out;
      }
      return cur;
    },

    beginFrame(ctx, opts) {
      opts = opts || {};
      const pal = opts.palette || ACTIVE_PALETTE;
      this._boxes = [];
      this._camZoom = opts.zoom || 1.0;
      this._camFocusX = opts.camX !== undefined ? opts.camX : 960;
      this._camFocusY = opts.camY !== undefined ? opts.camY : 539;

      const gx = 960 + (960 - this._camFocusX) * 0.18;
      const gy = 540 + (539 - this._camFocusY) * 0.18;
      const grad = ctx.createRadialGradient(gx, gy, 80, 960, 540, 1080);
      grad.addColorStop(0, pal.bgCenter);
      grad.addColorStop(1, pal.bgEdge);
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 1920, 1080);

      const stepPx = Math.max(24, Math.round((opts.gridStep || 48) * this._camZoom));
      ctx.strokeStyle = pal.grid;
      ctx.lineWidth = 1;
      const ox = ((960 - this._camFocusX * this._camZoom) % stepPx + stepPx) % stepPx;
      const oy = ((539 - this._camFocusY * this._camZoom) % stepPx + stepPx) % stepPx;
      ctx.beginPath();
      for (let x = ox; x < 1920; x += stepPx) { ctx.moveTo(x, 0); ctx.lineTo(x, 1080); }
      for (let y = oy; y < 1080; y += stepPx) { ctx.moveTo(0, y); ctx.lineTo(1920, y); }
      ctx.stroke();
    },

    cueCamera(ctx, cueIndex, cueProgress, stops, fn) {
      const defaultStop = { focusX: 960, focusY: 539, zoom: 1.0 };
      const list = (Array.isArray(stops) && stops.length > 0) ? stops : [defaultStop];
      const interp = this.cueValue(cueIndex, cueProgress, list.map(s => ({
        focusX: s.focusX !== undefined ? s.focusX : 960,
        focusY: s.focusY !== undefined ? s.focusY : 539,
        zoom: s.zoom !== undefined ? s.zoom : 1.0,
        spotlightR: s.spotlightR !== undefined ? s.spotlightR : 0
      })), 0.40);

      // Entrance push-in on cue 0 + subtle continuous cinema breathing so frame never freezes dead
      let zoom = interp.zoom;
      if ((cueIndex || 0) === 0 && list[0] && list[0].entranceZoom) {
        const ez = springEval(clamp((cueProgress || 0) / 0.46, 0, 1), "gentle");
        zoom = lerp(list[0].entranceZoom, interp.zoom, ez);
      }
      const breathe = 1 + 0.009 * Math.sin((cueProgress || 0) * Math.PI * 2);
      const finalCam = {
        focusX: interp.focusX + 3.5 * Math.sin((cueProgress || 0) * Math.PI * 2),
        focusY: interp.focusY + 2.2 * Math.cos((cueProgress || 0) * Math.PI * 2),
        zoom: zoom * breathe
      };

      this.beginFrame(ctx, { zoom: finalCam.zoom, camX: finalCam.focusX, camY: finalCam.focusY });
      this.withCamera(ctx, finalCam, () => {
        fn(finalCam);
        if (interp.spotlightR > 40) {
          this.drawSpotlight(ctx, { x: interp.focusX, y: interp.focusY, r: interp.spotlightR });
        }
      });
      return finalCam;
    },

    drawSpotlight(ctx, cfg) {
      cfg = cfg || {};
      const pal = ACTIVE_PALETTE;
      const x = cfg.x !== undefined ? cfg.x : 960;
      const y = cfg.y !== undefined ? cfg.y : 539;
      const r = cfg.r || 420;
      const strength = cfg.strength !== undefined ? cfg.strength : (pal.isDark ? 0.34 : 0.14);
      ctx.save();
      const g = ctx.createRadialGradient(x, y, r * 0.45, x, y, r * 2.35);
      g.addColorStop(0, "rgba(0,0,0,0)");
      g.addColorStop(1, pal.isDark ? `rgba(4,6,10,${strength})` : `rgba(15,23,42,${strength})`);
      ctx.fillStyle = g;
      ctx.fillRect(x - 2400, y - 1600, 4800, 3200);
      ctx.restore();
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
        cam_zoom: Number(this._camZoom.toFixed(3)),
        cam_focus: [Math.round(this._camFocusX), Math.round(this._camFocusY)],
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
      const prevZoom = this._camZoom, prevX = this._camFocusX, prevY = this._camFocusY;
      this._camZoom = zoom;
      this._camFocusX = fx;
      this._camFocusY = fy;
      document.getElementById("zoom-readout").textContent =
        (ACTIVE_PALETTE.name.toUpperCase()) + " CAMERA · " + zoom.toFixed(2) + "x";
      ctx.save();
      ctx.translate(960, 539);
      ctx.scale(zoom, zoom);
      ctx.translate(-fx, -fy);
      try { fn(); } finally {
        ctx.restore();
        this._camZoom = prevZoom;
        this._camFocusX = prevX;
        this._camFocusY = prevY;
      }
    },

    roundRectPath(ctx, x, y, w, h, r) {
      const rr = Math.min(r || 10, Math.abs(w) / 2, Math.abs(h) / 2);
      ctx.beginPath();
      ctx.moveTo(x + rr, y);
      ctx.arcTo(x + w, y, x + w, y + h, rr);
      ctx.arcTo(x + w, y + h, x, y + h, rr);
      ctx.arcTo(x, y + h, x, y, rr);
      ctx.arcTo(x, y, x + w, y, rr);
      ctx.closePath();
    },

    drawSurfacePanel(ctx, x1, y1, w, h, opts) {
      opts = opts || {};
      if (opts.frameless) return;
      const pal = ACTIVE_PALETTE;
      ctx.save();
      this.roundRectPath(ctx, x1, y1, w, h, opts.radius || 16);
      if (!pal.isDark) {
        ctx.shadowColor = "rgba(15, 23, 42, 0.06)";
        ctx.shadowBlur = 18;
        ctx.shadowOffsetY = 6;
      }
      ctx.fillStyle = opts.bg || pal.cardBg;
      ctx.fill();
      ctx.shadowColor = "transparent";
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;
      ctx.lineWidth = opts.active ? 2.4 : 1.5;
      ctx.strokeStyle = opts.active ? (opts.accent || pal.accentBlue) : pal.cardBorder;
      ctx.stroke();
      ctx.restore();
    },

    drawCrispText(ctx, text, x, y, opts) {
      opts = opts || {};
      const pal = ACTIVE_PALETTE;
      const size = opts.size || 22;
      const weight = opts.weight || "700";
      ctx.save();
      if (opts.alpha !== undefined) ctx.globalAlpha *= opts.alpha;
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

    drawPillTag(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const rawP = cfg.appear !== undefined ? clamp(cfg.appear, 0, 1) : 1.0;
      if (rawP <= 0.01) return;
      const sp = springEval(rawP, "bouncy");
      const col = cfg.color || pal.accentBlue;
      ctx.save();
      ctx.font = '700 ' + (cfg.size || 19) + 'px "Microsoft YaHei UI", Consolas, sans-serif';
      const w = cfg.w || (ctx.measureText(cfg.text || "").width + 36);
      const h = cfg.h || 40;
      this._registerBox(cfg.id || cfg.text, "pill", cfg.x - w / 2, cfg.y - h / 2, cfg.x + w / 2, cfg.y + h / 2, cfg.checkSafe);

      ctx.translate(cfg.x, cfg.y);
      ctx.scale(0.75 + 0.25 * sp, 0.75 + 0.25 * sp);
      ctx.globalAlpha = clamp(rawP * 1.4, 0, 1);
      this.roundRectPath(ctx, -w / 2, -h / 2, w, h, h / 2);
      ctx.fillStyle = pal.cardBg;
      ctx.fill();
      ctx.lineWidth = 2.0;
      ctx.strokeStyle = col;
      ctx.stroke();

      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.arc(-w / 2 + 16, 0, 4.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = pal.textPrimary;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(cfg.text || "", 6, 1);
      ctx.restore();
    },

    drawCircumscribe(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const col = cfg.color || pal.accentGold;
      const w = cfg.w || 340, h = cfg.h || 180;
      const pad = cfg.pad !== undefined ? cfg.pad : 12;
      const rx = cfg.x - w / 2 - pad, ry = cfg.y - h / 2 - pad;
      const rw = w + pad * 2, rh = h + pad * 2;
      const perim = 2 * (rw + rh);
      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;

      ctx.save();
      // Subtle outer laser stroke halo (zero muddy interior tint!)
      ctx.strokeStyle = col;
      ctx.globalAlpha = 0.22 + 0.08 * Math.sin(pulseT * Math.PI * 4);
      ctx.lineWidth = (cfg.width || 3.2) * 2.4;
      this.roundRectPath(ctx, rx, ry, rw, rh, cfg.radius || 16);
      ctx.stroke();

      ctx.globalAlpha = 1.0;
      ctx.lineWidth = cfg.width || 3.2;
      ctx.setLineDash([perim * 0.30, perim * 0.20]);
      ctx.lineDashOffset = -pulseT * perim * 1.1;
      this.roundRectPath(ctx, rx, ry, rw, rh, cfg.radius || 16);
      ctx.stroke();
      ctx.setLineDash([]);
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
        const dx = pts[i + 1][0] - pts[i][0], dy = pts[i + 1][1] - pts[i][1];
        const len = Math.hypot(dx, dy);
        if (len > 0.01) {
          segs.push({ x1: pts[i][0], y1: pts[i][1], x2: pts[i + 1][0], y2: pts[i + 1][1], len, start: totalLen });
          totalLen += len;
        }
      }
      if (totalLen <= 0.1) return;

      const targetLen = totalLen * prog;
      const col = cfg.color || pal.accentBlue;
      const lw = cfg.width || 3.8;

      const pointAtDist = (d) => {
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
      if (cfg.showTrack) {
        ctx.strokeStyle = pal.progTrack;
        ctx.lineWidth = lw;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        ctx.moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
        ctx.stroke();
      }

      ctx.strokeStyle = col;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      if (cfg.dashed) ctx.setLineDash(cfg.dash || [10, 7]);
      ctx.beginPath();
      ctx.moveTo(segs[0].x1, segs[0].y1);
      let tip = { x: segs[0].x1, y: segs[0].y1, ang: 0 };
      for (let i = 0; i < segs.length; i++) {
        const s = segs[i];
        if (targetLen >= s.start + s.len) {
          ctx.lineTo(s.x2, s.y2);
          tip = { x: s.x2, y: s.y2, ang: Math.atan2(s.y2 - s.y1, s.x2 - s.x1) };
        } else if (targetLen > s.start) {
          const u = (targetLen - s.start) / s.len;
          tip = { x: lerp(s.x1, s.x2, u), y: lerp(s.y1, s.y2, u), ang: Math.atan2(s.y2 - s.y1, s.x2 - s.x1) };
          ctx.lineTo(tip.x, tip.y);
          break;
        }
      }
      ctx.stroke();
      ctx.setLineDash([]);

      if (cfg.arrow !== false) {
        const head = cfg.headSize || 13;
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.moveTo(tip.x, tip.y);
        ctx.lineTo(tip.x - head * Math.cos(tip.ang - 0.42), tip.y - head * Math.sin(tip.ang - 0.42));
        ctx.lineTo(tip.x - head * Math.cos(tip.ang + 0.42), tip.y - head * Math.sin(tip.ang + 0.42));
        ctx.closePath();
        ctx.fill();
      }

      const pCount = cfg.particles !== undefined ? cfg.particles : 3;
      if (pCount > 0 && typeof cfg.pulseT === "number" && prog > 0.15) {
        const pCol = cfg.particleColor || pal.accentGold;
        for (let k = 0; k < pCount; k++) {
          const frac = ((cfg.pulseT + k / pCount) % 1.0 + 1.0) % 1.0;
          const pt = pointAtDist(frac * targetLen);
          ctx.fillStyle = pCol;
          ctx.globalAlpha = 0.26;
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, lw * 2.6, 0, Math.PI * 2);
          ctx.fill();
          ctx.globalAlpha = 1.0;
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, lw * 1.35, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      if (cfg.label && prog > 0.45) {
        const mid = pointAtDist(totalLen * 0.5);
        this.drawCrispText(ctx, cfg.label, mid.x + (cfg.labelDx || 0), mid.y + (cfg.labelDy !== undefined ? cfg.labelDy : -20), {
          size: cfg.labelSize || 18,
          color: col
        });
      }
      ctx.restore();
    },

    drawPhysicalMorph(ctx, cfg) {
      // 2.5D Isometric Physical Core/Block Collapse & Volume Comparison Actor
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 820, h = cfg.h || 320;
      const x1 = cfg.x - w / 2, y1 = cfg.y - h / 2;
      this._registerBox(cfg.id || "morph_core", "morph", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      const rawP = cfg.morph !== undefined ? clamp(cfg.morph, 0, 1) : 1.0;
      const sp = springEval(rawP, "bouncy");
      const targetScale = cfg.targetScale !== undefined ? cfg.targetScale : 0.46;
      const curScale = lerp(1.0, targetScale, clamp(sp, 0, 1.12));

      ctx.save();
      this.roundRectPath(ctx, x1, y1, w, h, 16);
      ctx.fillStyle = pal.cardBg;
      ctx.fill();
      ctx.lineWidth = 1.8;
      ctx.strokeStyle = pal.cardBorder;
      ctx.stroke();

      if (cfg.title) {
        this.drawCrispText(ctx, cfg.title, cfg.x, y1 + 30, { size: 21, color: pal.textPrimary });
      }

      const drawIsoCube = (cx, cy, bw, bh, depth, baseCol, topCol, sideCol, label, subLabel) => {
        const dx = depth * 0.72, dy = -depth * 0.46;
        const fx = cx - bw / 2, fy = cy - bh / 2 + 12;
        ctx.save();
        // Ground contact shadow
        ctx.fillStyle = pal.isDark ? "rgba(0,0,0,0.38)" : "rgba(15,23,42,0.10)";
        ctx.beginPath();
        ctx.ellipse(cx + dx * 0.35, fy + bh + 12, bw * 0.62, 11, 0, 0, Math.PI * 2);
        ctx.fill();

        // Front face
        ctx.fillStyle = baseCol;
        ctx.strokeStyle = pal.isDark ? "rgba(255,255,255,0.22)" : "rgba(15,23,42,0.22)";
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.rect(fx, fy, bw, bh);
        ctx.fill();
        ctx.stroke();

        // Top face
        ctx.fillStyle = topCol;
        ctx.beginPath();
        ctx.moveTo(fx, fy);
        ctx.lineTo(fx + dx, fy + dy);
        ctx.lineTo(fx + bw + dx, fy + dy);
        ctx.lineTo(fx + bw, fy);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();

        // Right side face
        ctx.fillStyle = sideCol;
        ctx.beginPath();
        ctx.moveTo(fx + bw, fy);
        ctx.lineTo(fx + bw + dx, fy + dy);
        ctx.lineTo(fx + bw + dx, fy + bh + dy);
        ctx.lineTo(fx + bw, fy + bh);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();

        // Lamination / core lines on front face
        ctx.strokeStyle = "rgba(255,255,255,0.26)";
        ctx.lineWidth = 1.3;
        for (let k = 1; k <= 3; k++) {
          const lx = fx + (bw * k) / 4;
          ctx.beginPath();
          ctx.moveTo(lx, fy + 8);
          ctx.lineTo(lx, fy + bh - 8);
          ctx.stroke();
        }
        ctx.restore();

        if (label) this.drawCrispText(ctx, label, cx, y1 + h - 46, { size: 19, color: pal.textPrimary });
        if (subLabel) this.drawCrispText(ctx, subLabel, cx, y1 + h - 20, { size: 16, color: pal.textSecondary, weight: "600" });
      };

      const leftX = x1 + w * 0.25, rightX = x1 + w * 0.75, midY = y1 + h * 0.50;
      const baseSize = Math.min(126, h * 0.40);

      // Left legacy massive block
      drawIsoCube(
        leftX, midY, baseSize * 1.15, baseSize, baseSize * 0.55,
        "#64748B", "#94A3B8", "#475569",
        cfg.fromLabel || "50Hz 传统工频铁芯",
        cfg.fromSub || "体积 100% · 笨重发热"
      );

      // Center dynamic transformation arrow + rolling compression ratio
      const ratioPct = Math.round(lerp(100, cfg.toPercent !== undefined ? cfg.toPercent : 25, easeOutCubic(rawP)));
      this.drawFlowArrow(ctx, {
        x1: x1 + w * 0.41, y1: midY, x2: x1 + w * 0.57, y2: midY,
        label: cfg.arrowLabel || ("体积坍缩 -> " + ratioPct + "%"),
        color: pal.accentGold, progress: clamp(rawP * 1.4, 0.2, 1), pulseT: cfg.pulseT !== undefined ? cfg.pulseT : rawP * 2, particles: 3
      });

      // Right collapsing high-frequency core + shockwave compression rings
      if (rawP > 0.05) {
        const ringT = ((cfg.pulseT !== undefined ? cfg.pulseT : rawP) * 1.8) % 1.0;
        ctx.save();
        ctx.strokeStyle = pal.accentGreen;
        ctx.globalAlpha = (1 - ringT) * 0.55;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.arc(rightX, midY, baseSize * 0.42 + ringT * 56, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      drawIsoCube(
        rightX, midY,
        baseSize * 1.15 * curScale, baseSize * curScale, baseSize * 0.55 * curScale,
        pal.accentGreen, "#34D399", "#047857",
        cfg.toLabel || "150kHz 氮化镓高频磁芯",
        cfg.toSub || ("仅 " + ratioPct + "% 体积 (-" + (100 - ratioPct) + "%)")
      );
      ctx.restore();
    },

    drawTransformer(ctx, cfg) {
      // Animated Magnetic-Coupling & Physical Isolation Trench Actor
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 780, h = cfg.h || 340;
      const cx = cfg.x, cy = cfg.y;
      const x1 = cx - w / 2, y1 = cy - h / 2;
      this._registerBox(cfg.id || "transformer", "transformer", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;
      const fluxOn = cfg.flux !== undefined ? clamp(cfg.flux, 0, 1) : 1.0;
      const gapW = cfg.gapWidth || 104;

      ctx.save();
      this.roundRectPath(ctx, x1, y1, w, h, 16);
      ctx.fillStyle = pal.cardBg;
      ctx.fill();
      ctx.lineWidth = 2.0;
      ctx.strokeStyle = pal.cardBorder;
      ctx.stroke();

      // Physical PCB Isolation Trench in center (zero conductive wire!)
      const gx1 = cx - gapW / 2, gy1 = y1 + 48, gh = h - 96;
      ctx.fillStyle = pal.isDark ? "rgba(56, 189, 248, 0.08)" : "rgba(217, 119, 6, 0.08)";
      ctx.fillRect(gx1, gy1, gapW, gh);
      ctx.strokeStyle = pal.accentGold;
      ctx.lineWidth = 2.2;
      ctx.setLineDash([7, 5]);
      ctx.strokeRect(gx1, gy1, gapW, gh);
      ctx.setLineDash([]);

      // Diagonal safety hatch marks inside trench
      ctx.save();
      ctx.beginPath();
      ctx.rect(gx1, gy1, gapW, gh);
      ctx.clip();
      ctx.strokeStyle = pal.isDark ? "rgba(251,191,36,0.16)" : "rgba(217,119,6,0.16)";
      ctx.lineWidth = 1.5;
      for (let yy = gy1 - gapW; yy < gy1 + gh + gapW; yy += 18) {
        ctx.beginPath();
        ctx.moveTo(gx1, yy);
        ctx.lineTo(gx1 + gapW, yy + gapW);
        ctx.stroke();
      }
      ctx.restore();

      // Expanding Magnetic Flux Ellipses bridging across the isolation trench!
      if (fluxOn > 0.05) {
        for (let k = 0; k < 4; k++) {
          const ph = ((pulseT * 1.6 + k / 4) % 1.0 + 1.0) % 1.0;
          const rx = lerp(34, w * 0.30, ph);
          const ry = lerp(28, gh * 0.46, ph);
          ctx.save();
          ctx.strokeStyle = pal.accentBlue;
          ctx.lineWidth = 2.6;
          ctx.globalAlpha = (1 - ph) * 0.78 * fluxOn;
          ctx.beginPath();
          ctx.ellipse(cx, cy + 4, rx, ry, 0, 0, Math.PI * 2);
          ctx.stroke();
          ctx.restore();
        }
      }

      // Draw helical copper windings (Primary on left = danger red, Secondary on right = safe green)
      const drawWinding = (wx, turns, col, leadLeft) => {
        const coilH = gh * 0.72;
        const top = cy + 4 - coilH / 2;
        const step = coilH / turns;
        const dir = leadLeft ? -1 : 1;
        ctx.save();
        ctx.strokeStyle = col;
        ctx.lineWidth = 5.2;
        ctx.lineCap = "round";
        // Lead-in & lead-out terminals
        ctx.beginPath();
        ctx.moveTo(wx + dir * 92, top);
        ctx.lineTo(wx, top);
        ctx.moveTo(wx, top + coilH);
        ctx.lineTo(wx + dir * 92, top + coilH);
        ctx.stroke();

        for (let i = 0; i < turns; i++) {
          const ty = top + i * step;
          ctx.beginPath();
          ctx.ellipse(wx, ty + step * 0.5, 28, step * 0.56, 0, leadLeft ? -Math.PI * 0.55 : Math.PI * 0.45, leadLeft ? Math.PI * 0.55 : Math.PI * 1.55);
          ctx.stroke();
        }
        ctx.restore();
      };

      const priX = cx - gapW / 2 - 48;
      const secX = cx + gapW / 2 + 48;
      drawWinding(priX, 6, pal.accentRed, true);
      drawWinding(secX, 3, pal.accentGreen, false);

      // Animated traveling current beads on primary & secondary leads
      if (fluxOn > 0.1) {
        const u = (pulseT * 2.2) % 1.0;
        ctx.fillStyle = pal.accentRed;
        ctx.beginPath();
        ctx.arc(lerp(priX - 88, priX - 8, u), cy + 4 - gh * 0.36, 6.5, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = pal.accentGreen;
        ctx.beginPath();
        ctx.arc(lerp(secX + 8, secX + 88, u), cy + 4 - gh * 0.36, 6.5, 0, Math.PI * 2);
        ctx.fill();
      }

      this.drawCrispText(ctx, cfg.title || "高频磁耦合变压器 · 零导线隔空传能", cx, y1 + 26, { size: 20, color: pal.textPrimary });
      this.drawCrispText(ctx, cfg.primaryLabel || "初级 220V 高压侧", x1 + w * 0.19, y1 + h - 24, { size: 17, color: pal.accentRed });
      this.drawCrispText(ctx, cfg.gapLabel || "≥6mm 安规隔离沟", cx, y1 + h - 24, { size: 17, color: pal.accentGold });
      this.drawCrispText(ctx, cfg.secondaryLabel || "次级 20V 安全侧", x1 + w * 0.81, y1 + h - 24, { size: 17, color: pal.accentGreen });
      ctx.restore();
    },

    drawOptocoupler(ctx, cfg) {
      // Animated Optocoupler Infrared Photon-Beam Feedback Bridge Actor
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 680, h = cfg.h || 230;
      const cx = cfg.x, cy = cfg.y;
      const x1 = cx - w / 2, y1 = cy - h / 2;
      this._registerBox(cfg.id || "optocoupler", "optocoupler", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;
      const active = cfg.active !== false;
      const dirLeft = cfg.direction !== "right"; // Default: right (secondary 20V) shoots IR beam left (primary PWM)

      ctx.save();
      this.roundRectPath(ctx, x1, y1, w, h, 16);
      ctx.fillStyle = pal.cardBg;
      ctx.fill();
      ctx.lineWidth = active ? 2.6 : 1.6;
      ctx.strokeStyle = active ? pal.accentBlue : pal.cardBorder;
      ctx.stroke();

      // Central dielectric optical barrier
      ctx.fillStyle = pal.isDark ? "rgba(56,189,248,0.10)" : "rgba(22,119,255,0.07)";
      ctx.fillRect(cx - 38, y1 + 38, 76, h - 72);
      ctx.strokeStyle = pal.accentGold;
      ctx.setLineDash([6, 5]);
      ctx.lineWidth = 1.8;
      ctx.strokeRect(cx - 38, y1 + 38, 76, h - 72);
      ctx.setLineDash([]);

      const emitterX = dirLeft ? cx + 150 : cx - 150;
      const receiverX = dirLeft ? cx - 150 : cx + 150;
      const midY = cy + 6;

      // Emitter IR LED node
      const glowR = 26 + 6 * Math.sin(pulseT * Math.PI * 6);
      ctx.fillStyle = pal.accentBlue;
      ctx.globalAlpha = active ? 0.20 : 0.06;
      ctx.beginPath();
      ctx.arc(emitterX, midY, glowR * 1.45, 0, Math.PI * 2);
      ctx.fill();
      ctx.globalAlpha = 1.0;

      ctx.strokeStyle = pal.accentGreen;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.arc(emitterX, midY, 28, 0, Math.PI * 2);
      ctx.stroke();
      // Diode triangle + cathode bar inside emitter, pointing toward the optical barrier
      const emitSign = dirLeft ? -1 : 1;
      ctx.fillStyle = pal.accentGreen;
      ctx.beginPath();
      ctx.moveTo(emitterX - emitSign * 10, midY - 11);
      ctx.lineTo(emitterX - emitSign * 10, midY + 11);
      ctx.lineTo(emitterX + emitSign * 11, midY);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = pal.accentGreen;
      ctx.lineWidth = 2.8;
      ctx.beginPath();
      ctx.moveTo(emitterX + emitSign * 12, midY - 11);
      ctx.lineTo(emitterX + emitSign * 12, midY + 11);
      ctx.stroke();

      // Receiver Phototransistor node
      ctx.strokeStyle = pal.accentGold;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.arc(receiverX, midY, 28, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(receiverX - 6, midY - 14);
      ctx.lineTo(receiverX - 6, midY + 14);
      ctx.moveTo(receiverX - 6, midY - 6);
      ctx.lineTo(receiverX + 12, midY - 15);
      ctx.moveTo(receiverX - 6, midY + 6);
      ctx.lineTo(receiverX + 12, midY + 15);
      ctx.stroke();

      // Flying Infrared Photon Wave-Packets crossing the isolation barrier!
      if (active) {
        const startX = dirLeft ? emitterX - 36 : emitterX + 36;
        const endX = dirLeft ? receiverX + 36 : receiverX - 36;
        for (let b = 0; b < 2; b++) {
          const by = midY + (b === 0 ? -11 : 11);
          ctx.strokeStyle = pal.accentBlue;
          ctx.globalAlpha = 0.35;
          ctx.lineWidth = 2.0;
          ctx.setLineDash([6, 6]);
          ctx.beginPath();
          ctx.moveTo(startX, by);
          ctx.lineTo(endX, by);
          ctx.stroke();
          ctx.setLineDash([]);

          for (let p = 0; p < 3; p++) {
            const u = ((pulseT * 1.9 + p / 3 + b * 0.16) % 1.0 + 1.0) % 1.0;
            const px = lerp(startX, endX, u);
            const py = by + Math.sin(u * Math.PI * 6) * 3.5;
            ctx.globalAlpha = 1.0;
            ctx.fillStyle = pal.accentBlue;
            ctx.beginPath();
            ctx.arc(px, py, 5.2, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }

      this.drawCrispText(ctx, cfg.title || "光电耦合器 (Optocoupler) · 红外光隔空报信", cx, y1 + 24, { size: 19, color: pal.textPrimary });
      this.drawCrispText(ctx, cfg.emitterLabel || "次级 LED 转红外光", emitterX, y1 + h - 22, { size: 16, color: pal.accentGreen });
      this.drawCrispText(ctx, cfg.barrierLabel || "光穿隔离沟", cx, y1 + h - 22, { size: 16, color: pal.accentBlue });
      this.drawCrispText(ctx, cfg.receiverLabel || "初级光敏管调占空比", receiverX, y1 + h - 22, { size: 16, color: pal.accentGold });
      ctx.restore();
    },

    drawChipActor(ctx, cfg) {
      // Animated Semiconductor / GaN / PWM / MCU Die Package Actor
      const pal = ACTIVE_PALETTE;
      const rawP = cfg.appear !== undefined ? clamp(cfg.appear, 0, 1) : 1.0;
      if (rawP <= 0.01) return;
      const sp = springEval(rawP, "snappy");

      const w = cfg.w || 320, h = cfg.h || 200;
      const cx = cfg.x, cy = cfg.y;
      this._registerBox(cfg.id || cfg.title || "chip", "chip", cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, cfg.checkSafe);

      const accent = cfg.accent || pal.accentGold;
      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;
      const active = cfg.active !== false;

      ctx.save();
      ctx.translate(cx, cy);
      ctx.scale(0.82 + 0.18 * sp, 0.82 + 0.18 * sp);
      ctx.globalAlpha = clamp(rawP * 1.3, 0, 1);

      // Metallic IC pins on left/right & top/bottom
      const pkgW = w * 0.62, pkgH = h * 0.62;
      ctx.strokeStyle = pal.lineNeutral;
      ctx.lineWidth = 4.5;
      for (let i = -2; i <= 2; i++) {
        const py = i * (pkgH * 0.18);
        ctx.beginPath();
        ctx.moveTo(-pkgW / 2 - 18, py);
        ctx.lineTo(-pkgW / 2, py);
        ctx.moveTo(pkgW / 2, py);
        ctx.lineTo(pkgW / 2 + 18, py);
        ctx.stroke();
      }
      for (let i = -2; i <= 2; i++) {
        const px = i * (pkgW * 0.18);
        ctx.beginPath();
        ctx.moveTo(px, -pkgH / 2 - 14);
        ctx.lineTo(px, -pkgH / 2);
        ctx.moveTo(px, pkgH / 2);
        ctx.lineTo(px, pkgH / 2 + 14);
        ctx.stroke();
      }

      // Radiating high-speed switching wave halo when active
      if (active) {
        const ph = (pulseT * 2.2) % 1.0;
        ctx.strokeStyle = accent;
        ctx.globalAlpha = (1 - ph) * 0.55;
        ctx.lineWidth = 2.4;
        this.roundRectPath(ctx, -pkgW / 2 - ph * 26, -pkgH / 2 - ph * 20, pkgW + ph * 52, pkgH + ph * 40, 16);
        ctx.stroke();
        ctx.globalAlpha = 1.0;
      }

      // Dark epoxy IC body
      this.roundRectPath(ctx, -pkgW / 2, -pkgH / 2, pkgW, pkgH, 12);
      ctx.fillStyle = pal.isDark ? "#131C27" : "#1E293B";
      ctx.fill();
      ctx.lineWidth = active ? 2.8 : 1.6;
      ctx.strokeStyle = active ? accent : "#64748B";
      ctx.stroke();

      // Pin-1 orientation dot
      ctx.fillStyle = accent;
      ctx.beginPath();
      ctx.arc(-pkgW / 2 + 16, -pkgH / 2 + 16, 4.5, 0, Math.PI * 2);
      ctx.fill();

      // Chip markings
      this.drawCrispText(ctx, cfg.chipCode || "GaN 150kHz", 0, -10, {
        size: 21, color: "#FFFFFF", stroke: "rgba(15,23,42,0.92)"
      });
      if (cfg.badge) {
        this.drawCrispText(ctx, cfg.badge, 0, 18, {
          size: 16, color: pal.isDark ? accent : "#FBBF24", stroke: "rgba(15,23,42,0.92)"
        });
      }
      if (cfg.title) {
        this.drawCrispText(ctx, cfg.title, 0, h / 2 - 14, { size: 18, color: pal.textPrimary });
      }
      ctx.restore();
    },

    drawCard(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const appear = cfg.appear !== undefined ? clamp(cfg.appear, 0, 1) : 1.0;
      if (appear <= 0.01) return;

      const sp = springEval(appear, "snappy");
      const w = cfg.w || 320, h = cfg.h || 168;
      const liftY = (1 - clamp(sp, 0, 1.1)) * 22;
      const x1 = cfg.x - w / 2, y1 = cfg.y - h / 2 + liftY;
      const accent = cfg.accent || pal.accentBlue;

      this._registerBox(cfg.id || cfg.title, "card", cfg.x - w / 2, cfg.y - h / 2, cfg.x + w / 2, cfg.y + h / 2, cfg.checkSafe);

      ctx.save();
      ctx.translate(cfg.x, cfg.y + liftY);
      const sc = (0.88 + 0.12 * sp) * (cfg.active ? 1.025 : 1.0);
      ctx.scale(sc, sc);
      ctx.translate(-cfg.x, -(cfg.y + liftY));

      ctx.globalAlpha = clamp(appear * 1.25, 0, 1) * (cfg.alpha !== undefined ? cfg.alpha : (cfg.active === false ? 0.72 : 1.0));
      ctx.shadowColor = pal.isDark ? "rgba(0,0,0,0.45)" : "rgba(15,23,42,0.09)";
      ctx.shadowBlur = cfg.active ? 24 : 14;
      ctx.shadowOffsetY = 6;
      this.roundRectPath(ctx, x1, y1, w, h, cfg.radius || 12);
      ctx.fillStyle = cfg.fill || (cfg.active === false ? pal.cardMutedBg : pal.cardBg);
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;

      ctx.lineWidth = cfg.active === false ? 1.2 : 2.6;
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
      this.drawEvolvingPath(ctx, {
        points: [[cfg.x1, cfg.y1], [cfg.x2, cfg.y2]],
        progress: cfg.progress !== undefined ? cfg.progress : 1.0,
        color: cfg.color,
        width: cfg.width || 3.6,
        dashed: cfg.dashed,
        headSize: cfg.headSize || 13,
        particles: cfg.particles !== undefined ? cfg.particles : 2,
        pulseT: cfg.pulseT,
        label: cfg.label,
        labelDy: cfg.labelDy,
        labelSize: cfg.labelSize
      });
    },

    drawCallout(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const appear = cfg.appear !== undefined ? clamp(cfg.appear, 0, 1) : 1.0;
      if (appear <= 0.01) return;
      const sp = springEval(appear, "bouncy");

      const tx = cfg.targetX, ty = cfg.targetY;
      const col = cfg.color || pal.accentGold;
      const pulse = 1 + 0.09 * Math.sin((cfg.pulseT || 0) * Math.PI * 4);
      const r = (cfg.r || 34) * pulse * clamp(sp, 0.2, 1.15);

      ctx.save();
      ctx.globalAlpha = clamp(appear * 1.3, 0, 1);
      ctx.font = '700 21px "Microsoft YaHei UI", Consolas, sans-serif';
      const tw = ctx.measureText(cfg.label || "").width + 34;
      const th = 44;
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

    drawWaveScope(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 760, h = cfg.h || 250;
      const x1 = cfg.x - w / 2, y1 = cfg.y - h / 2;
      this._registerBox(cfg.id || cfg.title || "scope", "plot", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      ctx.save();
      this.roundRectPath(ctx, x1, y1, w, h, 14);
      ctx.fillStyle = pal.cardBg;
      ctx.fill();
      ctx.lineWidth = cfg.active ? 2.4 : 1.6;
      ctx.strokeStyle = cfg.active ? (cfg.accent || pal.accentBlue) : pal.cardBorder;
      ctx.stroke();

      if (cfg.title) {
        ctx.fillStyle = pal.textPrimary;
        ctx.font = '700 18px "Microsoft YaHei UI", Consolas, sans-serif';
        ctx.textAlign = "left";
        ctx.fillText(cfg.title, x1 + 22, y1 + 30);
      }
      if (cfg.readout) {
        ctx.fillStyle = cfg.accent || pal.accentGold;
        ctx.font = '700 18px Consolas, "Microsoft YaHei UI", monospace';
        ctx.textAlign = "right";
        ctx.fillText(cfg.readout, x1 + w - 22, y1 + 30);
      }

      const px = x1 + 26, py = y1 + 50, pw = w - 52, ph = h - 70;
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
      const steps = Math.max(16, Math.round(220 * maxU));
      const phase = cfg.phase !== undefined ? cfg.phase : (cfg.playhead || 0);
      let tipX = px, tipY = py + ph * 0.5, tipCol = pal.accentBlue;

      (cfg.series || []).forEach((s) => {
        const col = s.color || pal.accentBlue;
        tipCol = col;
        ctx.strokeStyle = col;
        ctx.lineWidth = s.width || 3.2;
        ctx.lineJoin = "round";
        ctx.beginPath();
        for (let i = 0; i <= steps; i++) {
          const u = i / 220;
          const val = typeof s.fn === "function" ? clamp(s.fn(u, phase), -1, 1) : 0;
          const sx = px + u * pw;
          const sy = py + ph * 0.5 - val * (ph * 0.40);
          if (i === 0) ctx.moveTo(sx, sy);
          else ctx.lineTo(sx, sy);
          tipX = sx;
          tipY = sy;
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
      } else {
        ctx.fillStyle = tipCol;
        ctx.beginPath();
        ctx.arc(tipX, tipY, 5.2, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    },

    drawSignalPlot(ctx, cfg) {
      return this.drawWaveScope(ctx, cfg);
    },

    drawCompareBars(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 760, h = cfg.h || 260;
      const x1 = cfg.x - w / 2, y1 = cfg.y - h / 2;
      const prog = cfg.progress !== undefined ? springEval(cfg.progress, "gentle") : 1.0;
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

        const frac = clamp((it.value || 0) / Math.max(1e-6, it.max || 100), 0, 1) * clamp(prog, 0, 1.08);
        ctx.fillStyle = it.color || pal.accentBlue;
        this.roundRectPath(ctx, barLeft, cy - 12, Math.max(8, barMaxW * frac), 24, 6);
        ctx.fill();

        ctx.fillStyle = pal.textPrimary;
        ctx.font = '700 18px Consolas, "Microsoft YaHei UI", monospace';
        ctx.textAlign = "right";
        ctx.fillText(it.displayValue || String(it.value || ""), x1 + w - 26, cy);
      });
      ctx.restore();
    },

    /* =========================================================================
     * AMVActors v0.6.0: Living Hardware, RF, Signal-Processing & PCB Actors
     * ========================================================================= */
    drawCrystalClock(ctx, cfg) {
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 680, h = cfg.h || 265;
      const cx = cfg.x, cy = cfg.y;
      const x1 = cx - w / 2, y1 = cy - h / 2;
      this._registerBox(cfg.id || "crystal_clock", "crystal", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;
      const divRatio = cfg.divRatio || 2;
      const appear = cfg.appear !== undefined ? springEval(cfg.appear, "gentle") : 1.0;

      ctx.save();
      ctx.globalAlpha *= clamp(appear * 1.25, 0, 1);
      this.drawSurfacePanel(ctx, x1, y1, w, h, { frameless: cfg.frameless, active: cfg.active, accent: pal.accentGold });

      if (cfg.title) {
        this.drawCrispText(ctx, cfg.title, x1 + 24, y1 + 30, { size: 19, align: "left", color: pal.textPrimary });
      }
      if (cfg.badge) {
        this.drawCrispText(ctx, cfg.badge, x1 + w - 24, y1 + 30, { size: 18, align: "right", color: pal.accentGold });
      }

      // Left: Vibrating Quartz Piezo Resonator Symbol + Dual Load Caps (e.g. C97/C98 22pF)
      const qx = x1 + w * 0.23, qy = y1 + h * 0.54;
      const vib = Math.sin(pulseT * Math.PI * 16) * 3.2;

      // Standing wave acoustic halo around quartz crystal
      for (let k = 0; k < 2; k++) {
        const ph = ((pulseT * 2.2 + k * 0.5) % 1.0 + 1.0) % 1.0;
        ctx.save();
        ctx.strokeStyle = pal.accentGold;
        ctx.globalAlpha *= (1 - ph) * 0.50;
        ctx.lineWidth = 2.0;
        ctx.beginPath();
        ctx.arc(qx, qy, 26 + ph * 44, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      // Crystal electrodes + vibrating quartz slab
      ctx.strokeStyle = pal.textPrimary;
      ctx.lineWidth = 3.0;
      ctx.beginPath();
      ctx.moveTo(qx - 48, qy); ctx.lineTo(qx - 22, qy);
      ctx.moveTo(qx + 22, qy); ctx.lineTo(qx + 48, qy);
      ctx.moveTo(qx - 22, qy - 24); ctx.lineTo(qx - 22, qy + 24);
      ctx.moveTo(qx + 22, qy - 24); ctx.lineTo(qx + 22, qy + 24);
      ctx.stroke();

      ctx.fillStyle = pal.accentGold;
      ctx.strokeStyle = pal.accentGold;
      ctx.lineWidth = 2.4;
      this.roundRectPath(ctx, qx - 13 + vib, qy - 28, 26, 56, 4);
      ctx.globalAlpha *= 0.25;
      ctx.fill();
      ctx.globalAlpha /= 0.25;
      this.roundRectPath(ctx, qx - 13 + vib, qy - 28, 26, 56, 4);
      ctx.stroke();

      // Dual load capacitors to GND (C1 / C2)
      [-42, 42].forEach((dx) => {
        const lx = qx + dx;
        ctx.strokeStyle = pal.accentBlue;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(lx, qy); ctx.lineTo(lx, qy + 26);
        ctx.moveTo(lx - 11, qy + 26); ctx.lineTo(lx + 11, qy + 26);
        ctx.moveTo(lx - 11, qy + 33); ctx.lineTo(lx + 11, qy + 33);
        ctx.moveTo(lx, qy + 33); ctx.lineTo(lx, qy + 48);
        ctx.moveTo(lx - 10, qy + 48); ctx.lineTo(lx + 10, qy + 48);
        ctx.moveTo(lx - 6, qy + 53); ctx.lineTo(lx + 6, qy + 53);
        ctx.stroke();
      });
      this.drawCrispText(ctx, cfg.crystalLabel || "X5 · 27.12MHz", qx, qy - 46, { size: 17, color: pal.accentGold });
      this.drawCrispText(ctx, cfg.capLabel || "C97/C98 · 22pF×2", qx, y1 + h - 22, { size: 15, color: pal.textSecondary });

      // Right: Dual Synchronized Wave Track (Top = Base Crystal f0, Bottom = ÷N Carrier f0/N)
      const wx = x1 + w * 0.44, ww = w * 0.51;
      const wyTop = y1 + h * 0.41, wyBot = y1 + h * 0.72;

      // Divider pill between tracks
      this.drawCrispText(ctx, cfg.divLabel || ("÷" + divRatio + " 锁相分频 -> 13.56MHz 载波"), wx + ww * 0.5, y1 + h * 0.565, {
        size: 16, color: pal.accentGreen
      });

      const drawTrack = (ty, cycles, col, isSquare) => {
        ctx.save();
        ctx.strokeStyle = col;
        ctx.lineWidth = 2.8;
        ctx.beginPath();
        for (let i = 0; i <= 140; i++) {
          const u = i / 140;
          const ph = u * Math.PI * 2 * cycles - pulseT * 14;
          const s = isSquare ? Math.tanh(Math.sin(ph) * 4.5) : Math.sin(ph);
          const px = wx + u * ww;
          const py = ty - s * 20;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.restore();
      };
      drawTrack(wyTop, 6.0, pal.accentGold, false);
      drawTrack(wyBot, 6.0 / Math.max(1, divRatio), pal.accentGreen, false);

      ctx.restore();
    },

    drawFilterStage(ctx, cfg) {
      // Animated LC Low-Pass / Ferrite-Bead / RC Reset-Delay Schematic & Live Signal Filter Actor
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 860, h = cfg.h || 280;
      const cx = cfg.x, cy = cfg.y;
      const x1 = cx - w / 2, y1 = cy - h / 2;
      this._registerBox(cfg.id || "filter_stage", "filter", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      const mode = cfg.mode || "lc_lowpass"; // "lc_lowpass" | "ferrite_bead" | "rc_delay"
      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;
      const cleanP = cfg.cleanProgress !== undefined ? clamp(cfg.cleanProgress, 0, 1) : 1.0;

      ctx.save();
      this.drawSurfacePanel(ctx, x1, y1, w, h, { frameless: cfg.frameless, active: cfg.active, accent: pal.accentBlue });

      if (cfg.title) {
        this.drawCrispText(ctx, cfg.title, x1 + 24, y1 + 30, { size: 19, align: "left", color: pal.textPrimary });
      }
      if (cfg.cutoffLabel) {
        this.drawCrispText(ctx, cfg.cutoffLabel, x1 + w - 24, y1 + 30, { size: 18, align: "right", color: pal.accentGreen });
      }

      const midY = y1 + h * 0.49;
      const inX1 = x1 + 34, inX2 = cx - 108;
      const outX1 = cx + 108, outX2 = x1 + w - 34;

      // 1. Left Input Wave (Noisy multi-harmonic RF or high-ripple power rail or step edge)
      ctx.save();
      ctx.strokeStyle = mode === "rc_delay" ? pal.accentBlue : pal.accentRed;
      ctx.lineWidth = 2.8;
      ctx.beginPath();
      for (let i = 0; i <= 110; i++) {
        const u = i / 110;
        const px = lerp(inX1, inX2, u);
        let val = 0;
        if (mode === "ferrite_bead") {
          val = 0.25 + 0.55 * Math.sin(u * 38 - pulseT * 20) + 0.30 * Math.cos(u * 71 - pulseT * 31);
        } else if (mode === "rc_delay") {
          val = u < 0.18 ? -0.75 : 0.75;
        } else {
          val = 0.62 * Math.sin(u * Math.PI * 6 - pulseT * 11)
              + 0.34 * Math.sin(u * Math.PI * 18 - pulseT * 24)
              + 0.22 * Math.sin(u * Math.PI * 30 - pulseT * 36);
        }
        const py = midY - clamp(val, -1.05, 1.05) * 38;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();
      ctx.restore();
      this.drawCrispText(ctx, cfg.inLabel || (mode === "ferrite_bead" ? "含 13.56MHz 尖峰脉冲" : "基波 + 2/3 次高次谐波"), (inX1 + inX2) / 2, y1 + h - 26, {
        size: 16, color: mode === "rc_delay" ? pal.accentBlue : pal.accentRed
      });

      // 2. Center Schematic Filter Component (Inductor arches / Ferrite cylinder / Resistor + Shunt C to GND)
      ctx.save();
      ctx.strokeStyle = pal.accentGold;
      ctx.lineWidth = 3.4;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(inX2, midY);
      ctx.lineTo(cx - 64, midY);
      ctx.stroke();

      if (mode === "ferrite_bead") {
        // Angled Ferrite Bead cylinder block
        ctx.save();
        ctx.translate(cx - 12, midY);
        ctx.fillStyle = pal.accentGold;
        this.roundRectPath(ctx, -44, -15, 88, 30, 8);
        ctx.globalAlpha = 0.22;
        ctx.fill();
        ctx.globalAlpha = 1.0;
        ctx.strokeStyle = pal.accentGold;
        ctx.lineWidth = 2.8;
        ctx.stroke();
        // Diagonal lossy impedance hash bars
        for (let k = -24; k <= 24; k += 16) {
          ctx.beginPath();
          ctx.moveTo(k - 6, 11); ctx.lineTo(k + 6, -11);
          ctx.stroke();
        }
        ctx.restore();
      } else if (mode === "rc_delay") {
        // Precision zigzag/rectangular IEC resistor symbol
        this.roundRectPath(ctx, cx - 56, midY - 12, 84, 24, 4);
        ctx.stroke();
      } else {
        // Classic 4-arch copper inductor coil (e.g. L7/L8 560nH)
        ctx.beginPath();
        for (let a = 0; a < 4; a++) {
          const ax = cx - 48 + a * 24;
          ctx.arc(ax, midY, 12, Math.PI, 0, false);
        }
        ctx.stroke();
      }

      ctx.beginPath();
      ctx.moveTo(cx + 36, midY);
      ctx.lineTo(outX1, midY);
      ctx.stroke();

      // Shunt Capacitor to GND + Animated Noise Sparks Draining to GND!
      const capX = cx + 62;
      ctx.strokeStyle = pal.accentBlue;
      ctx.lineWidth = 2.8;
      ctx.beginPath();
      ctx.moveTo(capX, midY); ctx.lineTo(capX, midY + 34);
      ctx.moveTo(capX - 18, midY + 34); ctx.lineTo(capX + 18, midY + 34);
      ctx.moveTo(capX - 18, midY + 44); ctx.lineTo(capX + 18, midY + 44);
      ctx.moveTo(capX, midY + 44); ctx.lineTo(capX, midY + 70);
      ctx.moveTo(capX - 16, midY + 70); ctx.lineTo(capX + 16, midY + 70);
      ctx.moveTo(capX - 10, midY + 76); ctx.lineTo(capX + 10, midY + 76);
      ctx.moveTo(capX - 4, midY + 82); ctx.lineTo(capX + 4, midY + 82);
      ctx.stroke();

      // Animated high-frequency noise particles shunting down into GND!
      if (mode !== "rc_delay") {
        for (let p = 0; p < 3; p++) {
          const u = ((pulseT * 2.4 + p / 3) % 1.0 + 1.0) % 1.0;
          const py = lerp(midY + 4, midY + 68, u);
          ctx.fillStyle = pal.accentRed;
          ctx.globalAlpha = (1 - u * 0.75) * cleanP;
          ctx.beginPath();
          ctx.arc(capX + Math.sin(u * 12 + p) * 4, py, 4.2, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();

      this.drawCrispText(ctx, cfg.seriesLabel || (mode === "ferrite_bead" ? "L6 · 120Ω@100MHz" : "L7/L8 · 560nH"), cx - 10, midY - 34, {
        size: 17, color: pal.accentGold
      });
      this.drawCrispText(ctx, cfg.shuntLabel || "C110/C111 · 220pF 泄放接地", cx + 62, y1 + h - 26, {
        size: 15, color: pal.accentBlue
      });

      // 3. Right Output Wave (Pure fundamental 13.56MHz sine / flat clean DC / smooth RC charging curve)
      ctx.save();
      ctx.strokeStyle = pal.accentGreen;
      ctx.lineWidth = 3.4;
      ctx.beginPath();
      for (let i = 0; i <= 110; i++) {
        const u = i / 110;
        const px = lerp(outX1, outX2, u);
        let val = 0;
        if (mode === "ferrite_bead") {
          const remRipple = (1 - cleanP) * 0.45 * Math.sin(u * 40 - pulseT * 20);
          val = 0.32 + remRipple;
        } else if (mode === "rc_delay") {
          const charge = u < 0.12 ? -0.75 : (-0.75 + 1.50 * (1 - Math.exp(-(u - 0.12) * 5.2)));
          val = charge;
        } else {
          const cleanSine = 0.68 * Math.sin(u * Math.PI * 6 - pulseT * 11);
          const dirtyRem = (1 - cleanP) * 0.32 * Math.sin(u * Math.PI * 22 - pulseT * 26);
          val = cleanSine + dirtyRem;
        }
        const py = midY - clamp(val, -1.05, 1.05) * 38;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();
      ctx.restore();

      this.drawCrispText(ctx, cfg.outLabel || (mode === "ferrite_bead" ? "纯净 TVDD 供电" : "纯净 13.56MHz 正弦基波"), (outX1 + outX2) / 2, y1 + h - 26, {
        size: 16, color: pal.accentGreen
      });
      ctx.restore();
    },

    drawBalunStage(ctx, cfg) {
      // Differential TX1/TX2 (180° antiphase) -> 50Ω LC Balun -> IPEX/SMA Antenna -> NFC Card Backscatter -> RX+VMID
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 1120, h = cfg.h || 350;
      const cx = cfg.x, cy = cfg.y;
      const x1 = cx - w / 2, y1 = cy - h / 2;
      this._registerBox(cfg.id || "balun_stage", "balun", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;
      const showCard = cfg.showCard !== false;
      const rxActive = cfg.rxActive !== undefined ? clamp(cfg.rxActive, 0, 1) : (showCard ? 1.0 : 0.0);

      ctx.save();
      this.drawSurfacePanel(ctx, x1, y1, w, h, { frameless: cfg.frameless, active: cfg.active, accent: pal.accentGold });

      if (cfg.title) {
        this.drawCrispText(ctx, cfg.title, x1 + 26, y1 + 30, { size: 20, align: "left", color: pal.textPrimary });
      }
      if (cfg.readout) {
        this.drawCrispText(ctx, cfg.readout, x1 + w - 26, y1 + 30, { size: 18, align: "right", color: pal.accentGreen });
      }

      const txStart = x1 + 44, balX = x1 + w * 0.40, antX = x1 + w * 0.67, cardX = x1 + w * 0.87;
      const topY = y1 + h * 0.36, botY = y1 + h * 0.66, midY = (topY + botY) / 2;

      // 1. Differential TX1 (0°) & TX2 (180° out of phase) traveling waves
      const drawArmWave = (ay, phaseShift, col, label) => {
        ctx.save();
        ctx.strokeStyle = col;
        ctx.lineWidth = 2.8;
        ctx.beginPath();
        for (let i = 0; i <= 90; i++) {
          const u = i / 90;
          const px = lerp(txStart, balX - 72, u);
          const py = ay - Math.sin(u * Math.PI * 5 - pulseT * 12 + phaseShift) * 20;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.restore();
        this.drawCrispText(ctx, label, txStart + 10, ay - 30, { size: 16, align: "left", color: col });
      };
      drawArmWave(topY, 0, pal.accentGold, cfg.tx1Label || "TX1 (+相 · R163 1.5Ω)");
      drawArmWave(botY, Math.PI, pal.accentBlue, cfg.tx2Label || "TX2 (-相 · R164 1.5Ω)");

      // 2. Central LC Lattice Balun Bridge (Differential -> 50Ω Single-Ended)
      const bw = 148, bh = botY - topY + 66;
      ctx.save();
      this.roundRectPath(ctx, balX - bw / 2, midY - bh / 2, bw, bh, 14);
      ctx.fillStyle = pal.isDark ? "rgba(251, 191, 36, 0.10)" : "rgba(217, 119, 6, 0.08)";
      ctx.fill();
      ctx.lineWidth = 2.2;
      ctx.strokeStyle = pal.accentGold;
      ctx.stroke();

      // Lattice cross lines symbolizing LC phase synthesis
      ctx.strokeStyle = pal.accentGold;
      ctx.globalAlpha = 0.55;
      ctx.lineWidth = 2.0;
      ctx.beginPath();
      ctx.moveTo(balX - 46, topY); ctx.lineTo(balX + 46, midY);
      ctx.moveTo(balX - 46, botY); ctx.lineTo(balX + 46, midY);
      ctx.stroke();
      ctx.restore();

      this.drawCrispText(ctx, cfg.balunTitle || "LC 巴伦变换", balX, midY - 12, { size: 18, color: pal.textPrimary });
      this.drawCrispText(ctx, cfg.balunSub || "L10/L11 + C112~115", balX, midY + 14, { size: 14, color: pal.accentGold });

      // 3. Merged Double-Amplitude 50Ω Single-Ended Coax Feed -> IPEX/SMA Antenna Loop
      ctx.save();
      ctx.strokeStyle = pal.accentGreen;
      ctx.lineWidth = 3.6;
      ctx.beginPath();
      for (let i = 0; i <= 70; i++) {
        const u = i / 70;
        const px = lerp(balX + bw / 2, antX - 18, u);
        const py = midY - Math.sin(u * Math.PI * 4 - pulseT * 12) * 28;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.stroke();
      ctx.restore();
      this.drawCrispText(ctx, cfg.feedLabel || "50Ω 单端馈线 · JP4(IPEX)/JP5(SMA)", (balX + bw / 2 + antX) / 2, midY - 44, {
        size: 16, color: pal.accentGreen
      });

      // Antenna coil / SMA port + Radiating 13.56MHz Magnetic Field Rings
      ctx.save();
      ctx.strokeStyle = pal.accentGreen;
      ctx.lineWidth = 4.0;
      ctx.beginPath();
      ctx.ellipse(antX, midY, 16, 48, 0, 0, Math.PI * 2);
      ctx.stroke();

      for (let r = 0; r < 4; r++) {
        const ph = ((pulseT * 1.6 + r / 4) % 1.0 + 1.0) % 1.0;
        ctx.strokeStyle = pal.accentGreen;
        ctx.globalAlpha = (1 - ph) * 0.72;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.arc(antX + 10, midY, 22 + ph * (cardX - antX - 24), -0.68, 0.68);
        ctx.stroke();
      }
      ctx.restore();

      // 4. Optional Approaching NFC Card + 847kHz Load-Modulation Backscatter & RX/VMID Demodulation Tap!
      if (showCard) {
        const hoverX = cardX + Math.sin(pulseT * Math.PI * 2) * 8;
        ctx.save();
        this.roundRectPath(ctx, hoverX - 44, midY - 58, 88, 116, 10);
        ctx.fillStyle = pal.isDark ? "rgba(56, 189, 248, 0.14)" : "rgba(22, 119, 255, 0.10)";
        ctx.fill();
        ctx.lineWidth = 2.4;
        ctx.strokeStyle = pal.accentBlue;
        ctx.stroke();
        // Internal card coil loop
        this.roundRectPath(ctx, hoverX - 30, midY - 42, 60, 84, 6);
        ctx.lineWidth = 1.6;
        ctx.stroke();
        ctx.restore();
        this.drawCrispText(ctx, cfg.cardLabel || "NFC 卡线圈", hoverX, midY, { size: 15, color: pal.accentBlue });

        // Reverse backscatter wave arcs (blue)
        if (rxActive > 0.05) {
          ctx.save();
          for (let b = 0; b < 3; b++) {
            const ph = ((pulseT * 2.1 + b / 3) % 1.0 + 1.0) % 1.0;
            ctx.strokeStyle = pal.accentBlue;
            ctx.globalAlpha = (1 - ph) * 0.75 * rxActive;
            ctx.lineWidth = 2.2;
            ctx.setLineDash([6, 5]);
            ctx.beginPath();
            ctx.arc(hoverX - 36, midY, 18 + ph * (hoverX - antX - 32), Math.PI - 0.58, Math.PI + 0.58);
            ctx.stroke();
          }
          ctx.setLineDash([]);
          ctx.restore();
        }
      }

      // RX + VMID Demodulation Return Branch along bottom
      if (rxActive > 0.05) {
        const rxY = y1 + h - 34;
        this.drawEvolvingPath(ctx, {
          points: [[balX - 96, topY + 14], [balX - 96, rxY], [txStart + 36, rxY]],
          progress: rxActive,
          color: pal.accentBlue,
          width: 2.8,
          particles: 3,
          pulseT: pulseT * 2.0,
          particleColor: pal.accentBlue,
          label: cfg.rxLabel || "RX检波回传: R165(2.7kΩ) -> C116(1nF)隔直 + R166(1kΩ)/VMID偏置",
          labelDy: -16,
          labelSize: 15
        });
      }

      ctx.restore();
    },

    drawSpectrumBars(ctx, cfg) {
      // Frequency-Domain Harmonic Attenuation Visualizer (e.g., 13.56MHz pass vs 27.12/40.68MHz harmonic crush)
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 680, h = cfg.h || 265;
      const cx = cfg.x, cy = cfg.y;
      const x1 = cx - w / 2, y1 = cy - h / 2;
      this._registerBox(cfg.id || "spectrum_bars", "spectrum", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      const filtP = cfg.filterProgress !== undefined ? springEval(cfg.filterProgress, "gentle") : 1.0;
      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;

      ctx.save();
      this.drawSurfacePanel(ctx, x1, y1, w, h, { frameless: cfg.frameless, active: cfg.active, accent: pal.accentGreen });

      if (cfg.title) {
        this.drawCrispText(ctx, cfg.title, x1 + 24, y1 + 30, { size: 19, align: "left", color: pal.textPrimary });
      }
      if (cfg.cutoffText) {
        this.drawCrispText(ctx, cfg.cutoffText, x1 + w - 24, y1 + 30, { size: 17, align: "right", color: pal.accentGold });
      }

      const gx1 = x1 + 48, gx2 = x1 + w - 38, gy1 = y1 + 62, gy2 = y1 + h - 46;
      const gw = gx2 - gx1, gh = gy2 - gy1;

      // Baseline & grid
      ctx.strokeStyle = pal.grid;
      ctx.lineWidth = 1;
      for (let k = 0; k <= 3; k++) {
        const ly = gy1 + (gh * k) / 3;
        ctx.beginPath(); ctx.moveTo(gx1, ly); ctx.lineTo(gx2, ly); ctx.stroke();
      }

      const bars = cfg.bars || [
        { label: "13.56MHz 基波", raw: 0.95, filtered: 0.94, color: pal.accentGreen },
        { label: "27.12MHz 二次", raw: 0.68, filtered: 0.12, color: pal.accentRed },
        { label: "40.68MHz 三次", raw: 0.52, filtered: 0.06, color: pal.accentRed },
        { label: "54.24MHz 四次", raw: 0.36, filtered: 0.03, color: pal.accentRed }
      ];

      const slotW = gw / Math.max(1, bars.length);
      bars.forEach((b, idx) => {
        const bx = gx1 + slotW * (idx + 0.5);
        const bw = Math.min(54, slotW * 0.48);
        const jitter = 0.018 * Math.sin(pulseT * 14 + idx * 2.1);
        const curH = clamp(lerp(b.raw, b.filtered, clamp(filtP, 0, 1.05)) + jitter, 0.03, 1.0) * gh;

        // Ghost unfiltered outline when filtered down
        if (b.raw > b.filtered + 0.1 && filtP > 0.15) {
          ctx.save();
          ctx.strokeStyle = pal.textMuted;
          ctx.globalAlpha = 0.32;
          ctx.setLineDash([4, 4]);
          this.roundRectPath(ctx, bx - bw / 2, gy2 - b.raw * gh, bw, b.raw * gh, 6);
          ctx.stroke();
          ctx.setLineDash([]);
          ctx.restore();
        }

        ctx.fillStyle = b.color || pal.accentBlue;
        this.roundRectPath(ctx, bx - bw / 2, gy2 - curH, bw, curH, 6);
        ctx.fill();

        this.drawCrispText(ctx, b.label, bx, gy2 + 22, { size: 15, color: pal.textSecondary });
      });

      // Animated LC Low-Pass Transfer Curve overlay (fc cutoff knee)
      if (filtP > 0.05) {
        const kneeU = cfg.cutoffU || 0.30;
        ctx.save();
        ctx.strokeStyle = pal.accentGold;
        ctx.globalAlpha = clamp(filtP, 0, 1);
        ctx.lineWidth = 2.8;
        ctx.beginPath();
        for (let i = 0; i <= 90; i++) {
          const u = i / 90;
          const ratio = u / Math.max(0.05, kneeU);
          const gain = 1 / Math.sqrt(1 + Math.pow(ratio, 4)); // 2nd-order LC Butterworth/rolloff
          const px = gx1 + u * gw;
          const py = gy2 - (0.06 + 0.88 * gain) * gh;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.restore();
      }

      ctx.restore();
    },

    drawPinBus(ctx, cfg) {
      // Multi-Lane Digital Bus (SPI / I2C / Control Lines) with Pull-Up Indicators & Live Traveling Bit Packets
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 780, h = cfg.h || 295;
      const cx = cfg.x, cy = cfg.y;
      const x1 = cx - w / 2, y1 = cy - h / 2;
      this._registerBox(cfg.id || "pin_bus", "bus", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;
      const lanes = cfg.lanes || [
        { name: "SCK (Pin 30)", dir: "right", kind: "clock", color: pal.accentGold },
        { name: "MOSI (Pin 28)", dir: "right", kind: "data", color: pal.accentBlue },
        { name: "MISO (Pin 29)", dir: "left", kind: "data", color: pal.accentGreen },
        { name: "CS_N · R160 10k↑", dir: "right", kind: "ctrl", color: pal.accentBlue },
        { name: "IRQ · R161 10k↑", dir: "left", kind: "irq", color: pal.accentGold }
      ];

      ctx.save();
      this.drawSurfacePanel(ctx, x1, y1, w, h, { frameless: cfg.frameless, active: cfg.active, accent: pal.accentBlue });

      if (cfg.title) {
        this.drawCrispText(ctx, cfg.title, x1 + 24, y1 + 30, { size: 19, align: "left", color: pal.textPrimary });
      }
      if (cfg.strapBadge) {
        this.drawCrispText(ctx, cfg.strapBadge, x1 + w - 24, y1 + 30, { size: 17, align: "right", color: pal.accentGreen });
      }

      const lx1 = x1 + 215, lx2 = x1 + w - 42;
      const topY = y1 + 66;
      const rowH = (h - 84) / Math.max(1, lanes.length);

      lanes.forEach((ln, idx) => {
        const ly = topY + (idx + 0.5) * rowH;
        const col = ln.color || pal.accentBlue;

        this.drawCrispText(ctx, ln.name, x1 + 24, ly, { size: 16, align: "left", color: pal.textSecondary });

        // Base bus trace
        ctx.strokeStyle = pal.progTrack;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(lx1, ly); ctx.lineTo(lx2, ly);
        ctx.stroke();

        if (ln.kind === "clock") {
          // Live square clock train
          ctx.strokeStyle = col;
          ctx.lineWidth = 2.4;
          ctx.beginPath();
          for (let i = 0; i <= 96; i++) {
            const u = i / 96;
            const s = Math.sin(u * Math.PI * 16 - pulseT * 18) >= 0 ? 1 : -1;
            const px = lerp(lx1, lx2, u);
            const py = ly - s * 8;
            if (i === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          }
          ctx.stroke();
        } else {
          // Active signal trace + flying bit packets
          ctx.strokeStyle = col;
          ctx.globalAlpha = 0.65;
          ctx.lineWidth = 2.6;
          ctx.beginPath();
          ctx.moveTo(lx1, ly); ctx.lineTo(lx2, ly);
          ctx.stroke();
          ctx.globalAlpha = 1.0;

          for (let p = 0; p < 3; p++) {
            const rawU = ((pulseT * 1.5 + p / 3 + idx * 0.17) % 1.0 + 1.0) % 1.0;
            const u = ln.dir === "left" ? (1 - rawU) : rawU;
            const px = lerp(lx1 + 12, lx2 - 12, u);
            ctx.fillStyle = col;
            this.roundRectPath(ctx, px - 10, ly - 7, 20, 14, 5);
            ctx.fill();
          }
        }
      });

      ctx.restore();
    },

    drawPcbStackup(ctx, cfg) {
      // 4-Layer PCB Stackup Cross-Section, Return-Current Mirror & QFN Thermal Via Array Actor
      const pal = ACTIVE_PALETTE;
      const w = cfg.w || 960, h = cfg.h || 285;
      const cx = cfg.x, cy = cfg.y;
      const x1 = cx - w / 2, y1 = cy - h / 2;
      this._registerBox(cfg.id || "pcb_stackup", "pcb", x1, y1, x1 + w, y1 + h, cfg.checkSafe);

      const pulseT = cfg.pulseT !== undefined ? cfg.pulseT : 0;

      ctx.save();
      this.drawSurfacePanel(ctx, x1, y1, w, h, { frameless: cfg.frameless, active: cfg.active, accent: pal.accentGreen });

      if (cfg.title) {
        this.drawCrispText(ctx, cfg.title, x1 + 24, y1 + 30, { size: 19, align: "left", color: pal.textPrimary });
      }
      if (cfg.badge) {
        this.drawCrispText(ctx, cfg.badge, x1 + w - 24, y1 + 30, { size: 17, align: "right", color: pal.accentGreen });
      }

      const sx1 = x1 + 42, sw = w - 84;
      const layers = cfg.layers || [
        { name: "L1 Top · 50Ω 射频微带线 & QFN-40 贴装层", y: y1 + 78, h: 16, col: pal.accentGold },
        { name: "L2 GND · 完整零割裂参考地平面（镜像回流层）", y: y1 + 126, h: 16, col: pal.accentGreen },
        { name: "L3 PWR · 多域退耦电源内层（3.3V / DVDD）", y: y1 + 174, h: 16, col: pal.accentBlue },
        { name: "L4 Bot · 底层低速控制信号与缝合地铜", y: y1 + 222, h: 16, col: pal.textMuted }
      ];

      // FR-4 Dielectric Core background between L1..L4
      ctx.fillStyle = pal.isDark ? "rgba(16, 185, 129, 0.07)" : "rgba(5, 150, 105, 0.06)";
      ctx.fillRect(sx1, layers[0].y + 8, sw, layers[layers.length - 1].y - layers[0].y);

      const labelOffsetX = cfg.chipLabel === false ? (sx1 + 16) : (sx1 + Math.round(sw * 0.28));
      layers.forEach((ly) => {
        ctx.fillStyle = ly.col;
        ctx.globalAlpha = 0.85;
        this.roundRectPath(ctx, sx1, ly.y, sw, ly.h, 4);
        ctx.fill();
        ctx.globalAlpha = 1.0;
        this.drawCrispText(ctx, ly.name, labelOffsetX, ly.y - 12, { size: 15, align: "left", color: ly.col });
      });

      // QFN-40 EP Thermal Pad + Stitching GND Via Columns on Left
      if (cfg.chipLabel !== false) {
        const qfnX = sx1 + sw * 0.15;
        ctx.fillStyle = pal.textPrimary;
        this.roundRectPath(ctx, qfnX - 58, layers[0].y - 22, 116, 20, 4);
        ctx.fill();
        this.drawCrispText(ctx, cfg.chipLabel || "U23 QFN-40 EP焊盘", qfnX, layers[0].y - 34, { size: 15, color: pal.textPrimary });

        for (let v = -1; v <= 1; v++) {
          const vx = qfnX + v * 28;
          ctx.fillStyle = pal.accentGreen;
          ctx.fillRect(vx - 4, layers[0].y, 8, layers[3].y + layers[3].h - layers[0].y);
        }
      }

      // Forward 50Ω RF Signal Pulse on L1 -> Mirrored Tight Return Current on L2 GND!
      const rfStart = sx1 + sw * 0.36, rfEnd = sx1 + sw * 0.93;
      for (let p = 0; p < 4; p++) {
        const u = ((pulseT * 1.6 + p / 4) % 1.0 + 1.0) % 1.0;
        const fx = lerp(rfStart, rfEnd, u);
        // Forward RF packet on L1 (rightward)
        ctx.fillStyle = pal.accentGold;
        ctx.beginPath();
        ctx.arc(fx, layers[0].y + 8, 6.5, 0, Math.PI * 2);
        ctx.fill();
        // Mirrored return packet on L2 GND directly underneath (leftward)
        const rx = lerp(rfEnd, rfStart, u);
        ctx.fillStyle = pal.accentGreen;
        ctx.beginPath();
        ctx.arc(rx, layers[1].y + 8, 6.0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
  };

  window.K = window.AMVKit;

  /* =========================================================================
   * 3. Manifest Lifecycle & Default Bookmark-Driven Explainer Stage
   * ========================================================================= */
  const SCENE_MAP = {};
  let SUBTITLE_MOTION = "crisp";
  let MANIFEST_DEFAULT_PALETTE = "obsidian";
  let MANIFEST_PALETTE_OVERRIDES = null;

  window.initStudioManifest = function(manifest) {
    if (!manifest) return;
    MANIFEST_DEFAULT_PALETTE = manifest.palette || "obsidian";
    MANIFEST_PALETTE_OVERRIDES = manifest.palette_overrides || null;
    window.AMVKit.setPalette(MANIFEST_DEFAULT_PALETTE, MANIFEST_PALETTE_OVERRIDES);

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

    if (sc.index === 1) {
      K.cueCamera(ctx, cueIndex, cueProgress, [
        { focusX: 960, focusY: 535, zoom: 1.02, entranceZoom: 1.18 },
        { focusX: 960, focusY: 545, zoom: 1.10, spotlightR: 620 }
      ], () => {
        K.drawChipActor(ctx, {
          id: "c_gan", x: 340, y: 365, w: 330, h: 210,
          chipCode: "AMV v0.4 ENGINE", badge: "Spring + Camera",
          title: "二阶弹簧与自动运镜", accent: pal.gold, pulseT: tLocal * 2,
          appear: K.stagger(0, tLocal, 0.08, 0.28)
        });
        K.drawPhysicalMorph(ctx, {
          id: "m_core", x: 1180, y: 385, w: 980, h: 270,
          title: "具象 2.5D 物理形变算子 · 告别静态 PPT 文字框",
          fromLabel: "静态文字方框 PPT", fromSub: "体积臃肿 · 0 镜头运动",
          toLabel: "AMVKit 动态物理演员", toPercent: 25, morph: K.subProgress(tLocal, 0.08, 0.82),
          pulseT: tLocal * 2
        });
        K.drawEvolvingPath(ctx, {
          points: [[515, 365], [675, 365]],
          progress: K.subProgress(tLocal, 0.10, 0.45),
          color: pal.gold, particles: 3, pulseT: tLocal * 2.2, label: "响应式信号"
        });
        K.drawCompareBars(ctx, {
          id: "b_rate", x: 960, y: 745, w: 1340, h: 205,
          title: "AI 科普视频帧间动态活跃度与零重叠通过率",
          progress: K.subProgress(tLocal, 0.12, 0.78),
          items: [
            { label: "传统卡片式生成", value: 18, max: 100, displayValue: "静态 PPT 感", color: pal.muted },
            { label: "AMVKit v0.4 物理运镜", value: 96, max: 100, displayValue: "96% 真动画 + 零重叠", color: pal.green }
          ]
        });
      });
    } else if (sc.index === 2) {
      K.cueCamera(ctx, cueIndex, cueProgress, [
        { focusX: 960, focusY: 525, zoom: 1.03, entranceZoom: 1.15 },
        { focusX: 980, focusY: 470, zoom: 1.12, spotlightR: 600 }
      ], () => {
        K.drawWaveScope(ctx, {
          id: "p_sync", x: 960, y: 375, w: 1320, h: 280,
          title: "48kHz 原子级语音包络 vs 实时动态相位示波器",
          readout: K.rollingNumber(40, 0, tLocal, { suffix: ".00 ms 漂移" }),
          active: true, accent: pal.blue, phase: tLocal,
          series: [
            { color: pal.blue, width: 3.4, fn: (u, ph) => Math.sin(u * 26 - ph * 14) * Math.exp(-((u * 4) % 1) * 1.1) * 0.85 },
            { color: pal.green, width: 2.6, fn: (u, ph) => 0.48 * Math.cos(u * 16 - ph * 10) }
          ]
        });
        K.drawTransformer(ctx, {
          id: "tx_demo", x: 960, y: 710, w: 1120, h: 270,
          title: "具象工程演员示例 · 交变磁通波纹隔空耦合",
          pulseT: tLocal * 2, flux: 1.0
        });
      });
    } else {
      K.cueCamera(ctx, cueIndex, cueProgress, [
        { focusX: 960, focusY: 535, zoom: 1.02, entranceZoom: 1.14 },
        { focusX: 960, focusY: 510, zoom: 1.10, spotlightR: 640 }
      ], () => {
        K.drawOptocoupler(ctx, {
          id: "opto_demo", x: 960, y: 375, w: 1060, h: 245,
          pulseT: tLocal * 2, active: true
        });
        K.drawCard(ctx, {
          id: "s_eq", x: 560, y: 695, w: 540, h: 205,
          tag: "AUDIO MASTERING", title: "1.65kHz -6dB 人声凹槽",
          subtitle: "配乐自动避让人声齿音区 + 动态侧链闪避\\n输出 48kHz / 320kbps 清澈母带",
          accent: pal.blue, active: cueIndex === 0, progress: tLocal
        });
        K.drawCard(ctx, {
          id: "s_qa", x: 1360, y: 695, w: 540, h: 205,
          tag: "MOTION & LAYOUT GATE", title: "防重叠 + 动态能量双门禁",
          subtitle: "自动拦截静态 PPT 低动态画面\\n一键直出九宫格/十六宫格视觉速览",
          accent: pal.green, active: cueIndex >= 1, progress: tLocal
        });
        K.drawEvolvingPath(ctx, {
          points: [[838, 695], [1082, 695]],
          progress: K.subProgress(tLocal, 0.05, 0.55),
          color: pal.gold, particles: 3, pulseT: tLocal * 2.4, label: "--check-motion"
        });
      });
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

    const sc = SCENE_MAP[sceneKey] || {
      index: 1,
      total: 1,
      title: sceneKey || "Full-Bleed Explainer Stage",
      metrics: [
        { label: "采样级音画误差", value: "0.00 ms", tone: "gold" },
        { label: "排版防撞门禁", value: "SafeZone", tone: "green" }
      ]
    };

    window.AMVKit.setPalette(
      sc.palette || MANIFEST_DEFAULT_PALETTE,
      sc.palette_overrides || MANIFEST_PALETTE_OVERRIDES
    );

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
    // Smooth cinematic micro-dissolve & subtle zoom settle on scene entrance (first 10% of tLocal)
    const enterAlpha = tLocal < 0.07 ? (0.45 + 0.55 * easeOutCubic(tLocal / 0.07)) : 1.0;
    ctx.save();
    ctx.globalAlpha = enterAlpha;
    if (typeof window.drawCustomScene === "function") {
      window.drawCustomScene(ctx, sc, tLocal, cueIndex, cueProgress, window.AMVKit, globalProgress);
    } else {
      drawDefaultExplainerScene(ctx, sc, tLocal, cueIndex, cueProgress);
    }
    ctx.restore();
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
    aspect: str = "16:9",
) -> dict:
    """Build a ready-to-render demo manifest.json dictionary."""
    if palette not in SUPPORTED_PALETTES:
        raise ValueError(f"Unsupported palette '{palette}' (expected one of {SUPPORTED_PALETTES})")
    if aspect not in SUPPORTED_ASPECTS:
        raise ValueError(f"Unsupported aspect '{aspect}' (expected one of {SUPPORTED_ASPECTS})")
    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    is_fullstage = theme in {"cinema", "vibe"}
    return {
        "title": title,
        "brand": title,
        "theme": theme,
        "palette": palette,
        "aspect": aspect,
        "tag": f"{width}x{height} 30fps {palette.capitalize()} Stage"
        if is_fullstage
        else "1080p 30fps Code-Driven",
        "footer": "MIT 开源：github.com/linxi27667/agent-motion-video",
        "viewport_title": f"{palette.upper()} STAGE · 1.00x"
        if is_fullstage
        else "PRECISION CANVAS VIEWPORT — 1920x1080 30FPS",
        "studio_html": "studio.html",
        "width": width,
        "height": height,
        "fps": 30,
        "sync_mode": "atomic",
        "subtitle_motion": "glide" if theme == "vibe" else "crisp",
        "render": {
            "capture": "png" if is_fullstage else "jpeg",
            "supersample": 1.5 if is_fullstage else 1.0,
            "crf": 15 if is_fullstage else 18,
            "workers": 1,
            "speed": 1.05,
        },
        "tts": {
            "voice": DEFAULT_VOICE,
            "rate": DEFAULT_RATE,
            "lead_in_sec": 0.20,
            "tail_pad_sec": 0.48,
        },
        "bgm": {
            "enabled": True,
            "mode": "bundled",
            "start_sec": 0.0,
            "beat_sec": DEFAULT_BEAT_SEC,
            "offset_sec": DEFAULT_BEAT_OFFSET_SEC,
            "under_voice_db": DEFAULT_UNDER_VOICE_DB,
            "breather_lift_db": DEFAULT_BREATHER_LIFT_DB,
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
                    {"label": "输出规格", "value": "1080p 30fps", "tone": "gold" if is_fullstage else "blue"},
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
                    {"label": "中英衔接气口", "value": "40 ms", "tone": "gold" if is_fullstage else "blue"},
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
                    {"label": "框体重叠数", "value": "0 处", "tone": "gold" if is_fullstage else "blue"},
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
    palette: str = "auto",
    aspect: str = "16:9",
    force: bool = False,
) -> dict:
    """Scaffold a runnable manifest.json + anti-AI-slop studio.html project directory.

    Supports `palette='auto'` to automatically choose the best-fitting studio palette for `title`.
    """
    from .director import resolve_auto_palette

    if theme not in SUPPORTED_THEMES:
        raise ValueError(f"Unsupported theme '{theme}' (expected one of {SUPPORTED_THEMES})")
    palette = resolve_auto_palette(palette=palette, title=title, theme=theme)
    if palette not in SUPPORTED_PALETTES:
        raise ValueError(f"Unsupported palette '{palette}' (expected one of {SUPPORTED_PALETTES} or 'auto')")
    if aspect not in SUPPORTED_ASPECTS:
        raise ValueError(f"Unsupported aspect '{aspect}' (expected one of {SUPPORTED_ASPECTS})")

    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = target_dir / "manifest.json"
    html_path = target_dir / "studio.html"

    for p in (manifest_path, html_path):
        if p.exists() and not force:
            raise FileExistsError(f"Refusing to overwrite existing file without --force: {p}")

    manifest_data = build_default_manifest(title=title, theme=theme, palette=palette, aspect=aspect)
    if theme == "vibe":
        html_template = VIBE_CINEMA_HTML_TEMPLATE
    elif theme == "cinema":
        html_template = FULLBLEED_CINEMA_HTML_TEMPLATE
    else:
        html_template = STUDIO_HTML_TEMPLATE
    manifest_path.write_text(
        json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    html_path.write_text(html_template, encoding="utf-8")

    return {
        "project_dir": str(target_dir),
        "theme": theme,
        "palette": palette,
        "aspect": aspect,
        "manifest": str(manifest_path),
        "studio_html": str(html_path),
        "scene_count": len(manifest_data["scenes"]),
    }
