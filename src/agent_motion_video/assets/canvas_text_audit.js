(() => {
  const canvas = document.getElementById("hero-canvas");
  const subtitle = document.getElementById("subtitle");
  const ctx = canvas?.getContext("2d");
  if (!ctx || !subtitle) return;
  const textBoxes = [];
  const clipStack = [];
  let pathBox = null;
  let pathSimple = true;

  function toViewportBox(localBox) {
    const transform = ctx.getTransform();
    const bounds = canvas.getBoundingClientRect();
    const corners = [
      transform.transformPoint({ x: localBox.left, y: localBox.top }),
      transform.transformPoint({ x: localBox.left, y: localBox.bottom }),
      transform.transformPoint({ x: localBox.right, y: localBox.top }),
      transform.transformPoint({ x: localBox.right, y: localBox.bottom }),
    ];
    const xs = corners.map(p => bounds.left + p.x * bounds.width / canvas.width);
    const ys = corners.map(p => bounds.top + p.y * bounds.height / canvas.height);
    return {
      left: Math.min(...xs),
      top: Math.min(...ys),
      right: Math.max(...xs),
      bottom: Math.max(...ys),
    };
  }

  function intersectBoxes(a, b) {
    const left = Math.max(a.left, b.left);
    const top = Math.max(a.top, b.top);
    const right = Math.min(a.right, b.right);
    const bottom = Math.min(a.bottom, b.bottom);
    return right > left && bottom > top ? { left, top, right, bottom } : null;
  }

  function extendPathBox(x, y, w, h) {
    if (![x, y, w, h].every(Number.isFinite)) {
      pathSimple = false;
      return;
    }
    const left = Math.min(x, x + w);
    const right = Math.max(x, x + w);
    const top = Math.min(y, y + h);
    const bottom = Math.max(y, y + h);
    const vp = toViewportBox({ left, top, right, bottom });
    if (!pathBox) pathBox = vp;
    else {
      pathBox = {
        left: Math.min(pathBox.left, vp.left),
        top: Math.min(pathBox.top, vp.top),
        right: Math.max(pathBox.right, vp.right),
        bottom: Math.max(pathBox.bottom, vp.bottom),
      };
    }
  }

  const origSave = ctx.save.bind(ctx);
  const origRestore = ctx.restore.bind(ctx);
  const origReset = typeof ctx.reset === "function" ? ctx.reset.bind(ctx) : null;
  const origBeginPath = ctx.beginPath.bind(ctx);
  const origRect = ctx.rect.bind(ctx);
  const origRoundRect = typeof ctx.roundRect === "function" ? ctx.roundRect.bind(ctx) : null;
  const origClip = ctx.clip.bind(ctx);

  ctx.save = () => {
    clipStack.push(clipStack.length ? clipStack[clipStack.length - 1] : null);
    return origSave();
  };
  ctx.restore = () => {
    if (clipStack.length) clipStack.pop();
    return origRestore();
  };
  if (origReset) {
    ctx.reset = () => {
      clipStack.length = 0;
      pathBox = null;
      pathSimple = true;
      return origReset();
    };
  }
  ctx.beginPath = () => {
    pathBox = null;
    pathSimple = true;
    return origBeginPath();
  };
  ctx.rect = (x, y, w, h) => {
    if (pathSimple) extendPathBox(x, y, w, h);
    return origRect(x, y, w, h);
  };
  if (origRoundRect) {
    ctx.roundRect = (x, y, w, h, radii) => {
      if (pathSimple) extendPathBox(x, y, w, h);
      return origRoundRect(x, y, w, h, radii);
    };
  }
  for (const complex of ["arc", "ellipse", "bezierCurveTo", "quadraticCurveTo"]) {
    if (typeof ctx[complex] === "function") {
      const orig = ctx[complex].bind(ctx);
      ctx[complex] = (...args) => {
        pathSimple = false;
        return orig(...args);
      };
    }
  }
  ctx.clip = (...args) => {
    if (pathSimple && pathBox && args.length === 0) {
      const cur = clipStack.length ? clipStack[clipStack.length - 1] : null;
      const next = cur ? intersectBoxes(cur, pathBox) : { ...pathBox };
      const emptyBox = { left: 0, top: 0, right: 0, bottom: 0 };
      if (clipStack.length) clipStack[clipStack.length - 1] = next || emptyBox;
      else clipStack.push(next || emptyBox);
    } else if (pathSimple && pathBox && typeof args[0] === "string") {
      const cur = clipStack.length ? clipStack[clipStack.length - 1] : null;
      const next = cur ? intersectBoxes(cur, pathBox) : { ...pathBox };
      const emptyBox = { left: 0, top: 0, right: 0, bottom: 0 };
      if (clipStack.length) clipStack[clipStack.length - 1] = next || emptyBox;
      else clipStack.push(next || emptyBox);
    }
    return origClip(...args);
  };

  function record(text, x, y, maxWidth, outline) {
    if (!String(text).trim() || ctx.globalAlpha === 0 || maxWidth <= 0) return;
    const metrics = ctx.measureText(text);
    const scaleX = metrics.width > maxWidth ? maxWidth / metrics.width : 1;
    const left = x - metrics.actualBoundingBoxLeft * scaleX - outline;
    const right = x + metrics.actualBoundingBoxRight * scaleX + outline;
    const top = y - metrics.actualBoundingBoxAscent - outline;
    const bottom = y + metrics.actualBoundingBoxDescent + outline;
    let vp = toViewportBox({ left, top, right, bottom });
    const activeClip = clipStack.length ? clipStack[clipStack.length - 1] : null;
    if (activeClip) {
      const clipped = intersectBoxes(vp, activeClip);
      if (!clipped) return;
      vp = clipped;
    }
    textBoxes.push({ text: String(text), ...vp });
  }

  for (const method of ["fillText", "strokeText"]) {
    const draw = ctx[method].bind(ctx);
    ctx[method] = (...args) => {
      const [text, x, y, maxWidth = Infinity] = args;
      record(text, x, y, maxWidth, method === "strokeText" ? ctx.lineWidth / 2 : 0);
      return draw(...args);
    };
  }

  window.resetStudioCanvasTextAudit = () => {
    textBoxes.length = 0;
    clipStack.length = 0;
    pathBox = null;
    pathSimple = true;
  };
  window.getStudioCanvasTextIssues = () => {
    const sceneAudit = window.__amvCurrentSceneAudit || {};
    const allowOffscreen = Boolean(sceneAudit.allow_offscreen_text);
    const allowSubOverlap = Boolean(sceneAudit.allow_subtitle_overlap);
    const subVisible = getComputedStyle(subtitle).display !== "none" && Boolean(subtitle.textContent.trim());
    let subtitleLines = [];
    if (subVisible && !allowSubOverlap) {
      const range = document.createRange();
      range.selectNodeContents(subtitle);
      subtitleLines = [...range.getClientRects()];
    }
    const overlapsSubtitle = box => subtitleLines.some(line =>
      Math.min(box.right, line.right) - Math.max(box.left, line.left) > 3 &&
      Math.min(box.bottom, line.bottom) - Math.max(box.top, line.top) > 3
    );

    const issues = new Map();
    for (const box of textBoxes) {
      if (!allowOffscreen && (box.left < -3 || box.top < -3 || box.right > innerWidth + 3 || box.bottom > innerHeight + 3)) {
        issues.set("out:" + box.text, { kind: "canvas_text_out_of_frame", text: box.text });
      }
      if (subVisible && !allowSubOverlap && overlapsSubtitle(box)) {
        issues.set("sub:" + box.text, { kind: "canvas_text_over_subtitle", text: box.text });
      }
    }
    return [...issues.values()];
  };
})();
