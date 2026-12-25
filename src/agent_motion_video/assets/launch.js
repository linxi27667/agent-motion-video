// AMV Launch Director Mode — Full-bleed cinema compositing, 4 keynote operators, and adaptive captions.
(() => {
  "use strict";
  if (window.AMVLaunch) return;

  const FONT_UI = '"Noto Sans SC", "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif';
  const FONT_MONO = '"Cascadia Mono", "JetBrains Mono", "Consolas", monospace';

  const stage = document.querySelector("#stage");
  const sheet = document.createElement("style");
  sheet.textContent = `
    #stage.launch #subtitle {
      inset: auto 8% 5.2%; line-height: 1.26; font-weight: 700;
      letter-spacing: 0.015em; -webkit-text-stroke: 0.12em rgba(6, 10, 16, 0.92);
      paint-order: stroke fill;
      text-shadow: 0 4px 18px rgba(0, 0, 0, 0.62);
    }
    #stage.launch #subtitle b { font-weight: inherit; color: #FFD666; }
    #stage.launch #subtitle.theme-light {
      color: #111318;
      -webkit-text-stroke: 0.14em rgba(255, 255, 255, 0.94);
      text-shadow: 0 2px 10px rgba(255, 255, 255, 0.72);
    }
    #stage.launch #subtitle.theme-light b { color: #B84724; }
    .launch-progress {
      position: absolute; left: 0; right: 0; bottom: 0; height: 2px; z-index: 12;
      background: rgba(255, 255, 255, 0.14); pointer-events: none;
    }
    .launch-progress i {
      display: block; height: 100%; width: var(--pct, 0%);
      background: linear-gradient(90deg, #58D8FF, #FFD666);
    }
    @media (orientation: portrait) {
      #stage.launch #subtitle { inset: auto 8% 12% 8%; }
    }
  `;
  document.head.append(sheet);

  let progressBar = null;
  let progressFill = null;
  const decodedFigures = new Map();
  const decodedVideoFrames = new Map();

  const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const sub = (t, a, b) => clamp((t - a) / Math.max(1e-6, b - a), 0, 1);
  const easeOutCubic = x => 1 - Math.pow(1 - clamp(x), 3);
  const easeInOutCubic = x => {
    const u = clamp(x);
    return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
  };
  const spring = (t, stiffness = 210, damping = 16) => {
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

  function ensureProgressBar() {
    if (!progressBar && stage) {
      progressBar = document.createElement("div");
      progressBar.className = "launch-progress";
      progressFill = document.createElement("i");
      progressBar.appendChild(progressFill);
      stage.appendChild(progressBar);
    }
  }

  function caption(node, text, progress, scene, cueIndex, manifest) {
    if (stage) stage.classList.add("launch");
    const showProg = Boolean(manifest && manifest.show_progress);
    if (showProg) {
      ensureProgressBar();
      progressBar.style.display = "block";
      progressFill.style.setProperty("--pct", `${clamp(progress) * 100}%`);
    } else if (progressBar) {
      progressBar.style.display = "none";
    }

    node.replaceChildren();
    const clean = String(text || "");
    if (!clean.trim()) {
      node.style.visibility = "hidden";
      return;
    }
    node.style.visibility = "visible";
    clean.split(/\*([^*]+)\*/g).forEach((part, i) => {
      if (i % 2) {
        const b = document.createElement("b");
        b.textContent = part;
        node.appendChild(b);
      } else if (part) {
        node.appendChild(document.createTextNode(part));
      }
    });

    const minDim = Math.min(window.innerWidth || 1920, window.innerHeight || 1080);
    const bigPx = 0.049 * minDim;
    const smallPx = 0.039 * minDim;
    node.style.fontSize = `${bigPx}px`;
    if (node.clientHeight > bigPx * 1.45) {
      node.style.fontSize = `${smallPx}px`;
    }
  }

  function roundBox(ctx, x, y, w, h, r, fill, stroke, lw = 1.5) {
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

  function drawImageFitted(ctx, img, x, y, bw, bh, fit = "cover") {
    const iw = img.naturalWidth || img.width || 1;
    const ih = img.naturalHeight || img.height || 1;
    const scale = fit === "contain" ? Math.min(bw / iw, bh / ih) : Math.max(bw / iw, bh / ih);
    const dw = iw * scale;
    const dh = ih * scale;
    const dx = x + (bw - dw) / 2;
    const dy = y + (bh - dh) / 2;
    ctx.save();
    ctx.beginPath();
    ctx.rect(x, y, bw, bh);
    ctx.clip();
    if (fit === "contain") {
      ctx.fillStyle = "#06090E";
      ctx.fillRect(x, y, bw, bh);
    }
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(img, dx, dy, dw, dh);
    ctx.restore();
    return { dx, dy, dw, dh, scale };
  }

  function drawAlphaVignette(ctx, w, h, strength = 0.28) {
    if (!(strength > 0.005)) return;
    const g = ctx.createRadialGradient(
      w * 0.5,
      h * 0.46,
      Math.min(w, h) * 0.30,
      w * 0.5,
      h * 0.5,
      Math.hypot(w, h) * 0.58
    );
    g.addColorStop(0, "rgba(0,0,0,0)");
    g.addColorStop(1, `rgba(0,0,0,${clamp(strength, 0, 0.75)})`);
    ctx.save();
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
    ctx.restore();
  }

  function resolveCoord(val, maxVal) {
    return val >= 0 && val <= 1.0001 ? val * maxVal : val;
  }

  function resolveRect(rect, iw, ih) {
    const [rx, ry, rw, rh] = rect;
    const normalized =
      rx >= 0 && ry >= 0 && rw > 0 && rh > 0 && rx <= 1.0001 && ry <= 1.0001 && rw <= 1.0001 && rh <= 1.0001;
    if (normalized) {
      return [rx * iw, ry * ih, rw * iw, rh * ih];
    }
    return [rx, ry, rw, rh];
  }

  function drawCornerBrackets(ctx, x, y, w, h, arm, color, lw = 3.5) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = lw;
    ctx.lineCap = "round";
    const corners = [
      [[x, y + arm], [x, y], [x + arm, y]],
      [[x + w - arm, y], [x + w, y], [x + w, y + arm]],
      [[x, y + h - arm], [x, y + h], [x + arm, y + h]],
      [[x + w - arm, y + h], [x + w, y + h], [x + w, y + h - arm]],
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

  function drawTopChrome(ctx, scene, w, h, unit, dark = true) {
    const padX = Math.max(48, Math.round(56 * unit));
    const padY = Math.max(36, Math.round(44 * unit));
    const pillH = Math.round(46 * unit);
    const pillBg = dark ? "rgba(8,14,22,0.72)" : "rgba(255,255,255,0.84)";
    const pillBorder = dark ? "rgba(255,255,255,0.20)" : "rgba(17,19,24,0.14)";
    const textCol = dark ? "#F4F7FB" : "#111318";

    if (scene && scene.badge) {
      const label = String(scene.badge);
      ctx.save();
      ctx.font = `700 ${Math.round(21 * unit)}px ${FONT_MONO}`;
      const tw = ctx.measureText(label).width;
      const pw = Math.min(w * 0.44, tw + 46 * unit);
      roundBox(ctx, padX, padY, pw, pillH, pillH / 2, pillBg, pillBorder, 1.5 * unit);
      ctx.fillStyle = dark ? "#58D8FF" : "#0066CC";
      ctx.beginPath();
      ctx.arc(padX + 20 * unit, padY + pillH / 2, 5 * unit, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = textCol;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(label, padX + 34 * unit, padY + pillH / 2, pw - 44 * unit);
      ctx.restore();
    }

    const hudItems = scene && Array.isArray(scene.hud) ? scene.hud : [];
    if (hudItems.length) {
      let rx = w - padX;
      ctx.save();
      for (let i = hudItems.length - 1; i >= 0; i--) {
        const item = hudItems[i];
        const lText = String(item.label || "");
        const vText = String(item.value || "");
        ctx.font = `600 ${Math.round(17 * unit)}px ${FONT_MONO}`;
        const lw = lText ? ctx.measureText(lText).width + 12 * unit : 0;
        ctx.font = `700 ${Math.round(21 * unit)}px ${FONT_MONO}`;
        const vw = ctx.measureText(vText).width;
        const pw = lw + vw + 34 * unit;
        const px = rx - pw;
        if (px < padX + 40 * unit) break;
        const tone =
          item.tone === "ok"
            ? "#34D399"
            : item.tone === "warn"
            ? "#FBBF24"
            : item.tone === "danger"
            ? "#FF5C5C"
            : dark
            ? "#FFD666"
            : "#0066CC";
        roundBox(ctx, px, padY, pw, pillH, 10 * unit, pillBg, pillBorder, 1.5 * unit);
        ctx.textBaseline = "middle";
        ctx.textAlign = "left";
        if (lText) {
          ctx.font = `600 ${Math.round(17 * unit)}px ${FONT_MONO}`;
          ctx.fillStyle = dark ? "#9CB0C4" : "#5A6068";
          ctx.fillText(lText, px + 16 * unit, padY + pillH / 2);
        }
        ctx.font = `700 ${Math.round(21 * unit)}px ${FONT_MONO}`;
        ctx.fillStyle = tone;
        ctx.fillText(vText, px + 16 * unit + lw, padY + pillH / 2);
        rx = px - 12 * unit;
      }
      ctx.restore();
    }
  }

  function drawCallouts(ctx, opts) {
    const { width: w, height: h, scene, cueIndex = 0, cueProgress = 0.5, t = 0.5 } = opts;
    const unit = Math.min(w, h) / 1080;
    const clause = scene && Array.isArray(scene.clauses) ? scene.clauses[cueIndex] : null;
    const list = [];
    if (scene && Array.isArray(scene.callouts)) list.push(...scene.callouts);
    if (clause && Array.isArray(clause.callouts)) list.push(...clause.callouts);
    if (clause && Array.isArray(clause.pills)) list.push(...clause.pills);
    if (!list.length) return;

    const animK = easeOutCubic(sub(cueProgress, 0.0, 0.35));
    const maxSafeY = h * 0.78;
    const minSafeX = Math.max(48, 52 * unit);
    const maxSafeX = w - minSafeX;

    for (let i = 0; i < list.length; i++) {
      const c = list[i];
      if (!c) continue;
      const accent = c.color || "#FF4D4F";
      const pxRaw = resolveCoord(c.x ?? 0.72, w);
      const pyRaw = resolveCoord(c.y ?? 0.30, h);
      const title = String(c.text || c.label || "");
      const subtext = c.subtext ? String(c.subtext) : "";

      ctx.save();
      ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_UI}`;
      const tw = ctx.measureText(title).width;
      ctx.font = `500 ${Math.round(18 * unit)}px ${FONT_MONO}`;
      const sw = subtext ? ctx.measureText(subtext).width : 0;
      const pillW = Math.min(w * 0.40, Math.max(tw, sw) + 52 * unit);
      const pillH = (subtext ? 74 : 50) * unit;
      const px = clamp(pxRaw, minSafeX, Math.max(minSafeX, maxSafeX - pillW));
      const py = clamp(pyRaw, 40 * unit, Math.max(40 * unit, maxSafeY - pillH));

      if (Array.isArray(c.target) && c.target.length === 2) {
        const tx = clamp(resolveCoord(c.target[0], w), 24, w - 24);
        const ty = clamp(resolveCoord(c.target[1], h), 24, h * 0.85);
        const anchorX = tx < px + pillW / 2 ? px : px + pillW;
        const anchorY = py + pillH / 2;

        // Animated leader line
        const lx = lerp(tx, anchorX, animK);
        const ly = lerp(ty, anchorY, animK);
        ctx.strokeStyle = accent;
        ctx.lineWidth = 2.6 * unit;
        ctx.beginPath();
        ctx.moveTo(tx, ty);
        ctx.lineTo(lx, ly);
        ctx.stroke();

        // Pulsing highlight ring
        const pulse = 1 + 0.14 * Math.sin(t * Math.PI * 4 + i);
        const rr = (c.ring_r ? resolveCoord(c.ring_r, Math.min(w, h)) : 32 * unit) * pulse;
        ctx.strokeStyle = accent;
        ctx.lineWidth = 3.5 * unit;
        ctx.beginPath();
        ctx.arc(tx, ty, rr * (0.65 + 0.35 * animK), 0, Math.PI * 2);
        ctx.stroke();
        ctx.fillStyle = accent;
        ctx.beginPath();
        ctx.arc(tx, ty, 5.5 * unit, 0, Math.PI * 2);
        ctx.fill();
      }

      // Frosted callout pill
      ctx.globalAlpha = clamp(0.15 + 0.85 * animK);
      roundBox(ctx, px, py + (1 - animK) * 10 * unit, pillW, pillH, 12 * unit, "rgba(8,14,22,0.82)", accent, 2 * unit);
      const yShift = (1 - animK) * 10 * unit;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillStyle = accent;
      ctx.beginPath();
      ctx.arc(px + 20 * unit, py + yShift + (subtext ? 26 : 25) * unit, 5 * unit, 0, Math.PI * 2);
      ctx.fill();
      ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_UI}`;
      ctx.fillStyle = "#F7FAFC";
      ctx.fillText(title, px + 34 * unit, py + yShift + (subtext ? 26 : 25) * unit, pillW - 46 * unit);
      if (subtext) {
        ctx.font = `500 ${Math.round(18 * unit)}px ${FONT_MONO}`;
        ctx.fillStyle = "#B8C7D9";
        ctx.fillText(subtext, px + 34 * unit, py + yShift + 53 * unit, pillW - 46 * unit);
      }
      ctx.restore();
    }
  }

  function drawClauseMarkOverlay(ctx, opts) {
    const { width: w, height: h, scene, cueIndex = 0, cueProgress = 0.5 } = opts;
    const clause = scene && Array.isArray(scene.clauses) ? scene.clauses[cueIndex] : null;
    if (!clause || !Array.isArray(clause.mark) || clause.mark.length !== 4) return;
    const unit = Math.min(w, h) / 1080;
    const [mx, my, mw, mh] = resolveRect(clause.mark, w, h);
    const k = easeOutCubic(sub(cueProgress, 0.0, 0.35));
    const expand = lerp(24 * unit, 0, k);
    drawCornerBrackets(
      ctx,
      mx - expand,
      my - expand,
      mw + expand * 2,
      mh + expand * 2,
      Math.min(34 * unit, Math.min(mw, mh) * 0.35),
      clause.mark_color || "#FFD666",
      3.8 * unit
    );
  }

  // Operator 1: Full-Bleed real video / 3D / figure with floating callout pills & minimal HUD.
  function drawFullBleed(ctx, opts) {
    const { width: w, height: h, scene = {}, t = 0.5, transparentBase = false } = opts;
    const unit = Math.min(w, h) / 1080;
    const fit = (scene.video && typeof scene.video === "object" && scene.video.fit) || scene.fit || "cover";

    if (!transparentBase) {
      const frames = decodedVideoFrames.get(scene.key);
      const fig = scene.figure ? decodedFigures.get(scene.figure) : null;
      if (frames && frames.length) {
        const idx = Math.min(frames.length - 1, Math.floor(clamp(t, 0, 0.9999) * frames.length));
        drawImageFitted(ctx, frames[idx], 0, 0, w, h, fit);
      } else if (fig) {
        const zoom = lerp(1.0, 1.045, easeInOutCubic(t));
        ctx.save();
        ctx.translate(w / 2, h / 2);
        ctx.scale(zoom, zoom);
        ctx.translate(-w / 2, -h / 2);
        drawImageFitted(ctx, fig, 0, 0, w, h, fit);
        ctx.restore();
      } else {
        const g = ctx.createLinearGradient(0, h, w, 0);
        g.addColorStop(0, "#050910");
        g.addColorStop(1, "#102133");
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, w, h);
        const gx = lerp(w * 0.25, w * 0.75, easeInOutCubic(t));
        const gy = lerp(h * 0.35, h * 0.62, Math.sin(t * Math.PI));
        const bloom = ctx.createRadialGradient(gx, gy, 30 * unit, gx, gy, Math.max(w, h) * 0.56);
        bloom.addColorStop(0, "rgba(88,216,255,0.22)");
        bloom.addColorStop(0.5, "rgba(255,214,102,0.06)");
        bloom.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = bloom;
        ctx.fillRect(0, 0, w, h);
      }
    }

    drawAlphaVignette(ctx, w, h, scene.vignette ?? 0.26);
    drawClauseMarkOverlay(ctx, opts);
    drawCallouts(ctx, opts);
    drawTopChrome(ctx, scene, w, h, unit, true);

    if (scene.headline) {
      const k = easeOutCubic(sub(t, 0.04, 0.28));
      ctx.save();
      ctx.globalAlpha = k;
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      const hx = Math.max(48, 64 * unit);
      const hy = Math.round(h * 0.62) + (1 - k) * 16 * unit;
      ctx.font = `800 ${Math.round(56 * unit)}px ${FONT_UI}`;
      ctx.fillStyle = "#F5F8FC";
      ctx.shadowColor = "rgba(0,0,0,0.65)";
      ctx.shadowBlur = 22 * unit;
      ctx.fillText(String(scene.headline), hx, hy, w * 0.72);
      ctx.restore();
    }
  }

  function drawComparisonFallback(ctx, w, h, unit, isAfter, scene) {
    const bg = isAfter ? scene.after_color || "#071E1B" : scene.before_color || "#221215";
    const accent = isAfter ? "#34D399" : "#FF5C5C";
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);
    ctx.save();
    ctx.strokeStyle = isAfter ? "rgba(52,211,153,0.16)" : "rgba(255,92,92,0.16)";
    ctx.lineWidth = 1.5 * unit;
    const step = 64 * unit;
    for (let x = step; x < w; x += step) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = step; y < h; y += step) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = `800 ${Math.round(64 * unit)}px ${FONT_UI}`;
    ctx.fillStyle = accent;
    ctx.fillText(isAfter ? scene.after_title || "OPTIMIZED · 0 ERRORS" : scene.before_title || "BEFORE · CONGESTED", w / 2, h * 0.46, w * 0.76);
    ctx.restore();
  }

  // Operator 2: Full-bleed Before / After split-wipe comparison.
  function drawSplitWipe(ctx, opts) {
    const { width: w, height: h, scene = {}, t = 0.5 } = opts;
    const unit = Math.min(w, h) / 1080;
    const vertical = scene.direction === "vertical";
    const fit = scene.fit || "cover";
    const beforeImg = scene.before ? decodedFigures.get(scene.before) : null;
    const afterImg = scene.after ? decodedFigures.get(scene.after) : null;

    let ratio = 0.14;
    if (t < 0.12) ratio = 0.14;
    else if (t < 0.52) ratio = lerp(0.14, 0.86, easeInOutCubic(sub(t, 0.12, 0.52)));
    else if (t < 0.84) ratio = lerp(0.86, 0.50, easeInOutCubic(sub(t, 0.52, 0.84)));
    else ratio = 0.50;

    // BEFORE full viewport
    if (beforeImg) drawImageFitted(ctx, beforeImg, 0, 0, w, h, fit);
    else drawComparisonFallback(ctx, w, h, unit, false, scene);

    // AFTER clipped viewport
    const splitPos = vertical ? h * ratio : w * ratio;
    ctx.save();
    ctx.beginPath();
    if (vertical) ctx.rect(0, 0, w, splitPos);
    else ctx.rect(0, 0, splitPos, h);
    ctx.clip();
    if (afterImg) drawImageFitted(ctx, afterImg, 0, 0, w, h, fit);
    else drawComparisonFallback(ctx, w, h, unit, true, scene);
    ctx.restore();

    drawAlphaVignette(ctx, w, h, scene.vignette ?? 0.22);

    // Crisp divider bar + drag knob
    ctx.save();
    ctx.fillStyle = "#FFFFFF";
    ctx.shadowColor = "rgba(0,0,0,0.55)";
    ctx.shadowBlur = 14 * unit;
    if (vertical) {
      ctx.fillRect(0, splitPos - 2 * unit, w, 4 * unit);
      ctx.translate(w / 2, splitPos);
    } else {
      ctx.fillRect(splitPos - 2 * unit, 0, 4 * unit, h);
      ctx.translate(splitPos, h * 0.46);
    }
    ctx.beginPath();
    ctx.arc(0, 0, 26 * unit, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = "#0B111A";
    ctx.lineWidth = 3 * unit;
    if (vertical) {
      ctx.beginPath();
      ctx.moveTo(-7 * unit, -6 * unit);
      ctx.lineTo(0, -13 * unit);
      ctx.lineTo(7 * unit, -6 * unit);
      ctx.moveTo(-7 * unit, 6 * unit);
      ctx.lineTo(0, 13 * unit);
      ctx.lineTo(7 * unit, 6 * unit);
      ctx.stroke();
    } else {
      ctx.beginPath();
      ctx.moveTo(-6 * unit, -7 * unit);
      ctx.lineTo(-13 * unit, 0);
      ctx.lineTo(-6 * unit, 7 * unit);
      ctx.moveTo(6 * unit, -7 * unit);
      ctx.lineTo(13 * unit, 0);
      ctx.lineTo(6 * unit, 7 * unit);
      ctx.stroke();
    }
    ctx.restore();

    // Minimal corner labels (always inside safe zone)
    const padX = Math.max(48, 56 * unit);
    const padY = Math.max(36, 44 * unit);
    const afterLabel = String(scene.after_label || "AFTER");
    const beforeLabel = String(scene.before_label || "BEFORE");
    ctx.save();
    ctx.font = `700 ${Math.round(20 * unit)}px ${FONT_MONO}`;
    const aw = ctx.measureText(afterLabel).width + 36 * unit;
    const bw = ctx.measureText(beforeLabel).width + 36 * unit;
    const ph = 42 * unit;
    roundBox(ctx, padX, padY, aw, ph, 10 * unit, "rgba(7,24,20,0.82)", "#34D399", 1.8 * unit);
    roundBox(ctx, w - padX - bw, padY, bw, ph, 10 * unit, "rgba(28,12,14,0.82)", "#FF5C5C", 1.8 * unit);
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = "#34D399";
    ctx.fillText(afterLabel, padX + aw / 2, padY + ph / 2);
    ctx.fillStyle = "#FF8B8B";
    ctx.fillText(beforeLabel, w - padX - bw / 2, padY + ph / 2);
    ctx.restore();

    drawCallouts(ctx, opts);
  }

  // Operator 3: Full-bleed high-res SVG / diagram cinema pan & zoom with spotlight dimming.
  function drawCinemaPan(ctx, opts) {
    const { width: w, height: h, scene = {}, cueIndex = 0, cueProgress = 0.5, t = 0.5 } = opts;
    const unit = Math.min(w, h) / 1080;
    const img = scene.figure ? decodedFigures.get(scene.figure) : null;
    if (!img) {
      drawFullBleed(ctx, opts);
      return;
    }

    const iw = img.naturalWidth || img.width || 1920;
    const ih = img.naturalHeight || img.height || 1080;
    const full = [0, 0, iw, ih];
    const clauses = Array.isArray(scene.clauses) ? scene.clauses : [];
    const cur = clauses[cueIndex] || {};
    const prev = clauses[cueIndex - 1] || {};
    const from = prev.focus ? resolveRect(prev.focus, iw, ih) : full;
    const to = cur.focus ? resolveRect(cur.focus, iw, ih) : full;
    const ease = easeOutCubic(sub(cueProgress, 0.0, 0.48));
    const [sx, sy, sw, sh] = to.map((v, i) => lerp(from[i], v, ease));

    // Fill 100% viewport with subtle Ken Burns drift (no 24% left pillar / 66% box).
    const drift = lerp(1.0, 1.035, easeInOutCubic(t));
    const z = Math.min(w / sw, h / sh) * drift;
    const dx = w / 2 - (sx + sw / 2) * z;
    const dy = h / 2 - (sy + sh / 2) * z;

    ctx.fillStyle = "#060B12";
    ctx.fillRect(0, 0, w, h);
    ctx.save();
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(img, dx, dy, iw * z, ih * z);
    ctx.restore();

    if (Array.isArray(cur.mark) && cur.mark.length === 4) {
      const [ma, mb, mw, mh] = resolveRect(cur.mark, iw, ih);
      const rx = dx + ma * z;
      const ry = dy + mb * z;
      const rw = mw * z;
      const rh = mh * z;
      const spotAlpha = 0.50 * ease;

      // Spotlight dimming outside the active focus box via even-odd clip.
      ctx.save();
      ctx.fillStyle = `rgba(4,8,14,${spotAlpha})`;
      ctx.beginPath();
      ctx.rect(0, 0, w, h);
      ctx.roundRect(rx, ry, rw, rh, 12 * unit);
      ctx.fill("evenodd");
      ctx.restore();

      const accent = cur.mark_color || "#FFD666";
      ctx.save();
      ctx.strokeStyle = accent;
      ctx.lineWidth = 3.5 * unit;
      ctx.beginPath();
      ctx.roundRect(rx, ry, rw, rh, 10 * unit);
      ctx.stroke();
      ctx.restore();
      drawCornerBrackets(ctx, rx - 8 * unit, ry - 8 * unit, rw + 16 * unit, rh + 16 * unit, Math.min(34 * unit, Math.min(rw, rh) * 0.35), accent, 4 * unit);

      if (cur.label || cur.detail) {
        const lText = String(cur.label || "");
        const dText = String(cur.detail || "");
        ctx.save();
        ctx.font = `800 ${Math.round(28 * unit)}px ${FONT_UI}`;
        const lw = ctx.measureText(lText).width;
        ctx.font = `500 ${Math.round(20 * unit)}px ${FONT_UI}`;
        const dw = dText ? ctx.measureText(dText).width : 0;
        const cw = Math.min(w * 0.38, Math.max(lw, dw) + 48 * unit);
        const ch = (dText ? 88 : 56) * unit;
        let cx = rx + rw + 24 * unit;
        if (cx + cw > w - 48 * unit) cx = Math.max(48 * unit, rx - cw - 24 * unit);
        const cy = clamp(ry, 96 * unit, Math.max(96 * unit, h * 0.76 - ch));
        ctx.globalAlpha = ease;
        roundBox(ctx, cx, cy, cw, ch, 12 * unit, "rgba(7,13,20,0.86)", accent, 1.8 * unit);
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        if (lText) {
          ctx.font = `800 ${Math.round(28 * unit)}px ${FONT_UI}`;
          ctx.fillStyle = accent;
          ctx.fillText(lText, cx + 24 * unit, cy + (dText ? 30 : 28) * unit, cw - 48 * unit);
        }
        if (dText) {
          ctx.font = `500 ${Math.round(20 * unit)}px ${FONT_UI}`;
          ctx.fillStyle = "#DCE7F3";
          ctx.fillText(dText, cx + 24 * unit, cy + 62 * unit, cw - 48 * unit);
        }
        ctx.restore();
      }
    }

    drawAlphaVignette(ctx, w, h, scene.vignette ?? 0.24);
    drawCallouts(ctx, opts);
    drawTopChrome(ctx, scene, w, h, unit, true);
  }

  // Operator 4: Keynote Hero KPI card (obsidian_gold / apple_white / cobalt_tech).
  function drawHeroKpi(ctx, opts) {
    const { width: w, height: h, scene = {}, t = 0.5 } = opts;
    const unit = Math.min(w, h) / 1080;
    const theme = scene.theme || "obsidian_gold";
    const isLight = theme === "apple_white";

    const palette = isLight
      ? { bg: "#FFFFFF", bg2: "#F2F4F8", ink: "#111318", muted: "#5F6672", accent: "#0066CC", card: "#F6F8FB", border: "rgba(17,19,24,0.10)" }
      : theme === "cobalt_tech"
      ? { bg: "#050B14", bg2: "#0B1D33", ink: "#F5F8FC", muted: "#93ABC4", accent: "#58D8FF", card: "rgba(14,28,46,0.72)", border: "rgba(88,216,255,0.22)" }
      : { bg: "#07090D", bg2: "#15110B", ink: "#F7F4EC", muted: "#B0A690", accent: "#E6BE6A", card: "rgba(24,20,14,0.72)", border: "rgba(230,190,106,0.26)" };

    const g = ctx.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, palette.bg);
    g.addColorStop(1, palette.bg2);
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    // Subtle drifting keynote key light so the card breathes smoothly.
    const gx = lerp(w * 0.30, w * 0.70, easeInOutCubic(t));
    const glow = ctx.createRadialGradient(gx, h * 0.38, 24 * unit, gx, h * 0.38, Math.max(w, h) * 0.52);
    glow.addColorStop(0, isLight ? "rgba(0,102,204,0.10)" : theme === "cobalt_tech" ? "rgba(88,216,255,0.20)" : "rgba(230,190,106,0.20)");
    glow.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);

    const hasMetrics = Array.isArray(scene.metrics) && scene.metrics.length > 0;
    const centerY = hasMetrics ? h * 0.39 : h * 0.44;
    const introK = easeOutCubic(sub(t, 0.02, 0.30));
    const kpiScale = lerp(0.92, 1.0, spring(sub(t, 0.02, 0.45) * 1.4, 190, 15));

    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    if (scene.eyebrow) {
      ctx.globalAlpha = introK;
      ctx.font = `700 ${Math.round(24 * unit)}px ${FONT_MONO}`;
      ctx.fillStyle = palette.accent;
      ctx.fillText(String(scene.eyebrow).toUpperCase(), w / 2, centerY - 122 * unit, w * 0.80);
    }

    let kpiText = scene.kpi !== undefined ? String(scene.kpi) : "";
    if (typeof scene.kpi_from === "number" && typeof scene.kpi_to === "number") {
      const val = lerp(scene.kpi_from, scene.kpi_to, easeOutCubic(sub(t, 0.08, 0.58)));
      const dec = Number.isInteger(scene.kpi_decimals) ? scene.kpi_decimals : 0;
      kpiText = `${scene.kpi_prefix || ""}${val.toFixed(dec)}${scene.kpi_suffix || ""}`;
    }

    if (kpiText) {
      ctx.save();
      ctx.translate(w / 2, centerY);
      ctx.scale(kpiScale, kpiScale);
      ctx.globalAlpha = introK;
      ctx.font = `800 ${Math.round(148 * unit)}px ${FONT_MONO}`;
      ctx.fillStyle = palette.ink;
      ctx.fillText(kpiText, 0, 0, w * 0.86);
      ctx.restore();
    }

    if (scene.headline) {
      ctx.globalAlpha = easeOutCubic(sub(t, 0.14, 0.40));
      ctx.font = `800 ${Math.round(52 * unit)}px ${FONT_UI}`;
      ctx.fillStyle = kpiText ? palette.accent : palette.ink;
      ctx.fillText(String(scene.headline), w / 2, centerY + (kpiText ? 102 * unit : 0), w * 0.82);
    }

    const ruleW = Math.min(w * 0.24, 340 * unit) * easeOutCubic(sub(t, 0.18, 0.52));
    ctx.fillStyle = palette.accent;
    ctx.globalAlpha = 0.85;
    ctx.fillRect(w / 2 - ruleW / 2, centerY + 148 * unit, ruleW, 3.5 * unit);

    if (scene.subhead) {
      ctx.globalAlpha = easeOutCubic(sub(t, 0.22, 0.50));
      ctx.font = `500 ${Math.round(28 * unit)}px ${FONT_UI}`;
      ctx.fillStyle = palette.muted;
      ctx.fillText(String(scene.subhead), w / 2, centerY + 190 * unit, w * 0.78);
    }
    ctx.restore();

    if (hasMetrics) {
      const items = scene.metrics.slice(0, 4);
      const count = items.length;
      const gap = 28 * unit;
      const cardW = Math.min(380 * unit, (w * 0.82 - gap * (count - 1)) / count);
      const cardH = 136 * unit;
      const totalW = count * cardW + (count - 1) * gap;
      const startX = w / 2 - totalW / 2;
      const cardY = Math.min(h * 0.64, h * 0.78 - cardH);

      for (let i = 0; i < count; i++) {
        const m = items[i];
        const mk = easeOutCubic(sub(t, 0.18 + i * 0.08, 0.44 + i * 0.08));
        const x = startX + i * (cardW + gap);
        const y = cardY + (1 - mk) * 20 * unit;
        ctx.save();
        ctx.globalAlpha = mk;
        roundBox(ctx, x, y, cardW, cardH, 16 * unit, palette.card, m.accent || palette.border, 1.8 * unit);
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.font = `800 ${Math.round(44 * unit)}px ${FONT_MONO}`;
        ctx.fillStyle = m.accent || palette.ink;
        ctx.fillText(String(m.value ?? ""), x + cardW / 2, y + 52 * unit, cardW - 32 * unit);
        ctx.font = `600 ${Math.round(20 * unit)}px ${FONT_UI}`;
        ctx.fillStyle = palette.muted;
        ctx.fillText(String(m.label ?? ""), x + cardW / 2, y + 98 * unit, cardW - 32 * unit);
        ctx.restore();
      }
    }

    drawTopChrome(ctx, scene, w, h, unit, !isLight);
  }

  function inferLayout(scene) {
    if (scene.layout) return scene.layout;
    if (scene.before && scene.after) return "split_wipe";
    if (scene.video) return "full_bleed";
    if (scene.figure) return "cinema_pan";
    if (scene.kpi !== undefined || (Array.isArray(scene.metrics) && scene.metrics.length)) return "hero_kpi";
    return "full_bleed";
  }

  async function loadImageOnce(cache, key, src) {
    if (!key || !src || cache.has(key)) return;
    const img = new Image();
    img.src = src;
    await img.decode();
    cache.set(key, img);
  }

  const prevPrepare = window.prepareStudio;
  window.prepareStudio = async manifest => {
    if (prevPrepare) await prevPrepare(manifest);
    const scenes = (manifest && Array.isArray(manifest.scenes)) ? manifest.scenes : [];
    const figMap = window.amvFigures || new Map();
    const vidMap = window.amvVideoFrames || new Map();
    const isLaunch = manifest && manifest.profile === "launch";

    for (const scene of scenes) {
      if (manifest._render_scene && scene.key !== manifest._render_scene) continue;
      for (const field of ["figure", "before", "after"]) {
        const ref = scene[field];
        if (ref) await loadImageOnce(decodedFigures, ref, figMap.get(ref) || ref);
      }
      if (vidMap.has(scene.key) && !decodedVideoFrames.has(scene.key)) {
        const urls = vidMap.get(scene.key) || [];
        const imgs = [];
        for (const u of urls) {
          const im = new Image();
          im.src = u;
          await im.decode();
          imgs.push(im);
        }
        decodedVideoFrames.set(scene.key, imgs);
      }
      if (!isLaunch || (window.shots && Object.hasOwn(window.shots, scene.key))) continue;
      window.shots = window.shots || {};
      const layout = inferLayout(scene);
      if (layout === "split_wipe") window.shots[scene.key] = args => drawSplitWipe(args.ctx, args);
      else if (layout === "cinema_pan") window.shots[scene.key] = args => drawCinemaPan(args.ctx, args);
      else if (layout === "hero_kpi") window.shots[scene.key] = args => drawHeroKpi(args.ctx, args);
      else window.shots[scene.key] = args => drawFullBleed(args.ctx, args);
    }
  };

  window.AMVLaunch = {
    version: "1.0.0",
    caption,
    drawFullBleed,
    drawSplitWipe,
    drawCinemaPan,
    drawHeroKpi,
    drawCallouts,
    inferLayout,
  };
})();
