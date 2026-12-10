// All imagery is drawn in Canvas. The same reflection is rendered under the fog in both wide shots.
(() => {
  const W = 1920, H = 1080;
  const ink = "#122529", light = "#f5ead6", green = "#9bded2", warm = "#efbb7b";
  const clamp = x => Math.min(1, Math.max(0, x));
  const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
  const mix = (a, b, x) => a + (b - a) * x;
  const noise = n => { const x = Math.sin(n * 127.1 + 78.233) * 43758.5453; return x - Math.floor(x); };

  function rect(c, x, y, w, h, color, radius = 0) {
    c.fillStyle = color;
    c.beginPath(); c.roundRect(x, y, w, h, radius); c.fill();
  }
  function disc(c, x, y, r, color) {
    c.fillStyle = color;
    c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill();
  }
  function line(c, points, color, width = 2) {
    c.strokeStyle = color; c.lineWidth = width; c.lineCap = "round"; c.lineJoin = "round";
    c.beginPath();
    points.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y));
    c.stroke();
  }
  function gradient(c, x0, y0, x1, y1, stops) {
    const g = c.createLinearGradient(x0, y0, x1, y1);
    stops.forEach(([at, color]) => g.addColorStop(at, color));
    return g;
  }
  function text(c, value, x, y, size, color = light, align = "left") {
    c.fillStyle = color;
    c.font = `600 ${size}px "Microsoft YaHei", "Noto Sans CJK SC", sans-serif`;
    c.textBaseline = "middle"; c.textAlign = align;
    c.fillText(value, x, y);
  }
  function stage({ ctx, width, height }, top, bottom) {
    ctx.scale(width / W, height / H);
    rect(ctx, 0, 0, W, H, gradient(ctx, 0, 0, W, H, [[0,top],[1,bottom]]));
  }

  function reflection(c, x, y, w, h, blur = 0) {
    c.save(); c.translate(x, y); c.scale(w / 790, h / 650);
    if (blur) c.filter = "blur(9px)";
    rect(c, -20, -20, 850, 700, gradient(c, 0, 0, 790, 650, [[0,"#537974"],[.51,"#344440"],[1,"#a88252"]]));
    rect(c, 488, 67, 226, 498, "#544738", 103);
    rect(c, 507, 82, 190, 467, gradient(c, 510, 80, 710, 549, [[0,"#f9d390"],[1,"#775137"]]), 88);
    for (let i = 0; i < 5; i += 1) line(c, [[531 + i * 30, 138], [531 + i * 30, 485]], "#f1bc793a");
    for (let i = 0; i < 5; i += 1) line(c, [[25, 125 + 100 * i], [450, 125 + 100 * i]], "#bdd3b73b");

    // Human-scale landmark in the reflection. The arch stays visible if the figure is veiled.
    c.fillStyle = "#233834";
    c.beginPath(); c.ellipse(310, 629, 154, 184, 0, Math.PI, Math.PI * 2); c.fill();
    rect(c, 280, 360, 57, 116, "#bd865e", 21);
    c.save(); c.translate(303, 320);
    c.fillStyle = "#d8aa83";
    c.beginPath(); c.ellipse(0, 0, 62, 84, -.09, 0, Math.PI * 2); c.fill();
    c.fillStyle = "#263334";
    c.beginPath(); c.ellipse(-8, -36, 70, 53, -.20, Math.PI * .99, Math.PI * 2.15); c.fill();
    line(c, [[-38,-6],[-20,-10],[-10,-6]], "#5d5345", 3);
    line(c, [[11,-8],[29,-12],[37,-7]], "#5d5345", 3);
    line(c, [[-15,36],[9,39]], "#986d56", 3);
    c.restore();
    line(c, [[236,488],[304,553],[365,486]], "#e6c69a", 7);
    c.restore();
  }

  function mirror(c, x, y, w, h, fog, revealed) {
    rect(c, x-15, y-13, w+30, h+28, "#0b1d20", 44);
    rect(c, x-5, y-5, w+10, h+10, "#d1b795", 34);
    c.save();
    c.beginPath(); c.roundRect(x, y, w, h, 30); c.clip();
    reflection(c, x, y, w, h);
    if (fog > 0) {
      c.save();
      const split = x + revealed * w;
      c.beginPath(); c.rect(split, y, w * (1 - revealed), h); c.clip();
      c.globalAlpha = fog;
      reflection(c, x, y, w, h, 1);
      rect(c, x, y, w, h, gradient(c, x, y, x+w, y+h, [[0,"#c3dfd9f0"],[1,"#819e9acd"]]));
      for (let i = 0; i < 276; i += 1) {
        const px = x + 8 + noise(i * 3 + 20) * (w - 16);
        const py = y + 8 + noise(i * 3 + 41) * (h - 16);
        const r = 1 + noise(i * 3 + 9) * 4;
        disc(c, px, py, r, "#e1f9f877");
        disc(c, px + r*.25, py + r*.7, r*.66, "#46696b4a");
      }
      c.restore();
    }
    c.restore();
  }

  function droplet(c, x, y, rx, ry) {
    c.save(); c.translate(x, y); c.scale(rx, ry);
    const paint = c.createRadialGradient(-.4,-.48,.07,0,0,1.13);
    paint.addColorStop(0,"#edfffa");
    paint.addColorStop(.22,"#b5e8e0");
    paint.addColorStop(.71,"#467a87");
    paint.addColorStop(1,"#0b2434");
    disc(c,0,0,1,paint);
    disc(c,-.38,-.49,.10,"#f4fffc");
    c.restore();
  }

  window.shots = {
    fog(frame) {
      const { ctx: c, t, cueIndex, cueProgress } = frame;
      stage(frame, "#132c2e", "#0d2225");
      c.save();
      c.translate(0, -t * 22);
      for (let i=0;i<9;i+=1) line(c, [[0,114+100*i],[W,114+100*i]], "#8ea8a021", 2);
      for (let i=0;i<13;i+=1) line(c, [[160*i,0],[160*i,918]], "#859d9720", 2);
      const fog = ease(t * 1.23);
      mirror(c, 889, 91, 840, 709, fog, 0);
      rect(c, 803, 800, 1005, 52, "#0a1b1e", 13);
      rect(c, 769, 793, 1075, 28, "#94a19a", 9);
      rect(c, 1292, 729, 21, 67, "#ccaa7f", 5);
      line(c, [[1303,728],[1342,710],[1371,723]], "#e6c79d", 13);
      c.restore();
      text(c, "浴室里的镜子", 127, 285, 78);
      text(c, "为什么会起雾？", 127, 397, 86, green);
      line(c, [[129,499],[701,499]], "#a2c3b76a", 2);
      if (cueIndex === 1) {
        c.globalAlpha = ease(cueProgress * 4);
        text(c, "擦一下，倒影就回来", 128, 571, 36, warm);
        c.globalAlpha = 1;
      }
    },

    glass(frame) {
      const { ctx: c, t, cueIndex, cueProgress } = frame;
      stage(frame, "#172a31", "#17202b");
      const glassX = 1350 - 125 * ease(t);
      const seam = gradient(c, glassX, 0, glassX+200, 0, [[0,"#dbfff4"],[.08,"#84bdc1"],[.35,"#346271"],[1,"#1c3543"]]);
      rect(c, glassX, 89, 216, 764, seam, 12);
      line(c, [[glassX+19,110],[glassX+19,831]], "#c7fbefb0", 2);
      text(c, "暖湿空气", 127, 178, 57, warm);
      text(c, "冷镜面", 1630, 178, 57, green);
      for (let i=0;i<82;i+=1) {
        const progress = (t * .56 + noise(i+5)) % 1;
        const x = mix(183, glassX-42, progress);
        const y = 285 + noise(i*3+66)*465 + Math.sin(progress*8+i)*23;
        const alpha = Math.sin(progress * Math.PI) * .65;
        c.globalAlpha = alpha;
        disc(c,x,y,2.2+noise(i+24)*4,i%4===0 ? light : warm);
      }
      c.globalAlpha = 1;
      if (cueIndex === 1) {
        const growth = ease(cueProgress);
        for (let i=0;i<10;i+=1) {
          const r = Math.max(.5, (7 + 36*noise(i+21))*ease(growth*1.7-i*.048));
          droplet(c, glassX-r*.66, 242+57*i, r, r*1.13);
        }
        text(c, "冷到露点", 848, 815, 49, green);
      }
    },

    optics(frame) {
      const { ctx: c, t, cueIndex, cueProgress } = frame;
      stage(frame, "#f4e9d4", "#d4d8cb");
      text(c, "干净镜面", 448, 154, 65, ink, "center");
      text(c, "覆着小水滴", 1440, 154, 65, ink, "center");
      line(c, [[960,107],[960,826]], "#617c7766", 2);
      for (const [mid, wet] of [[448,false],[1440,true]]) {
        const targetY = 630;
        const sourceU = ease(t * 4);
        const scatter = wet && cueIndex === 1 ? ease(cueProgress * 1.45) : 0;
        line(c, [[mid-310,targetY],[mid+292,targetY]], "#173d40", 18);
        line(c, [[mid-310,targetY-7],[mid+292,targetY-7]], "#668b83", 2);
        if (wet) {
          for (let i=0;i<7;i+=1) droplet(c,mid-265+i*86,targetY-15,17+9*noise(i),22);
        }
        for (let i=0;i<3;i+=1) {
          const hit = mid-140+86*i;
          const x = hit - 190, y = 282;
          line(c, [[x,y],[mix(x,hit,sourceU),mix(y,targetY-12,sourceU)]], "#b46a38", 6);
          const fan = wet ? [ -.59, -.25, .12, .47 ] : [0];
          fan.forEach(angle => {
            const strength = wet ? scatter : ease((t - .25) * 4);
            const toX = hit+mix(190,190+angle*340,scatter);
            const toY = 282+Math.abs(angle)*55;
            line(c, [[hit,targetY-14],[mix(hit,toX,strength),mix(targetY-14,toY,strength)]], "#277a75", 6);
          });
        }
      }
      text(c, cueIndex === 1 ? "同一束光，走了不同的方向" : "光照到镜面", 960, 792, 42, ink, "center");
    },

    wipe(frame) {
      const { ctx: c, cueIndex, cueProgress, t } = frame;
      stage(frame, "#212e2d", "#102429");
      const x = 296, y = 56, w = 1328, h = 794;
      const swept = cueIndex === 0 ? ease(cueProgress * 1.2) : 1;
      mirror(c,x,y,w,h,.98,swept);
      if (swept > .015 && swept < .99) {
        const wipeX = x + swept * w;
        c.save();
        c.beginPath(); c.roundRect(x,y,w,h,30); c.clip();
        line(c, [[wipeX,y],[wipeX,y+h]], "#dae9da9c", 5);
        const clothY = y + h*.63 + 35*Math.sin(t*4);
        c.translate(wipeX,clothY); c.rotate(-.14);
        rect(c,-55,-66,125,182,"#2e493e8b",27);
        rect(c,-65,-81,125,179,gradient(c,-65,-80,65,90,[[0,"#e7caa1"],[1,"#a67c5f"]]),26);
        for(let i=0;i<6;i+=1) line(c,[[-49,-54+i*21],[43,-45+i*21]],"#79625361",2);
        c.restore();
      }
    },
  };
})();
