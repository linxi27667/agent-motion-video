"""Anti-AI-slop Motion Studio HTML5 Canvas template and manifest scaffolder."""

from __future__ import annotations

import json
from pathlib import Path

from .beat_bgm import DEFAULT_BEAT_OFFSET_SEC, DEFAULT_BEAT_SEC
from .narration import DEFAULT_RATE, DEFAULT_VOICE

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
  .metric-val.amber { color: #D97706; }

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

  #subtitle-wrap {
    position: absolute;
    bottom: 28px;
    left: 48px;
    right: 48px;
    display: flex;
    justify-content: center;
    pointer-events: none;
    z-index: 10;
  }
  #subtitle-box {
    background: rgba(14, 16, 19, 0.90);
    border: 1px solid #2E3440;
    border-radius: 4px;
    padding: 12px 26px;
    color: #F8FAFC;
    font-size: 22px;
    font-weight: 600;
    line-height: 1.45;
    text-align: center;
    max-width: 1160px;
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
        <div class="status-item"><span class="sdot" style="background:#2EB872"></span>BEAT-GRID 1.0628s</div>
        <div class="status-item"><span class="sdot" style="background:#E5A032"></span>AUTO-DUCK -18dB</div>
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

    // Subtle 40px ISA-101 engineering coordinate grid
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

    // Pipeline stage cards across center canvas
    const stages = [
      { id: "01", title: "NARRATION", sub: "10-16 Char Breath Clauses", color: "#1677FF" },
      { id: "02", title: "BEAT-GRID", sub: "1.0628s Vibe Bar Snap", color: "#2EB872" },
      { id: "03", title: "CANVAS STEP", sub: "Deterministic tLocal [0..1]", color: "#E5A032" },
      { id: "04", title: "FFMPEG MUX", sub: "Sidechain -18dB + H.264", color: "#38BDF8" }
    ];

    const boxW = 246;
    const boxH = 142;
    const gap = 46;
    const startX = Math.round((W - (stages.length * boxW + (stages.length - 1) * gap)) / 2);
    const centerY = 290;

    // Animated signal bus lines & data packets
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

    // Bottom real-time sidechain ducking & beat envelope telemetry Oscilloscope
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
      "SIDECHAIN ENVELOPE & BEAT LOCK   tLocal=" + tLocal.toFixed(3) + "   global=" + (globalProgress * 100).toFixed(1) + "%",
      scopeX + 20,
      scopeY + 30
    );

    // Beat markers inside oscilloscope
    const nBeats = 12;
    for (let b = 0; b <= nBeats; b++) {
      const gx = scopeX + 24 + ((scopeW - 48) * b) / nBeats;
      ctx.strokeStyle = b % 4 === 0 ? "#2D3646" : "#1C212B";
      ctx.beginPath();
      ctx.moveTo(gx, scopeY + 52);
      ctx.lineTo(gx, scopeY + scopeH - 26);
      ctx.stroke();
    }

    // Voice waveform trace (top track) & Ducked BGM trace (bottom track)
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

    // Playhead cursor
    const playX = scopeX + 24 + tLocal * innerW;
    ctx.strokeStyle = "#F59E0B";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(playX, scopeY + 48);
    ctx.lineTo(playX, scopeY + scopeH - 22);
    ctx.stroke();
  }

  // Deterministic frame-exact entry hook (supports 4-arg and 5-arg signatures)
  window.renderSceneFrame = function(...args) {
    let sceneKey, tLocal, subtitle, globalProgress;
    if (args.length >= 5) {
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
        { label: "Beat Period", value: "1.0628 s", tone: "green" },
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
    document.getElementById("subtitle-box").textContent = subtitle || "";

    const canvas = document.getElementById("stage-canvas");
    const ctx = canvas.getContext("2d");
    drawPrecisionViewport(ctx, canvas.width, canvas.height, sc.index || 1, Number(tLocal || 0), Number(globalProgress || 0));
  };
</script>
</body>
</html>
"""


def build_default_manifest(title: str = "Code-Driven Product Demo") -> dict:
    """Build a ready-to-render demo manifest.json dictionary."""
    return {
        "title": title,
        "brand": title,
        "tag": "1080p 30fps Code-Driven",
        "footer": "github.com/linxi27667/agent-motion-video · MIT",
        "viewport_title": "PRECISION CANVAS VIEWPORT — 1920x1080 30FPS",
        "studio_html": "studio.html",
        "width": 1920,
        "height": 1080,
        "fps": 30,
        "tts": {
            "voice": DEFAULT_VOICE,
            "rate": DEFAULT_RATE,
            "lead_in_sec": 0.16,
            "tail_pad_sec": 0.42,
        },
        "bgm": {
            "enabled": True,
            "mode": "procedural_vibe",
            "beat_sec": DEFAULT_BEAT_SEC,
            "offset_sec": DEFAULT_BEAT_OFFSET_SEC,
            "under_voice_db": -18.0,
            "breather_lift_db": 5.5,
        },
        "scenes": [
            {
                "key": "intro_architecture",
                "step_label": "CHAPTER 01 / 03",
                "title": "告别录屏掉帧：代码直出 30 帧产品大片",
                "description": "左侧采用瑞士平面纯白高清晰信息栏，右侧采用 ISA-101 精密深灰画布，逐帧确定性步进渲染。",
                "code": "$ amv init --dir ./demo_video\n$ amv render --manifest ./demo_video/manifest.json --out ./demo.mp4",
                "metrics": [
                    {"label": "输出规格", "value": "1080p 30fps", "tone": "blue"},
                    {"label": "时间抖动", "value": "0.00 ms", "tone": "green"},
                    {"label": "色彩编码", "value": "YUV420P", "tone": ""},
                    {"label": "外部素材依赖", "value": "0", "tone": "green"},
                ],
                "narration": "传统屏幕录制经常遇到鼠标抖动、加载转圈与音画不同步。通过无头浏览器逐帧驱动 HTML5 画布，我们可以用纯代码稳定直出三十帧高清产品演示视频。",
                "subtitles": [
                    "告别录屏鼠标抖动与卡顿：无头浏览器逐帧步进驱动 HTML5 画布。",
                    "左侧瑞士纯白规格栏 + 右侧精密深灰舞台，纯代码稳定直出 1080p 30fps 成片。",
                ],
            },
            {
                "key": "tts_and_beat_grid",
                "step_label": "CHAPTER 02 / 03",
                "title": "播音级呼吸断句与 Vibe 卡点网格",
                "description": "自动将长句拆分为 10 至 16 字呼吸短句，并将每个章节的转场时长自动吸附至 1.0628 秒音乐节拍网格。",
                "code": "$ amv beat-grid --duration 45 --beat-sec 1.0628\n$ amv synth-bgm --out bgm.wav --duration 45",
                "metrics": [
                    {"label": "默认播音音色", "value": "Yunyang -2%", "tone": "blue"},
                    {"label": "舒适语速", "value": "4.0 字/秒", "tone": "green"},
                    {"label": "节拍周期", "value": "1.0628 s", "tone": ""},
                    {"label": "四拍小节", "value": "4.2512 s", "tone": ""},
                ],
                "narration": "内置播音级中文断句引擎，把密集的技术长句切分为十到十六字的自然呼吸节拍；同时自动合成零版权极简电子乐，让每次章节切换都精准踩在鼓点上。",
                "subtitles": [
                    "播音级断句引擎：自动切分 10–16 字呼吸短句，保持约每秒 4 字舒适语速。",
                    "纯 Python 程序化合成 Vibe 极简电子 BGM，章节切换自动对齐 1.0628 秒节拍。",
                ],
            },
            {
                "key": "sidechain_signoff",
                "step_label": "CHAPTER 03 / 03",
                "title": "侧链闪避混音与反 AI 腔质量门禁",
                "description": "人声朗读时背景音乐自动压低至负 18 分贝，段落留白处柔和回升，并在交付前自动抽帧核验。",
                "code": "$ amv mix-bgm --video raw.mp4 --bgm bgm.wav --out final.mp4\n$ amv audit --video final.mp4 --html studio.html",
                "metrics": [
                    {"label": "人声下闪避", "value": "-18.0 dB", "tone": "blue"},
                    {"label": "间隙回升", "value": "+5.5 dB", "tone": "green"},
                    {"label": "AI 腔违规项", "value": "0 项", "tone": "green"},
                    {"label": "流媒体快启", "value": "+faststart", "tone": ""},
                ],
                "narration": "借助 FFmpeg 动态侧链压缩，人声响起时背景乐自动退居负十八分贝，停顿间隙自然回升；渲染完成后一条审计命令即可校验帧完整性与反 AI 腔视觉规范。",
                "subtitles": [
                    "FFmpeg 动态侧链闪避：人声下压至 -18dB 不抢词，章节停顿处柔和回升。",
                    "内置 audit 视觉与抽帧门禁：拦截黑帧、紫色渐变与粗左边框，确保交付即精品。",
                ],
            },
        ],
    }


def scaffold_project(
    target_dir: Path,
    title: str = "Code-Driven Product Demo",
    force: bool = False,
) -> dict:
    """Scaffold a runnable manifest.json + anti-AI-slop studio.html project directory."""
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = target_dir / "manifest.json"
    html_path = target_dir / "studio.html"

    for p in (manifest_path, html_path):
        if p.exists() and not force:
            raise FileExistsError(f"Refusing to overwrite existing file without --force: {p}")

    manifest_data = build_default_manifest(title=title)
    manifest_path.write_text(
        json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    html_path.write_text(STUDIO_HTML_TEMPLATE, encoding="utf-8")

    return {
        "project_dir": str(target_dir),
        "manifest": str(manifest_path),
        "studio_html": str(html_path),
        "scene_count": len(manifest_data["scenes"]),
    }
