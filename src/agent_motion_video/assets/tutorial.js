// Optional studio layer. Use real source pixels, never infer a diagram from the narration.
(() => {
  "use strict";
  const stage = document.querySelector("#stage");
  const sheet = document.createElement("style");
  sheet.textContent = `
    #stage.tutorial #subtitle {
      inset: auto 6% 5.3%; line-height: 1.24; font-weight: 700;
      letter-spacing: 0; -webkit-text-stroke-width: .08em;
    }
    .tutorial #subtitle b { font-weight: inherit; color: #ffda63; }
    .tutorial #subtitle.theme-light b { color: #934105; }
    .lesson-bar {
      position: absolute; z-index: 8; left: 3%; right: 3%; bottom: 2.1%;
      display: grid; align-items: center; grid-template-columns: 1fr 34% 1fr;
      color: #aabac9; font: 500 2.1vmin/1.2 Consolas, monospace;
      font-variant-numeric: tabular-nums;
    }
    .lesson-bar span { overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
    .lesson-bar i { height: .45vmin; background: #293746; }
    .lesson-bar i::after { content: ''; display: block; height: 100%; background: #ffda63; width: var(--pct); }
    .lesson-bar time { text-align: right; }
    @media (orientation: portrait) {
      #stage.tutorial #subtitle { inset: auto 12% 14% 6%; }
      .lesson-bar { left: 6%; right: 12%; bottom: 10%; }
    }
  `;
  document.head.append(sheet);
  const add = (parent, name) => parent.appendChild(document.createElement(name));
  const footer = add(stage, "div");
  const credit = add(footer, "span");
  const meter = add(footer, "i");
  const clock = add(footer, "time");
  function stamp(t) {
    return [Math.floor(t / 60), Math.floor(t % 60)].map(n => String(n).padStart(2, "0")).join(":");
  }
  function caption(node, text, progress, scene, cueIndex, manifest) {
    stage.classList.add("tutorial");
    footer.className = "lesson-bar";
    node.replaceChildren();
    text.split(/\*([^*]+)\*/g).forEach((part, i) => {
      if (i % 2) add(node, "b").textContent = part;
      else node.append(document.createTextNode(part));
    });
    // Short labels stay prominent. Shrink long lines only to the legibility floor before wrapping.
    const size = Math.min(innerWidth, innerHeight);
    node.style.fontSize = 5.55 * size / 100 + "px";
    if (node.clientHeight > 1.3 * .0555 * size) node.style.fontSize = .043 * size + "px";
    credit.textContent = manifest.footer || manifest.title || "";
    meter.style.setProperty("--pct", (progress * 100) + "%");
    const duration = manifest.timeline_seconds;
    clock.textContent = duration ? stamp(progress * duration) + " / " + stamp(duration)
                                : String(cueIndex + 1) + " / " + scene.clauses.length;
  }

  // Zoom between two authored source rectangles. A random seek gives exactly the same pose.
  function illustrate(image, {ctx, width: w, height: h, scene, cueIndex, cueProgress}) {
    const portrait = h > w;
    const unit = Math.min(w, h) / 1080;
    const c = scene.clauses[cueIndex];
    const {naturalWidth: iw, naturalHeight: ih} = image;
    const box = portrait ? [.05*w,.195*h,.90*w,.445*h] : [.311*w,.155*h,.659*w,.663*h];
    const [x,y,bw,bh] = box;
    const full = [0,0,iw,ih];
    const from = scene.clauses[cueIndex - 1]?.focus || full;
    const to = c.focus || full;
    const ease = 1 - Math.pow(1 - Math.min(1, cueProgress * 2.3), 3);
    const [sx,sy,sw,sh] = to.map((v,i) => from[i] + (v-from[i])*ease);
    const z = Math.min(bw/sw,bh/sh) * (1 + .025*cueProgress*(1-cueProgress));
    const dx = x+bw/2 - (sx+sw/2)*z, dy = y+bh/2 - (sy+sh/2)*z;
    const bg = ctx.createLinearGradient(0,h,w,0);
    bg.addColorStop(0,"#04080c"); bg.addColorStop(1,"#102231");
    ctx.fillStyle = bg;
    ctx.fillRect(0,0,w,h);
    ctx.save();
    ctx.beginPath(); ctx.rect(x,y,bw,bh); ctx.clip();
    ctx.beginPath(); ctx.rect(x+(bw-sw*z)/2,y+(bh-sh*z)/2,sw*z,sh*z); ctx.clip();
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(image, dx, dy, iw*z, ih*z);
    if (c.mark) {
      const [a,b,m,n] = c.mark;
      ctx.lineWidth = 4*unit;
      ctx.strokeStyle = "#ffcf38";
      ctx.shadowColor = "#231801"; ctx.shadowBlur = 6*unit;
      ctx.setLineDash([2*(m+n)*z*ease,2*(m+n)*z+1]);
      ctx.strokeRect(dx+a*z,dy+b*z,m*z,n*z);
    }
    ctx.restore();
    const left = portrait ? w*.055 : w*.035;
    const wt = portrait ? .86*w : .244*w;
    function label(value, x0, y0, size, color, maxWidth, mono=false) {
      ctx.font = "bold " + size*unit + "px " + (mono ? "Consolas,monospace" : '"Microsoft YaHei",sans-serif');
      ctx.fillStyle = color;
      ctx.fillText(value || "", x0, y0, maxWidth);
    }
    label(scene.chapter, left, h*.063, 29, "#83ccff", .87*w, true);
    label(scene.heading, left, h*.124, 52, "#f3f8fc", .9*w);
    const top = portrait ? h*.69 : h*.385;
    const n = i => String(i).padStart(2,"0");
    label(n(cueIndex+1)+" / "+n(scene.clauses.length),left,top,30,"#a4baca",wt,true);
    label(c.label,left,top+91*unit,68,"#ffda63",wt);
    ctx.fillStyle = "#ffda63";
    ctx.fillRect(left,top+121*unit,wt*(.15+.6*ease),4*unit);
    label(c.detail,left,top+183*unit,38,"#daebfa",wt);
  }

  const prepare = window.prepareStudio;
  window.prepareStudio = async manifest => {
    if (prepare) await prepare(manifest);
    for (const scene of manifest.scenes) {
      if (manifest._render_scene && scene.key !== manifest._render_scene) continue;
      if (!scene.figure || Object.hasOwn(window.shots, scene.key)) continue;
      const image = new Image();
      image.src = window.amvFigures?.get(scene.figure) || scene.figure;
      await image.decode();
      for (const cue of scene.clauses) {
        for (const rect of [cue.focus, cue.mark]) {
          if (!rect) continue;
          const [x,y,w,h] = rect;
          if (rect.length !== 4 || !rect.every(Number.isFinite) || x<0 || y<0 || w<=0 || h<=0 ||
              x+w>image.naturalWidth || y+h>image.naturalHeight) {
            throw new Error("Invalid source rectangle for " + scene.key + ": " + rect);
          }
        }
      }
      window.shots[scene.key] = args => illustrate(image, args);
    }
  };
  window.AMVTutorial = {caption, illustrate};
})();
