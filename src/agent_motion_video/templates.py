"""Anti-AI-slop Motion Studio HTML5 Canvas templates (Full-Bleed Dark Cinema + Swiss Split) and manifest scaffolder."""

from __future__ import annotations

import json
from pathlib import Path

from .beat_bgm import DEFAULT_BEAT_OFFSET_SEC, DEFAULT_BEAT_SEC
from .narration import DEFAULT_RATE, DEFAULT_VOICE, VIRAL_SHORT_RATE

FULLBLEED_CINEMA_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>Agent Motion Video — Full-Bleed Dark Cinema</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px;
    height: 1080px;
    overflow: hidden;
    background: #080A0D;
    font-family: "Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC", "Segoe UI", sans-serif;
    -webkit-font-smoothing: antialiased;
    font-variant-numeric: tabular-nums;
    color: #F8FAFC;
  }

  #stage {
    position: relative;
    width: 1920px;
    height: 1080px;
    background: #080A0D;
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
    height: 185px;
    background: linear-gradient(180deg, rgba(6,8,11,0.92) 0%, rgba(6,8,11,0.58) 58%, rgba(6,8,11,0) 100%);
    pointer-events: none;
    z-index: 3;
  }
  .vignette-bottom {
    position: absolute;
    bottom: 0; left: 0; right: 0;
    height: 250px;
    background: linear-gradient(0deg, rgba(6,8,11,0.94) 0%, rgba(6,8,11,0.66) 60%, rgba(6,8,11,0) 100%);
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
    font-size: 20px;
    font-weight: 700;
    color: #FBBF24;
    background: rgba(251, 191, 36, 0.14);
    border: 1.5px solid rgba(251, 191, 36, 0.55);
    padding: 3px 12px;
    border-radius: 4px;
    letter-spacing: 0.04em;
  }
  .hud-topic {
    font-size: 19px;
    font-weight: 700;
    color: #93C5FD;
    letter-spacing: 0.01em;
  }
  .hud-headline {
    font-size: 44px;
    font-weight: 700;
    color: #FFFFFF;
    letter-spacing: -0.015em;
    text-shadow: 0 4px 18px rgba(0,0,0,0.85);
  }

  .hud-metrics {
    display: flex;
    align-items: center;
    gap: 28px;
    background: rgba(14, 18, 24, 0.84);
    border: 1px solid rgba(255, 255, 255, 0.14);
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
    height: 48px;
    background: rgba(255, 255, 255, 0.14);
  }
  .hud-m-val {
    font-size: 42px;
    font-weight: 700;
    line-height: 1.08;
    letter-spacing: -0.02em;
    color: #FFFFFF;
  }
  .hud-m-val.gold, .hud-m-val.amber { color: #FBBF24; }
  .hud-m-val.green { color: #34D399; }
  .hud-m-val.blue { color: #60A5FA; }
  .hud-m-lbl {
    font-size: 18px;
    font-weight: 600;
    color: #CBD5E1;
    margin-top: 3px;
  }

  #mode-banner {
    position: absolute;
    top: 114px;
    left: 56px;
    z-index: 6;
    display: none;
    align-items: center;
    gap: 10px;
    background: rgba(14, 19, 26, 0.92);
    border: 1.5px solid #34D399;
    border-radius: 6px;
    padding: 6px 16px;
    font-size: 21px;
    font-weight: 700;
    color: #F8FAFC;
    box-shadow: 0 8px 24px rgba(0,0,0,0.65);
  }
  .mode-dot {
    width: 11px;
    height: 11px;
    border-radius: 2px;
    background: #34D399;
  }

  /* Zero-Box Floating Outlined Cinema Subtitles (8.5px stroke-behind-fill, unobstructed hero canvas) */
  #sub-wrap {
    position: absolute;
    bottom: 62px;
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
    color: #FFFFFF;
    text-align: center;
    letter-spacing: 0.015em;
    paint-order: stroke fill;
    -webkit-text-stroke: 8.5px rgba(6, 8, 12, 0.96);
    text-shadow: 0 4px 16px rgba(0, 0, 0, 0.92), 0 2px 4px rgba(0, 0, 0, 0.98);
    max-width: 1780px;
  }
  #sub-box .hl {
    color: #FBBF24;
    padding: 0 3px;
    paint-order: stroke fill;
    -webkit-text-stroke: 8.5px rgba(6, 8, 12, 0.96);
  }
  #sub-box .hl-green, #sub-box .ok {
    color: #34D399;
    padding: 0 3px;
    paint-order: stroke fill;
    -webkit-text-stroke: 8.5px rgba(6, 8, 12, 0.96);
  }
  #sub-box .hl-blue, #sub-box .bl {
    color: #60A5FA;
    padding: 0 3px;
    paint-order: stroke fill;
    -webkit-text-stroke: 8.5px rgba(6, 8, 12, 0.96);
  }

  #bottom-strip {
    position: absolute;
    bottom: 24px;
    left: 56px;
    right: 56px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    z-index: 8;
    font-family: Consolas, "Microsoft YaHei UI", monospace;
    font-size: 19px;
    font-weight: 700;
    color: #94A3B8;
  }
  .prog-outer {
    width: 420px;
    height: 5px;
    background: rgba(255,255,255,0.14);
    border-radius: 3px;
    overflow: hidden;
  }
  #prog-inner {
    height: 100%;
    width: 0%;
    background: #FBBF24;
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
        <span class="hud-topic" id="topic-label">agent-motion-video · 1080p 30fps Full-Bleed Cinema</span>
      </div>
      <div class="hud-headline" id="headline">代码驱动全屏暗黑动效与无框描边字幕</div>
    </div>

    <div class="hud-metrics">
      <div class="hud-m-item">
        <div class="hud-m-val gold" id="m1-val">0.00 ms</div>
        <div class="hud-m-lbl" id="m1-lbl">采样级音画误差</div>
      </div>
      <div class="hud-m-divider"></div>
      <div class="hud-m-item">
        <div class="hud-m-val green" id="m2-val">1080p30</div>
        <div class="hud-m-lbl" id="m2-lbl">无损超采样直出</div>
      </div>
    </div>
  </div>

  <div id="mode-banner">
    <span class="mode-dot" id="mode-dot"></span>
    <span id="mode-text">DETERMINISTIC CANVAS PIPELINE</span>
  </div>

  <div id="sub-wrap">
    <div id="sub-box">Ready</div>
  </div>

  <div id="bottom-strip">
    <span id="footer-left">MIT 开源：github.com/linxi27667/agent-motion-video</span>
    <div class="prog-outer"><div id="prog-inner"></div></div>
    <span id="zoom-readout">FULL-BLEED CAD · 1.00x</span>
  </div>
