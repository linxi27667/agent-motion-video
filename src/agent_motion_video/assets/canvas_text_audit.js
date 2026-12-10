(() => {
  const canvas = document.getElementById("hero-canvas");
  const subtitle = document.getElementById("subtitle");
  const ctx = canvas?.getContext("2d");
  if (!ctx || !subtitle) return;
  const textBoxes = [];

  function record(text, x, y, maxWidth, outline) {
    if (!String(text).trim() || ctx.globalAlpha === 0 || maxWidth <= 0) return;
    const metrics = ctx.measureText(text);
    const scaleX = metrics.width > maxWidth ? maxWidth / metrics.width : 1;
    const left = x - metrics.actualBoundingBoxLeft * scaleX - outline;
    const right = x + metrics.actualBoundingBoxRight * scaleX + outline;
    const top = y - metrics.actualBoundingBoxAscent - outline;
    const bottom = y + metrics.actualBoundingBoxDescent + outline;
    const transform = ctx.getTransform();
    const corners = [
      transform.transformPoint({ x: left, y: top }),
      transform.transformPoint({ x: left, y: bottom }),
      transform.transformPoint({ x: right, y: top }),
      transform.transformPoint({ x: right, y: bottom }),
    ];
    const bounds = canvas.getBoundingClientRect();
    const xs = corners.map(p => bounds.left + p.x * bounds.width / canvas.width);
    const ys = corners.map(p => bounds.top + p.y * bounds.height / canvas.height);
    textBoxes.push({
      text: String(text),
      left: Math.min(...xs), top: Math.min(...ys),
      right: Math.max(...xs), bottom: Math.max(...ys),
    });
  }

  for (const method of ["fillText", "strokeText"]) {
    const draw = ctx[method].bind(ctx);
    ctx[method] = (...args) => {
      const [text, x, y, maxWidth = Infinity] = args;
      record(text, x, y, maxWidth, method === "strokeText" ? ctx.lineWidth / 2 : 0);
      return draw(...args);
    };
  }

  window.resetStudioCanvasTextAudit = () => { textBoxes.length = 0; };
  window.getStudioCanvasTextIssues = () => {
    const range = document.createRange();
    range.selectNodeContents(subtitle);
    const subtitleLines = [...range.getClientRects()];
    const overlapsSubtitle = box => subtitleLines.some(line =>
      Math.min(box.right, line.right) - Math.max(box.left, line.left) > 3 &&
      Math.min(box.bottom, line.bottom) - Math.max(box.top, line.top) > 3
    );

    const issues = new Map();
    for (const box of textBoxes) {
      if (box.left < -3 || box.top < -3 || box.right > innerWidth + 3 || box.bottom > innerHeight + 3) {
        issues.set("out:" + box.text, { kind: "canvas_text_out_of_frame", text: box.text });
      }
      if (overlapsSubtitle(box)) {
        issues.set("sub:" + box.text, { kind: "canvas_text_over_subtitle", text: box.text });
      }
    }
    return [...issues.values()];
  };
})();
