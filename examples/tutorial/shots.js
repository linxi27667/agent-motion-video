// Codex-V6 style flagship tutorial shots (Acts 1, 2, 3, 5).
// Act 4 ("routes") intentionally omits a shots.js handler so tutorial.js renders ports.svg
// declaratively via focus/mark rectangles — demonstrating hybrid declarative + custom scenes.
(() => {
  "use strict";

  const FONT_UI = '"Microsoft YaHei", "PingFang SC", sans-serif';
  const FONT_MONO = 'Consolas, "Cascadia Mono", monospace';
  const C = {
    bg0: "#040910",
    bg1: "#0e1f2f",
    panel: "#0b1521",
    panelHi: "#122334",
    border: "#294156",
    text: "#f2f7fc",
    muted: "#8ea8be",
    cyan: "#58d8ff",
    mint: "#54e3b8",
    gold: "#ffda63",
    red: "#ff6b6b",
    blue: "#4c8dff",
  };

  const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
  const easeOut = (v) => 1 - Math.pow(1 - clamp(v), 3);

  function backdrop(ctx, w, h, t) {
    const g = ctx.createLinearGradient(0, h, w, 0);
    g.addColorStop(0, C.bg0);
    g.addColorStop(1, C.bg1);
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    ctx.save();
    ctx.strokeStyle = "rgba(88, 216, 255, 0.06)";
    ctx.lineWidth = 1;
    const step = 48;
    const ox = (t * 18) % step;
    for (let x = -step + ox; x < w; x += step) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = 0; y < h; y += step) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }
    ctx.restore();
  }

  function roundBox(ctx, x, y, w, h, r, fill, stroke, lw = 2) {
    ctx.save();
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lw;
      ctx.stroke();
    }
    ctx.restore();
  }

  function header(ctx, w, scene, metricA, metricB) {
    ctx.save();
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = "left";
    ctx.font = `700 24px ${FONT_MONO}`;
    ctx.fillStyle = C.cyan;
    ctx.fillText(scene.chapter || "", 68, 66, 900);

    ctx.font = `700 44px ${FONT_UI}`;
    ctx.fillStyle = C.text;
    ctx.fillText(scene.heading || "", 68, 122, 1180);

    const drawMetric = (spec, rx) => {
      if (!spec) return;
      const [num, lbl] = spec.split("|");
      ctx.textAlign = "right";
      ctx.font = `700 42px ${FONT_MONO}`;
      ctx.fillStyle = C.gold;
      ctx.fillText(num, rx, 92, 240);
      ctx.font = `600 20px ${FONT_UI}`;
      ctx.fillStyle = C.muted;
      ctx.fillText(lbl || "", rx, 122, 240);
    };
    drawMetric(metricA, w - 340);
    drawMetric(metricB, w - 68);

    ctx.strokeStyle = "rgba(130, 180, 215, 0.22)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(68, 144);
    ctx.lineTo(w - 68, 144);
    ctx.stroke();
    ctx.restore();
  }

  function typedText(ctx, text, x, y, size, color, progress, mono = false, maxW = 1400) {
    const n = Math.max(0, Math.round(text.length * clamp(progress)));
    const slice = text.slice(0, n);
    ctx.save();
    ctx.font = `600 ${size}px ${mono ? FONT_MONO : FONT_UI}`;
    ctx.fillStyle = color;
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    ctx.fillText(slice, x, y, maxW);
    if (progress > 0 && progress < 1) {
      const m = ctx.measureText(slice).width;
      ctx.fillStyle = C.cyan;
      ctx.fillRect(x + m + 4, y - size * 0.45, 3, size * 0.9);
    }
    ctx.restore();
  }

  function drawVectorBoard(ctx, bx, by, bw, bh, progress) {
    roundBox(ctx, bx, by, bw, bh, 18, "#081c2c", "#2d6a87", 2.5);
    // Copper traces growing deterministically
    const traces = [
      [[0.12, 0.28], [0.36, 0.28], [0.44, 0.42], [0.64, 0.42]],
      [[0.12, 0.36], [0.32, 0.36], [0.40, 0.50], [0.64, 0.50]],
      [[0.12, 0.68], [0.28, 0.68], [0.35, 0.60], [0.54, 0.60]],
      [[0.74, 0.24], [0.88, 0.24], [0.88, 0.72], [0.74, 0.72]],
      [[0.48, 0.78], [0.66, 0.78], [0.72, 0.66], [0.86, 0.66]],
    ];
    ctx.save();
    ctx.lineWidth = 4;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    traces.forEach((pts, idx) => {
      const k = easeOut((progress - idx * 0.08) * 1.7);
      if (k <= 0.01) return;
      ctx.strokeStyle = idx % 2 === 0 ? C.mint : C.cyan;
      ctx.beginPath();
      ctx.moveTo(bx + pts[0][0] * bw, by + pts[0][1] * bh);
      const segs = pts.length - 1;
      const drawSegs = k * segs;
      for (let i = 0; i < segs; i++) {
        const f = clamp(drawSegs - i);
        if (f <= 0) break;
        const p0 = pts[i];
        const p1 = pts[i + 1];
        ctx.lineTo(
          bx + (p0[0] + (p1[0] - p0[0]) * f) * bw,
          by + (p0[1] + (p1[1] - p0[1]) * f) * bh
        );
      }
      ctx.stroke();
    });

    // Main MCU package & USB ports
    roundBox(ctx, bx + bw * 0.48, by + bh * 0.32, bw * 0.24, bh * 0.34, 10, "#102538", C.gold, 2.5);
    ctx.fillStyle = C.text;
    ctx.font = `700 26px ${FONT_MONO}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("ESP32-P4", bx + bw * 0.60, by + bh * 0.49, bw * 0.22);

    // Two USB-C connectors on left edge
    roundBox(ctx, bx + bw * 0.04, by + bh * 0.22, bw * 0.12, bh * 0.18, 12, "#193449", C.mint, 2);
    roundBox(ctx, bx + bw * 0.04, by + bh * 0.60, bw * 0.12, bh * 0.18, 12, "#193449", C.cyan, 2);
    ctx.font = `700 18px ${FONT_MONO}`;
    ctx.fillStyle = C.mint;
    ctx.fillText("CN1", bx + bw * 0.10, by + bh * 0.31);
    ctx.fillStyle = C.cyan;
    ctx.fillText("CN2", bx + bw * 0.10, by + bh * 0.69);

    // Subtle animated scan bar
    const sx = bx + 20 + ((progress * 1.4) % 1) * (bw - 40);
    const sg = ctx.createLinearGradient(sx - 50, 0, sx + 50, 0);
    sg.addColorStop(0, "rgba(88, 216, 255, 0)");
    sg.addColorStop(0.5, "rgba(88, 216, 255, 0.22)");
    sg.addColorStop(1, "rgba(88, 216, 255, 0)");
    ctx.fillStyle = sg;
    ctx.fillRect(sx - 50, by + 4, 100, bh - 8);
    ctx.restore();
  }

  window.shots = {
    opening({ ctx, width: w, height: h, t, cueIndex, cueProgress, scene }) {
      backdrop(ctx, w, h, t);
      const k = easeOut(t * 1.8);
      const parts = Math.round(152 * easeOut(t * 1.3));
      const wires = Math.round(917 * easeOut(t * 1.1));
      header(ctx, w, scene, `${parts}|器件`, `${wires}|导线`);

      // Left hero title block
      ctx.save();
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      ctx.font = `800 108px ${FONT_MONO}`;
      ctx.fillStyle = C.cyan;
      ctx.fillText("DeepSeek", 82, 385 + 28 * (1 - k), 760);

      ctx.font = `800 88px ${FONT_UI}`;
      ctx.fillStyle = C.text;
      ctx.fillText("也能画四层板吗？", 82, 505 + 18 * (1 - k), 780);

      roundBox(ctx, 82, 560, 620, 74, 12, C.panelHi, C.border, 2);
      ctx.font = `700 30px ${FONT_MONO}`;
      ctx.fillStyle = C.gold;
      ctx.textBaseline = "middle";
      ctx.fillText("6 SHEETS  ·  4 LAYERS  ·  CLI FLOW", 112, 597, 560);

      // Step pill highlight on cue 1
      const stepLabels = ["01 写清需求", "02 查料核脚", "03 拆双路径", "04 复核尺寸"];
      stepLabels.forEach((lbl, i) => {
        const px = 82 + i * 182;
        const active = cueIndex === 1 && i <= Math.floor(cueProgress * 4);
        roundBox(ctx, px, 686, 166, 54, 10, active ? "#1b364d" : C.panel, active ? C.gold : C.border, 1.5);
        ctx.font = `600 22px ${FONT_UI}`;
        ctx.fillStyle = active ? C.gold : C.muted;
        ctx.textAlign = "center";
        ctx.fillText(lbl, px + 83, 713, 150);
      });
      ctx.restore();

      // Right vector board visual
      drawVectorBoard(ctx, 940, 224, 892, 584, 0.25 + 0.75 * t);
    },

    prompt({ ctx, width: w, height: h, t, cueIndex, cueProgress, scene }) {
      backdrop(ctx, w, h, t);
      header(ctx, w, scene, "BAD vs GOOD|指令对比", "STAGE 1|先原理图");

      const wx = 190, wy = 198, ww = 1540, wh = 636;
      const zoom = 1.03 - 0.03 * easeOut(t * 2);
      ctx.save();
      ctx.translate(w / 2, wy + wh / 2);
      ctx.scale(zoom, zoom);
      ctx.translate(-w / 2, -(wy + wh / 2));

      roundBox(ctx, wx, wy, ww, wh, 22, C.panel, "#365068", 2.5);
      // Window top bar
      roundBox(ctx, wx + 2, wy + 2, ww - 4, 66, 20, "#132231", null);
      [C.red, C.gold, C.mint].forEach((col, i) => {
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.arc(wx + 42 + i * 32, wy + 36, 9, 0, Math.PI * 2);
        ctx.fill();
      });
      ctx.font = `700 28px ${FONT_MONO}`;
      ctx.fillStyle = C.text;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText("AI Hardware Agent  /  MCP Session", wx + 150, wy + 36, 700);
      ctx.textAlign = "right";
      ctx.fillStyle = C.cyan;
      ctx.fillText("DeepSeek + EDA CLI", wx + ww - 40, wy + 36, 420);

      if (cueIndex === 0) {
        // Bad vague prompt crossed out in red
        const p = easeOut(cueProgress * 1.9);
        typedText(ctx, "我要做一块开发板。", wx + 68, wy + 250, 58, C.muted, p, false, 1000);
        if (cueProgress > 0.45) {
          const sk = easeOut((cueProgress - 0.45) * 3.2);
          ctx.strokeStyle = C.red;
          ctx.lineWidth = 7;
          ctx.beginPath();
          ctx.moveTo(wx + 60, wy + 250);
          ctx.lineTo(wx + 60 + 540 * sk, wy + 250);
          ctx.stroke();

          roundBox(ctx, wx + 68, wy + 350, 960, 110, 14, "rgba(255, 107, 107, 0.12)", C.red, 2);
          ctx.fillStyle = C.red;
          ctx.font = `700 32px ${FONT_UI}`;
          ctx.textAlign = "left";
          ctx.fillText("缺少主控、接口用途与阶段约束 → 模型会盲猜连线", wx + 102, wy + 405, 890);
        }
      } else {
        // Structured 3-line prompt
        const lines = [
          "1. 做一块四层摄像头开发板，ESP32-P4 主控，C6 负责无线。",
          "2. 两个 Type-C：CN1 直连主控，CN2 经串口芯片下载程序。",
          "3. 先按立创料号核对引脚并只出原理图，等我确认再布局。",
        ];
        lines.forEach((line, idx) => {
          const lp = clamp((cueProgress - idx * 0.15) * 3.6);
          typedText(ctx, line, wx + 64, wy + 178 + idx * 102, 40, idx === 2 ? C.gold : C.text, lp, false, 1380);
        });

        // Attachment chip + send button pulse
        roundBox(ctx, wx + 64, wy + 516, 360, 68, 12, "#16304a", C.cyan, 2);
        ctx.font = `700 30px ${FONT_MONO}`;
        ctx.fillStyle = C.cyan;
        ctx.textAlign = "left";
        ctx.fillText("@ board_spec.md", wx + 96, wy + 550, 310);

        const pulse = easeOut(clamp((cueProgress - 0.65) * 3));
        const bx = wx + ww - 92, by = wy + 550;
        ctx.fillStyle = pulse > 0.1 ? C.mint : C.blue;
        ctx.beginPath();
        ctx.arc(bx, by, 38, 0, Math.PI * 2);
        ctx.fill();
        if (pulse > 0) {
          ctx.strokeStyle = `rgba(84, 227, 184, ${1 - pulse * 0.85})`;
          ctx.lineWidth = 4;
          ctx.beginPath();
          ctx.arc(bx, by, 38 + 34 * pulse, 0, Math.PI * 2);
          ctx.stroke();
        }
        ctx.strokeStyle = "#041118";
        ctx.lineWidth = 5;
        ctx.beginPath();
        ctx.moveTo(bx, by + 14);
        ctx.lineTo(bx, by - 14);
        ctx.moveTo(bx - 12, by - 2);
        ctx.lineTo(bx, by - 14);
        ctx.lineTo(bx + 12, by - 2);
        ctx.stroke();
      }
      ctx.restore();
    },

    parts({ ctx, width: w, height: h, t, cueIndex, cueProgress, scene }) {
      backdrop(ctx, w, h, t);
      header(ctx, w, scene, "48|搜索调用", "27|引脚查询");

      const rows = [
        ["ESP32-P4NRW32", "C22387510", "105"],
        ["ESP32-C6FH4", "C6908287", "33"],
        ["CH343P", "C2846043", "17"],
        ["TYPE-C-31-M-12", "C165948", "16"],
      ];

      // Left parts table
      const tx = 68, ty = 196, tw = 1040, th = 626;
      roundBox(ctx, tx, ty, tw, th, 16, C.panel, C.border, 2);
      ctx.save();
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      ctx.font = `700 28px ${FONT_MONO}`;
      ctx.fillStyle = C.cyan;
      ctx.fillText("eda_parts_search  →  eda_lcsc_pins", tx + 36, ty + 46, 900);

      ctx.font = `600 24px ${FONT_UI}`;
      ctx.fillStyle = C.muted;
      ctx.fillText("器件型号", tx + 36, ty + 112);
      ctx.fillText("立创料号", tx + 520, ty + 112);
      ctx.textAlign = "right";
      ctx.fillText("引脚数", tx + tw - 42, ty + 112);

      const hi = cueIndex === 1 ? easeOut(cueProgress * 2.5) : easeOut(clamp((cueProgress - 0.5) * 2.5));
      rows.forEach(([name, code, pins], i) => {
        const ry = ty + 190 + i * 96;
        const a = easeOut(clamp((t * 3.2 - i * 0.25)));
        if (i === 3 && hi > 0.01) {
          roundBox(ctx, tx + 20, ry - 38, (tw - 40) * hi, 76, 10, "rgba(255, 218, 99, 0.16)", C.gold, 2);
        }
        ctx.strokeStyle = "rgba(130, 175, 210, 0.16)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(tx + 24, ry - 44);
        ctx.lineTo(tx + tw - 24, ry - 44);
        ctx.stroke();

        ctx.globalAlpha = a;
        ctx.textAlign = "left";
        ctx.font = `700 32px ${FONT_MONO}`;
        ctx.fillStyle = i === 3 && hi > 0.3 ? C.gold : C.text;
        ctx.fillText(name, tx + 36, ry, 460);
        ctx.fillStyle = i === 3 && hi > 0.3 ? C.gold : C.cyan;
        ctx.fillText(code, tx + 520, ry, 280);
        ctx.textAlign = "right";
        ctx.fillStyle = C.mint;
        ctx.fillText(pins, tx + tw - 42, ry, 140);
        ctx.globalAlpha = 1;
      });

      // Bottom CLI command bar
      roundBox(ctx, tx + 24, ty + th - 72, tw - 48, 52, 10, "#07111a", "#26435a", 1.5);
      ctx.textAlign = "left";
      ctx.font = `600 24px ${FONT_MONO}`;
      ctx.fillStyle = C.mint;
      ctx.fillText("$ uv run agent-eda lcsc-pins C165948 --live", tx + 44, ty + th - 46, tw - 88);
      ctx.restore();

      // Right 16-pin live inspection card
      const px = 1144, py = 196, pw = 708, ph = 626;
      roundBox(ctx, px, py, pw, ph, 16, C.panel, cueIndex === 1 ? C.gold : C.border, 2);
      ctx.save();
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      ctx.font = `700 28px ${FONT_MONO}`;
      ctx.fillStyle = C.gold;
      ctx.fillText("SYS_LIB  /  C165948  (16 PINS)", px + 34, py + 46, pw - 68);

      const pins = [
        ["A1B12", "GND"], ["A4B9", "VBUS"], ["A5", "CC1"], ["A6", "DP1"],
        ["A7", "DN1"], ["A8", "SBU1"], ["B5", "CC2"], ["B6", "DP2"],
        ["B7", "DN2"], ["B8", "SBU2"], ["B1A12", "GND"], ["B4A9", "VBUS"],
        ["EH1", "SHELL"], ["EH2", "SHELL"], ["EH3", "SHELL"], ["EH4", "SHELL"],
      ];
      const showN = cueIndex === 0 ? Math.floor(cueProgress * 8) : 8 + Math.ceil(cueProgress * 8);
      pins.forEach(([num, label], i) => {
        if (i >= showN) return;
        const col = Math.floor(i / 8);
        const row = i % 8;
        const ix = px + 36 + col * 336;
        const iy = py + 114 + row * 56;
        ctx.font = `700 26px ${FONT_MONO}`;
        ctx.fillStyle = C.cyan;
        ctx.fillText(num, ix, iy, 120);
        ctx.fillStyle = label.startsWith("DP") || label.startsWith("DN") ? C.gold : C.text;
        ctx.fillText(label, ix + 130, iy, 170);
      });
      ctx.restore();
    },

    review({ ctx, width: w, height: h, t, cueIndex, cueProgress, scene }) {
      backdrop(ctx, w, h, t);
      header(ctx, w, scene, "132.08 mm|实测板宽", "9|缩板未通");

      // Left: Board dimension honesty check (100mm coupon limit vs 132.08mm)
      const lx = 68, ly = 196, lw = 980, lh = 626;
      roundBox(ctx, lx, ly, lw, lh, 16, C.panel, C.border, 2);

      const bx = lx + 64, by = ly + 116, bw = 820, bh = 380;
      const limitW = bw * (100 / 132.08);
      const reveal = easeOut(t * 2.1);

      // Green within-100mm zone
      roundBox(ctx, bx, by, limitW, bh, 12, "rgba(84, 227, 184, 0.10)", C.mint, 2.5);
      // Red overflow zone (+32.08mm)
      const overW = (bw - limitW) * reveal;
      roundBox(ctx, bx + limitW, by, overW, bh, 12, "rgba(255, 107, 107, 0.16)", C.red, 2.5);

      ctx.save();
      ctx.textBaseline = "middle";
      ctx.font = `700 28px ${FONT_MONO}`;
      ctx.textAlign = "center";
      ctx.fillStyle = C.mint;
      ctx.fillText("≤ 100 mm 免费打样界线", bx + limitW / 2, by - 34, 520);
      ctx.fillStyle = C.red;
      ctx.fillText("+32.08 mm", bx + limitW + (bw - limitW) / 2, by - 34, 220);

      // Inside zones: honest status tags
      ctx.font = `700 32px ${FONT_UI}`;
      ctx.fillStyle = C.text;
      ctx.fillText("132.08 × 91.44 mm 大板：0 飞线", bx + limitW / 2, by + 165, 560);
      ctx.font = `600 26px ${FONT_UI}`;
      ctx.fillStyle = C.muted;
      ctx.fillText("缩至 98 × 88 mm 后仍有 9 条网络未布通", bx + limitW / 2, by + 230, 560);

      // Dimension ruler line at bottom
      ctx.strokeStyle = C.gold;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(bx, by + bh + 46);
      ctx.lineTo(bx + bw * reveal, by + bh + 46);
      ctx.stroke();
      ctx.fillStyle = C.gold;
      ctx.font = `700 26px ${FONT_MONO}`;
      ctx.fillText("132.08 mm  (实测工程数据 · 未打样未通电)", bx + bw / 2, by + bh + 86, 800);
      ctx.restore();

      // Right: Takeaway cards + closing challenge
      const rx = 1084, ry = 196, rw = 768;
      roundBox(ctx, rx, ry, rw, 170, 16, C.panelHi, C.mint, 2);
      roundBox(ctx, rx, ry + 198, rw, 170, 16, C.panelHi, C.gold, 2);
      const qPulse = cueIndex === 1 ? easeOut(cueProgress * 2.4) : 0.35;
      roundBox(ctx, rx, ry + 396, rw, 230, 16, "#14263a", cueIndex === 1 ? C.cyan : C.border, 2.5);

      ctx.save();
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.font = `700 30px ${FONT_UI}`;
      ctx.fillStyle = C.mint;
      ctx.fillText("原理图初稿：值得交给 DeepSeek", rx + 34, ry + 62, rw - 68);
      ctx.font = `500 25px ${FONT_UI}`;
      ctx.fillStyle = C.muted;
      ctx.fillText("查料、核脚、6 页分区清晰，方便工程师复核", rx + 34, ry + 116, rw - 68);

      ctx.font = `700 30px ${FONT_UI}`;
      ctx.fillStyle = C.gold;
      ctx.fillText("布局布线：仍需工程师亲自把关", rx + 34, ry + 260, rw - 68);
      ctx.font = `500 25px ${FONT_UI}`;
      ctx.fillStyle = C.muted;
      ctx.fillText("器件松散、局部孤岛与板框边界必须实测收敛", rx + 34, ry + 314, rw - 68);

      ctx.globalAlpha = qPulse;
      ctx.font = `700 24px ${FONT_MONO}`;
      ctx.fillStyle = C.cyan;
      ctx.fillText("TRY IT  /  动手改图思考题", rx + 34, ry + 448, rw - 68);
      ctx.font = `700 34px ${FONT_UI}`;
      ctx.fillStyle = C.text;
      ctx.fillText("取消独立串口下载口、只留主控 USB", rx + 34, ry + 512, rw - 68);
      ctx.fillStyle = C.gold;
      ctx.fillText("U7 (CH343P) 还用不用留？", rx + 34, ry + 568, rw - 68);
      ctx.restore();
    },
  };
})();
