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

    // 17. typography: Beat-locked kinetic word slam with spring overshoot and accent pill.
    kinetic_word_slam(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#0A0D12";
      ctx.fillRect(0, 0, w, h);

      // Subtle drifting editorial grid lines
      ctx.save();
      ctx.strokeStyle = "rgba(255,255,255,0.045)";
      ctx.lineWidth = 1;
      const shift = (t * 80 * unit) % (64 * unit);
      for (let gx = shift; gx < w; gx += 64 * unit) {
        ctx.beginPath();
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, h);
        ctx.stroke();
      }
      ctx.restore();

      const words = (Array.isArray(o.items) && o.items.length)
        ? o.items.map(String)
        : (o.title && o.title.includes(" ") ? o.title.split(/\s+/).slice(0, 4) : ["CODE", "EXACT", "MOTION", "CINEMA"]);
      const accentIdx = Number.isInteger(raw.accentIndex) ? raw.accentIndex : Math.max(0, words.length - 1);
      const stepSpan = 0.62 / Math.max(1, words.length);
      const baseY = h * 0.52 - ((words.length - 1) * 112 * unit) / 2;

      ctx.save();
      ctx.font = `700 ${Math.round(22 * unit)}px ${FONT_MONO}`;
      ctx.fillStyle = o.accent;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(o.eyebrow || "OPEN DIRECTOR · KINETIC", w / 2, h * 0.14);

      for (let i = 0; i < words.length; i++) {
        const beat = 0.06 + i * stepSpan;
        if (t < beat) continue;
        const dt = t - beat;
        const k = spring(dt * 4.2, 230, 15);
        const sc = lerp(1.55, 1.0, k);
        const alpha = easeOutCubic(sub(dt, 0, 0.08));
        const wy = baseY + i * 112 * unit;
        const isAcc = i === accentIdx;
        const fontSize = Math.round((isAcc ? 92 : 80) * unit);

        ctx.save();
        ctx.translate(w / 2, wy);
        ctx.scale(sc, sc);
        ctx.globalAlpha = alpha;
        ctx.font = `900 ${fontSize}px ${FONT_UI}`;
        const tw = Math.min(w * 0.78, ctx.measureText(words[i]).width);
        if (isAcc) {
          const padX = 34 * unit;
          const padY = 16 * unit;
          roundBox(ctx, -tw / 2 - padX, -fontSize * 0.52 - padY / 2, tw + padX * 2, fontSize * 1.04 + padY, 12 * unit, o.accent, null);
          ctx.fillStyle = "#081018";
        } else {
          ctx.fillStyle = o.ink;
        }
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(words[i], 0, 0, w * 0.80);
        ctx.restore();
      }
      if (o.subtitle) {
        ctx.globalAlpha = easeOutCubic(sub(t, 0.68, 0.88));
        ctx.fillStyle = o.muted;
        ctx.font = `500 ${Math.round(28 * unit)}px ${FONT_MONO}`;
        ctx.fillText(o.subtitle, w / 2, h * 0.88, w * 0.8);
      }
      ctx.restore();
    },

    // 18. explainer: Editorial unified code diff with struck removals & sliding emerald additions.
    code_diff_walkthrough(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#0C1016";
      ctx.fillRect(0, 0, w, h);

      const px = w * 0.08;
      const py = h * 0.12;
      const pw = w * 0.84;
      const ph = h * 0.76;
      roundBox(ctx, px, py, pw, ph, 16 * unit, "#111720", "rgba(255,255,255,0.14)", 1.5 * unit);

      // Editor header chrome
      roundBox(ctx, px, py, pw, 58 * unit, 16 * unit, "#171F2B", null);
      ctx.fillStyle = "#171F2B";
      ctx.fillRect(px, py + 42 * unit, pw, 16 * unit);
      for (let d = 0; d < 3; d++) {
        ctx.fillStyle = ["#EF6B6B", "#F3C65F", "#3FB97B"][d];
        ctx.beginPath();
        ctx.arc(px + 28 * unit + d * 22 * unit, py + 29 * unit, 6 * unit, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.font = `700 ${Math.round(22 * unit)}px ${FONT_MONO}`;
      ctx.fillStyle = o.muted;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(raw.fileName || "src/shots.js  ·  UNIFIED DIFF", px + 104 * unit, py + 29 * unit);

      const lines = (Array.isArray(o.items) && o.items.length) ? o.items : [
        { kind: "ctx", line: 12, code: "export function renderFrame({ ctx, glCanvas, timeSec }) {" },
        { kind: "del", line: 13, code: "-  const progress = Math.random(); // nondeterministic" },
        { kind: "del", line: 14, code: "-  ctx.fillStyle = '#8b5cf6'; // hard-coded template" },
        { kind: "add", line: 13, code: "+  const cam = AMV3D.camera([0, 1.2, 4.2], [0, 0, 0], { mm: 38 });" },
        { kind: "add", line: 14, code: "+  const pt = AMV3D.project(cam, [0, 0.4, 0], width, height);" },
        { kind: "add", line: 15, code: "+  drawStage(cam, { board: { rotation: [0, timeSec * 0.9, 0] } });" },
        { kind: "ctx", line: 16, code: "}" },
      ];

      const rowH = Math.min(72 * unit, (ph - 96 * unit) / Math.max(1, lines.length));
      const startY = py + 76 * unit;
      const scanRow = Math.floor(easeInOutCubic(t) * lines.length);

      lines.forEach((ln, idx) => {
        const ry = startY + idx * rowH;
        const kind = ln.kind || "ctx";
        const appear = easeOutCubic(sub(t, 0.04 + idx * 0.08, 0.20 + idx * 0.08));
        if (appear <= 0.01) return;

        ctx.save();
        ctx.globalAlpha = appear;
        const slideX = kind === "add" ? (1 - appear) * 44 * unit : 0;
        if (kind === "del") {
          ctx.fillStyle = "rgba(239, 92, 92, 0.16)";
          ctx.fillRect(px + 8 * unit, ry, pw - 16 * unit, rowH - 6 * unit);
          ctx.fillStyle = "#EF5C5C";
          ctx.fillRect(px + 8 * unit, ry, 5 * unit, rowH - 6 * unit);
        } else if (kind === "add") {
          ctx.fillStyle = "rgba(38, 194, 129, 0.16)";
          ctx.fillRect(px + 8 * unit + slideX, ry, pw - 16 * unit - slideX, rowH - 6 * unit);
          ctx.fillStyle = "#26C281";
          ctx.fillRect(px + 8 * unit + slideX, ry, 5 * unit, rowH - 6 * unit);
        } else if (idx === scanRow) {
          ctx.fillStyle = "rgba(88, 216, 255, 0.06)";
          ctx.fillRect(px + 8 * unit, ry, pw - 16 * unit, rowH - 6 * unit);
        }

        ctx.font = `600 ${Math.round(21 * unit)}px ${FONT_MONO}`;
        ctx.fillStyle = "rgba(160,178,196,0.55)";
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";
        ctx.fillText(String(ln.line ?? idx + 1).padStart(2, "0"), px + 62 * unit, ry + (rowH - 6 * unit) / 2);

        ctx.textAlign = "left";
        ctx.fillStyle = kind === "del" ? "#F7A8A8" : (kind === "add" ? "#A3F7CE" : o.ink);
        const textX = px + 84 * unit + slideX;
        const textY = ry + (rowH - 6 * unit) / 2;
        ctx.fillText(String(ln.code || ""), textX, textY, pw - 116 * unit);

        if (kind === "del" && t > 0.35) {
          const strikeK = easeOutCubic(sub(t, 0.35 + idx * 0.04, 0.56 + idx * 0.04));
          const tw = Math.min(pw - 130 * unit, ctx.measureText(String(ln.code || "")).width);
          ctx.strokeStyle = "#EF5C5C";
          ctx.lineWidth = 2.5 * unit;
          ctx.beginPath();
          ctx.moveTo(textX, textY);
          ctx.lineTo(textX + tw * strikeK, textY);
          ctx.stroke();
        }
        ctx.restore();
      });
    },

    // 19. data: Comparative horizontal benchmark bar race with baseline rule & winner delta badge.
    benchmark_bar_race(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#0B1017";
      ctx.fillRect(0, 0, w, h);

      const items = (Array.isArray(o.items) && o.items.length) ? o.items : [
        { label: "AMV v2.1 (PNG + Workers)", value: 94, unit: "fps", highlight: true },
        { label: "Single-Worker Render", value: 42, unit: "fps", highlight: false },
        { label: "Screen Capture + NLE", value: 28, unit: "fps", highlight: false },
        { label: "Manual Keyframe Edit", value: 14, unit: "fps", highlight: false },
      ];
      const maxVal = Math.max(1, ...items.map(it => Number(it.value) || 0)) * 1.15;
      const gx = w * 0.09;
      const gy = h * 0.24;
      const gw = w * 0.82;
      const gh = h * 0.60;
      const labelW = gw * 0.30;
      const trackX = gx + labelW + 24 * unit;
      const trackW = gw - labelW - 150 * unit;

      ctx.fillStyle = o.ink;
      ctx.font = `800 ${Math.round(44 * unit)}px ${FONT_UI}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      ctx.fillText(o.title || "BENCHMARK THROUGHPUT", gx, gy - 44 * unit, gw * 0.72);

      // Optional reference baseline dashed rule
      const baseline = Number.isFinite(raw.baseline) ? Number(raw.baseline) : maxVal * 0.35;
      const baseX = trackX + clamp(baseline / maxVal, 0.05, 0.95) * trackW;
      ctx.save();
      ctx.setLineDash([8 * unit, 8 * unit]);
      ctx.strokeStyle = "rgba(255,255,255,0.22)";
      ctx.lineWidth = 2 * unit;
      ctx.beginPath();
      ctx.moveTo(baseX, gy - 10 * unit);
      ctx.lineTo(baseX, gy + gh);
      ctx.stroke();
      ctx.restore();

      const rowGap = gh / Math.max(1, items.length);
      const barH = Math.min(62 * unit, rowGap * 0.56);

      items.forEach((it, idx) => {
        const y = gy + idx * rowGap + (rowGap - barH) / 2;
        const grow = easeOutExpo(sub(t, 0.08 + idx * 0.07, 0.58 + idx * 0.07));
        const val = Number(it.value) || 0;
        const curVal = val * grow;
        const bw = Math.max(6 * unit, (curVal / maxVal) * trackW);
        const hi = Boolean(it.highlight);

        ctx.fillStyle = hi ? o.ink : o.muted;
        ctx.font = `${hi ? 700 : 600} ${Math.round(24 * unit)}px ${FONT_UI}`;
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";
        ctx.fillText(String(it.label || `ITEM ${idx + 1}`), trackX - 24 * unit, y + barH / 2, labelW);

        roundBox(ctx, trackX, y, trackW, barH, 10 * unit, "rgba(255,255,255,0.05)", "rgba(255,255,255,0.08)", 1.2 * unit);
        roundBox(ctx, trackX, y, bw, barH, 10 * unit, hi ? o.accent : "#3B526B", null);

        ctx.fillStyle = hi ? o.accent2 : o.ink;
        ctx.font = `800 ${Math.round(26 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "left";
        ctx.fillText(`${curVal.toFixed(val % 1 ? 1 : 0)}${it.unit ? " " + it.unit : ""}`, trackX + bw + 18 * unit, y + barH / 2);
      });

      const badgeK = spring(sub(t, 0.56, 0.82) * 2.2, 200, 15);
      if (badgeK > 0.02) {
        const bText = raw.deltaBadge || "3.4x FASTER";
        ctx.save();
        ctx.translate(gx + gw - 124 * unit, gy - 62 * unit);
        ctx.scale(lerp(0.7, 1.0, badgeK), lerp(0.7, 1.0, badgeK));
        roundBox(ctx, -124 * unit, -28 * unit, 248 * unit, 56 * unit, 10 * unit, o.accent2, null);
        ctx.fillStyle = "#081018";
        ctx.font = `900 ${Math.round(26 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(bText, 0, 0);
        ctx.restore();
      }
    },

    // 20. hardware: Isometric layered hardware teardown exploding along Z with precision callouts.
    hardware_teardown_callout(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#090E14";
      ctx.fillRect(0, 0, w, h);

      const layers = (Array.isArray(o.items) && o.items.length) ? o.items : [
        { label: "CNC ALUMINUM SHELL", spec: "6061-T6 · 1.4mm WALL", color: "#4D647A" },
        { label: "VAPOR THERMAL SHIELD", spec: "COPPER FOIL + GRAPHITE", color: "#C68B45" },
        { label: "4-LAYER MAIN PCB", spec: "ENIG GOLD · 50 OHM RF", color: "#196A4D" },
        { label: "BATTERY & CHASSIS", spec: "4800 mAh · DUAL CELL", color: "#283546" },
      ];
      const spreadK = easeInOutCubic(sub(t, 0.08, 0.56)) * Number(raw.explodeSpread ?? 1.0);
      const drift = Math.sin(t * Math.PI * 2) * 8 * unit;
      const cx = w * 0.36;
      const cy = h * 0.52;
      const plateW = 340 * unit;
      const plateH = 148 * unit;
      const gap = lerp(24 * unit, 128 * unit, spreadK);
      const totalH = (layers.length - 1) * gap;

      // Vertical alignment guide axis
      ctx.save();
      ctx.setLineDash([6 * unit, 6 * unit]);
      ctx.strokeStyle = "rgba(88,216,255,0.28)";
      ctx.lineWidth = 2 * unit;
      ctx.beginPath();
      ctx.moveTo(cx, cy - totalH * 0.65 - 60 * unit);
      ctx.lineTo(cx, cy + totalH * 0.65 + 80 * unit);
      ctx.stroke();
      ctx.restore();

      // Draw bottom-to-top so upper plates occlude lower ones naturally
      for (let i = layers.length - 1; i >= 0; i--) {
        const ly = cy - totalH / 2 + i * gap + drift * (i - 1.5) * 0.18;
        const col = layers[i].color || "#2A4159";
        const thickness = 18 * unit;

        // Side skirt
        ctx.save();
        ctx.beginPath();
        ctx.moveTo(cx - plateW / 2, ly);
        ctx.lineTo(cx, ly + plateH / 2);
        ctx.lineTo(cx + plateW / 2, ly);
        ctx.lineTo(cx + plateW / 2, ly + thickness);
        ctx.lineTo(cx, ly + plateH / 2 + thickness);
        ctx.lineTo(cx - plateW / 2, ly + thickness);
        ctx.closePath();
        ctx.fillStyle = "rgba(8,14,22,0.88)";
        ctx.fill();
        ctx.strokeStyle = "rgba(255,255,255,0.22)";
        ctx.lineWidth = 1.5 * unit;
        ctx.stroke();

        // Top isometric diamond face
        ctx.beginPath();
        ctx.moveTo(cx, ly - plateH / 2);
        ctx.lineTo(cx + plateW / 2, ly);
        ctx.lineTo(cx, ly + plateH / 2);
        ctx.lineTo(cx - plateW / 2, ly);
        ctx.closePath();
        ctx.fillStyle = col;
        ctx.fill();
        ctx.strokeStyle = "rgba(255,255,255,0.34)";
        ctx.lineWidth = 2 * unit;
        ctx.stroke();
        ctx.restore();

        // Elbow callout leader to right column
        const callK = easeOutCubic(sub(t, 0.24 + i * 0.09, 0.50 + i * 0.09));
        if (callK > 0.02) {
          const anchorX = cx + plateW * 0.36;
          const elbowX = w * 0.58;
          const endX = lerp(anchorX, elbowX, callK);
          ctx.save();
          ctx.strokeStyle = o.accent;
          ctx.lineWidth = 2.2 * unit;
          ctx.beginPath();
          ctx.moveTo(anchorX, ly);
          ctx.lineTo(endX, ly);
          ctx.stroke();
          ctx.fillStyle = o.accent;
          ctx.beginPath();
          ctx.arc(anchorX, ly, 5 * unit, 0, Math.PI * 2);
          ctx.fill();

          ctx.globalAlpha = callK;
          ctx.textAlign = "left";
          ctx.textBaseline = "middle";
          ctx.font = `800 ${Math.round(26 * unit)}px ${FONT_MONO}`;
          ctx.fillStyle = o.ink;
          ctx.fillText(`0${i + 1}  ${layers[i].label || "LAYER"}`, elbowX + 18 * unit, ly - 12 * unit, w * 0.36);
          ctx.font = `500 ${Math.round(21 * unit)}px ${FONT_MONO}`;
          ctx.fillStyle = o.muted;
          ctx.fillText(String(layers[i].spec || ""), elbowX + 18 * unit, ly + 18 * unit, w * 0.36);
          ctx.restore();
        }
      }

      ctx.fillStyle = o.accent;
      ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.fillText(o.title || "HARDWARE TEARDOWN", w * 0.08, h * 0.11);
    },

    // 21. hardware: Dark solder-mask PCB stage with ENIG pads, vias & animated signal packets.
    pcb_trace_signal_flow(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#071410";
      ctx.fillRect(0, 0, w, h);

      // Matte PCB board slab with gold tooling holes
      const bx = w * 0.07;
      const by = h * 0.13;
      const bw = w * 0.86;
      const bh = h * 0.74;
      roundBox(ctx, bx, by, bw, bh, 18 * unit, "#0D241C", "#C99A3B", 2.5 * unit);
      for (const [hx, hy] of [[bx + 32 * unit, by + 32 * unit], [bx + bw - 32 * unit, by + 32 * unit], [bx + 32 * unit, by + bh - 32 * unit], [bx + bw - 32 * unit, by + bh - 32 * unit]]) {
        ctx.strokeStyle = "#D8AE52";
        ctx.lineWidth = 4 * unit;
        ctx.beginPath();
        ctx.arc(hx, hy, 11 * unit, 0, Math.PI * 2);
        ctx.stroke();
      }

      const cx = w * 0.50;
      const cy = h * 0.50;
      const icSize = 210 * unit;
      const buses = (Array.isArray(o.items) && o.items.length) ? o.items : [
        { label: "USB-C 90R DIFF", color: "#58D8FF", side: "left", yOff: -120 },
        { label: "24V BUCK POWER", color: "#F4B942", side: "left", yOff: 120 },
        { label: "QSPI FLASH 80MHz", color: "#4AE39B", side: "right", yOff: -120 },
        { label: "CAN-FD / RS485", color: "#FF9F5A", side: "right", yOff: 120 },
      ];

      // Draw copper traces + animated signal pulse
      buses.forEach((bus, idx) => {
        const isLeft = (bus.side || (idx % 2 === 0 ? "left" : "right")) === "left";
        const yOff = Number(bus.yOff ?? ((idx < 2 ? -1 : 1) * 110)) * unit;
        const x0 = cx + (isLeft ? -icSize / 2 : icSize / 2);
        const y0 = cy + yOff * 0.35;
        const xMid = cx + (isLeft ? -icSize * 1.15 : icSize * 1.15);
        const x1 = isLeft ? bx + 92 * unit : bx + bw - 92 * unit;
        const y1 = cy + yOff;
        const pts = [[x0, y0], [xMid, y0], [xMid + (isLeft ? -48 * unit : 48 * unit), y1], [x1, y1]];
        const col = bus.color || o.accent;

        ctx.save();
        ctx.strokeStyle = "rgba(216,174,82,0.34)";
        ctx.lineWidth = 7 * unit;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        pts.forEach(([px, py], pi) => (pi === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py)));
        ctx.stroke();

        // Via ring at bend
        ctx.fillStyle = "#071410";
        ctx.strokeStyle = "#D8AE52";
        ctx.lineWidth = 3 * unit;
        ctx.beginPath();
        ctx.arc(xMid, y0, 8 * unit, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();

        // Moving signal packet along trace polyline
        const segP = (t * 1.8 + idx * 0.22) % 1;
        const segIdx = Math.min(2, Math.floor(segP * 3));
        const localP = segP * 3 - segIdx;
        const sx = lerp(pts[segIdx][0], pts[segIdx + 1][0], localP);
        const sy = lerp(pts[segIdx][1], pts[segIdx + 1][1], localP);
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.arc(sx, sy, 9 * unit, 0, Math.PI * 2);
        ctx.fill();

        // Terminal pad & label
        roundBox(ctx, x1 - 14 * unit, y1 - 14 * unit, 28 * unit, 28 * unit, 6 * unit, "#D8AE52", null);
        ctx.font = `700 ${Math.round(21 * unit)}px ${FONT_MONO}`;
        ctx.fillStyle = col;
        ctx.textAlign = isLeft ? "left" : "right";
        ctx.textBaseline = "bottom";
        ctx.fillText(String(bus.label || `BUS ${idx + 1}`), isLeft ? x1 : x1, y1 - 24 * unit);
        ctx.restore();
      });

      // Central QFN package with gold pins
      for (let p = 0; p < 8; p++) {
        const off = -icSize * 0.36 + (p / 7) * icSize * 0.72;
        ctx.fillStyle = "#D8AE52";
        ctx.fillRect(cx + off - 5 * unit, cy - icSize / 2 - 12 * unit, 10 * unit, 14 * unit);
        ctx.fillRect(cx + off - 5 * unit, cy + icSize / 2 - 2 * unit, 10 * unit, 14 * unit);
        ctx.fillRect(cx - icSize / 2 - 12 * unit, cy + off - 5 * unit, 14 * unit, 10 * unit);
        ctx.fillRect(cx + icSize / 2 - 2 * unit, cy + off - 5 * unit, 14 * unit, 10 * unit);
      }
      roundBox(ctx, cx - icSize / 2, cy - icSize / 2, icSize, icSize, 14 * unit, "#161B20", "#4A5560", 2.5 * unit);
      ctx.fillStyle = "#D8AE52";
      ctx.beginPath();
      ctx.arc(cx - icSize / 2 + 24 * unit, cy - icSize / 2 + 24 * unit, 6 * unit, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#F4F7FB";
      ctx.font = `800 ${Math.round(24 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(raw.chipLabel || "STM32H7", cx, cy - 8 * unit, icSize - 24 * unit);
      ctx.fillStyle = "#8EA6BC";
      ctx.font = `600 ${Math.round(17 * unit)}px ${FONT_MONO}`;
      ctx.fillText(raw.boardSpec || "4L · 50R CPWG", cx, cy + 26 * unit, icSize - 20 * unit);

      ctx.fillStyle = "#F4F7FB";
      ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.fillText(o.title || "PCB SIGNAL INTEGRITY", bx, by - 24 * unit);
    },

    // 22. explainer: Directed architecture pipeline graph with animated data packets.
    architecture_node_graph(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#0B1118";
      ctx.fillRect(0, 0, w, h);

      const stages = (Array.isArray(o.items) && o.items.length) ? o.items : [
        { label: "SPEC / MCP", detail: "JSON-RPC 2.0", metric: "12 TOOLS" },
        { label: "STAGE", detail: "WebGL2 + 2D", metric: "30/60 FPS" },
        { label: "TIMELINE", detail: "Hybrid Sync", metric: "EXACT CUTS" },
        { label: "MIXER", detail: "RMS Ducking", metric: "48 kHz" },
        { label: "EXPORT", detail: "H.264 + SRT", metric: "0 DRIFT" },
      ];
      const n = stages.length;
      const marginX = w * 0.07;
      const gap = 36 * unit;
      const nodeW = (w - marginX * 2 - gap * (n - 1)) / n;
      const nodeH = 210 * unit;
      const cy = h * 0.52;
      const activePos = t * n;

      ctx.fillStyle = o.accent;
      ctx.font = `700 ${Math.round(22 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.fillText(o.eyebrow || "DETERMINISTIC PIPELINE", marginX, h * 0.16);
      ctx.fillStyle = o.ink;
      ctx.font = `800 ${Math.round(46 * unit)}px ${FONT_UI}`;
      ctx.fillText(o.title || "SYSTEM ARCHITECTURE", marginX, h * 0.23, w * 0.84);

      for (let i = 0; i < n; i++) {
        const nx = marginX + i * (nodeW + gap);
        const ny = cy - nodeH / 2;
        const lit = activePos >= i;
        const pulse = clamp(1 - Math.abs(activePos - (i + 0.5)), 0, 1);

        if (i < n - 1) {
          const ex0 = nx + nodeW;
          const ex1 = nx + nodeW + gap;
          ctx.strokeStyle = lit ? o.accent : "rgba(255,255,255,0.18)";
          ctx.lineWidth = 3 * unit;
          ctx.beginPath();
          ctx.moveTo(ex0, cy);
          ctx.lineTo(ex1, cy);
          ctx.stroke();

          // Traveling packet dot
          const pktU = (t * 2.4 + i * 0.25) % 1;
          ctx.fillStyle = o.accent2;
          ctx.beginPath();
          ctx.arc(lerp(ex0, ex1, pktU), cy, 6 * unit, 0, Math.PI * 2);
          ctx.fill();
        }

        const rise = (1 - easeOutCubic(sub(t, i * 0.08, i * 0.08 + 0.22))) * 26 * unit;
        roundBox(
          ctx,
          nx,
          ny + rise,
          nodeW,
          nodeH,
          16 * unit,
          lit ? "#122130" : o.panel,
          lit ? o.accent : "rgba(255,255,255,0.15)",
          (lit ? 2.5 + pulse : 1.5) * unit,
        );
        ctx.fillStyle = lit ? o.accent : o.muted;
        ctx.font = `700 ${Math.round(18 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(`0${i + 1}`, nx + 20 * unit, ny + 34 * unit + rise);

        ctx.fillStyle = o.ink;
        ctx.font = `800 ${Math.round(25 * unit)}px ${FONT_MONO}`;
        ctx.fillText(String(stages[i].label || `NODE ${i + 1}`), nx + 20 * unit, ny + 92 * unit + rise, nodeW - 40 * unit);

        ctx.fillStyle = o.muted;
        ctx.font = `500 ${Math.round(20 * unit)}px ${FONT_UI}`;
        ctx.fillText(String(stages[i].detail || ""), nx + 20 * unit, ny + 132 * unit + rise, nodeW - 40 * unit);

        if (stages[i].metric) {
          ctx.fillStyle = o.accent2;
          ctx.font = `700 ${Math.round(19 * unit)}px ${FONT_MONO}`;
          ctx.fillText(String(stages[i].metric), nx + 20 * unit, ny + 174 * unit + rise, nodeW - 40 * unit);
        }
      }
    },

    // 23. comparison: Crisp dual-pane split-screen verdict (legacy flaws vs upgraded wins).
    split_screen_verdict(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#0C1016";
      ctx.fillRect(0, 0, w, h);

      const padX = w * 0.06;
      const topY = h * 0.16;
      const paneW = (w - padX * 2 - 28 * unit) / 2;
      const paneH = h * 0.62;
      const leftX = padX;
      const rightX = padX + paneW + 28 * unit;
      const revealRight = easeOutCubic(sub(t, 0.22, 0.56));

      roundBox(ctx, leftX, topY, paneW, paneH, 18 * unit, "#1A1518", "rgba(255,107,107,0.40)", 2 * unit);
      ctx.save();
      ctx.globalAlpha = 0.25 + 0.75 * revealRight;
      roundBox(ctx, rightX, topY, paneW, paneH, 18 * unit, "#10211B", "rgba(63,211,148,0.55)", 2.5 * unit);
      ctx.restore();

      ctx.font = `800 ${Math.round(32 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillStyle = "#FF7A7A";
      ctx.fillText(raw.leftTitle || "BEFORE · TEMPLATE LOCK-IN", leftX + 36 * unit, topY + 56 * unit, paneW - 72 * unit);
      ctx.fillStyle = "#4AE39B";
      ctx.fillText(raw.rightTitle || "AFTER · OPEN DIRECTOR", rightX + 36 * unit, topY + 56 * unit, paneW - 72 * unit);

      const leftItems = raw.leftItems || ["Rigid boxed HUD chrome", "Manual audio ducking", "Screen-record jitter"];
      const rightItems = raw.rightItems || ["Zero-chrome WebGL2 + 2D stage", "Real RMS sidechain + SFX bus", "Frame-exact PNG + audit gates"];

      leftItems.forEach((txt, i) => {
        const k = easeOutCubic(sub(t, 0.08 + i * 0.09, 0.24 + i * 0.09));
        const iy = topY + 148 * unit + i * 110 * unit;
        ctx.save();
        ctx.globalAlpha = k;
        ctx.fillStyle = "#FF7A7A";
        ctx.font = `800 ${Math.round(28 * unit)}px ${FONT_MONO}`;
        ctx.fillText("×", leftX + 36 * unit, iy);
        ctx.fillStyle = "#D4C6C8";
        ctx.font = `600 ${Math.round(28 * unit)}px ${FONT_UI}`;
        ctx.fillText(String(txt), leftX + 74 * unit, iy, paneW - 110 * unit);
        ctx.restore();
      });

      rightItems.forEach((txt, i) => {
        const k = easeOutCubic(sub(t, 0.30 + i * 0.10, 0.48 + i * 0.10));
        const iy = topY + 148 * unit + i * 110 * unit;
        ctx.save();
        ctx.globalAlpha = k;
        const slide = (1 - k) * 28 * unit;
        ctx.fillStyle = "#4AE39B";
        ctx.font = `800 ${Math.round(28 * unit)}px ${FONT_MONO}`;
        ctx.fillText("✓", rightX + 36 * unit + slide, iy);
        ctx.fillStyle = o.ink;
        ctx.font = `700 ${Math.round(28 * unit)}px ${FONT_UI}`;
        ctx.fillText(String(txt), rightX + 74 * unit + slide, iy, paneW - 110 * unit);
        ctx.restore();
      });

      // Verdict ribbon
      const vk = easeOutExpo(sub(t, 0.62, 0.84));
      if (vk > 0.02) {
        const ry = topY + paneH + 34 * unit;
        roundBox(ctx, padX, ry, (w - padX * 2) * vk, 64 * unit, 12 * unit, "#162433", o.accent, 2 * unit);
        ctx.fillStyle = o.accent2;
        ctx.font = `800 ${Math.round(25 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.fillText(raw.verdict || o.title || "VERDICT: COMPILE DETERMINISTIC CINEMA", w / 2, ry + 32 * unit, w * 0.82);
      }
    },

    // 24. opening: Keynote monolith opener with precision light slit parting into display title.
    launch_monolith_opener(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#07090D";
      ctx.fillRect(0, 0, w, h);

      // Subtle architectural radial horizon behind monolith doors
      const openK = easeOutExpo(sub(t, 0.14, 0.54));
      const slitGap = openK * w * 0.44;
      const g = ctx.createRadialGradient(w / 2, h * 0.48, 12 * unit, w / 2, h * 0.48, w * 0.52);
      g.addColorStop(0, "rgba(217,156,67,0.22)");
      g.addColorStop(0.45, "rgba(88,216,255,0.08)");
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);

      // Precision vertical light slit before parting
      const slitH = easeOutCubic(sub(t, 0.02, 0.22)) * h * 0.78;
      ctx.fillStyle = "#F4C26B";
      ctx.fillRect(w / 2 - slitGap - 2 * unit, h / 2 - slitH / 2, 3 * unit, slitH);
      ctx.fillRect(w / 2 + slitGap - 1 * unit, h / 2 - slitH / 2, 3 * unit, slitH);

      // Monolith sliding shutters
      const doorW = Math.max(0, w / 2 - slitGap);
      ctx.fillStyle = "#0E1218";
      ctx.fillRect(0, 0, doorW, h);
      ctx.fillRect(w - doorW, 0, doorW, h);

      // Title + release badge revealed inside parted aperture
      const textK = easeOutCubic(sub(t, 0.30, 0.66));
      if (textK > 0.01) {
        ctx.save();
        ctx.globalAlpha = textK;
        const eyebrow = o.eyebrow || "OPEN DIRECTOR · v2.1.0";
        ctx.font = `700 ${Math.round(22 * unit)}px ${FONT_MONO}`;
        const pillW = ctx.measureText(eyebrow).width + 44 * unit;
        roundBox(ctx, w / 2 - pillW / 2, h * 0.31, pillW, 44 * unit, 22 * unit, "rgba(244,194,107,0.14)", "#F4C26B", 1.5 * unit);
        ctx.fillStyle = "#F4C26B";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(eyebrow, w / 2, h * 0.31 + 22 * unit);

        ctx.fillStyle = o.ink;
        ctx.font = `900 ${Math.round(88 * unit)}px ${FONT_UI}`;
        ctx.fillText(o.title || "AGENT MOTION VIDEO", w / 2, h * 0.49 + (1 - textK) * 18 * unit, w * 0.80);

        if (o.subtitle) {
          ctx.fillStyle = o.muted;
          ctx.font = `500 ${Math.round(30 * unit)}px ${FONT_UI}`;
          ctx.fillText(o.subtitle, w / 2, h * 0.61, w * 0.72);
        }
        ctx.restore();
      }
    },

    // 25. hardware: Isometric 3D turntable pedestal with azimuth degree ring & focal reticle HUD.
    turntable_3d_pedestal(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#0A0D12";
      ctx.fillRect(0, 0, w, h);

      const cx = w * 0.50;
      const cy = h * 0.56;
      const turns = Number(raw.turns ?? 0.65);
      const yaw = t * Math.PI * 2 * turns + 0.45;
      const rx = 310 * unit;
      const ry = 104 * unit;

      // Pedestal azimuth ellipse & degree ticks
      ctx.save();
      ctx.strokeStyle = "rgba(216,174,82,0.42)";
      ctx.lineWidth = 2.5 * unit;
      ctx.beginPath();
      ctx.ellipse(cx, cy + 72 * unit, rx, ry, 0, 0, Math.PI * 2);
      ctx.stroke();

      for (let d = 0; d < 24; d++) {
        const a = (d / 24) * Math.PI * 2 + yaw;
        const inner = d % 6 === 0 ? 0.86 : 0.93;
        ctx.strokeStyle = d % 6 === 0 ? o.accent2 : "rgba(255,255,255,0.22)";
        ctx.lineWidth = (d % 6 === 0 ? 2.5 : 1.5) * unit;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(a) * rx * inner, cy + 72 * unit + Math.sin(a) * ry * inner);
        ctx.lineTo(cx + Math.cos(a) * rx, cy + 72 * unit + Math.sin(a) * ry);
        ctx.stroke();
      }

      // Project rotating 3D chamfered module box onto 2D stage
      const proj = (x, y, z) => {
        const c = Math.cos(yaw);
        const s = Math.sin(yaw);
        const xr = x * c - z * s;
        const zr = x * s + z * c;
        return [cx + xr * 190 * unit, cy - y * 155 * unit + zr * 66 * unit];
      };
      const verts = [
        [-1.0, -0.18, -0.68], [1.0, -0.18, -0.68], [1.0, -0.18, 0.68], [-1.0, -0.18, 0.68],
        [-1.0, 0.24, -0.68], [1.0, 0.24, -0.68], [1.0, 0.24, 0.68], [-1.0, 0.24, 0.68],
      ].map(([x, y, z]) => proj(x, y, z));

      const faces = [
        { idx: [0, 1, 2, 3], fill: "#132620" },
        { idx: [0, 1, 5, 4], fill: "#1C3B31" },
        { idx: [1, 2, 6, 5], fill: "#163028" },
        { idx: [2, 3, 7, 6], fill: "#21473B" },
        { idx: [3, 0, 4, 7], fill: "#18342B" },
        { idx: [4, 5, 6, 7], fill: "#1E4D3E" },
      ];
      faces.forEach(f => {
        ctx.beginPath();
        f.idx.forEach((vi, k) => (k === 0 ? ctx.moveTo(verts[vi][0], verts[vi][1]) : ctx.lineTo(verts[vi][0], verts[vi][1])));
        ctx.closePath();
        ctx.fillStyle = f.fill;
        ctx.fill();
        ctx.strokeStyle = "#D8AE52";
        ctx.lineWidth = 2.2 * unit;
        ctx.stroke();
      });

      // Rotating top heatsink die
      const die = [[-0.36, 0.26, -0.32], [0.36, 0.26, -0.32], [0.36, 0.26, 0.32], [-0.36, 0.26, 0.32]].map(([x, y, z]) => proj(x, y, z));
      ctx.beginPath();
      die.forEach((p, k) => (k === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.closePath();
      ctx.fillStyle = "#222A33";
      ctx.fill();
      ctx.strokeStyle = o.accent;
      ctx.lineWidth = 2 * unit;
      ctx.stroke();

      // Framing reticle & telemetry HUD
      drawCornerBrackets(ctx, cx - 280 * unit, cy - 170 * unit, 560 * unit, 320 * unit, 0, 32 * unit, "rgba(88,216,255,0.55)", 2.5 * unit);
      const deg = Math.round(((yaw * 180) / Math.PI) % 360);
      ctx.fillStyle = o.ink;
      ctx.font = `800 ${Math.round(36 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.fillText(o.title || "3D STUDIO TURNTABLE", w * 0.08, h * 0.13);
      ctx.fillStyle = o.accent2;
      ctx.font = `700 ${Math.round(22 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "right";
      ctx.fillText(`AZIMUTH ${String(deg).padStart(3, "0")}°  ·  ${raw.lensSpec || "38mm · f/2.8"}`, w * 0.92, h * 0.13);
      ctx.restore();
    },

    // 26. explainer: Studio terminal typing CLI/MCP command and streaming structured [PASS] checks.
    terminal_command_cascade(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#090D12";
      ctx.fillRect(0, 0, w, h);

      const tx = w * 0.08;
      const ty = h * 0.13;
      const tw = w * 0.84;
      const th = h * 0.74;
      roundBox(ctx, tx, ty, tw, th, 16 * unit, "#0F151D", "rgba(255,255,255,0.16)", 1.8 * unit);
      roundBox(ctx, tx, ty, tw, 54 * unit, 16 * unit, "#161F2A", null);
      ctx.fillStyle = "#161F2A";
      ctx.fillRect(tx, ty + 38 * unit, tw, 16 * unit);

      ctx.font = `700 ${Math.round(21 * unit)}px ${FONT_MONO}`;
      ctx.fillStyle = o.muted;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(o.title || "AMV OPEN DIRECTOR SHELL", tx + 28 * unit, ty + 27 * unit);

      const cmd = raw.command || "amv audit --manifest film/manifest.json --check-layout --check-motion";
      const typeP = sub(t, 0.04, 0.34);
      const shownCmd = cmd.slice(0, Math.round(cmd.length * typeP));
      const cmdY = ty + 104 * unit;
      ctx.fillStyle = o.accent;
      ctx.font = `700 ${Math.round(25 * unit)}px ${FONT_MONO}`;
      ctx.fillText("$", tx + 32 * unit, cmdY);
      ctx.fillStyle = o.ink;
      ctx.fillText(shownCmd, tx + 62 * unit, cmdY, tw - 110 * unit);

      if (typeP < 1 || Math.floor(t * 12) % 2 === 0) {
        const cw = Math.min(tw - 120 * unit, ctx.measureText(shownCmd).width);
        ctx.fillStyle = o.accent2;
        ctx.fillRect(tx + 68 * unit + cw, cmdY - 14 * unit, 12 * unit, 28 * unit);
      }

      const logs = (Array.isArray(o.items) && o.items.length) ? o.items : [
        { tag: "PASS", text: "manifest schema valid (profile=open, sync_mode=timeline)" },
        { tag: "PASS", text: "headless chromium stage: 0 js_errors, 0 layout_issues" },
        { tag: "PASS", text: "rms sidechain ducking active (-8.0 dB, attack 15ms)" },
        { tag: "INFO", text: "mcp stdio schema budget: 12 tools / <6 KB JSON" },
        { tag: "PASS", text: "1080p30 PNG pipe ready -> 0.00s AV sync drift" },
      ];

      logs.forEach((entry, i) => {
        const k = easeOutCubic(sub(t, 0.36 + i * 0.10, 0.48 + i * 0.10));
        if (k <= 0.01) return;
        const ly = cmdY + 76 * unit + i * 74 * unit;
        const tag = String(entry.tag || "INFO").toUpperCase();
        const tagColor = tag === "PASS" ? "#3FD394" : (tag === "WARN" ? "#F4C26B" : o.accent);
        ctx.save();
        ctx.globalAlpha = k;
        roundBox(ctx, tx + 32 * unit, ly - 18 * unit, 92 * unit, 36 * unit, 6 * unit, "rgba(255,255,255,0.06)", tagColor, 1.5 * unit);
        ctx.fillStyle = tagColor;
        ctx.font = `800 ${Math.round(18 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.fillText(tag, tx + 78 * unit, ly);
        ctx.fillStyle = o.ink;
        ctx.font = `500 ${Math.round(23 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "left";
        ctx.fillText(String(entry.text || ""), tx + 144 * unit, ly, tw - 180 * unit);
        ctx.restore();
      });
    },

    // 27. hardware: 4-Layer PCB copper peel-away comparison (L1/L2 GND/L3 PWR/L4 BOT).
    pcb_layer_peel_compare(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#080C10";
      ctx.fillRect(0, 0, w, h);

      const layers = (Array.isArray(raw.layers) && raw.layers.length) ? raw.layers : [
        { name: "L1 · TOP SIGNAL", role: "50R CPWG + ENIG PADS", color: "#19523C", trace: "#D8AE52" },
        { name: "L2 · SOLID GND", role: "100% FARADAY PLANE", color: "#113A4B", trace: "#58D8FF" },
        { name: "L3 · POWER ISLANDS", role: "24V / 5V / 3.3V SPLIT", color: "#4A2F13", trace: "#F4C26B" },
        { name: "L4 · BOT RETURN", role: "LOW-SPEED + STITCH VIAS", color: "#1F2D3A", trace: "#3FD394" },
      ];

      ctx.fillStyle = o.ink;
      ctx.font = `800 ${Math.round(38 * unit)}px ${FONT_UI}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(o.title || "4-LAYER PCB COPPER PEEL", w * 0.07, h * 0.11);
      ctx.fillStyle = o.muted;
      ctx.font = `600 ${Math.round(21 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "right";
      ctx.fillText(raw.boardSpec || "4L FR4-7628 · 50 OHM CPWG · ENIG", w * 0.93, h * 0.11);

      const bx = w * 0.07;
      const by = h * 0.21;
      const bw = w * 0.56;
      const bh = h * 0.64;

      // Animated peel curtain sweeping across PCB board stage
      const peelP = easeInOutCubic(sub(t, 0.06, 0.92));
      const activeIdx = Math.min(layers.length - 1, Math.floor(peelP * layers.length));
      const localP = (peelP * layers.length) - activeIdx;
      const nextIdx = Math.min(layers.length - 1, activeIdx + 1);
      const splitX = bx + bw * (1.0 - localP);

      const drawBoardLayer = (ly, clipX, clipW) => {
        ctx.save();
        ctx.beginPath();
        ctx.rect(clipX, by, clipW, bh);
        ctx.clip();
        roundBox(ctx, bx, by, bw, bh, 18 * unit, ly.color, ly.trace, 2.5 * unit);

        // Copper traces & pour pattern unique to layer
        ctx.strokeStyle = ly.trace;
        ctx.lineWidth = 3 * unit;
        ctx.globalAlpha = 0.72;
        for (let r = 0; r < 6; r++) {
          const y0 = by + (r + 1) * (bh / 7);
          ctx.beginPath();
          ctx.moveTo(bx + 36 * unit, y0);
          ctx.lineTo(bx + bw * 0.42, y0);
          ctx.lineTo(bx + bw * 0.48, y0 + (r % 2 === 0 ? 22 : -22) * unit);
          ctx.lineTo(bx + bw - 36 * unit, y0 + (r % 2 === 0 ? 22 : -22) * unit);
          ctx.stroke();
        }
        // Central QFN pad footprint & stitching vias
        const qx = bx + bw * 0.5 - 78 * unit;
        const qy = by + bh * 0.5 - 78 * unit;
        roundBox(ctx, qx, qy, 156 * unit, 156 * unit, 8 * unit, "rgba(10,14,18,0.82)", ly.trace, 2.2 * unit);
        for (let v = 0; v < 8; v++) {
          const vx = bx + 54 * unit + v * ((bw - 108 * unit) / 7);
          for (const vy of [by + 32 * unit, by + bh - 32 * unit]) {
            ctx.beginPath();
            ctx.arc(vx, vy, 7 * unit, 0, Math.PI * 2);
            ctx.fillStyle = "#090D12";
            ctx.fill();
            ctx.strokeStyle = "#D8AE52";
            ctx.lineWidth = 2.5 * unit;
            ctx.stroke();
          }
        }
        ctx.restore();
      };

      drawBoardLayer(layers[nextIdx], bx, bw);
      drawBoardLayer(layers[activeIdx], bx, Math.max(0, splitX - bx));

      // Luminous peel seam bar
      ctx.save();
      ctx.strokeStyle = "#FFFFFF";
      ctx.lineWidth = 3 * unit;
      ctx.beginPath();
      ctx.moveTo(splitX, by - 10 * unit);
      ctx.lineTo(splitX, by + bh + 10 * unit);
      ctx.stroke();
      ctx.restore();

      // Right-hand stackup inspector cards
      const sx = w * 0.67;
      const sw = w * 0.26;
      const cardH = (bh - 36 * unit) / layers.length;
      layers.forEach((ly, i) => {
        const cy = by + i * (cardH + 12 * unit);
        const isCur = i === activeIdx || (i === nextIdx && localP > 0.5);
        roundBox(
          ctx, sx, cy, sw, cardH, 12 * unit,
          isCur ? "rgba(255,255,255,0.09)" : "rgba(255,255,255,0.03)",
          isCur ? ly.trace : "rgba(255,255,255,0.14)",
          (isCur ? 2.4 : 1.2) * unit
        );
        ctx.fillStyle = ly.trace;
        ctx.fillRect(sx + 16 * unit, cy + 20 * unit, 10 * unit, cardH - 40 * unit);
        ctx.fillStyle = o.ink;
        ctx.font = `800 ${Math.round(23 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "left";
        ctx.fillText(ly.name, sx + 40 * unit, cy + cardH * 0.36, sw - 54 * unit);
        ctx.fillStyle = o.muted;
        ctx.font = `500 ${Math.round(18 * unit)}px ${FONT_MONO}`;
        ctx.fillText(ly.role || "", sx + 40 * unit, cy + cardH * 0.68, sw - 54 * unit);
      });
    },

    // 28. hardware: 32-bit MCU register bitfield highlighter with hex flip & decoded field cards.
    mcu_register_bitfield(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#090E14";
      ctx.fillRect(0, 0, w, h);

      const regName = raw.registerName || "RCC_PLLCFGR";
      const addr = raw.address || "0x4002_3804";
      const resetHex = raw.resetValue || "0x2400_3010";
      const targetHex = raw.targetValue || "0x0740_5408";
      const fields = (Array.isArray(raw.fields) && raw.fields.length) ? raw.fields : [
        { name: "PLLQ", hi: 27, lo: 24, desc: "USB/SDIO 48MHz Div", value: "0x7" },
        { name: "PLLSRC", hi: 22, lo: 22, desc: "HSE Crystal Source", value: "1" },
        { name: "PLLP", hi: 17, lo: 16, desc: "SYSCLK Main Div (/2)", value: "00" },
        { name: "PLLN", hi: 14, lo: 6, desc: "VCO Multiplier x336", value: "336" },
        { name: "PLLM", hi: 5, lo: 0, desc: "HSE Input Pre-Div /8", value: "8" },
      ];

      const activeFieldIdx = Math.min(fields.length - 1, Math.floor(sub(t, 0.08, 0.92) * fields.length));
      const transitioned = t > 0.38;

      // Header bar
      ctx.fillStyle = o.accent;
      ctx.font = `700 ${Math.round(21 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(`REGISTER BITFIELD INSPECTOR  ·  ${addr}`, w * 0.07, h * 0.10);
      ctx.fillStyle = o.ink;
      ctx.font = `900 ${Math.round(44 * unit)}px ${FONT_MONO}`;
      ctx.fillText(o.title || regName, w * 0.07, h * 0.17);

      // Live hex transition readout pill
      const hexTxt = transitioned ? targetHex : resetHex;
      roundBox(ctx, w * 0.65, h * 0.11, w * 0.28, 72 * unit, 12 * unit, "#121B26", transitioned ? "#3FD394" : o.accent, 2 * unit);
      ctx.fillStyle = o.muted;
      ctx.font = `700 ${Math.round(16 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "center";
      ctx.fillText(transitioned ? "ACTIVE CONFIG VALUE" : "RESET DEFAULT", w * 0.79, h * 0.11 + 20 * unit);
      ctx.fillStyle = transitioned ? "#3FD394" : o.ink;
      ctx.font = `800 ${Math.round(30 * unit)}px ${FONT_MONO}`;
      ctx.fillText(hexTxt, w * 0.79, h * 0.11 + 50 * unit);

      // 32-bit register strip (split cleanly into 2 rows of 16 bits: [31:16] and [15:0])
      const parseVal = (s) => parseInt(String(s).replace(/[^0-9a-fA-F]/g, ""), 16) >>> 0;
      const numVal = parseVal(hexTxt);
      const gx = w * 0.07;
      const gw = w * 0.86;
      const cellW = gw / 16;
      const cellH = 62 * unit;

      for (let row = 0; row < 2; row++) {
        const ry = h * (row === 0 ? 0.28 : 0.41);
        for (let col = 0; col < 16; col++) {
          const bit = (row === 0 ? 31 : 15) - col;
          const bitVal = (numVal >>> bit) & 1;
          const fIdx = fields.findIndex(f => bit <= f.hi && bit >= f.lo);
          const isFocus = fIdx === activeFieldIdx;
          const cx = gx + col * cellW;
          const fill = isFocus ? "rgba(88,216,255,0.22)" : (fIdx >= 0 ? "rgba(255,255,255,0.06)" : "#0E141B");
          const stroke = isFocus ? o.accent : (fIdx >= 0 ? "rgba(255,255,255,0.22)" : "rgba(255,255,255,0.08)");
          roundBox(ctx, cx + 2 * unit, ry, cellW - 4 * unit, cellH, 6 * unit, fill, stroke, (isFocus ? 2.4 : 1.1) * unit);

          ctx.fillStyle = o.muted;
          ctx.font = `600 ${Math.round(14 * unit)}px ${FONT_MONO}`;
          ctx.textAlign = "center";
          ctx.fillText(String(bit), cx + cellW / 2, ry + 15 * unit);

          ctx.fillStyle = isFocus ? o.accent : (bitVal ? "#3FD394" : "#8FA3B8");
          ctx.font = `800 ${Math.round(24 * unit)}px ${FONT_MONO}`;
          ctx.fillText(String(bitVal), cx + cellW / 2, ry + 42 * unit);
        }
      }

      // Decoded bitfield callout cards along bottom
      const cardGap = 18 * unit;
      const cardW = (gw - (fields.length - 1) * cardGap) / Math.max(1, fields.length);
      const cardY = h * 0.58;
      const cardH = h * 0.28;
      fields.forEach((f, idx) => {
        const fx = gx + idx * (cardW + cardGap);
        const isFocus = idx === activeFieldIdx;
        const k = easeOutCubic(sub(t, 0.05 + idx * 0.06, 0.20 + idx * 0.06));
        ctx.save();
        ctx.globalAlpha = k;
        roundBox(
          ctx, fx, cardY - (isFocus ? 10 * unit : 0), cardW, cardH, 12 * unit,
          isFocus ? "#132231" : "#0F161F",
          isFocus ? o.accent : "rgba(255,255,255,0.14)",
          (isFocus ? 2.6 : 1.2) * unit
        );
        const baseY = cardY - (isFocus ? 10 * unit : 0);
        ctx.fillStyle = isFocus ? o.accent : o.accent2;
        ctx.font = `800 ${Math.round(24 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "left";
        ctx.fillText(f.name, fx + 18 * unit, baseY + 34 * unit, cardW - 36 * unit);
        ctx.fillStyle = o.muted;
        ctx.font = `600 ${Math.round(17 * unit)}px ${FONT_MONO}`;
        ctx.fillText(`BITS [${f.hi}:${f.lo}]`, fx + 18 * unit, baseY + 66 * unit);
        ctx.fillStyle = o.ink;
        ctx.font = `700 ${Math.round(28 * unit)}px ${FONT_MONO}`;
        ctx.fillText(`= ${f.value ?? "0"}`, fx + 18 * unit, baseY + 114 * unit, cardW - 36 * unit);
        ctx.fillStyle = o.muted;
        ctx.font = `500 ${Math.round(17 * unit)}px ${FONT_UI}`;
        ctx.fillText(f.desc || "", fx + 18 * unit, baseY + cardH - 34 * unit, cardW - 36 * unit);
        ctx.restore();
      });
    },

    // 29. hardware: Multi-channel logic analyzer & oscilloscope waveform trace with protocol pills.
    logic_analyzer_trace(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#080C10";
      ctx.fillRect(0, 0, w, h);

      const channels = (Array.isArray(raw.channels) && raw.channels.length) ? raw.channels : [
        { name: "CS#", kind: "cs", color: "#F4C26B" },
        { name: "SCLK", kind: "clock", color: "#58D8FF" },
        { name: "MOSI", kind: "data", color: "#3FD394" },
        { name: "MISO", kind: "data2", color: "#FF9F43" },
        { name: "VBUS 3.3V", kind: "analog", color: "#38BDF8" },
      ];
      const packets = (Array.isArray(raw.packets) && raw.packets.length) ? raw.packets : [
        { label: "CMD 0x03", start: 0.14, end: 0.34 },
        { label: "ADDR 0x10", start: 0.36, end: 0.56 },
        { label: "DATA 0x00F0", start: 0.58, end: 0.84 },
      ];

      // Header
      ctx.fillStyle = o.ink;
      ctx.font = `800 ${Math.round(34 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(o.title || "LOGIC ANALYZER TRACE", w * 0.06, h * 0.09);
      ctx.fillStyle = o.accent;
      ctx.font = `600 ${Math.round(20 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "right";
      ctx.fillText(raw.sampleRate || "100 MS/s · TRIG RISING CS#", w * 0.94, h * 0.09);

      const gx = w * 0.17;
      const gy = h * 0.18;
      const gw = w * 0.77;
      const gh = h * 0.68;
      const laneH = gh / channels.length;

      roundBox(ctx, gx, gy, gw, gh, 10 * unit, "#0C1219", "rgba(255,255,255,0.14)", 1.5 * unit);

      // Vertical graticule
      ctx.strokeStyle = "rgba(255,255,255,0.06)";
      ctx.lineWidth = 1;
      for (let k = 1; k < 10; k++) {
        const vx = gx + (gw * k) / 10;
        ctx.beginPath();
        ctx.moveTo(vx, gy);
        ctx.lineTo(vx, gy + gh);
        ctx.stroke();
      }

      const phase = t * 2.2;
      const sweepX = gx + gw * easeOutCubic(sub(t, 0.04, 0.88));

      channels.forEach((ch, idx) => {
        const ly = gy + idx * laneH;
        const midY = ly + laneH * 0.55;
        const amp = laneH * 0.28;
        ctx.fillStyle = ch.color || o.accent;
        ctx.font = `700 ${Math.round(21 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "right";
        ctx.fillText(ch.name, gx - 18 * unit, midY);

        ctx.save();
        ctx.beginPath();
        ctx.rect(gx, ly, Math.max(4, sweepX - gx), laneH);
        ctx.clip();
        ctx.strokeStyle = ch.color || o.accent;
        ctx.lineWidth = 3 * unit;
        ctx.beginPath();

        const steps = 160;
        for (let s = 0; s <= steps; s++) {
          const u = s / steps;
          const px = gx + u * gw;
          let py = midY;
          if (ch.kind === "cs") {
            py = (u > 0.12 && u < 0.86) ? (midY + amp) : (midY - amp);
          } else if (ch.kind === "clock") {
            const active = u > 0.14 && u < 0.84;
            const hi = active && (Math.floor((u * 32) + phase) % 2 === 0);
            py = hi ? (midY - amp) : (midY + amp);
          } else if (ch.kind === "analog") {
            const ripple = Math.sin(u * 26 + phase * 4) * amp * 0.28 + Math.exp(-Math.pow((u - 0.58) * 18, 2)) * amp * 0.85;
            py = midY - ripple;
          } else {
            const seed = ch.kind === "data2" ? 7 : 3;
            const bit = ((Math.floor(u * 20 + phase * 0.5) * seed + idx) % 3) === 0;
            py = (u > 0.14 && u < 0.84 && bit) ? (midY - amp) : (midY + amp);
          }
          if (s === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.restore();
      });

      // Decoded packet pills along bottom strip
      packets.forEach((pk, i) => {
        const px0 = gx + pk.start * gw;
        const px1 = gx + pk.end * gw;
        if (sweepX < px0) return;
        const alpha = easeOutCubic(sub(t, 0.20 + i * 0.14, 0.36 + i * 0.14));
        ctx.save();
        ctx.globalAlpha = alpha;
        roundBox(ctx, px0, gy + gh + 16 * unit, px1 - px0, 42 * unit, 8 * unit, "rgba(63,211,148,0.14)", "#3FD394", 1.8 * unit);
        ctx.fillStyle = "#3FD394";
        ctx.font = `700 ${Math.round(19 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.fillText(pk.label, (px0 + px1) / 2, gy + gh + 37 * unit, px1 - px0 - 12 * unit);
        ctx.restore();
      });

      // Trigger cursor & delta-T caliper
      const c1 = gx + gw * 0.36;
      const c2 = gx + gw * (0.36 + 0.22 * easeOutCubic(sub(t, 0.30, 0.72)));
      ctx.save();
      ctx.strokeStyle = "#F4C26B";
      ctx.lineWidth = 2 * unit;
      ctx.setLineDash([8 * unit, 6 * unit]);
      ctx.beginPath();
      ctx.moveTo(c1, gy);
      ctx.lineTo(c1, gy + gh);
      ctx.moveTo(c2, gy);
      ctx.lineTo(c2, gy + gh);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#F4C26B";
      ctx.font = `700 ${Math.round(19 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "center";
      ctx.fillText(raw.deltaLabel || "dt = 12.5 us", (c1 + c2) / 2, gy - 18 * unit);
      ctx.restore();
    },

    // 30. data: Engineering BOM cost / performance waterfall comparison chart.
    waterfall_cost_perf(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#0A0F15";
      ctx.fillRect(0, 0, w, h);

      const unitSym = raw.unit ?? "$";
      const items = (Array.isArray(raw.items) && raw.items.length) ? raw.items : [
        { label: "Baseline BOM", delta: 48.0, kind: "start" },
        { label: "MCU Consolid.", delta: -9.5, kind: "delta" },
        { label: "4L Integrated", delta: -6.2, kind: "delta" },
        { label: "TVS Upgrade", delta: 2.4, kind: "delta" },
        { label: "Power BOM", delta: -4.9, kind: "delta" },
        { label: "Final v2.2", delta: 29.8, kind: "total" },
      ];

      ctx.fillStyle = o.ink;
      ctx.font = `800 ${Math.round(40 * unit)}px ${FONT_UI}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(o.title || "COST / PERFORMANCE WATERFALL", w * 0.07, h * 0.11);

      const badgeTxt = raw.deltaBadge || "-38% NET DELTA";
      roundBox(ctx, w * 0.72, h * 0.075, w * 0.21, 52 * unit, 26 * unit, "rgba(63,211,148,0.16)", "#3FD394", 2 * unit);
      ctx.fillStyle = "#3FD394";
      ctx.font = `800 ${Math.round(22 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "center";
      ctx.fillText(badgeTxt, w * 0.825, h * 0.075 + 26 * unit);

      const gx = w * 0.09;
      const gy = h * 0.23;
      const gw = w * 0.82;
      const gh = h * 0.58;

      // Compute running waterfall bounds
      let running = 0;
      const bars = items.map((it) => {
        if (it.kind === "start") {
          running = Number(it.delta);
          return { ...it, y0: 0, y1: running };
        }
        if (it.kind === "total") {
          return { ...it, y0: 0, y1: running };
        }
        const prev = running;
        running += Number(it.delta);
        return { ...it, y0: prev, y1: running };
      });
      const maxVal = Math.max(1, ...bars.map(b => Math.max(b.y0, b.y1))) * 1.15;
      const toY = (v) => gy + gh - (v / maxVal) * gh;

      // Horizontal reference grid
      ctx.strokeStyle = "rgba(255,255,255,0.08)";
      ctx.lineWidth = 1.5 * unit;
      for (let k = 0; k <= 4; k++) {
        const py = gy + (gh * k) / 4;
        ctx.beginPath();
        ctx.moveTo(gx, py);
        ctx.lineTo(gx + gw, py);
        ctx.stroke();
      }

      const slotW = gw / bars.length;
      const barW = slotW * 0.56;
      bars.forEach((b, i) => {
        const k = easeOutCubic(sub(t, 0.06 + i * 0.11, 0.28 + i * 0.11));
        if (k <= 0.01) return;
        const bx = gx + i * slotW + (slotW - barW) / 2;
        const topVal = Math.max(b.y0, b.y1);
        const botVal = Math.min(b.y0, b.y1);
        const animTop = lerp(botVal, topVal, k);
        const pyTop = toY(animTop);
        const pyBot = toY(botVal);
        const col = b.kind === "start" ? "#58D8FF" : (b.kind === "total" ? "#F4C26B" : (b.delta < 0 ? "#3FD394" : "#EF6B6B"));

        roundBox(ctx, bx, pyTop, barW, Math.max(4 * unit, pyBot - pyTop), 8 * unit, col, null);

        // Connector rail to next bar
        if (i < bars.length - 1 && k > 0.75) {
          const cy = toY(b.y1);
          ctx.save();
          ctx.strokeStyle = "rgba(255,255,255,0.28)";
          ctx.setLineDash([5 * unit, 5 * unit]);
          ctx.lineWidth = 1.8 * unit;
          ctx.beginPath();
          ctx.moveTo(bx + barW, cy);
          ctx.lineTo(bx + slotW, cy);
          ctx.stroke();
          ctx.restore();
        }

        // Value label
        const sign = b.kind === "delta" && b.delta > 0 ? "+" : "";
        const valDisp = b.kind === "total" ? b.y1 : b.delta;
        ctx.fillStyle = col;
        ctx.font = `800 ${Math.round(23 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.fillText(`${sign}${Number(valDisp).toFixed(1)}${unitSym}`, bx + barW / 2, pyTop - 20 * unit);

        ctx.fillStyle = o.ink;
        ctx.font = `600 ${Math.round(20 * unit)}px ${FONT_UI}`;
        ctx.fillText(b.label, bx + barW / 2, gy + gh + 34 * unit, slotW - 10 * unit);
      });
    },

    // 31. explainer: Multi-bus hardware/software architecture with glowing dataflow pulses.
    architecture_dataflow_pulse(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#080D13";
      ctx.fillRect(0, 0, w, h);

      const nodes = (Array.isArray(raw.nodes) && raw.nodes.length) ? raw.nodes : [
        { label: "SENSOR AFE", sub: "24-bit ADC", throughput: "1.2 MB/s" },
        { label: "DMA RING", sub: "Zero-Copy", throughput: "48 MB/s" },
        { label: "MCU CORE", sub: "DSP + FFT", throughput: "168 MHz" },
        { label: "CAN-FD / MQTT", sub: "Telemetry", throughput: "5 Mbps" },
      ];
      const buses = (Array.isArray(raw.buses) && raw.buses.length) ? raw.buses : ["SPI 20MHz", "AHB DMA", "RTOS Queue"];

      ctx.fillStyle = o.accent;
      ctx.font = `700 ${Math.round(21 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(raw.eyebrow || "REAL-TIME DATAFLOW TELEMETRY", w * 0.07, h * 0.11);
      ctx.fillStyle = o.ink;
      ctx.font = `800 ${Math.round(42 * unit)}px ${FONT_UI}`;
      ctx.fillText(o.title || "ARCHITECTURE DATAFLOW PULSE", w * 0.07, h * 0.18);

      const n = nodes.length;
      const marginX = w * 0.07;
      const usableW = w - marginX * 2;
      const gap = 88 * unit;
      const nodeW = (usableW - (n - 1) * gap) / n;
      const nodeH = 220 * unit;
      const cy = h * 0.54;
      const activeStage = Math.min(n - 1, Math.floor(t * n * 1.15));

      // Draw multi-lane buses & animated glowing pulses first
      for (let i = 0; i < n - 1; i++) {
        const x0 = marginX + i * (nodeW + gap) + nodeW;
        const x1 = x0 + gap;
        for (const dy of [-22 * unit, 0, 22 * unit]) {
          ctx.strokeStyle = "rgba(88,216,255,0.28)";
          ctx.lineWidth = 3 * unit;
          ctx.beginPath();
          ctx.moveTo(x0, cy + dy);
          ctx.lineTo(x1, cy + dy);
          ctx.stroke();

          // Travelling pulse packet
          const pFrac = (t * 2.4 + i * 0.25 + (dy === 0 ? 0.3 : 0)) % 1.0;
          const px = lerp(x0 + 6 * unit, x1 - 6 * unit, pFrac);
          ctx.fillStyle = dy === 0 ? "#F4C26B" : o.accent;
          ctx.beginPath();
          ctx.arc(px, cy + dy, 6.5 * unit, 0, Math.PI * 2);
          ctx.fill();
        }
        if (buses[i]) {
          ctx.fillStyle = o.muted;
          ctx.font = `700 ${Math.round(17 * unit)}px ${FONT_MONO}`;
          ctx.textAlign = "center";
          ctx.fillText(buses[i], (x0 + x1) / 2, cy - 48 * unit);
        }
      }

      // Nodes
      nodes.forEach((nd, i) => {
        const nx = marginX + i * (nodeW + gap);
        const ny = cy - nodeH / 2;
        const isAct = i === activeStage;
        const ent = easeOutCubic(sub(t, 0.04 + i * 0.08, 0.20 + i * 0.08));
        ctx.save();
        ctx.globalAlpha = ent;
        roundBox(
          ctx, nx, ny, nodeW, nodeH, 16 * unit,
          isAct ? "#132433" : "#0F1721",
          isAct ? o.accent : "rgba(255,255,255,0.18)",
          (isAct ? 2.8 : 1.4) * unit
        );
        ctx.fillStyle = isAct ? o.accent : o.muted;
        ctx.font = `700 ${Math.round(16 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.fillText(`STAGE 0${i + 1}`, nx + nodeW / 2, ny + 34 * unit);

        ctx.fillStyle = o.ink;
        ctx.font = `800 ${Math.round(25 * unit)}px ${FONT_UI}`;
        ctx.fillText(nd.label, nx + nodeW / 2, ny + 92 * unit, nodeW - 24 * unit);

        ctx.fillStyle = o.muted;
        ctx.font = `500 ${Math.round(19 * unit)}px ${FONT_MONO}`;
        ctx.fillText(nd.sub || "", nx + nodeW / 2, ny + 132 * unit, nodeW - 24 * unit);

        roundBox(ctx, nx + 24 * unit, ny + nodeH - 54 * unit, nodeW - 48 * unit, 34 * unit, 6 * unit, "rgba(63,211,148,0.12)", "#3FD394", 1.2 * unit);
        ctx.fillStyle = "#3FD394";
        ctx.font = `700 ${Math.round(18 * unit)}px ${FONT_MONO}`;
        ctx.fillText(nd.throughput || "ACTIVE", nx + nodeW / 2, ny + nodeH - 37 * unit);
        ctx.restore();
      });
    },

    // 32. explainer: Dual-pane terminal command typewriter & live timestamped RTT log stream.
    terminal_stream_typewriter(ctx, raw = {}) {
      const o = defaults(raw);
      const { width: w, height: h, unit, t } = o;
      ctx.fillStyle = raw.bg || "#080C11";
      ctx.fillRect(0, 0, w, h);

      const px = w * 0.07;
      const py = h * 0.10;
      const pw = w * 0.86;
      const ph = h * 0.80;
      roundBox(ctx, px, py, pw, ph, 16 * unit, "#0D131B", "rgba(255,255,255,0.16)", 1.8 * unit);

      // Window titlebar
      roundBox(ctx, px, py, pw, 52 * unit, 16 * unit, "#141D28", null);
      ctx.fillStyle = "#141D28";
      ctx.fillRect(px, py + 36 * unit, pw, 16 * unit);
      ctx.fillStyle = o.muted;
      ctx.font = `700 ${Math.round(20 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(o.title || "HARDWARE DEBUG TERMINAL · LIVE STREAM", px + 28 * unit, py + 26 * unit);

      // Top command typewriter pane
      const cmd = raw.command || "rtt-viewer-cli protocol-decode field_capture.log --protocols auto --out-html report.html";
      const typeP = sub(t, 0.03, 0.34);
      const shown = cmd.slice(0, Math.round(cmd.length * typeP));
      const cmdY = py + 102 * unit;
      ctx.fillStyle = "#3FD394";
      ctx.font = `800 ${Math.round(24 * unit)}px ${FONT_MONO}`;
      ctx.fillText(">_", px + 28 * unit, cmdY);
      ctx.fillStyle = o.ink;
      ctx.font = `600 ${Math.round(23 * unit)}px ${FONT_MONO}`;
      ctx.fillText(shown, px + 76 * unit, cmdY, pw - 110 * unit);
      if (typeP < 1 || Math.floor(t * 14) % 2 === 0) {
        const curW = Math.min(pw - 120 * unit, ctx.measureText(shown).width);
        ctx.fillStyle = o.accent;
        ctx.fillRect(px + 80 * unit + curW, cmdY - 14 * unit, 12 * unit, 28 * unit);
      }

      // Divider rule
      ctx.strokeStyle = "rgba(255,255,255,0.12)";
      ctx.lineWidth = 1.5 * unit;
      ctx.beginPath();
      ctx.moveTo(px + 24 * unit, py + 142 * unit);
      ctx.lineTo(px + pw - 24 * unit, py + 142 * unit);
      ctx.stroke();

      // Streaming RTT log lines
      const logs = (Array.isArray(raw.logs) && raw.logs.length) ? raw.logs : [
        { ts: "00:00.010", tag: "BOOT", text: "Cortex-M4 @ 168MHz · RTT CB @ 0x20001040" },
        { ts: "00:00.024", tag: "MODBUS", text: "Slave 01 FC03 Read Holding Regs [240, 400] CRC OK (14.2ms)" },
        { ts: "00:00.085", tag: "AT+URC", text: "AT+CSQ -> +CSQ: 28,0 -> OK (35.0ms)" },
        { ts: "00:00.120", tag: "GNSS", text: "$GNGGA 31.2304N, 121.4737E · 11 sats · HDOP 0.92" },
        { ts: "00:00.165", tag: "OK", text: "Exported timeline.html (Zero-CDN · 100% checksum pass)" },
      ];

      logs.forEach((lg, i) => {
        const k = easeOutCubic(sub(t, 0.34 + i * 0.11, 0.45 + i * 0.11));
        if (k <= 0.01) return;
        const ly = py + 188 * unit + i * 82 * unit;
        const tag = String(lg.tag || "INFO").toUpperCase();
        const tcol = tag === "OK" ? "#3FD394" : (tag === "BOOT" ? "#F4C26B" : o.accent);
        ctx.save();
        ctx.globalAlpha = k;
        ctx.fillStyle = o.muted;
        ctx.font = `600 ${Math.round(19 * unit)}px ${FONT_MONO}`;
        ctx.fillText(lg.ts || "00:00.000", px + 28 * unit, ly);
        roundBox(ctx, px + 162 * unit, ly - 17 * unit, 108 * unit, 34 * unit, 6 * unit, "rgba(255,255,255,0.05)", tcol, 1.5 * unit);
        ctx.fillStyle = tcol;
        ctx.font = `800 ${Math.round(17 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "center";
        ctx.fillText(tag, px + 216 * unit, ly);
        ctx.fillStyle = o.ink;
        ctx.font = `500 ${Math.round(21 * unit)}px ${FONT_MONO}`;
        ctx.textAlign = "left";
        ctx.fillText(lg.text || "", px + 288 * unit, ly, pw - 318 * unit);
        ctx.restore();
      });

      // Pinned bottom telemetry status bar
      const footY = py + ph - 52 * unit;
      ctx.fillStyle = "#141D28";
      ctx.fillRect(px + 2 * unit, footY, pw - 4 * unit, 50 * unit);
      ctx.fillStyle = "#3FD394";
      ctx.font = `700 ${Math.round(19 * unit)}px ${FONT_MONO}`;
      ctx.textAlign = "left";
      ctx.fillText(raw.footerTelemetry || "SWD 4MHz · CRC 100% · 0 DROPS · ZERO-CDN", px + 28 * unit, footY + 25 * unit);
    },
  };

  window.AMVRecipes = {
    version: "2.2.0",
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
