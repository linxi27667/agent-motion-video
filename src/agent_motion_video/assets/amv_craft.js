/* AMVCraft v1.0 — Zero-dependency Cinematic Visual Craft & WebGL2 Look-Dev Engine for agent-motion-video. */
(() => {
  if (window.AMVCraft) return;

  const clamp = (v, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smoothstep = (e0, e1, x) => {
    const u = clamp((x - e0) / Math.max(1e-6, e1 - e0), 0, 1);
    return u * u * (3 - 2 * u);
  };
  const easeOutCubic = x => 1 - Math.pow(1 - clamp(x), 3);
  const easeInOutCubic = x => {
    const u = clamp(x);
    return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
  };
  const spring = (t, stiffness = 170, damping = 18) => {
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
  const subProgress = (t, a, b) => clamp((t - a) / Math.max(1e-6, b - a), 0, 1);

  const FONTS = {
    display: '"Noto Sans SC", "PingFang SC", "DengXian", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif',
    serif: '"STSong", "Songti SC", "Noto Serif CJK SC", "Source Han Serif SC", "SimSun", serif',
    calligraphy: '"STKaiti", "Kaiti SC", "LXGW WenKai", "STSong", "KaiTi", serif',
    sans: '"Noto Sans SC", "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif',
    mono: '"Cascadia Mono", "JetBrains Mono", "Consolas", "SFMono-Regular", monospace',
  };

  const LOOKS = {
    studio_dark: {
      name: "studio_dark",
      label: "Studio Dark Hardware",
      subtitleTheme: "dark",
      bg: "#0A0D12",
      bg2: "#131922",
      ink: "#F4F6FA",
      muted: "#95A2B5",
      accent: "#E8A849",
      accent2: "#5CC8E8",
      surface: "rgba(22, 28, 38, 0.72)",
      hairline: "rgba(255, 255, 255, 0.14)",
      titleFont: "display",
      postFx: { enabled: true, bloom: 0.22, bloomThreshold: 190, grain: 0.030, vignette: 0.34, paperTexture: 0.0, grade: "cool_studio" },
    },
    editorial_paper: {
      name: "editorial_paper",
      label: "Editorial Print & Paper",
      subtitleTheme: "light",
      bg: "#F3EFE6",
      bg2: "#E7E0D2",
      ink: "#191C20",
      muted: "#5C6066",
      accent: "#C24627",
      accent2: "#1E6663",
      surface: "rgba(255, 252, 246, 0.86)",
      hairline: "rgba(25, 28, 32, 0.14)",
      titleFont: "serif",
      postFx: { enabled: true, bloom: 0.06, bloomThreshold: 235, grain: 0.026, vignette: 0.16, paperTexture: 0.36, grade: "warm_print" },
    },
    optical_macro: {
      name: "optical_macro",
      label: "Optical Macro Science",
      subtitleTheme: "dark",
      bg: "#071117",
      bg2: "#10242E",
      ink: "#F4F1E8",
      muted: "#96B3BC",
      accent: "#F2B866",
      accent2: "#6CE0D4",
      surface: "rgba(12, 28, 36, 0.74)",
      hairline: "rgba(176, 226, 224, 0.18)",
      titleFont: "serif",
      postFx: { enabled: true, bloom: 0.30, bloomThreshold: 175, grain: 0.028, vignette: 0.38, paperTexture: 0.0, grade: "cinematic_teal_amber" },
    },
    ink_gold: {
      name: "ink_gold",
      label: "Ink & Gold Xuan Paper",
      subtitleTheme: "light",
      bg: "#EFECE3",
      bg2: "#E3DDD0",
      ink: "#16191D",
      muted: "#5A5A56",
      accent: "#B83424",
      accent2: "#C29434",
      surface: "rgba(247, 244, 236, 0.84)",
      hairline: "rgba(22, 25, 29, 0.16)",
      titleFont: "calligraphy",
      postFx: { enabled: true, bloom: 0.08, bloomThreshold: 230, grain: 0.032, vignette: 0.22, paperTexture: 0.48, grade: "warm_ink" },
    },
  };

  function resolveLook(manifest, scene) {
    const raw = (scene && scene.look) || (manifest && manifest.look) || null;
    if (!raw || raw === "none") return null;
    if (typeof raw === "string") {
      const base = LOOKS[raw];
      if (!base) return null;
      const customPost = Object.assign({}, base.postFx, (manifest && manifest.post_fx) || {}, (scene && scene.post_fx) || {});
      return Object.assign({}, base, { postFx: customPost });
    }
    if (typeof raw === "object") {
      const base = LOOKS[raw.preset || raw.name] || LOOKS.optical_macro;
      const customPost = Object.assign({}, base.postFx, raw.postFx || raw.post_fx || {}, (manifest && manifest.post_fx) || {}, (scene && scene.post_fx) || {});
      return Object.assign({}, base, raw, { postFx: customPost });
    }
    return null;
  }

  // ---------- Cached Procedural Textures (Paper Fiber & Film Grain Tile) ----------
  let _grainTile = null;
  function getGrainTile() {
    if (_grainTile) return _grainTile;
    const size = 256;
    const c = document.createElement("canvas");
    c.width = size;
    c.height = size;
    const g = c.getContext("2d");
    const img = g.createImageData(size, size);
    const d = img.data;
    let seed = 133791;
    for (let i = 0; i < size * size; i++) {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      const n1 = (seed >>> 16) / 65535;
      seed = (seed * 1664525 + 1013904223) >>> 0;
      const n2 = (seed >>> 16) / 65535;
      // Approximate Gaussian distribution centered at 128
      const val = clamp(Math.round(128 + (n1 + n2 - 1) * 110), 0, 255);
      const off = i * 4;
      d[off] = val;
      d[off + 1] = val;
      d[off + 2] = val;
      d[off + 3] = 255;
    }
    g.putImageData(img, 0, 0);
    _grainTile = c;
    return c;
  }

  let _paperTile = null;
  function getPaperTile() {
    if (_paperTile) return _paperTile;
    const size = 384;
    const c = document.createElement("canvas");
    c.width = size;
    c.height = size;
    const g = c.getContext("2d");
    g.fillStyle = "#EAE5D9";
    g.fillRect(0, 0, size, size);

    // Subtle organic fiber blotches
    for (let i = 0; i < 180; i++) {
      const x = hash1(i * 3.1 + 1) * size;
      const y = hash1(i * 3.1 + 2) * size;
      const r = 18 + hash1(i * 3.1 + 3) * 56;
      const dark = i % 2 === 0;
      const grad = g.createRadialGradient(x, y, 0, x, y, r);
      grad.addColorStop(0, dark ? "rgba(126, 114, 92, 0.045)" : "rgba(255, 253, 247, 0.055)");
      grad.addColorStop(1, "rgba(0,0,0,0)");
      g.fillStyle = grad;
      g.beginPath();
      g.arc(x, y, r, 0, Math.PI * 2);
      g.fill();
    }
    // Fine Xuan-paper cellulose fibers
    g.lineWidth = 0.85;
    for (let i = 0; i < 420; i++) {
      const x = hash1(i * 7.3 + 11) * size;
      const y = hash1(i * 7.3 + 23) * size;
      const ang = hash1(i * 7.3 + 37) * Math.PI * 2;
      const len = 8 + hash1(i * 7.3 + 53) * 28;
      const bend = (hash1(i * 7.3 + 71) - 0.5) * 9;
      g.strokeStyle = i % 3 === 0 ? "rgba(110, 98, 76, 0.075)" : "rgba(255, 252, 242, 0.095)";
      g.beginPath();
      g.moveTo(x, y);
      g.quadraticCurveTo(x + Math.cos(ang) * len * 0.5 - Math.sin(ang) * bend, y + Math.sin(ang) * len * 0.5 + Math.cos(ang) * bend, x + Math.cos(ang) * len, y + Math.sin(ang) * len);
      g.stroke();
    }
    _paperTile = c;
    return c;
  }

  // ---------- WebGL2 Fullscreen Shader Engine + 4 Built-in Cinematic Shaders ----------
  const _VERT_300 = `#version 300 es
  precision highp float;
  const vec2 POS[3] = vec2[3](vec2(-1.0, -1.0), vec2(3.0, -1.0), vec2(-1.0, 3.0));
  out vec2 v_uv;
  void main() {
    vec2 p = POS[gl_VertexID];
    v_uv = p * 0.5 + 0.5;
    gl_Position = vec4(p, 0.0, 1.0);
  }`;

  const _NOISE_LIB = `
  float amvHash(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
  }
  float amvNoise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(
      mix(amvHash(i + vec2(0.0, 0.0)), amvHash(i + vec2(1.0, 0.0)), u.x),
      mix(amvHash(i + vec2(0.0, 1.0)), amvHash(i + vec2(1.0, 1.0)), u.x),
      u.y
    );
  }
  float amvFbm(vec2 p) {
    float v = 0.0;
    float a = 0.5;
    mat2 rot = mat2(0.80, -0.60, 0.60, 0.80);
    for (int i = 0; i < 5; i++) {
      v += a * amvNoise(p);
      p = rot * p * 2.03 + vec2(17.1, 31.7);
      a *= 0.5;
    }
    return v;
  }`;

  const SHADER_PRESETS = {
    volumetric_fog: `#version 300 es
    precision highp float;
    in vec2 v_uv;
    out vec4 fragColor;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float u_density;
    uniform vec3 u_colorA;
    uniform vec3 u_colorB;
    uniform vec3 u_glowColor;
    uniform vec2 u_lightPos;
    ${_NOISE_LIB}
    void main() {
      vec2 uv = v_uv;
      vec2 asp = vec2(u_resolution.x / max(1.0, u_resolution.y), 1.0);
      vec2 p = (uv - 0.5) * asp;
      vec2 lp = (u_lightPos - 0.5) * asp;

      // Deep layered studio gradient with dithering to eliminate banding
      vec3 base = mix(u_colorA, u_colorB, smoothstep(0.0, 1.0, uv.y * 0.8 + uv.x * 0.25));

      // Soft off-screen atmospheric directional light shafts (zero on-screen starburst singularity)
      vec2 toP = p - lp;
      float dist = length(toP);
      vec2 shaftDir = normalize(vec2(lp.x - 0.5, lp.y - 0.5) + vec2(0.001));
      float across = dot(p, vec2(-shaftDir.y, shaftDir.x));
      float along = dot(p - lp, -shaftDir);
      float curtain = 0.5 + 0.5 * sin(across * 5.2 + amvFbm(vec2(across * 2.2, u_time * 0.14)) * 2.6);
      float shaft = smoothstep(-0.3, 1.35, along) * exp(-dist * 1.15) * (0.58 + 0.42 * curtain);

      // Multi-layer advected warm steam / mist
      vec2 flow1 = vec2(p.x * 1.55 - u_time * 0.07, p.y * 1.55 - u_time * 0.20);
      vec2 warp = vec2(amvFbm(flow1), amvFbm(flow1 + vec2(5.2, 1.3)));
      float steam = amvFbm(flow1 + warp * 1.35);
      float wisp = smoothstep(0.30, 0.86, steam) * clamp(u_density, 0.0, 1.5);

      // Subtle floating micro bokeh light motes
      float motes = 0.0;
      for (int i = 0; i < 12; i++) {
        float fi = float(i);
        vec2 mp = vec2(
          fract(amvHash(vec2(fi, 1.7)) + u_time * (0.015 + 0.01 * amvHash(vec2(fi, 3.1)))) - 0.5,
          fract(amvHash(vec2(fi, 9.2)) + u_time * (0.04 + 0.025 * amvHash(vec2(fi, 5.4)))) - 0.5
        ) * asp;
        float d = length(p - mp);
        float r = 0.015 + 0.032 * amvHash(vec2(fi, 11.3));
        motes += smoothstep(r, r * 0.15, d) * (0.08 + 0.14 * amvHash(vec2(fi, 7.9)));
      }

      vec3 col = base;
      col += u_glowColor * shaft * 0.42;
      col = mix(col, mix(u_colorB * 1.45, u_glowColor * 0.95, 0.35), wisp * 0.42);
      col += u_glowColor * motes * (0.55 + 0.45 * wisp);
      // 1-LSB triangular dither to prevent 8-bit gradient banding
      col += (amvHash(gl_FragCoord.xy + fract(u_time)) - 0.5) / 255.0;
      fragColor = vec4(col, 1.0);
    }`,

    studio_backdrop: `#version 300 es
    precision highp float;
    in vec2 v_uv;
    out vec4 fragColor;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform vec3 u_colorA;
    uniform vec3 u_colorB;
    uniform vec3 u_glowColor;
    uniform vec2 u_lightPos;
    ${_NOISE_LIB}
    void main() {
      vec2 uv = v_uv;
      vec2 asp = vec2(u_resolution.x / max(1.0, u_resolution.y), 1.0);
      vec2 p = (uv - 0.5) * asp;
      vec2 lp = (u_lightPos - 0.5) * asp;
      float softbox = exp(-dot(p - lp, p - lp) * 1.65);
      float floorBand = smoothstep(0.32, 0.0, uv.y);
      float sweep = exp(-pow((p.x - sin(u_time * 0.35) * 0.35) * 2.1, 2.0)) * floorBand * 0.18;
      float microGrid = (smoothstep(0.985, 1.0, abs(sin(p.x * 38.0))) + smoothstep(0.985, 1.0, abs(sin(p.y * 38.0)))) * 0.025 * softbox;
      vec3 col = mix(u_colorA, u_colorB, smoothstep(0.0, 1.0, uv.y));
      col += u_glowColor * (softbox * 0.24 + sweep);
      col += vec3(microGrid);
      col += (amvHash(gl_FragCoord.xy + fract(u_time)) - 0.5) / 255.0;
      fragColor = vec4(col, 1.0);
    }`,

    ink_wash: `#version 300 es
    precision highp float;
    in vec2 v_uv;
    out vec4 fragColor;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float u_spread;
    uniform vec2 u_center;
    uniform vec3 u_paperColor;
    uniform vec3 u_inkColor;
    uniform vec3 u_goldColor;
    ${_NOISE_LIB}
    void main() {
      vec2 uv = v_uv;
      vec2 asp = vec2(u_resolution.x / max(1.0, u_resolution.y), 1.0);
      vec2 p = (uv - u_center) * asp;
      float paperGrain = (amvFbm(uv * 28.0) - 0.5) * 0.045;
      vec3 paper = u_paperColor + vec3(paperGrain, paperGrain * 0.9, paperGrain * 0.72);

      // Domain-warped organic capillary ink diffusion
      vec2 q = vec2(amvFbm(p * 3.0 + u_time * 0.08), amvFbm(p * 3.0 + vec2(4.2, 2.7)));
      float d = length(p) + (amvFbm(p * 3.6 + q * 1.45) - 0.45) * 0.36;
      float radius = max(0.01, u_spread);
      float body = 1.0 - smoothstep(radius * 0.45, radius, d);
      // Coffee-ring capillary pigment rim
      float rim = exp(-pow((d - radius * 0.86) * 18.0, 2.0)) * smoothstep(0.02, 0.2, radius);
      float wash = clamp(body * 0.78 + rim * 0.46, 0.0, 1.0);
      float goldStreak = smoothstep(0.76, 0.92, amvFbm(p * 7.0 + q * 2.2)) * rim;

      vec3 col = mix(paper, u_inkColor, wash * 0.88);
      col = mix(col, u_goldColor, goldStreak * 0.65);
      col += (amvHash(gl_FragCoord.xy) - 0.5) / 255.0;
      fragColor = vec4(col, 1.0);
    }`,

    caustics_optics: `#version 300 es
    precision highp float;
    in vec2 v_uv;
    out vec4 fragColor;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform vec3 u_colorA;
    uniform vec3 u_colorB;
    uniform vec3 u_glowColor;
    ${_NOISE_LIB}
    void main() {
      vec2 uv = v_uv;
      vec2 asp = vec2(u_resolution.x / max(1.0, u_resolution.y), 1.0);
      vec2 p = (uv - 0.5) * asp * 3.2;
      float c1 = amvFbm(p + vec2(u_time * 0.14, -u_time * 0.09));
      float c2 = amvFbm(p * 1.4 + vec2(-u_time * 0.11, u_time * 0.13) + c1 * 1.2);
      float ridge = pow(clamp(1.0 - abs(c2 - 0.5) * 4.4, 0.0, 1.0), 3.0);
      vec3 base = mix(u_colorA, u_colorB, smoothstep(0.0, 1.0, uv.y));
      vec3 col = base + u_glowColor * ridge * 0.28;
      col += (amvHash(gl_FragCoord.xy) - 0.5) / 255.0;
      fragColor = vec4(col, 1.0);
    }`,
  };

  function createShaderController(glCanvas) {
    let gl = null;
    let vao = null;
    const programs = new Map();
    let hasDrawnThisFrame = false;

    function ensureGl() {
      if (gl) return gl;
      if (!glCanvas) return null;
      gl = glCanvas.getContext("webgl2", {
        alpha: true,
        antialias: true,
        depth: true,
        premultipliedAlpha: true,
        preserveDrawingBuffer: true,
      });
      if (!gl) return null;
      vao = gl.createVertexArray();
      return gl;
    }

    function compile(id, fragmentSource) {
      const ctx = ensureGl();
      if (!ctx) return null;
      if (programs.has(id)) return programs.get(id);
      const vs = ctx.createShader(ctx.VERTEX_SHADER);
      ctx.shaderSource(vs, _VERT_300);
      ctx.compileShader(vs);
      if (!ctx.getShaderParameter(vs, ctx.COMPILE_STATUS)) {
        throw new Error("AMVCraft vertex shader error: " + ctx.getShaderInfoLog(vs));
      }
      const fs = ctx.createShader(ctx.FRAGMENT_SHADER);
      ctx.shaderSource(fs, fragmentSource);
      ctx.compileShader(fs);
      if (!ctx.getShaderParameter(fs, ctx.COMPILE_STATUS)) {
        throw new Error(`AMVCraft fragment shader (${id}) error: ` + ctx.getShaderInfoLog(fs));
      }
      const prog = ctx.createProgram();
      ctx.attachShader(prog, vs);
      ctx.attachShader(prog, fs);
      ctx.linkProgram(prog);
      ctx.deleteShader(vs);
      ctx.deleteShader(fs);
      if (!ctx.getProgramParameter(prog, ctx.LINK_STATUS)) {
        throw new Error(`AMVCraft shader link (${id}) error: ` + ctx.getProgramInfoLog(prog));
      }
      programs.set(id, prog);
      return prog;
    }

    function draw(id, uniforms = {}) {
      const ctx = ensureGl();
      if (!ctx) return false;
      const prog = programs.get(id);
      if (!prog) throw new Error("Shader not compiled: " + id);
      ctx.viewport(0, 0, glCanvas.width, glCanvas.height);
      ctx.useProgram(prog);
      ctx.bindVertexArray(vao);
      const allUniforms = Object.assign({ u_resolution: [glCanvas.width, glCanvas.height] }, uniforms);
      for (const [name, value] of Object.entries(allUniforms)) {
        const loc = ctx.getUniformLocation(prog, name);
        if (loc === null) continue;
        if (typeof value === "number") ctx.uniform1f(loc, value);
        else if (Array.isArray(value)) {
          if (value.length === 2) ctx.uniform2f(loc, value[0], value[1]);
          else if (value.length === 3) ctx.uniform3f(loc, value[0], value[1], value[2]);
          else if (value.length === 4) ctx.uniform4f(loc, value[0], value[1], value[2], value[3]);
        }
      }
      ctx.drawArrays(ctx.TRIANGLES, 0, 3);
      ctx.bindVertexArray(null);
      hasDrawnThisFrame = true;
      return true;
    }

    function preset(name, uniforms = {}) {
      const src = SHADER_PRESETS[name];
      if (!src) throw new Error("Unknown shader preset: " + name);
      compile("__preset_" + name, src);
      const defaults = {
        u_time: 0,
        u_density: 0.9,
        u_spread: 0.55,
        u_center: [0.5, 0.5],
        u_lightPos: [0.72, 0.78],
        u_colorA: [0.03, 0.07, 0.10],
        u_colorB: [0.07, 0.15, 0.19],
        u_glowColor: [0.95, 0.72, 0.40],
        u_paperColor: [0.937, 0.925, 0.890],
        u_inkColor: [0.085, 0.098, 0.114],
        u_goldColor: [0.78, 0.60, 0.22],
      };
      return draw("__preset_" + name, Object.assign(defaults, uniforms));
    }

    function clear() {
      hasDrawnThisFrame = false;
      if (!gl) return;
      gl.viewport(0, 0, glCanvas.width, glCanvas.height);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    }

    return {
      get gl() { return ensureGl(); },
      get hasContext() { return gl !== null; },
      get active() { return hasDrawnThisFrame || gl !== null; },
      markActive() { hasDrawnThisFrame = true; },
      presets: Object.keys(SHADER_PRESETS),
      compile,
      draw,
      preset,
      clear,
    };
  }

  // ---------- Visual Craft Primitives (Materials, Optics, Ink, Typography, 2.5D) ----------
  const fx = {
    paperTexture(ctx, width, height, { alpha = 0.45, tint = null } = {}) {
      ctx.save();
      if (tint) {
        ctx.fillStyle = tint;
        ctx.fillRect(0, 0, width, height);
      }
      ctx.globalAlpha = alpha;
      const pat = ctx.createPattern(getPaperTile(), "repeat");
      if (pat) {
        ctx.fillStyle = pat;
        ctx.fillRect(0, 0, width, height);
      }
      ctx.restore();
    },

    glassPanel(ctx, x, y, w, h, r = 24, {
      fillTop = "rgba(255,255,255,0.11)",
      fillBottom = "rgba(10,18,26,0.42)",
      rimColor = "rgba(255,255,255,0.28)",
      shadowBlur = 34,
      shadowColor = "rgba(0,0,0,0.45)",
      innerGlow = "rgba(255,255,255,0.06)",
    } = {}) {
      ctx.save();
      ctx.shadowColor = shadowColor;
      ctx.shadowBlur = shadowBlur;
      ctx.shadowOffsetY = 14;
      const g = ctx.createLinearGradient(x, y, x, y + h);
      g.addColorStop(0, fillTop);
      g.addColorStop(1, fillBottom);
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, r);
      ctx.fill();
      ctx.restore();

      // Fresnel top bevel specular highlight
      ctx.save();
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, r);
      ctx.clip();
      const spec = ctx.createLinearGradient(x, y, x + w * 0.4, y + h * 0.45);
      spec.addColorStop(0, innerGlow);
      spec.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = spec;
      ctx.fillRect(x, y, w, h);
      ctx.restore();

      ctx.save();
      const rim = ctx.createLinearGradient(x, y, x, y + h);
      rim.addColorStop(0, rimColor);
      rim.addColorStop(0.5, "rgba(255,255,255,0.08)");
      rim.addColorStop(1, "rgba(255,255,255,0.16)");
      ctx.strokeStyle = rim;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.roundRect(x + 0.75, y + 0.75, w - 1.5, h - 1.5, Math.max(0, r - 0.75));
      ctx.stroke();
      ctx.restore();
    },

    droplet(ctx, x, y, rx, ry = rx, { tint = "#9CE6DF", warm = "#FFE8B8", alpha = 1.0 } = {}) {
      if (rx <= 0.4 || ry <= 0.4 || alpha <= 0.01) return;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(x, y);
      // Soft contact shadow under droplet
      ctx.save();
      ctx.scale(rx * 1.12, ry * 1.08);
      const sh = ctx.createRadialGradient(0.22, 0.34, 0.1, 0.22, 0.34, 1.05);
      sh.addColorStop(0, "rgba(2, 10, 16, 0.56)");
      sh.addColorStop(1, "rgba(2, 10, 16, 0)");
      ctx.fillStyle = sh;
      ctx.beginPath();
      ctx.arc(0.22, 0.34, 1.05, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      // Refractive body with backlit internal caustic crescent
      ctx.save();
      ctx.scale(rx, ry);
      const body = ctx.createRadialGradient(-0.34, -0.38, 0.08, 0.05, 0.08, 1.08);
      body.addColorStop(0, "rgba(246, 255, 253, 0.94)");
      body.addColorStop(0.28, tint);
      body.addColorStop(0.72, "rgba(24, 68, 82, 0.88)");
      body.addColorStop(1, "rgba(7, 24, 34, 0.96)");
      ctx.fillStyle = body;
      ctx.beginPath();
      ctx.arc(0, 0, 1, 0, Math.PI * 2);
      ctx.fill();

      // Bottom-right internal focused caustic glow
      const caustic = ctx.createRadialGradient(0.32, 0.38, 0.02, 0.32, 0.38, 0.62);
      caustic.addColorStop(0, warm);
      caustic.addColorStop(0.45, "rgba(180, 245, 236, 0.42)");
      caustic.addColorStop(1, "rgba(180, 245, 236, 0)");
      ctx.globalCompositeOperation = "lighter";
      ctx.fillStyle = caustic;
      ctx.beginPath();
      ctx.arc(0, 0, 0.96, 0, Math.PI * 2);
      ctx.fill();

      // Primary + secondary specular catchlights
      ctx.fillStyle = "rgba(255, 255, 255, 0.96)";
      ctx.beginPath();
      ctx.ellipse(-0.36, -0.40, 0.22, 0.13, -0.55, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "rgba(255, 255, 255, 0.55)";
      ctx.beginPath();
      ctx.arc(-0.14, -0.56, 0.07, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      ctx.restore();
    },

    lightBeam(ctx, x0, y0, x1, y1, {
      color = "#F4BA64",
      coreColor = "#FFF9EC",
      width = 3.2,
      glow = 18,
      progress = 1.0,
      alpha = 1.0,
      pulse = null,
    } = {}) {
      const p = clamp(progress, 0, 1);
      if (p <= 0.001 || alpha <= 0.001) return;
      const ex = lerp(x0, x1, p);
      const ey = lerp(y0, y1, p);
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.lineCap = "round";
      ctx.globalCompositeOperation = "lighter";

      // Soft outer optical bloom halo
      ctx.strokeStyle = color;
      ctx.shadowColor = color;
      ctx.shadowBlur = glow;
      ctx.lineWidth = width * 2.4;
      ctx.globalAlpha = alpha * 0.32;
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.lineTo(ex, ey);
      ctx.stroke();

      // Main chromatic beam
      ctx.shadowBlur = glow * 0.5;
      ctx.lineWidth = width;
      ctx.globalAlpha = alpha * 0.88;
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.lineTo(ex, ey);
      ctx.stroke();

      // Incandescent core filament
      ctx.shadowBlur = 0;
      ctx.strokeStyle = coreColor;
      ctx.lineWidth = Math.max(1.0, width * 0.42);
      ctx.globalAlpha = alpha * 0.94;
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.lineTo(ex, ey);
      ctx.stroke();

      // Optional travelling photon packet
      if (typeof pulse === "number") {
        const u = ((pulse % 1) + 1) % 1;
        if (u <= p) {
          const px = lerp(x0, x1, u);
          const py = lerp(y0, y1, u);
          const g = ctx.createRadialGradient(px, py, 0, px, py, width * 5.2);
          g.addColorStop(0, coreColor);
          g.addColorStop(0.35, color);
          g.addColorStop(1, "rgba(0,0,0,0)");
          ctx.fillStyle = g;
          ctx.globalAlpha = alpha * 0.9;
          ctx.beginPath();
          ctx.arc(px, py, width * 5.2, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();
    },

    inkStroke(ctx, points, {
      color = "#15181C",
      goldAccent = null,
      maxWidth = 36,
      bristles = 9,
      dryness = 0.42,
      progress = 1.0,
      seed = 1,
    } = {}) {
      if (!points || points.length < 2) return;
      const limit = Math.max(2, Math.floor(points.length * clamp(progress, 0, 1)));
      ctx.save();
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      for (let b = 0; b < bristles; b++) {
        const frac = bristles > 1 ? b / (bristles - 1) - 0.5 : 0;
        const offsetScale = frac * maxWidth * 0.82;
        const isGold = goldAccent && b === bristles - 1;
        ctx.strokeStyle = isGold ? goldAccent : color;
        ctx.globalAlpha = isGold ? 0.65 : clamp(0.92 - Math.abs(frac) * dryness * 1.15, 0.16, 0.95);
        for (let i = 1; i < limit; i++) {
          const u = i / (points.length - 1);
          const taper = Math.sin(clamp(u, 0.02, 0.98) * Math.PI);
          // Dry-brush flying-white (飞白) bristle gaps near outer edges & tail
          if (Math.abs(frac) > 0.25 && hash1(i * 13.7 + b * 41.3 + seed) < dryness * u * 0.65) continue;
          const [x0, y0] = points[i - 1];
          const [x1, y1] = points[i];
          const dx = x1 - x0;
          const dy = y1 - y0;
          const len = Math.hypot(dx, dy) || 1;
          const nx = -dy / len;
          const ny = dx / len;
          const off = offsetScale * (0.35 + 0.65 * taper);
          ctx.lineWidth = Math.max(0.8, (maxWidth / bristles) * (0.55 + 1.15 * taper));
          ctx.beginPath();
          ctx.moveTo(x0 + nx * off, y0 + ny * off);
          ctx.lineTo(x1 + nx * off, y1 + ny * off);
          ctx.stroke();
        }
      }
      ctx.restore();
    },

    depthImage(ctx, img, x, y, w, h, {
      zoom = 1.0,
      panX = 0,
      panY = 0,
      blur = 0,
      alpha = 1.0,
      radius = 0,
      grade = null,
    } = {}) {
      if (!img || !img.naturalWidth) return;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      if (radius > 0) ctx.roundRect(x, y, w, h, radius);
      else ctx.rect(x, y, w, h);
      ctx.clip();
      if (blur > 0.2) ctx.filter = `blur(${blur.toFixed(1)}px)`;
      const imgAspect = img.naturalWidth / img.naturalHeight;
      const boxAspect = w / h;
      let drawW = w * zoom;
      let drawH = h * zoom;
      if (imgAspect > boxAspect) drawW = drawH * imgAspect;
      else drawH = drawW / imgAspect;
      const dx = x + (w - drawW) * 0.5 + panX;
      const dy = y + (h - drawH) * 0.5 + panY;
      ctx.drawImage(img, dx, dy, drawW, drawH);
      ctx.filter = "none";
      if (grade) {
        ctx.fillStyle = grade;
        ctx.fillRect(x, y, w, h);
      }
      ctx.restore();
    },

    camera(ctx, width, height, {
      focusX = width * 0.5,
      focusY = height * 0.5,
      zoom = 1.0,
      rotate = 0,
      swayT = null,
      swayAmp = 4.0,
    } = {}, drawFn) {
      ctx.save();
      let ox = 0;
      let oy = 0;
      let rot = rotate;
      if (typeof swayT === "number") {
        ox = Math.sin(swayT * 0.9) * swayAmp;
        oy = Math.cos(swayT * 0.65) * swayAmp * 0.65;
        rot += Math.sin(swayT * 0.45) * 0.0022;
      }
      ctx.translate(width * 0.5 + ox, height * 0.5 + oy);
      if (Math.abs(rot) > 1e-5) ctx.rotate(rot);
      ctx.scale(zoom, zoom);
      ctx.translate(-focusX, -focusY);
      drawFn();
      ctx.restore();
    },
  };

  // ---------- Magazine-Grade Typography & Leader Callouts ----------
  const type = {
    headline(ctx, {
      eyebrow = "",
      title = "",
      subtitle = "",
      x = 96,
      y = 110,
      align = "left",
      titleSize = 62,
      eyebrowSize = 18,
      subtitleSize = 24,
      color = "#F4F1E8",
      accent = "#F2B866",
      muted = "rgba(244,241,232,0.72)",
      fontStyle = "serif",
      reveal = 1.0,
      ruleWidth = 56,
    } = {}) {
      const r = easeOutCubic(clamp(reveal, 0, 1));
      if (r <= 0.01) return;
      ctx.save();
      ctx.globalAlpha = r;
      ctx.textAlign = align;
      ctx.textBaseline = "top";
      let cy = y + (1 - r) * 18;

      if (eyebrow) {
        ctx.font = `600 ${eyebrowSize}px ${FONTS.mono}`;
        ctx.fillStyle = accent;
        ctx.fillText(eyebrow.toUpperCase(), x, cy);
        cy += eyebrowSize + 14;
      }
      if (title) {
        const fam = FONTS[fontStyle] || FONTS.serif;
        ctx.font = `700 ${titleSize}px ${fam}`;
        ctx.fillStyle = color;
        const lines = String(title).split("\n");
        for (const line of lines) {
          ctx.fillText(line, x, cy);
          cy += titleSize * 1.28;
        }
      }
      if (ruleWidth > 0) {
        const rw = ruleWidth * r;
        const rx = align === "center" ? x - rw * 0.5 : align === "right" ? x - rw : x;
        ctx.fillStyle = accent;
        ctx.fillRect(rx, cy + 10, rw, 2.5);
        cy += 28;
      }
      if (subtitle) {
        ctx.font = `400 ${subtitleSize}px ${FONTS.sans}`;
        ctx.fillStyle = muted;
        ctx.fillText(subtitle, x, cy);
      }
      ctx.restore();
    },

    callout(ctx, {
      targetX,
      targetY,
      labelX,
      labelY,
      label = "",
      value = "",
      accent = "#F2B866",
      color = "#F4F1E8",
      align = "left",
      reveal = 1.0,
    } = {}) {
      const r = easeOutCubic(clamp(reveal, 0, 1));
      if (r <= 0.01) return;
      ctx.save();
      ctx.globalAlpha = r;
      const midX = lerp(targetX, labelX, 0.52);
      const ex = lerp(targetX, labelX, r);
      const ey = lerp(targetY, labelY, r);

      // Anchor dot with soft optical halo
      ctx.fillStyle = accent;
      ctx.shadowColor = accent;
      ctx.shadowBlur = 12;
      ctx.beginPath();
      ctx.arc(targetX, targetY, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;

      // Crisp architectural hairline leader
      ctx.strokeStyle = accent;
      ctx.globalAlpha = r * 0.8;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(targetX, targetY);
      ctx.lineTo(midX, ey);
      ctx.lineTo(ex, ey);
      ctx.stroke();

      ctx.globalAlpha = r;
      ctx.textAlign = align;
      ctx.textBaseline = "bottom";
      const padX = align === "right" ? -10 : 10;
      if (label) {
        ctx.font = `600 22px ${FONTS.sans}`;
        ctx.fillStyle = color;
        ctx.fillText(label, labelX + padX, labelY - 4);
      }
      if (value) {
        ctx.textBaseline = "top";
        ctx.font = `600 18px ${FONTS.mono}`;
        ctx.fillStyle = accent;
        ctx.fillText(value, labelX + padX, labelY + 5);
      }
      ctx.restore();
    },
  };

  // ---------- Scene Transitions ----------
  const transition = {
    curtain(ctx, w, h, t, { inSpan = 0.08, outSpan = 0.08, color = "#05080B" } = {}) {
      let a = 0;
      if (inSpan > 0 && t < inSpan) a = 1 - easeOutCubic(t / inSpan);
      else if (outSpan > 0 && t > 1 - outSpan) a = easeInOutCubic((t - (1 - outSpan)) / outSpan);
      if (a <= 0.005) return;
      ctx.save();
      ctx.globalAlpha = a;
      ctx.fillStyle = color;
      ctx.fillRect(0, 0, w, h);
      ctx.restore();
    },
  };

  // ---------- Unified Cinema Look-Dev Post-FX Compositor ----------
  let _bloomBuf = null;
  let _bloomCtx = null;

  function applyPostFx(postCtx, sources, width, height, postFx, frameSeed = 0) {
    postCtx.reset();
    if (!postFx || postFx.enabled === false) return false;
    if (!sources || !sources.length) return false;

    // 0. Composite live layers (WebGL2 + 2D) onto the post-processing buffer first
    for (const src of sources) {
      if (src && src.width > 0 && src.height > 0) {
        postCtx.drawImage(src, 0, 0, width, height);
      }
    }

    // 1. Optional procedural paper fiber texture (multiply preserves crisp dark ink without milky veil)
    const paperAmt = Number(postFx.paperTexture || 0);
    if (paperAmt > 0.005) {
      postCtx.save();
      postCtx.globalCompositeOperation = "multiply";
      postCtx.globalAlpha = clamp(paperAmt, 0, 0.72);
      const pat = postCtx.createPattern(getPaperTile(), "repeat");
      if (pat) {
        postCtx.fillStyle = pat;
        postCtx.fillRect(0, 0, width, height);
      }
      postCtx.restore();
    }

    // 2. Optical Bloom (thresholded 1/4-res specular glow so only highlights bloom cleanly)
    const bloomAmt = Number(postFx.bloom || 0);
    if (bloomAmt > 0.005) {
      const bw = Math.max(160, Math.round(width / 4));
      const bh = Math.max(90, Math.round(height / 4));
      if (!_bloomBuf || _bloomBuf.width !== bw || _bloomBuf.height !== bh) {
        _bloomBuf = document.createElement("canvas");
        _bloomBuf.width = bw;
        _bloomBuf.height = bh;
        _bloomCtx = _bloomBuf.getContext("2d", { willReadFrequently: true });
      }
      _bloomCtx.reset();
      _bloomCtx.filter = "none";
      _bloomCtx.drawImage(postCtx.canvas, 0, 0, bw, bh);

      const thresh = clamp(Number(postFx.bloomThreshold ?? 185), 60, 250);
      const img = _bloomCtx.getImageData(0, 0, bw, bh);
      const d = img.data;
      const denom = Math.max(1, 255 - thresh);
      for (let i = 0; i < d.length; i += 4) {
        const lum = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
        if (lum <= thresh) {
          d[i] = 0;
          d[i + 1] = 0;
          d[i + 2] = 0;
          d[i + 3] = 0;
        } else {
          const k = Math.pow((lum - thresh) / denom, 1.35);
          d[i] = Math.round(d[i] * k);
          d[i + 1] = Math.round(d[i + 1] * k);
          d[i + 2] = Math.round(d[i + 2] * k);
          d[i + 3] = Math.round(255 * k);
        }
      }
      _bloomCtx.putImageData(img, 0, 0);

      postCtx.save();
      postCtx.globalCompositeOperation = "screen";
      postCtx.globalAlpha = clamp(bloomAmt, 0, 0.85);
      postCtx.filter = `blur(${Math.max(10, Math.round(width * 0.011))}px)`;
      postCtx.drawImage(_bloomBuf, 0, 0, width, height);
      postCtx.filter = "none";
      postCtx.restore();
    }

    // 3. Soft Cinema Vignette (lens optical falloff)
    const vigAmt = Number(postFx.vignette || 0);
    if (vigAmt > 0.005) {
      postCtx.save();
      const cx = width * 0.5;
      const cy = height * 0.5;
      const r0 = Math.min(width, height) * 0.38;
      const r1 = Math.hypot(cx, cy) * 1.06;
      const vg = postCtx.createRadialGradient(cx, cy, r0, cx, cy, r1);
      vg.addColorStop(0, "rgba(0,0,0,0)");
      vg.addColorStop(0.68, `rgba(0,0,0,${(vigAmt * 0.24).toFixed(3)})`);
      vg.addColorStop(1, `rgba(0,0,0,${clamp(vigAmt, 0, 0.85).toFixed(3)})`);
      postCtx.fillStyle = vg;
      postCtx.fillRect(0, 0, width, height);
      postCtx.restore();
    }

    // 4. Deterministic Cinema Film Grain (soft-light over real composited pixels — kills plastic banding)
    const grainAmt = Number(postFx.grain || 0);
    if (grainAmt > 0.002) {
      const tile = getGrainTile();
      const ox = Math.floor(hash1(frameSeed * 19.31 + 1.7) * tile.width);
      const oy = Math.floor(hash1(frameSeed * 43.17 + 9.3) * tile.height);
      postCtx.save();
      postCtx.globalAlpha = clamp(grainAmt * 2.2, 0, 0.24);
      postCtx.globalCompositeOperation = "soft-light";
      const pat = postCtx.createPattern(tile, "repeat");
      if (pat) {
        postCtx.translate(-ox, -oy);
        postCtx.fillStyle = pat;
        postCtx.fillRect(ox, oy, width + tile.width, height + tile.height);
      }
      postCtx.restore();
    }
    return true;
  }

  window.AMVCraft = {
    version: "1.0.0",
    math: { clamp, lerp, smoothstep, easeOutCubic, easeInOutCubic, spring, hash1, subProgress },
    fonts: FONTS,
    looks: LOOKS,
    resolveLook,
    createShaderController,
    fx,
    type,
    transition,
    applyPostFx,
  };
})();