</div>

<script>
  const SCENE_MAP = {};
  let SUBTITLE_MOTION = "crisp";
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const easeOutCubic = t => 1 - Math.pow(1 - clamp(t, 0, 1), 3);

  window.initStudioManifest = function(manifest) {
    if (!manifest) return;
    const topic = [manifest.brand, manifest.tag].filter(Boolean).join(" · ");
    if (topic) document.getElementById("topic-label").textContent = topic;
    if (manifest.footer) document.getElementById("footer-left").textContent = manifest.footer;
    if (manifest.viewport_title) document.getElementById("zoom-readout").textContent = manifest.viewport_title;
    if (manifest.subtitle_motion) SUBTITLE_MOTION = manifest.subtitle_motion;

    (manifest.scenes || []).forEach((sc, idx, arr) => {
      SCENE_MAP[sc.key] = Object.assign({ index: idx + 1, total: arr.length }, sc);
    });
  };

  function drawFullBleedStage(ctx, W, H, sceneIdx, tLocal, globalProgress) {
    const kZoom = sceneIdx === 1 ? lerp(1.35, 1.00, easeOutCubic(clamp(tLocal / 0.28, 0, 1))) : 1.00;
    const grad = ctx.createRadialGradient(W * 0.5, H * 0.5, 80, W * 0.5, H * 0.5, 1040);
    grad.addColorStop(0, "#10161D");
    grad.addColorStop(1, "#07090C");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);

    const gridPx = Math.round(48 * kZoom);
    ctx.strokeStyle = "rgba(255,255,255,0.032)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let x = (W / 2) % gridPx; x < W; x += gridPx) { ctx.moveTo(x, 0); ctx.lineTo(x, H); }
    for (let y = (H / 2) % gridPx; y < H; y += gridPx) { ctx.moveTo(0, y); ctx.lineTo(W, y); }
    ctx.stroke();

    // Centered Hero Engineering Board Frame (clears top HUD and bottom floating subtitle)
    const bw = 1360 * kZoom, bh = 680 * kZoom;
    const rx = (W - bw) / 2, ry = (H - bh) / 2 + 12;
    ctx.fillStyle = "#0D1914";
    ctx.fillRect(rx, ry, bw, bh);
    ctx.strokeStyle = "#34D399";
    ctx.lineWidth = 2.4;
    ctx.strokeRect(rx, ry, bw, bh);

    // Animated pipeline modules & precision octilinear copper traces
    const nodes = [
      { id: "U1", name: "ATOMIC TTS 48kHz", x: 0.18, y: 0.36, col: "#60A5FA" },
      { id: "U2", name: "PAUSE TIGHTENER", x: 0.50, y: 0.36, col: "#34D399" },
      { id: "U3", name: "STROKE SUBTITLE", x: 0.82, y: 0.36, col: "#FBBF24" },
      { id: "U4", name: "VOCAL-POCKET EQ", x: 0.34, y: 0.72, col: "#F87171" },
      { id: "U5", name: "PNG 4:4:4 LANCZOS", x: 0.68, y: 0.72, col: "#34D399" }
    ];

    const links = [[0,1],[1,2],[0,3],[1,4],[3,4],[4,2]];
    ctx.lineCap = "round";
    links.forEach(([a, b], li) => {
      const x1 = rx + nodes[a].x * bw, y1 = ry + nodes[a].y * bh;
      const x2 = rx + nodes[b].x * bw, y2 = ry + nodes[b].y * bh;
      const midX = lerp(x1, x2, 0.5);
      const prog = clamp((tLocal * 1.4) - li * 0.08, 0, 1);
      ctx.strokeStyle = li % 2 === 0 ? "#EF5350" : "#4C9AFF";
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(lerp(x1, midX, clamp(prog * 2, 0, 1)), y1);
      if (prog > 0.5) {
        ctx.lineTo(lerp(midX, x2, clamp((prog - 0.5) * 2, 0, 1)), lerp(y1, y2, clamp((prog - 0.5) * 2, 0, 1)));
      }
      ctx.stroke();
    });

    nodes.forEach((nd, idx) => {
      const nx = rx + nd.x * bw, ny = ry + nd.y * bh;
      const nw = 250 * kZoom, nh = 108 * kZoom;
      const active = ((sceneIdx - 1) % nodes.length) === idx || tLocal > idx * 0.16;
      ctx.fillStyle = active ? "rgba(15, 23, 30, 0.94)" : "rgba(11, 16, 22, 0.86)";
      ctx.strokeStyle = active ? nd.col : "rgba(148, 163, 184, 0.35)";
      ctx.lineWidth = active ? 2.4 : 1.2;
      ctx.fillRect(nx - nw / 2, ny - nh / 2, nw, nh);
      ctx.strokeRect(nx - nw / 2, ny - nh / 2, nw, nh);

      ctx.fillStyle = nd.col;
      ctx.font = "700 16px Consolas, monospace";
      ctx.textAlign = "center";
      ctx.fillText(nd.id, nx, ny - 16);

      ctx.fillStyle = "#FFFFFF";
      ctx.font = "700 20px 'Microsoft YaHei UI', sans-serif";
      ctx.fillText(nd.name, nx, ny + 18);
    });

    // Golden signoff scanline on final stage
    if (sceneIdx >= 3 && tLocal > 0.08 && tLocal < 0.86) {
      const sy = lerp(ry, ry + bh, (tLocal - 0.08) / 0.78);
      ctx.strokeStyle = "#FBBF24";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(rx, sy);
      ctx.lineTo(rx + bw, sy);
      ctx.stroke();
    }
    document.getElementById("zoom-readout").textContent = "FULL-BLEED CINEMA · " + kZoom.toFixed(2) + "x";
  }

  window.renderSceneFrame = function(...args) {
    let sceneKey, tLocal, subtitle, globalProgress, cueElapsedSec;
    if (args.length >= 5 && typeof args[0] === "string" && typeof args[1] === "string") {
      [, sceneKey, tLocal, subtitle, globalProgress, cueElapsedSec] = args;
    } else {
      [sceneKey, tLocal, subtitle, globalProgress, cueElapsedSec] = args;
    }

    const sc = SCENE_MAP[sceneKey] || {
      index: 1,
      total: 1,
      title: sceneKey || "Full-Bleed Dark Cinema",
      metrics: [
        { label: "采样级音画误差", value: "0.00 ms", tone: "gold" },
        { label: "无框描边字幕", value: "8.5 px", tone: "green" }
      ]
    };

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

    document.getElementById("prog-inner").style.width = clamp((globalProgress || 0) * 100, 0, 100).toFixed(1) + "%";

    const canvas = document.getElementById("hero-canvas");
    const ctx = canvas.getContext("2d");
    drawFullBleedStage(ctx, canvas.width, canvas.height, sc.index || 1, Number(tLocal || 0), Number(globalProgress || 0));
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

  /* Left Swiss Flat-White Editorial Spec Column */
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

  /* Right ISA-101 Precision Canvas Viewport */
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

  /* Zero-Box Floating Outlined Subtitles */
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


def build_default_manifest(title: str = "Code-Driven Product Demo", theme: str = "cinema") -> dict:
    """Build a ready-to-render demo manifest.json dictionary for 'cinema' or 'split' theme."""
    is_cinema = theme == "cinema"
    return {
        "title": title,
        "brand": title,
        "theme": theme,
        "tag": "1080p 30fps Full-Bleed Cinema" if is_cinema else "1080p 30fps Code-Driven",
        "footer": "MIT 开源：github.com/linxi27667/agent-motion-video",
        "viewport_title": "FULL-BLEED CINEMA · 1.00x" if is_cinema else "PRECISION CANVAS VIEWPORT — 1920x1080 30FPS",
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
                "title": "全屏暗黑主舞台 · 无框描边悬浮字幕",
                "description": "移除传统白底侧栏与黑底字幕方框，采用 8.5px 深色外描边悬浮大字幕完整露出核心画面。",
                "code": "$ amv init --dir ./demo_video --theme cinema\n$ amv render --manifest ./demo_video/manifest.json --out ./demo.mp4",
                "metrics": [
                    {"label": "输出规格", "value": "1080p 30fps", "tone": "gold" if is_cinema else "blue"},
                    {"label": "音画累计漂移", "value": "0.00 ms", "tone": "green"},
                    {"label": "色彩采样", "value": "PNG 4:4:4", "tone": ""},
                    {"label": "外部依赖", "value": "0", "tone": "green"},
                ],
                "narration": "告别屏幕录制的鼠标抖动与黑底方框遮挡，全屏暗黑主舞台配合无底框外描边大字幕，直接用代码编译三十帧超清产品大片。",
                "clauses": [
                    {
                        "tts": "告别屏幕录制的鼠标抖动与黑底方框遮挡，",
                        "sub": '告别录屏抖动与 <span class="hl">黑底字幕方框</span> 遮挡',
                    },
                    {
                        "tts": "全屏暗黑主舞台配合无底框外描边大字幕，直接直出超清产品大片。",
                        "sub": '全屏暗黑主舞台 + <span class="hl-green">8.5px 外描边悬浮大字幕</span>',
                    },
                ],
            },
            {
                "key": "tts_and_beat_grid",
                "step_label": "STAGE 02 / 03",
                "title": "原子级 48kHz 采样锁死 · 中英混读零断续",
                "description": "逐句独立合成并自动收紧中英切换空白死区至 40 毫秒，屏幕字幕与人声逐字同文零漂移。",
                "banner": "48kHz PCM 句内死区扫描：中英切换 280ms 空白自动收紧至 40ms",
                "code": "$ amv render --manifest manifest.json --out film.mp4 --capture png --supersample 1.5",
                "metrics": [
                    {"label": "中英衔接气口", "value": "40 ms", "tone": "gold" if is_cinema else "blue"},
                    {"label": "采样对齐精度", "value": "48 kHz", "tone": "green"},
                    {"label": "节拍周期", "value": "1.0628 s", "tone": ""},
                    {"label": "四拍小节", "value": "4.2512 s", "tone": ""},
                ],
                "narration": "引擎将每条字幕作为独立原子切片合成，自动消除中英文切换时的机械空白停顿，精确在每次呼吸气口中点同步切词。",
                "clauses": [
                    {
                        "tts": "每条字幕独立合成48千赫兹音频，自动消除AI中英切换死区，",
                        "sub": '原子级 <span class="hl">48kHz</span> 逐句合成 · 自动消除 <span class="hl">AI 中英切换</span> 断续死区',
                    },
                    {
                        "tts": "屏幕字幕与人声逐字同文，精确在呼吸气口中点同步切换。",
                        "sub": '字幕与人声逐字同文 · <span class="hl-green">呼吸中点帧级同步切换</span>',
                    },
                ],
            },
            {
                "key": "sidechain_signoff",
                "step_label": "STAGE 03 / 03",
                "title": "1.65kHz 人声凹槽精混与多进程无损压制",
                "description": "配乐自动挖出负 6 分贝人声中频凹槽并配合动态侧链闪避，多进程超采样直出成片。",
                "banner": "BGM 1650Hz -6dB 人声凹槽 EQ + 动态侧链闪避 (-16 LUFS)",
                "code": "$ amv mix-bgm --video raw.mp4 --bgm bgm.wav --out final.mp4\n$ amv audit --video final.mp4 --html studio.html",
                "metrics": [
                    {"label": "人声凹槽 EQ", "value": "-6.0 dB", "tone": "green"},
                    {"label": "人声下闪避", "value": "-18.0 dB", "tone": "gold" if is_cinema else "blue"},
                    {"label": "AI 腔违规项", "value": "0 项", "tone": "green"},
                    {"label": "流媒体快启", "value": "+faststart", "tone": ""},
                ],
                "narration": "配乐在一点六五千赫兹自动挖出负六分贝人声凹槽并叠加侧链闪避，人声清澈不发糊，渲染完成后一键通过抽帧质量门禁。",
                "clauses": [
                    {
                        "tts": "配乐自动挖出负六分贝人声中频凹槽，叠加动态侧链闪避，",
                        "sub": '配乐 <span class="hl">1.65kHz -6dB</span> 人声凹槽 + <span class="hl-green">动态侧链闪避</span>',
                    },
                    {
                        "tts": "人声字字清澈不发糊，渲染完成后一键通过抽帧质量门禁！",
                        "sub": '人声字字清澈不发糊 · 一键通过 <span class="hl-green">audit 抽帧门禁</span>',
                    },
                ],
            },
        ],
    }


def scaffold_project(
    target_dir: Path,
    title: str = "Code-Driven Product Demo",
    theme: str = "cinema",
    force: bool = False,
) -> dict:
    """Scaffold a runnable manifest.json + anti-AI-slop studio.html project directory."""
    if theme not in {"cinema", "split"}:
        raise ValueError(f"Unsupported theme '{theme}' (expected 'cinema' or 'split')")

    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = target_dir / "manifest.json"
    html_path = target_dir / "studio.html"

    for p in (manifest_path, html_path):
        if p.exists() and not force:
            raise FileExistsError(f"Refusing to overwrite existing file without --force: {p}")

    manifest_data = build_default_manifest(title=title, theme=theme)
    html_template = FULLBLEED_CINEMA_HTML_TEMPLATE if theme == "cinema" else STUDIO_HTML_TEMPLATE
    manifest_path.write_text(
        json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    html_path.write_text(html_template, encoding="utf-8")

    return {
        "project_dir": str(target_dir),
        "theme": theme,
        "manifest": str(manifest_path),
        "studio_html": str(html_path),
        "scene_count": len(manifest_data["scenes"]),
    }
