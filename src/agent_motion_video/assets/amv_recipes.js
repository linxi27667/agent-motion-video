/* AMVRecipes v1.0 — Curated zero-dependency Canvas 2D shot-recipe library for agent-motion-video.
 *
 * Motion timing, easing curves, spring damping, and choreography inspired by video-shotcraft
 * (Apache License 2.0, Vincentwei1021/video-shotcraft). Re-implemented from scratch in pure HTML5
 * Canvas 2D with zero Remotion runtime, external assets, or third-party brand marks.
 */
(() => {
  "use strict";
  if (window.AMVRecipes) return;

  const FONT_UI = '"Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif';
  const FONT_MONO = '"Cascadia Mono", "JetBrains Mono", "Consolas", monospace';
  const FONT_SERIF = '"STSong", "Songti SC", "Noto Serif CJK SC", serif';

  const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const sub = (t, a, b) => clamp((t - a) / Math.max(1e-6, b - a), 0, 1);
  const easeOutCubic = x => 1 - Math.pow(1 - clamp(x), 3);
  const easeInCubic = x => Math.pow(clamp(x), 3);
  const easeInOutCubic = x => {
    const u = clamp(x);
    return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
  };
  const easeOutExpo = x => (clamp(x) >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(x)));
  const spring = (t, stiffness = 210, damping = 15) => {
    const x = Math.max(0, t);
    if (x <= 0) return 0;
    const w0 = Math.sqrt(Math.max(1, stiffness));
    const zeta = damping / (2 * w0);
    if (zeta < 1) {
      const wd = w0 * Math.sqrt(1 - zeta * zeta);
      return 1 - Math.exp(-zeta * w0 * x) * (Math.cos(wd * x) + (zeta / Math.sqrt(1 - zeta * zeta)) * Math.sin(wd * x));
    }
    return 1 - Math.exp(-w0 * x) * (1 + w0 * x);
  };
  const hash1 = n => {
    const x = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
    return x - Math.floor(x);
  };

  function defaults(opts) {
    const width = opts.width || 1920;
    const height = opts.height || 1080;
    return {
      width,
      height,
      unit: Math.min(width, height) / 1080,
      t: clamp(opts.t ?? 0.5),
      cueIndex: opts.cueIndex ?? 0,
      cueProgress: clamp(opts.cueProgress ?? opts.t ?? 0.5),
      bg: opts.bg || "#091119",
      bg2: opts.bg2 || "#132231",
      panel: opts.panel || "#0D1A26",
      ink: opts.ink || "#F4F7FB",
      muted: opts.muted || "#8EA6BC",
      accent: opts.accent || "#58D8FF",
      accent2: opts.accent2 || "#FFDA63",
      danger: opts.danger || "#FF6B6B",
      title: opts.title || "AMV RECIPE",
      subtitle: opts.subtitle || "",
      eyebrow: opts.eyebrow || "",
      items: opts.items || null,
      image: opts.image || null,
      beforeImage: opts.beforeImage || null,
      afterImage: opts.afterImage || null,
      targets: opts.targets || null,
      values: opts.values || null,
      variant: opts.variant || "",
    };
  }

  function isDarkHex(hex) {
    if (typeof hex !== "string") return true;
    const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(hex.trim());
    if (!m) return true;
    const h = m[1].length === 3 ? m[1].split("").map(c => c + c).join("") : m[1];
    const r = parseInt(h.slice(0, 2), 16);
    const g = parseInt(h.slice(2, 4), 16);
    const b = parseInt(h.slice(4, 6), 16);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b < 128;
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

  function drawCornerBrackets(ctx, x, y, w, h, expand, arm, color, lw = 3.5) {
    const ox = x - expand;
    const oy = y - expand;
    const ow = w + expand * 2;
    const oh = h + expand * 2;
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = lw;
    ctx.lineCap = "round";
    const corners = [
      [[ox, oy + arm], [ox, oy], [ox + arm, oy]],
      [[ox + ow - arm, oy], [ox + ow, oy], [ox + ow, oy + arm]],
      [[ox, oy + oh - arm], [ox, oy + oh], [ox + arm, oy + oh]],
      [[ox + ow - arm, oy + oh], [ox + ow, oy + oh], [ox + ow, oy + oh - arm]],
    ];
    for (const [p0, p1, p2] of corners) {
      ctx.beginPath();
      ctx.moveTo(p0[0], p0[1]);
      ctx.lineTo(p1[0], p1[1]);
      ctx.lineTo(p2[0], p2[1]);
      ctx.stroke();
    }
    ctx.restore();
  }

  const RECIPES = {
    // 1. opening: Synchronized wide-tracked wordmark crystallization.
    letterspace_materialize(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      const g = ctx.createLinearGradient(0, h, w, 0);
      g.addColorStop(0, o.bg);
      g.addColorStop(1, o.bg2);
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);

      // Ambient drifting radial key light so the opening feels alive immediately.
      const glowX = lerp(w * 0.34, w * 0.66, easeInOutCubic(t));
      const glow = ctx.createRadialGradient(glowX, h * 0.48, 24 * unit, glowX, h * 0.48, Math.max(w, h) * 0.46);
      glow.addColorStop(0, "rgba(88,216,255,0.22)");
      glow.addColorStop(0.45, "rgba(88,216,255,0.06)");
      glow.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, w, h);

      const p = easeInOutCubic(sub(t, 0.04, 0.56));
      const drawDash = 0.14 + 0.86 * p;
      const word = o.title.toUpperCase();
      const chars = [...word];
      const fontSize = Math.round(96 * unit);
      const tracking = fontSize * lerp(0.56, 0.36, easeOutCubic(sub(t, 0.0, 0.68)));
      ctx.save();
      ctx.font = `600 ${fontSize}px ${FONT_MONO}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      const widths = chars.map(ch => ctx.measureText(ch).width + tracking);
      const totalW = widths.reduce((a, b) => a + b, -tracking);
      let cx = w / 2 - totalW / 2;

      // Subtle architectural baseline rule expanding outward with wordmark tracking.
      const ruleW = Math.min(w * 0.72, totalW * (0.35 + 0.65 * easeOutCubic(sub(t, 0.04, 0.62))));
      ctx.strokeStyle = o.accent;
      ctx.globalAlpha = 0.25 + 0.55 * easeOutCubic(sub(t, 0.04, 0.5));
      ctx.lineWidth = Math.max(1.5, 2.2 * unit);
      ctx.beginPath();
      ctx.moveTo(w / 2 - ruleW / 2, h * 0.555);
      ctx.lineTo(w / 2 + ruleW / 2, h * 0.555);
      ctx.stroke();
      ctx.globalAlpha = 1;

      for (let i = 0; i < chars.length; i++) {
        const cw = widths[i] - tracking;
        const px = cx + cw / 2;
        const py = h * 0.47;
        ctx.save();
        // Faint guide outline for legibility on early frames.
        ctx.globalAlpha = 0.14 * (1 - p);
        ctx.strokeStyle = o.accent;
        ctx.lineWidth = Math.max(1, 1.5 * unit);
        ctx.strokeText(chars[i], px, py);

        ctx.globalAlpha = 0.35 + 0.65 * p;
        ctx.strokeStyle = o.ink;
        ctx.lineWidth = Math.max(1.5, 2.8 * unit);
        ctx.setLineDash([Math.max(60, fontSize * 4.0) * drawDash, fontSize * 4.5]);
        ctx.strokeText(chars[i], px, py);
        if (p > 0.58) {
          ctx.globalAlpha = sub(p, 0.58, 0.96);
          ctx.fillStyle = o.ink;
          ctx.fillText(chars[i], px, py);
        }
        ctx.restore();
        cx += widths[i];
      }
      if (o.subtitle) {
        ctx.globalAlpha = easeOutCubic(sub(t, 0.38, 0.72));
        ctx.font = `500 ${Math.round(28 * unit)}px ${FONT_UI}`;
        ctx.fillStyle = o.accent;
        ctx.fillText(o.subtitle, w / 2, h * 0.615, w * 0.78);
      }
      ctx.restore();
    },

    // 2. opening / rhythm: Letterpress breathing chapter card with single accent word & rule.
    paper_title_card(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      const paper = raw.bg || "#F6F2E9";
      const dark = isDarkHex(paper);
      ctx.fillStyle = paper;
      ctx.fillRect(0, 0, w, h);
      const glow = ctx.createRadialGradient(w * 0.5, h * 0.46, 20 * unit, w * 0.5, h * 0.46, w * 0.55);
      if (dark) {
        glow.addColorStop(0, "rgba(255,255,255,0.06)");
        glow.addColorStop(1, "rgba(0,0,0,0.42)");
      } else {
        glow.addColorStop(0, "rgba(255,252,244,0.85)");
        glow.addColorStop(1, "rgba(224,214,196,0.32)");
      }
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, w, h);

      const accentColor = raw.accent || (dark ? "#58D8FF" : "#B84724");
      const ink = raw.ink || (dark ? "#F4F7FB" : "#1C1E22");
      const subColor = dark ? o.muted : "#5B5F66";
      const words = o.title.split(/\s+/).filter(Boolean);
      const accentIdx = Number.isInteger(raw.accentWordIndex) ? raw.accentWordIndex : Math.max(0, words.length - 1);
      const fontSize = Math.round(92 * unit);
      ctx.save();
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      ctx.font = `700 ${fontSize}px ${FONT_SERIF}`;
      const spaceW = fontSize * 0.28;
      const widths = words.map(wd => ctx.measureText(wd).width);
      const totalW = widths.reduce((a, b) => a + b, 0) + spaceW * Math.max(0, words.length - 1);
      let x = w / 2 - totalW / 2;
      const y = h * 0.46;
      const fadeOut = 1 - sub(t, 0.88, 1.0);
      ctx.globalAlpha = fadeOut;

      for (let i = 0; i < words.length; i++) {
        const k = easeOutCubic(sub(t, 0.06 + i * 0.07, 0.28 + i * 0.07));
        const sc = lerp(1.28, 1.0, k);
        ctx.save();
        ctx.translate(x + widths[i] / 2, y);
        ctx.scale(sc, sc);
        ctx.globalAlpha = k * fadeOut;
        ctx.font = `${i === accentIdx ? "italic " : ""}700 ${fontSize}px ${FONT_SERIF}`;
        ctx.fillStyle = i === accentIdx ? accentColor : ink;
        ctx.textAlign = "center";
        ctx.fillText(words[i], 0, 0);
        ctx.restore();
        x += widths[i] + spaceW;
      }

      const ruleK = easeOutCubic(sub(t, 0.34, 0.62));
      ctx.fillStyle = accentColor;
      ctx.fillRect(w / 2 - 110 * unit, y + 66 * unit, 220 * unit * ruleK, 6 * unit);

      if (o.subtitle) {
        ctx.globalAlpha = sub(t, 0.42, 0.66) * fadeOut;
        ctx.font = `500 ${Math.round(28 * unit)}px ${FONT_MONO}`;
        ctx.fillStyle = subColor;
        ctx.textAlign = "center";
        ctx.fillText(o.subtitle, w / 2, y + 118 * unit, w * 0.72);
      }
      ctx.restore();
    },

    // 3. camera: Fast 6-frame ease-in punch zoom with anticipation pull-back & rebound/impact settle.
    crash_zoom_punch(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = o.bg;
      ctx.fillRect(0, 0, w, h);

      const impact = o.variant === "impact_shake";
      const antic = sub(t, 0.20, 0.30);
      const punch = easeInCubic(sub(t, 0.30, 0.44));
      const rebound = easeOutCubic(sub(t, 0.44, 0.56));
      let zoom = 1.0 - 0.04 * antic;
      if (t >= 0.30) {
        zoom = impact ? lerp(0.96, 2.15, punch) : lerp(0.96, 2.28, punch) - 0.12 * rebound;
      }
      let shakeX = 0;
      let shakeY = 0;
      if (impact && t >= 0.44 && t <= 0.66) {
        const dt = (t - 0.44) * 32;
        const amp = 14 * unit * Math.exp(-dt / 1.8);
        shakeX = Math.sin(dt * 7.3) * amp;
        shakeY = Math.cos(dt * 9.1) * amp;
      }

      const tx = (raw.focusX ?? w * 0.5);
      const ty = (raw.focusY ?? h * 0.5);
      ctx.save();
      ctx.translate(w / 2 + shakeX, h / 2 + shakeY);
      ctx.scale(zoom, zoom);
      ctx.translate(-tx, -ty);

      const cardW = 480 * unit;
      const cardH = 260 * unit;
      for (let r = 0; r < 2; r++) {
        for (let c = 0; c < 3; c++) {
          const bx = w * 0.5 + (c - 1) * 530 * unit - cardW / 2;
          const by = h * 0.5 + (r - 0.5) * 310 * unit - cardH / 2;
          const isTarget = r === 0 && c === 1;
          roundBox(ctx, bx, by, cardW, cardH, 16 * unit, o.panel, isTarget ? o.accent : "rgba(255,255,255,0.12)", (isTarget ? 3 : 1.5) * unit);
          ctx.fillStyle = isTarget ? o.accent : o.muted;
          ctx.font = `700 ${Math.round(28 * unit)}px ${FONT_MONO}`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(isTarget ? o.title : `NODE 0${r * 3 + c + 1}`, bx + cardW / 2, by + cardH / 2 - (isTarget ? 14 * unit : 0), cardW - 40 * unit);
          if (isTarget && o.subtitle) {
            ctx.fillStyle = o.ink;
            ctx.font = `500 ${Math.round(22 * unit)}px ${FONT_UI}`;
            ctx.fillText(o.subtitle, bx + cardW / 2, by + cardH / 2 + 28 * unit, cardW - 48 * unit);
          }
          if (isTarget && t >= 0.14) {
            const lk = spring(sub(t, 0.14, 0.34) * 1.4, 220, 16);
            drawCornerBrackets(ctx, bx - 10 * unit, by - 10 * unit, cardW + 20 * unit, cardH + 20 * unit, lerp(90 * unit, 0, lk), 34 * unit, o.accent2, 4 * unit);
          }
        }
      }
      ctx.restore();

      if (t >= 0.44 && t <= 0.54) {
        const flash = (1 - sub(t, 0.44, 0.54)) * (impact ? 0.24 : 0.14);
        ctx.fillStyle = impact ? `rgba(120,255,140,${flash})` : `rgba(255,220,140,${flash})`;
        ctx.fillRect(0, 0, w, h);
      }
    },

    // 4. camera / opening: Slow hero card showcase with radial spotlight pool & elevation shadow.
    spotlight_hero_card(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = o.bg;
      ctx.fillRect(0, 0, w, h);

      const drift = easeInOutCubic(t);
      const spot = ctx.createRadialGradient(w * lerp(0.42, 0.56, drift), h * 0.44, 30 * unit, w * 0.5, h * 0.5, w * 0.62);
      spot.addColorStop(0, "rgba(88,216,255,0.22)");
      spot.addColorStop(0.55, "rgba(18,36,52,0.12)");
      spot.addColorStop(1, "rgba(0,0,0,0.82)");
      ctx.fillStyle = spot;
      ctx.fillRect(0, 0, w, h);

      const sc = lerp(0.94, 1.04, drift);
      const cw = Math.min(w * 0.72, 1080 * unit);
      const ch = Math.min(h * 0.56, 560 * unit);
      ctx.save();
      ctx.translate(w / 2, h * 0.48);
      ctx.scale(sc, sc);
      ctx.shadowColor = "rgba(0,0,0,0.6)";
      ctx.shadowBlur = 60 * unit;
      ctx.shadowOffsetY = 24 * unit;
      roundBox(ctx, -cw / 2, -ch / 2, cw, ch, 24 * unit, o.panel, "rgba(255,255,255,0.16)", 2 * unit);
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;

      if (o.image) {
        ctx.save();
        ctx.beginPath();
        ctx.roundRect(-cw / 2 + 18 * unit, -ch / 2 + 18 * unit, cw - 36 * unit, ch - 36 * unit, 16 * unit);
        ctx.clip();
        ctx.drawImage(o.image, -cw / 2 + 18 * unit, -ch / 2 + 18 * unit, cw - 36 * unit, ch - 36 * unit);
        ctx.restore();
      } else {
        ctx.textAlign = "left";
        ctx.textBaseline = "alphabetic";
        ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_MONO}`;
        ctx.fillStyle = o.accent;
        ctx.fillText(o.eyebrow || "FEATURE SPOTLIGHT", -cw / 2 + 64 * unit, -ch / 2 + 88 * unit);
        ctx.font = `800 ${Math.round(64 * unit)}px ${FONT_UI}`;
        ctx.fillStyle = o.ink;
        ctx.fillText(o.title, -cw / 2 + 64 * unit, -ch / 2 + 210 * unit, cw - 128 * unit);
        ctx.font = `500 ${Math.round(32 * unit)}px ${FONT_UI}`;
        ctx.fillStyle = o.muted;
        ctx.fillText(o.subtitle, -cw / 2 + 64 * unit, -ch / 2 + 286 * unit, cw - 128 * unit);
        ctx.fillStyle = o.accent;
        ctx.fillRect(-cw / 2 + 64 * unit, ch / 2 - 84 * unit, (cw - 128 * unit) * easeOutCubic(sub(t, 0.1, 0.7)), 5 * unit);
      }
      ctx.restore();
    },

    // 5. effects: Constant-velocity scanline that locks corner brackets strictly after passing target bottom edge.
    scanline_annotate_focus(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = o.bg;
      ctx.fillRect(0, 0, w, h);

      const bx = w * 0.09;
      const by = h * 0.14;
      const bw = w * 0.82;
      const bh = h * 0.72;
      roundBox(ctx, bx, by, bw, bh, 18 * unit, o.panel, "rgba(130,175,210,0.28)", 2 * unit);

      const targets = o.targets || [
        { label: "HEADER / LOGO", x: 0.05, y: 0.08, w: 0.28, h: 0.12 },
        { label: "PRIMARY CTA", x: 0.68, y: 0.10, w: 0.26, h: 0.11 },
        { label: "HERO CANVAS", x: 0.05, y: 0.28, w: 0.56, h: 0.44 },
        { label: "SPEC MATRIX", x: 0.66, y: 0.30, w: 0.29, h: 0.40 },
        { label: "PALETTE BAR", x: 0.05, y: 0.80, w: 0.90, h: 0.12 },
      ];

      // Draw neutral underlying layout blocks first.
      for (const tg of targets) {
        roundBox(ctx, bx + tg.x * bw, by + tg.y * bh, tg.w * bw, tg.h * bh, 10 * unit, "rgba(255,255,255,0.04)", "rgba(255,255,255,0.10)", 1.5 * unit);
      }

      // Strictly LINEAR scanline (zero easing!) from top to bottom during t in [0.05, 0.58].
      const scanP = clamp((t - 0.05) / 0.53, 0, 1);
      const scanY = by - 12 * unit + (bh + 24 * unit) * scanP;
      let fired = 0;

      for (const tg of targets) {
        const tx = bx + tg.x * bw;
        const ty = by + tg.y * bh;
        const tw = tg.w * bw;
        const th = tg.h * bh;
        const triggerP = clamp(((ty + th) - (by - 12 * unit)) / (bh + 24 * unit), 0, 1);
        const triggerT = 0.05 + triggerP * 0.53;
        if (t >= triggerT) {
          fired++;
          const dt = t - triggerT;
          const k = spring(dt * 3.8, 210, 15);
          const arm = lerp(38 * unit, 24 * unit, easeOutCubic(sub(dt, 0.02, 0.14)));
          drawCornerBrackets(ctx, tx, ty, tw, th, lerp(64 * unit, 0, k), arm, o.accent, 3.5 * unit);
          if (dt < 0.10) {
            const flashA = 0.075 * (1 - dt / 0.10);
            ctx.fillStyle = `rgba(88,216,255,${flashA})`;
            ctx.fillRect(tx, ty, tw, th);
          }
          // Typewriter machine label lagging slightly behind bracket lock.
          const labelP = clamp((dt - 0.03) / 0.14, 0, 1);
          if (labelP > 0) {
            const chars = Math.max(1, Math.round(tg.label.length * labelP));
            const shown = tg.label.slice(0, chars);
            ctx.save();
            ctx.font = `700 ${Math.round(20 * unit)}px ${FONT_MONO}`;
            const lw = ctx.measureText(shown).width + 24 * unit;
            const lh = 34 * unit;
            const ly = Math.max(by + 6 * unit, ty - lh - 6 * unit);
            roundBox(ctx, tx, ly, lw, lh, 6 * unit, o.accent, null);
            ctx.fillStyle = "#06111B";
            ctx.textAlign = "left";
            ctx.textBaseline = "middle";
            ctx.fillText(shown, tx + 12 * unit, ly + lh / 2);
            ctx.restore();
          }
        }
      }

      if (t >= 0.05 && t <= 0.62) {
        const trail = ctx.createLinearGradient(0, scanY - 120 * unit, 0, scanY);
        trail.addColorStop(0, "rgba(88,216,255,0)");
        trail.addColorStop(1, "rgba(88,216,255,0.20)");
        ctx.fillStyle = trail;
        ctx.fillRect(bx, Math.max(by, scanY - 120 * unit), bw, Math.min(120 * unit, scanY - by));
        ctx.fillStyle = o.accent;
        ctx.fillRect(bx, scanY, bw, 3 * unit);
      }

      ctx.save();
      ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_MONO}`;
      ctx.fillStyle = fired === targets.length ? o.accent : o.muted;
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      const status = fired === targets.length ? "SCAN COMPLETE" : `SIGNALS ${String(fired).padStart(2, "0")} / ${String(targets.length).padStart(2, "0")}`;
      ctx.fillText(`${o.title}  ·  ${status}`, bx, by - 24 * unit, bw);
      ctx.restore();
    },

    // 6. effects: Linear spotlight reveal with edge-hugging glow beam (wake/sleep or corner reveal).
    spotlight_sweep_reveal(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = "#030508";
      ctx.fillRect(0, 0, w, h);

      const cx = w * 0.5;
      const cy = h * 0.48;
      const pw = Math.min(w * 0.76, 1180 * unit);
      const ph = Math.min(h * 0.58, 560 * unit);
      const left = cx - pw / 2;
      const top = cy - ph / 2;
      const linearT = clamp(t);

      // Base illuminated panel clipped by linear spotlight sweep.
      ctx.save();
      ctx.beginPath();
      if (o.variant === "corner_expand") {
        ctx.arc(left, top, linearT * Math.hypot(pw, ph) * 1.15, 0, Math.PI * 2);
      } else {
        const beamX = lerp(left - 80 * unit, left + pw + 80 * unit, linearT);
        ctx.arc(beamX, cy, Math.max(220 * unit, ph * 0.62), 0, Math.PI * 2);
      }
      ctx.clip();

      roundBox(ctx, left, top, pw, ph, 20 * unit, o.panel, o.accent, 2 * unit);
      ctx.fillStyle = o.ink;
      ctx.font = `800 ${Math.round(62 * unit)}px ${FONT_UI}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(o.title, cx, cy - 22 * unit, pw - 100 * unit);
      if (o.subtitle) {
        ctx.fillStyle = o.accent;
        ctx.font = `600 ${Math.round(30 * unit)}px ${FONT_MONO}`;
        ctx.fillText(o.subtitle, cx, cy + 56 * unit, pw - 120 * unit);
      }
      ctx.restore();

      // Edge-hugging luminous beam along the top edge following the probe head.
      const bx = lerp(left, left + pw, linearT);
      const glow = ctx.createRadialGradient(bx, top, 2 * unit, bx, top, 120 * unit);
      glow.addColorStop(0, o.accent);
      glow.addColorStop(0.25, "rgba(150,120,255,0.45)");
      glow.addColorStop(1, "rgba(150,120,255,0)");
      ctx.fillStyle = glow;
      ctx.fillRect(bx - 120 * unit, top - 60 * unit, 240 * unit, 120 * unit);
      ctx.fillStyle = "#FFFFFF";
      ctx.fillRect(bx - 40 * unit, top - 2 * unit, 80 * unit, 4 * unit);
    },

    // 7. effects: Escalating combo slam counter with global hit-stop feel and concentration flash.
    impact_hit_feedback(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = o.bg;
      ctx.fillRect(0, 0, w, h);

      const hits = o.items || [
        { label: "SCRIPT", metric: "-40m" },
        { label: "VOICE", metric: "-25m" },
        { label: "EDIT", metric: "-90m" },
      ];
      const slotGap = 0.24;
      let combo = 0;
      const cw = 360 * unit;
      const ch = 220 * unit;
      const gap = 46 * unit;
      const startX = w / 2 - (hits.length * cw + (hits.length - 1) * gap) / 2;

      for (let i = 0; i < hits.length; i++) {
        const hitT = 0.14 + i * slotGap;
        if (t < hitT - 0.08) continue;
        const drop = easeInCubic(sub(t, hitT - 0.08, hitT));
        const landed = t >= hitT;
        if (landed) combo++;
        const settle = landed ? Math.exp(-(t - hitT) * 18) : 0;
        const yOff = (1 - drop) * -280 * unit;
        const x = startX + i * (cw + gap);
        const y = h * 0.44 + yOff;
        roundBox(ctx, x, y, cw, ch, 16 * unit, o.panel, landed ? o.accent2 : o.accent, (landed ? 3 : 2) * unit);
        ctx.fillStyle = o.muted;
        ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(hits[i].label || `HIT ${i + 1}`, x + cw / 2, y + 72 * unit);
        ctx.fillStyle = o.ink;
        ctx.font = `800 ${Math.round(54 * unit)}px ${FONT_MONO}`;
        ctx.fillText(hits[i].metric || `+${i + 1}`, x + cw / 2, y + 144 * unit);

        if (landed && t - hitT < 0.18) {
          const ft = (t - hitT) / 0.18;
          ctx.save();
          ctx.globalAlpha = 1 - ft;
          ctx.fillStyle = o.accent2;
          ctx.font = `italic 900 ${Math.round((68 + i * 14) * unit)}px ${FONT_MONO}`;
          ctx.fillText(hits[i].metric || "HIT!", x + cw / 2, y - 24 * unit - ft * 90 * unit);
          ctx.restore();
        }
        if (settle > 0.25 && i === hits.length - 1) {
          // Brief anime-style concentration rays on final hit.
          ctx.save();
          ctx.strokeStyle = `rgba(255,255,255,${settle * 0.45})`;
          ctx.lineWidth = 2.5 * unit;
          for (let r = 0; r < 24; r++) {
            const ang = (r / 24) * Math.PI * 2 + i;
            ctx.beginPath();
            ctx.moveTo(w / 2 + Math.cos(ang) * 280 * unit, h / 2 + Math.sin(ang) * 280 * unit);
            ctx.lineTo(w / 2 + Math.cos(ang) * 900 * unit, h / 2 + Math.sin(ang) * 900 * unit);
            ctx.stroke();
          }
          ctx.restore();
        }
      }

      if (combo > 0) {
        const pulse = 1 + 0.28 * Math.exp(-((t - (0.14 + (combo - 1) * slotGap)) * 18));
        ctx.save();
        ctx.translate(w - 220 * unit, 190 * unit);
        ctx.scale(pulse, pulse);
        ctx.rotate((-2 * combo * Math.PI) / 180);
        ctx.fillStyle = o.accent2;
        ctx.font = `italic 900 ${Math.round((96 + combo * 14) * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(`×${combo}`, 0, 0);
        ctx.restore();
      }
    },

    // 8. typography: Headline lands, then slanted tapered marker underline draws briskly left-to-right.
    marker_underline_title(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#FAF7F0";
      ctx.fillRect(0, 0, w, h);

      const ink = raw.ink || "#181C21";
      const marker = raw.accent || "#F6B93B";
      const kTitle = easeOutCubic(sub(t, 0.05, 0.28));
      const fontSize = Math.round(92 * unit);
      ctx.save();
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.font = `800 ${fontSize}px ${FONT_UI}`;
      ctx.globalAlpha = kTitle;
      const y = h * 0.46 + (1 - kTitle) * 24 * unit;
      const textW = Math.min(w * 0.78, ctx.measureText(o.title).width);

      // Marker stroke starts strictly AFTER title settles (+4..8f equivalent).
      const strokeK = easeOutCubic(sub(t, 0.36, 0.56));
      if (strokeK > 0.01) {
        const x0 = w / 2 - textW * 0.52;
        const x1 = x0 + textW * 1.04 * strokeK;
        const y0 = y + fontSize * 0.48;
        const y1 = y0 - 8 * unit * strokeK; // slight upward slant matching italic energy
        ctx.save();
        ctx.strokeStyle = marker;
        ctx.lineCap = "round";
        const segs = 16;
        for (let i = 0; i < segs; i++) {
          const u0 = i / segs;
          const u1 = (i + 1) / segs;
          if (u0 >= strokeK) break;
          const f = Math.min(1, u1 / Math.max(0.01, strokeK));
          const sx = lerp(x0, x1, u0 / strokeK);
          const ex = lerp(x0, x1, f);
          const sy = lerp(y0, y1, u0 / strokeK) + (hash1(i * 13.7) - 0.5) * 3.5 * unit;
          const ey = lerp(y0, y1, f) + (hash1((i + 1) * 13.7) - 0.5) * 3.5 * unit;
          ctx.lineWidth = (10 + 10 * Math.sin(u0 * Math.PI)) * unit;
          ctx.beginPath();
          ctx.moveTo(sx, sy);
          ctx.lineTo(ex, ey);
          ctx.stroke();
        }
        ctx.restore();
      }
      ctx.fillStyle = ink;
      ctx.fillText(o.title, w / 2, y, w * 0.84);
      if (o.subtitle) {
        ctx.globalAlpha = easeOutCubic(sub(t, 0.50, 0.72));
        ctx.font = `500 ${Math.round(32 * unit)}px ${FONT_UI}`;
        ctx.fillStyle = isDarkHex(raw.bg || "#FAF7F0") ? o.muted : "#5A6068";
        ctx.fillText(o.subtitle, w / 2, y + 108 * unit, w * 0.76);
      }
      ctx.restore();
    },

    // 9. interaction: Search bar typing -> staggered filter collapse -> target glide + double click ripple.
    type_and_filter(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = o.bg;
      ctx.fillRect(0, 0, w, h);

      const query = o.title || "esp32-p4";
      const typeP = sub(t, 0.06, 0.36);
      const chars = Math.round(query.length * typeP);
      const barW = Math.min(w * 0.62, 960 * unit);
      const barH = 84 * unit;
      const bx = w / 2 - barW / 2;
      const by = h * 0.16;
      roundBox(ctx, bx, by, barW, barH, 16 * unit, o.panel, o.accent, 2.5 * unit);

      ctx.save();
      ctx.font = `700 ${Math.round(36 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      const shown = query.slice(0, chars);
      ctx.fillStyle = o.ink;
      ctx.fillText(shown, bx + 42 * unit, by + barH / 2);
      const blinkOn = typeP < 1 || Math.floor(t * 14) % 2 === 0;
      if (blinkOn) {
        const cw = ctx.measureText(shown).width;
        ctx.fillStyle = o.accent;
        ctx.fillRect(bx + 48 * unit + cw, by + 20 * unit, 3.5 * unit, barH - 40 * unit);
      }
      ctx.restore();

      const filterP = sub(t, 0.44, 0.66);
      const labels = o.items || ["STM32", query.toUpperCase(), "CH343P", "CANFD", "RS485", "LAN8720"];
      const cols = 3;
      const cw = 300 * unit;
      const ch = 160 * unit;
      const gx = 36 * unit;
      const gy = 32 * unit;
      const gridX = w / 2 - (cols * cw + (cols - 1) * gx) / 2;
      const gridY = h * 0.34;
      const targetIdx = Math.min(labels.length - 1, Number.isInteger(raw.targetIndex) ? raw.targetIndex : 1);

      for (let i = 0; i < labels.length; i++) {
        const row = Math.floor(i / cols);
        const col = i % cols;
        const sx = gridX + col * (cw + gx);
        const sy = gridY + row * (ch + gy);
        const isTarget = i === targetIdx;
        if (!isTarget) {
          const out = easeOutCubic(sub(filterP, i * 0.08, i * 0.08 + 0.42));
          if (out >= 1) continue;
          ctx.save();
          ctx.globalAlpha = 1 - out;
          roundBox(ctx, sx, sy + out * 20 * unit, cw, ch, 14 * unit, o.panel, "rgba(255,255,255,0.14)", 1.5 * unit);
          ctx.fillStyle = o.muted;
          ctx.font = `700 ${Math.round(28 * unit)}px ${FONT_MONO}`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(String(labels[i]), sx + cw / 2, sy + ch / 2 + out * 20 * unit);
          ctx.restore();
        } else {
          const glide = easeInOutCubic(sub(t, 0.56, 0.76));
          const tx = lerp(sx, gridX, glide);
          const ty = lerp(sy, gridY, glide) - Math.sin(glide * Math.PI) * 18 * unit;
          roundBox(ctx, tx, ty, cw, ch, 16 * unit, o.panel, o.accent2, 3 * unit);
          ctx.fillStyle = o.accent2;
          ctx.font = `800 ${Math.round(32 * unit)}px ${FONT_MONO}`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(String(labels[i]), tx + cw / 2, ty + ch / 2);

          if (t >= 0.78) {
            for (const lag of [0, 0.05]) {
              const rp = sub(t, 0.78 + lag, 0.96 + lag);
              if (rp > 0 && rp < 1) {
                ctx.save();
                ctx.strokeStyle = `rgba(255,218,99,${1 - rp})`;
                ctx.lineWidth = 3.5 * unit;
                ctx.beginPath();
                ctx.arc(tx + cw / 2, ty + ch / 2, lerp(16 * unit, 92 * unit, rp), 0, Math.PI * 2);
                ctx.stroke();
                ctx.restore();
              }
            }
          }
        }
      }
    },

    // 10. ui-entrance: Stacked card pile crouch anticipation -> hard-accelerating card deal into grid.
    deck_deal_flyin(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = o.bg;
      ctx.fillRect(0, 0, w, h);

      const nCards = 9;
      const cols = 3;
      const cw = 300 * unit;
      const ch = 164 * unit;
      const gx = 34 * unit;
      const gy = 28 * unit;
      const gridLeft = w * 0.56 - (cols * cw + (cols - 1) * gx) / 2;
      const gridTop = h * 0.22;
      const pileX = w * 0.14;
      const pileY = h * 0.50;
      const antic = easeOutCubic(sub(t, 0.06, 0.18));

      for (let k = nCards - 1; k >= 0; k--) {
        // Hard-accelerating dispatch schedule (interval contracts quadratically).
        const cue = 0.18 + 0.055 * k - 0.0032 * k * (k - 1);
        const fly = easeOutCubic(sub(t, cue, cue + 0.15));
        const tx = gridLeft + (k % cols) * (cw + gx);
        const ty = gridTop + Math.floor(k / cols) * (ch + gy);
        const sx = pileX + (((k * 7) % 9) - 4) * 2.4 * unit - antic * 28 * unit * (k === 0 ? 1 : 0.2);
        const sy = pileY - k * 4.5 * unit + antic * 34 * unit;
        const x = lerp(sx, tx, fly);
        const y = lerp(sy, ty, fly) - Math.sin(fly * Math.PI) * 90 * unit;
        const rot = lerp((((k * 5) % 7) - 3) * 0.025, 0, fly);
        const sc = 1 + Math.sin(fly * Math.PI) * 0.08;

        ctx.save();
        ctx.translate(x + cw / 2, y + ch / 2);
        ctx.rotate(rot);
        ctx.scale(sc, sc);
        roundBox(ctx, -cw / 2, -ch / 2, cw, ch, 14 * unit, o.panel, fly > 0.9 ? o.accent : "rgba(255,255,255,0.18)", 2 * unit);
        ctx.fillStyle = fly > 0.9 ? o.ink : o.muted;
        ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        const label = (o.items && o.items[k]) || `SHOT ${String(k + 1).padStart(2, "0")}`;
        ctx.fillText(String(label), -cw / 2 + 24 * unit, -12 * unit, cw - 48 * unit);
        ctx.fillStyle = o.accent;
        ctx.fillRect(-cw / 2 + 24 * unit, 26 * unit, (cw - 80 * unit) * (0.35 + hash1(k + 3) * 0.55), 8 * unit);
        ctx.restore();
      }
      ctx.fillStyle = o.muted;
      ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.fillText(o.title, gridLeft, gridTop - 36 * unit);
    },

    // 11. ui-entrance: Progressive card autofill with jumping cursor, strike-through price downgrade & highlighter.
    product_card_assemble(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#F2EFE8";
      ctx.fillRect(0, 0, w, h);

      const accent = raw.accent || "#2457D6";
      const cw = Math.min(w * 0.72, 1180 * unit);
      const ch = Math.min(h * 0.66, 620 * unit);
      const cx = w / 2 - cw / 2;
      const cy = h / 2 - ch / 2;
      const breathe = lerp(1.0, 1.03, easeInOutCubic(t));

      ctx.save();
      ctx.translate(w / 2, h / 2);
      ctx.scale(breathe, breathe);
      ctx.translate(-w / 2, -h / 2);
      roundBox(ctx, cx, cy, cw, ch, 22 * unit, "#FFFFFF", "#D8D4C9", 2 * unit);

      const slots = [
        { k: 0.08, x: cx + 48 * unit, y: cy + 48 * unit, w: cw * 0.36, h: ch - 96 * unit }, // media
        { k: 0.20, x: cx + cw * 0.44, y: cy + 68 * unit, w: cw * 0.48, h: 64 * unit }, // title
        { k: 0.36, x: cx + cw * 0.44, y: cy + 178 * unit, w: cw * 0.32, h: 74 * unit }, // price
        { k: 0.56, x: cx + cw * 0.44, y: cy + 292 * unit, w: cw * 0.48, h: 120 * unit }, // body
        { k: 0.74, x: cx + cw * 0.44, y: cy + ch - 126 * unit, w: 280 * unit, h: 68 * unit }, // cta
      ];

      // Skeleton bars -> filled content.
      slots.forEach((s, idx) => {
        const fillK = easeOutExpo(sub(t, s.k, s.k + 0.14));
        if (fillK < 1) {
          ctx.save();
          ctx.globalAlpha = 1 - fillK;
          roundBox(ctx, s.x, s.y, s.w, s.h, 12 * unit, "#E6E4DE", null);
          ctx.restore();
        }
        if (fillK > 0.02) {
          ctx.save();
          ctx.globalAlpha = fillK;
          const rise = (1 - fillK) * 18 * unit;
          if (idx === 0) {
            roundBox(ctx, s.x, s.y + rise, s.w, s.h, 14 * unit, "#162438", null);
            ctx.fillStyle = accent;
            ctx.font = `700 ${Math.round(30 * unit)}px ${FONT_MONO}`;
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText("LIVE ASSET", s.x + s.w / 2, s.y + s.h / 2 + rise);
          } else if (idx === 1) {
            ctx.fillStyle = "#181B20";
            ctx.font = `800 ${Math.round(48 * unit)}px ${FONT_UI}`;
            ctx.textAlign = "left";
            ctx.textBaseline = "middle";
            ctx.fillText(o.title, s.x, s.y + s.h / 2 + rise, s.w);
          } else if (idx === 2) {
            const drop = sub(t, 0.44, 0.54);
            ctx.font = `700 ${Math.round(48 * unit)}px ${FONT_MONO}`;
            ctx.fillStyle = drop > 0 ? "#8E9299" : "#181B20";
            ctx.fillText(raw.oldPrice || "$449", s.x, s.y + 38 * unit + rise);
            if (drop > 0) {
              ctx.strokeStyle = "#C43E3E";
              ctx.lineWidth = 6 * unit;
              ctx.beginPath();
              ctx.moveTo(s.x - 4 * unit, s.y + 38 * unit);
              ctx.lineTo(s.x + 135 * unit * drop, s.y + 38 * unit);
              ctx.stroke();
              const pop = spring(sub(t, 0.48, 0.68) * 1.3, 180, 14);
              ctx.save();
              ctx.translate(s.x + 180 * unit, s.y + 38 * unit);
              ctx.scale(lerp(1.18, 1.0, pop), lerp(1.18, 1.0, pop));
              ctx.fillStyle = accent;
              ctx.font = `800 ${Math.round(52 * unit)}px ${FONT_MONO}`;
              ctx.fillText(raw.newPrice || "FREE", 0, 0);
              ctx.restore();
            }
          } else if (idx === 3) {
            const hl = easeOutCubic(sub(t, 0.64, 0.74));
            ctx.fillStyle = "rgba(36,87,214,0.16)";
            ctx.fillRect(s.x, s.y + 8 * unit, s.w * 0.88 * hl, 42 * unit);
            ctx.fillStyle = "#2E333A";
            ctx.font = `500 ${Math.round(28 * unit)}px ${FONT_UI}`;
            ctx.textAlign = "left";
            ctx.fillText(o.subtitle || "Structured spec & live preview", s.x, s.y + 30 * unit + rise, s.w);
          } else if (idx === 4) {
            roundBox(ctx, s.x, s.y, s.w * easeOutCubic(sub(t, 0.74, 0.86)), s.h, 12 * unit, "#181B20", null);
            ctx.fillStyle = "#FFFFFF";
            ctx.font = `700 ${Math.round(26 * unit)}px ${FONT_MONO}`;
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.fillText(raw.cta || "OPEN STUDIO", s.x + s.w / 2, s.y + s.h / 2);
          }
          ctx.restore();
        }
      });

      // Autofill cursor jumping between active slots.
      if (t < 0.86) {
        let active = slots[0];
        let next = slots[0];
        let mix = 0;
        for (let i = 0; i < slots.length; i++) {
          if (t >= slots[i].k) {
            active = slots[i];
            next = slots[Math.min(slots.length - 1, i + 1)];
            mix = easeInOutCubic(sub(t, active.k, active.k + 0.08));
          }
        }
        const fx = lerp(active.x, next.x, mix * 0.15);
        const fy = lerp(active.y, next.y, mix * 0.15);
        const fw = lerp(active.w, next.w, mix * 0.15);
        const fh = lerp(active.h, next.h, mix * 0.15);
        roundBox(ctx, fx - 4 * unit, fy - 4 * unit, fw + 8 * unit, fh + 8 * unit, 14 * unit, null, accent, 2.5 * unit);
      }
      ctx.restore();
    },

    // 12. data: Fast-whip -> rebound -> slow-inspection scrub before/after comparison slider.
    before_after_slider(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = o.bg;
      ctx.fillRect(0, 0, w, h);

      const padX = w * 0.08;
      const padY = h * 0.14;
      const bw = w - padX * 2;
      const bh = h - padY * 2;

      // Fast whip (0.10->0.22: 8%->76%), rebound (0.22->0.34: 76%->70%), pause, slow scrub (0.44->0.78: 70%->40%).
      let ratio = 0.08;
      if (t < 0.10) {
        ratio = 0.08 - 0.015 * sub(t, 0.05, 0.10);
      } else if (t < 0.22) {
        ratio = lerp(0.065, 0.76, easeOutCubic(sub(t, 0.10, 0.22)));
      } else if (t < 0.34) {
        ratio = lerp(0.76, 0.70, easeInOutCubic(sub(t, 0.22, 0.34)));
      } else if (t < 0.44) {
        ratio = 0.70;
      } else if (t < 0.78) {
        ratio = lerp(0.70, 0.40, easeInOutCubic(sub(t, 0.44, 0.78)));
      } else {
        ratio = 0.40;
      }

      // BEFORE layer (desaturated / muted).
      roundBox(ctx, padX, padY, bw, bh, 18 * unit, "#1B2027", "rgba(255,255,255,0.16)", 2 * unit);
      if (o.beforeImage) {
        ctx.drawImage(o.beforeImage, padX, padY, bw, bh);
      } else {
        ctx.fillStyle = "#4A525E";
        ctx.font = `700 ${Math.round(48 * unit)}px ${FONT_UI}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(raw.beforeTitle || "RAW DRAFT / NO GRADE", w / 2, h / 2);
      }

      // AFTER layer clipped to slider X.
      const splitX = padX + bw * ratio;
      ctx.save();
      ctx.beginPath();
      ctx.rect(padX, padY, bw * ratio, bh);
      ctx.clip();
      const ag = ctx.createLinearGradient(padX, padY, padX + bw, padY + bh);
      ag.addColorStop(0, "#0C2438");
      ag.addColorStop(1, "#184E5A");
      ctx.fillStyle = ag;
      ctx.fillRect(padX, padY, bw, bh);
      if (o.afterImage) {
        ctx.drawImage(o.afterImage, padX, padY, bw, bh);
      } else {
        ctx.fillStyle = o.accent;
        ctx.font = `800 ${Math.round(54 * unit)}px ${FONT_UI}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(o.title || "GRADED / FINAL", w / 2, h / 2);
      }
      ctx.restore();

      // Corner tags well inside safe area.
      roundBox(ctx, padX + 24 * unit, padY + 24 * unit, 130 * unit, 44 * unit, 8 * unit, "rgba(0,0,0,0.58)", o.accent, 1.5 * unit);
      roundBox(ctx, padX + bw - 154 * unit, padY + 24 * unit, 130 * unit, 44 * unit, 8 * unit, "rgba(0,0,0,0.58)", "rgba(255,255,255,0.28)", 1.5 * unit);
      ctx.font = `700 ${Math.round(20 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = o.accent;
      ctx.fillText("AFTER", padX + 89 * unit, padY + 46 * unit);
      ctx.fillStyle = o.muted;
      ctx.fillText("BEFORE", padX + bw - 89 * unit, padY + 46 * unit);

      // Divider line & velocity-stretched handle.
      ctx.fillStyle = "#FFFFFF";
      ctx.fillRect(splitX - 2 * unit, padY, 4 * unit, bh);
      const whipping = t >= 0.10 && t <= 0.24;
      ctx.save();
      ctx.translate(splitX, h / 2);
      ctx.scale(whipping ? 1.18 : 1.0, 1.0);
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(0, 0, 28 * unit, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#0A141E";
      ctx.lineWidth = 3 * unit;
      ctx.beginPath();
      ctx.moveTo(-8 * unit, -7 * unit);
      ctx.lineTo(-14 * unit, 0);
      ctx.lineTo(-8 * unit, 7 * unit);
      ctx.moveTo(8 * unit, -7 * unit);
      ctx.lineTo(14 * unit, 0);
      ctx.lineTo(8 * unit, 7 * unit);
      ctx.stroke();
      ctx.restore();
    },

    // 13. data: Real-time oscilloscope stream with deterministic Gaussian spike event & alert color flip.
    oscilloscope_stream(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#050B12";
      ctx.fillRect(0, 0, w, h);

      const gx = w * 0.08;
      const gy = h * 0.22;
      const gw = w * 0.84;
      const gh = h * 0.56;
      roundBox(ctx, gx, gy, gw, gh, 16 * unit, "#07131E", "rgba(88,216,255,0.22)", 2 * unit);

      ctx.strokeStyle = "rgba(88,216,255,0.09)";
      ctx.lineWidth = 1;
      for (let i = 1; i < 6; i++) {
        ctx.beginPath();
        ctx.moveTo(gx, gy + (gh * i) / 6);
        ctx.lineTo(gx + gw, gy + (gh * i) / 6);
        ctx.stroke();
      }

      const phase = Math.min(t, 0.78) * 6.0;
      const samples = 140;
      const spikeCenter = 0.56;
      let peakVal = 0;
      ctx.save();
      ctx.beginPath();
      for (let i = 0; i <= samples; i++) {
        const u = i / samples;
        const x = gx + 20 * unit + u * (gw - 40 * unit);
        const worldU = u + phase * 0.35;
        const base = Math.sin(worldU * 14) * 0.14 + Math.sin(worldU * 29 + 1.2) * 0.05;
        const dist = (u + (phase - 3.2) * 0.12) - spikeCenter;
        const spike = Math.exp(-(dist * dist) / 0.0022) * 0.52;
        const val = base + spike;
        peakVal = Math.max(peakVal, val);
        const y = gy + gh * 0.62 - val * gh * 0.78;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      const alert = peakVal > 0.38;
      ctx.strokeStyle = alert ? o.danger : o.accent;
      ctx.lineWidth = 4.5 * unit;
      ctx.stroke();
      ctx.restore();

      ctx.font = `700 ${Math.round(30 * unit)}px ${FONT_MONO}`;
      ctx.fillStyle = o.muted;
      ctx.textAlign = "left";
      ctx.fillText(o.title || "LIVE SIGNAL STREAM", gx, gy - 26 * unit);
      ctx.textAlign = "right";
      ctx.fillStyle = alert ? o.danger : o.accent;
      const readout = alert ? "SPIKE +2.2x" : "NOMINAL";
      ctx.fillText(readout, gx + gw, gy - 26 * unit);
    },

    // 14. data: Chart value bursts above ceiling rule, then Y-axis smoothly rescales.
    axis_rescale_shock(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#F5F1E7";
      ctx.fillRect(0, 0, w, h);

      const gx = w * 0.12;
      const gy = h * 0.24;
      const gw = w * 0.76;
      const gh = h * 0.58;
      const vals = o.values || [18, 28, 36, 44, 58, 72, 165];
      const rescale = easeOutExpo(sub(t, 0.56, 0.76));
      const yMax = lerp(100, 200, rescale);
      const drawP = easeOutCubic(sub(t, 0.08, 0.48));

      ctx.strokeStyle = "rgba(25,28,32,0.16)";
      ctx.lineWidth = 1.5 * unit;
      const step = rescale > 0.3 ? 50 : 25;
      for (let v = 0; v <= yMax; v += step) {
        const py = gy + gh - (v / yMax) * gh;
        ctx.beginPath();
        ctx.moveTo(gx, py);
        ctx.lineTo(gx + gw, py);
        ctx.stroke();
        ctx.fillStyle = "#5B6068";
        ctx.font = `600 ${Math.round(22 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";
        ctx.fillText(String(v), gx - 16 * unit, py);
      }

      const maxIdx = drawP * (vals.length - 1);
      ctx.save();
      ctx.strokeStyle = t >= 0.42 && rescale < 0.4 ? (raw.accent || "#C4472B") : "#182438";
      ctx.lineWidth = 6 * unit;
      ctx.lineJoin = "round";
      ctx.beginPath();
      for (let i = 0; i < vals.length; i++) {
        if (i > Math.ceil(maxIdx)) break;
        const frac = i <= maxIdx ? 1 : maxIdx - Math.floor(maxIdx);
        const px = gx + (i / (vals.length - 1)) * gw;
        const rawPy = gy + gh - (vals[i] / yMax) * gh;
        if (i === 0) ctx.moveTo(px, rawPy);
        else {
          const prevX = gx + ((i - 1) / (vals.length - 1)) * gw;
          const prevY = gy + gh - (vals[i - 1] / yMax) * gh;
          ctx.lineTo(lerp(prevX, px, frac), lerp(prevY, rawPy, frac));
        }
      }
      ctx.stroke();
      ctx.restore();

      ctx.fillStyle = "#181C21";
      ctx.font = `800 ${Math.round(40 * unit)}px ${FONT_UI}`;
      ctx.textAlign = "left";
      ctx.fillText(o.title || "OFF THE CHARTS", gx, gy - 44 * unit);
    },

    // 15. data: Staggered 270-degree ignition needle self-test sweeping max arc then settling to target.
    gauge_needle_selftest(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = o.bg;
      ctx.fillRect(0, 0, w, h);

      const gauges = o.items || [
        { label: "FPS", value: 0.96, readout: "60" },
        { label: "SYNC", value: 0.99, readout: "0ms" },
        { label: "QUALITY", value: 0.88, readout: "PNG" },
      ];
      const r = 138 * unit;
      const gap = 360 * unit;
      const startAngle = Math.PI * 0.75;
      const sweepArc = Math.PI * 1.5;

      gauges.forEach((g, idx) => {
        const gx = w / 2 + (idx - (gauges.length - 1) / 2) * gap;
        const gy = h * 0.50;
        const delay = idx * 0.06;
        const up = easeOutCubic(sub(t, 0.08 + delay, 0.28 + delay));
        const back = spring(sub(t, 0.28 + delay, 0.72 + delay) * 1.6, 175, 13);
        const norm = t < 0.28 + delay ? up : lerp(1.0, g.value ?? 0.8, back);
        const ang = startAngle + sweepArc * clamp(norm, 0, 1.04);

        ctx.save();
        ctx.strokeStyle = "rgba(255,255,255,0.14)";
        ctx.lineWidth = 18 * unit;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.arc(gx, gy, r, startAngle, startAngle + sweepArc);
        ctx.stroke();

        ctx.strokeStyle = idx === 1 ? o.accent2 : o.accent;
        ctx.beginPath();
        ctx.arc(gx, gy, r, startAngle, ang);
        ctx.stroke();

        // Mechanical needle.
        ctx.save();
        ctx.translate(gx, gy);
        ctx.rotate(ang);
        ctx.fillStyle = "#FFFFFF";
        ctx.beginPath();
        ctx.moveTo(-16 * unit, -6 * unit);
        ctx.lineTo(r - 22 * unit, 0);
        ctx.lineTo(-16 * unit, 6 * unit);
        ctx.closePath();
        ctx.fill();
        ctx.restore();

        ctx.fillStyle = o.ink;
        ctx.font = `800 ${Math.round(44 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(g.readout || `${Math.round((g.value ?? 0.8) * 100)}%`, gx, gy + r * 0.72);
        ctx.fillStyle = o.muted;
        ctx.font = `700 ${Math.round(22 * unit)}px ${FONT_MONO}`;
        ctx.fillText(g.label || `G${idx + 1}`, gx, gy + r * 1.06);
        ctx.restore();
      });
    },

    // 16. transition: Concentric anchor pulse -> solid circle hollowing into ring -> iris reveal.
    circle_match_iris(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      const cx = raw.centerX ?? w * 0.5;
      const cy = raw.centerY ?? h * 0.5;

      // Scene A background.
      ctx.fillStyle = o.bg;
      ctx.fillRect(0, 0, w, h);
      const pulse = 1 + 0.16 * Math.sin(sub(t, 0.08, 0.30) * Math.PI * 2);
      ctx.fillStyle = o.accent;
      ctx.beginPath();
      ctx.arc(cx, cy, 40 * unit * pulse, 0, Math.PI * 2);
      ctx.fill();

      // Iris reveal into Scene B with concentric ring chart.
      const irisP = easeInCubic(sub(t, 0.30, 0.62));
      if (irisP > 0.005) {
        const ringR = lerp(38 * unit, 210 * unit, easeOutExpo(sub(t, 0.30, 0.58)));
        const clipR = ringR + Math.hypot(w, h) * irisP;
        ctx.save();
        ctx.beginPath();
        ctx.arc(cx, cy, clipR, 0, Math.PI * 2);
        ctx.clip();

        ctx.fillStyle = o.bg2;
        ctx.fillRect(0, 0, w, h);

        const sweep = easeInOutCubic(sub(t, 0.42, 0.80)) * (raw.targetPercent ?? 0.87);
        ctx.strokeStyle = "rgba(255,255,255,0.12)";
        ctx.lineWidth = lerp(74 * unit, 36 * unit, easeOutExpo(sub(t, 0.30, 0.58)));
        ctx.beginPath();
        ctx.arc(cx, cy, ringR, 0, Math.PI * 2);
        ctx.stroke();

        ctx.strokeStyle = o.accent2;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.arc(cx, cy, ringR, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * sweep);
        ctx.stroke();

        ctx.fillStyle = o.ink;
        ctx.font = `800 ${Math.round(86 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(`${Math.round(sweep * 100)}%`, cx, cy);
        ctx.restore();
      }
    },
  };

  window.AMVRecipes = {
    version: "1.0.0",
    list() {
      return Object.keys(RECIPES);
    },
    draw(name, ctx, opts = {}) {
      if (!Object.hasOwn(RECIPES, name)) {
        throw new Error(`Unknown AMV recipe: ${name}`);
      }
      return RECIPES[name](ctx, opts);
    },
    recipes: RECIPES,
    math: { clamp, lerp, sub, easeOutCubic, easeInCubic, easeInOutCubic, easeOutExpo, spring },
  };
})();
