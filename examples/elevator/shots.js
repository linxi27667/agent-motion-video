/* Original Canvas shots for the elevator explainer. All motion is driven by frame inputs. */
(() => {
  const mix = (a, b, p) => a + (b - a) * p;
  const clamp = p => Math.max(0, Math.min(1, p));
  const ease = p => (1 - Math.cos(Math.PI * clamp(p))) / 2;
  const pulse = p => Math.sin(Math.PI * clamp(p));
  const dark = "#101a21";
  const cream = "#f8efdb";
  const gold = "#ffcc78";
  const mint = "#a3e7cd";
  const red = "#ec886e";

  function view({ ctx, width, height }, top, bottom) {
    ctx.scale(width / 1080, height / 1920);
    const paint = ctx.createLinearGradient(0, 0, 0, 1920);
    paint.addColorStop(0, top);
    paint.addColorStop(1, bottom);
    ctx.fillStyle = paint;
    ctx.fillRect(0, 0, 1080, 1920);
  }

  function rect(ctx, x, y, w, h, color, radius = 0) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, radius);
    ctx.fill();
  }

  function line(ctx, points, color, weight = 3) {
    ctx.strokeStyle = color;
    ctx.lineWidth = weight;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.beginPath();
    points.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    ctx.stroke();
  }

  function disk(ctx, x, y, r, color) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fill();
  }

  function type(ctx, text, x, y, size, color = cream, align = "left", family = "") {
    ctx.font = `600 ${size}px ${family || '"Microsoft YaHei", "Noto Sans CJK SC", sans-serif'}`;
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.textBaseline = "middle";
    ctx.fillText(text, x, y);
  }

  function arrow(ctx, x, from, to, color, w = 14) {
    const head = Math.sign(from - to) * 26;
    line(ctx, [[x, from], [x, to]], color, w);
    line(ctx, [[x - 22, to + head], [x, to], [x + 22, to + head]], color, w);
  }

  window.shots = {
    cabin(frame) {
      const { ctx, t, cueIndex, cueProgress } = frame;
      view(frame, "#211d1a", "#10151b");
      const lamp = ctx.createRadialGradient(455, 595, 15, 455, 595, 590);
      lamp.addColorStop(0, "#795139");
      lamp.addColorStop(1, "#211d1a00");
      ctx.fillStyle = lamp;
      ctx.fillRect(0, 0, 1080, 1300);
      type(ctx, "上升时，", 105, 315, 91);
      type(ctx, "为什么会变轻？", 105, 428, 91);

      // Track the cabin while the shaft moves downward around it.
      const ride = t * 490;
      const cabinY = 813 - 112 * ease(t);
      rect(ctx, 168, 660, 600, 750, "#111519", 20);
      ctx.save();
      ctx.beginPath();
      ctx.rect(169, 660, 596, 750);
      ctx.clip();
      for (let i = 0; i < 7; i += 1) {
        const y = 510 + i * 148 + ride % 148;
        line(ctx, [[171, y], [766, y]], "#78624c", 4);
      }
      line(ctx, [[205, 650], [205, 1440]], "#9b856c");
      line(ctx, [[727, 650], [727, 1440]], "#9b856c");
      rect(ctx, 224, cabinY, 483, 560, "#d2aa78", 20);
      rect(ctx, 244, cabinY + 22, 443, 510, "#272c31", 12);
      const steel = ctx.createLinearGradient(265, 0, 666, 0);
      steel.addColorStop(0, "#545047");
      steel.addColorStop(0.52, "#bfa681");
      steel.addColorStop(1, "#5a554a");
      rect(ctx, 270, cabinY + 129, 391, 402, steel, 8);
      line(ctx, [[465, cabinY + 129], [465, cabinY + 530]], "#262826", 6);
      rect(ctx, 371, cabinY + 46, 190, 55, "#121a19", 8);
      type(ctx, String(Math.min(8, 5 + Math.floor(t * 4))).padStart(2, "0"), 476, cabinY + 75, 40, mint, "center", "monospace");
      arrow(ctx, 416, cabinY + 84, cabinY + 65, mint, 3);
      ctx.restore();
      arrow(ctx, 866, 1120, 780 + 80 * ease(t), gold);
      if (cueIndex === 1) {
        ctx.globalAlpha = ease(cueProgress * 2.8);
        type(ctx, "还在向上", 861, 1200, 41, gold, "center");
      }
    },

    scale(frame) {
      const { ctx, cueIndex, cueProgress, t } = frame;
      view(frame, "#153834", "#0a211f");
      const pressure = [pulse(cueProgress) * 6, 0, -pulse(cueProgress) * 6][cueIndex];
      const reading = (60 + pressure).toFixed(1);
      const tilt = -0.095 + 0.20 * ease(t);
      type(ctx, "带一台秤进去", 103, 340, 89);
      line(ctx, [[104, 436], [853, 436]], "#729c87");

      ctx.save();
      ctx.translate(485, 985);
      ctx.rotate(tilt);
      const shadow = ctx.createRadialGradient(22, 165, 30, 22, 165, 460);
      shadow.addColorStop(0, "#081311");
      shadow.addColorStop(1, "#08131100");
      ctx.fillStyle = shadow;
      ctx.fillRect(-460, -300, 920, 950);
      rect(ctx, -358, -250, 716, 537, "#8aa698", 86);
      rect(ctx, -358, -277, 716, 529, "#d5e1cc", 86);
      rect(ctx, -322, -246, 644, 463, "#a7c3ad", 65);
      for (let j = 0; j < 14; j += 1) {
        for (let i = 0; i < 22; i += 1) {
          disk(ctx, -284 + 27 * i, 5 + 13 * j, 2.1, "#859e88");
        }
      }
      rect(ctx, -209, -199, 418, 173, "#152523", 30);
      type(ctx, reading, -27, -113, 125, mint, "center", "monospace");
      type(ctx, "kg", 133, -90, 32, mint, "center", "monospace");
      ctx.restore();
      type(ctx, ["刚起步", "匀速上升", "快到站"][cueIndex], 486, 1390, 53, mint, "center");
    },

    force(frame) {
      const { ctx, cueIndex, cueProgress } = frame;
      view(frame, "#ead9b4", "#c8aa7c");
      const compression = [0, 37 * ease(cueProgress), mix(37, -22, ease(cueProgress))][cueIndex];
      const floor = 1175 + compression * 0.4;
      type(ctx, "地板推了你一下", 100, 337, 82, dark);
      type(ctx, "F ↑", 815, 466, 55, "#5c5140", "left", "monospace");

      ctx.save();
      ctx.translate(0, compression * 0.56);
      disk(ctx, 438, 734, 53, dark);
      line(ctx, [[442, 830], [436, 974], [414, 1090], [389, 1157]], dark, 39);
      line(ctx, [[436, 973], [487, 1079], [519, 1157]], dark, 39);
      line(ctx, [[442, 842], [387, 923], [323, 949]], dark, 28);
      line(ctx, [[442, 842], [490, 904], [546, 931]], dark, 28);
      line(ctx, [[367, 1163], [406, 1163]], dark, 30);
      line(ctx, [[502, 1163], [542, 1163]], dark, 30);
      ctx.restore();
      rect(ctx, 122, floor, 724, 53, dark);
      for (let i = 0; i < 14; i += 1) {
        line(ctx, [[130 + i * 50, floor + 55], [109 + i * 50, floor + 78]], "#7c694c", 4);
      }
      arrow(ctx, 651, floor - 25, floor - 260 - compression * 3.1, "#a13825", 22);
      arrow(ctx, 217, 801, 1037, "#5e5140", 13);
      type(ctx, "重力", 168, 738, 39, "#5e5140");
      type(ctx, "支持力", 594, 675, 48, "#902c1f");
      type(ctx, ["秤读的是支持力", "支持力变大", "支持力变小"][cueIndex], 480, 1436, 47, dark, "center");
    },

    trace(frame) {
      const { ctx, t } = frame;
      view(frame, "#2b1830", "#171523");
      const p = ease(t * 1.2);
      type(ctx, "上升的全程", 100, 333, 92);
      type(ctx, "轿厢位置", 103, 538, 43, gold);
      type(ctx, "秤的示数", 103, 1001, 43, mint);
      const x = u => 109 + 721 * u;
      // Illustrative trip with acceleration, constant speed and braking.
      const distance = u => {
        if (u < 0.25) return 8 * u * u / 3;
        if (u > 0.75) return 1 - 8 * (1 - u) ** 2 / 3;
        return (u - 0.125) / 0.75;
      };
      const position = u => 895 - 269 * distance(Math.min(1, u / 0.90));
      const zone = u => u < 0.225 ? 0 : u < 0.675 || u >= 0.90 ? 1 : 2;
      const weight = u => 1248 + [-104, 0, 104][zone(u)];
      rect(ctx, x(0), 591, x(p) - x(0), 856, "#a893bd19");
      line(ctx, [[109, 895], [833, 895]], "#5e4e60");
      line(ctx, [[109, 1248], [833, 1248]], "#5e4e60");
      line(ctx, [[x(p), 603], [x(p), 1444]], "#715c74", 3);
      for (const [fn, color] of [[position, gold], [weight, mint]]) {
        const steps = Array.from({ length: 91 }, (_, i) => i / 90);
        line(ctx, steps.map(u => [x(u), fn(u)]), "#675469", 4);
        line(ctx, steps.map(u => [x(u * p), fn(u * p)]), color, 10);
        disk(ctx, x(p), fn(p), 15, color);
      }
      type(ctx, "起步", 109, 1512, 39, "#d0becf");
      type(ctx, "匀速", 466, 1512, 39, "#d0becf", "center");
      type(ctx, "停稳", 830, 1512, 39, red, "right");
    },
  };
})();
