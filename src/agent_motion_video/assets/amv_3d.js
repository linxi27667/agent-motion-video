// AMV3D — independent helpers, no renderer or global scene is created on import.
(() => {
  "use strict";
  const { sin, cos, PI, min, max, sqrt, exp } = Math,
    TAU = 2 * PI;
  const add = (a, b) => a.map((x, i) => x + b[i]),
    sub = (a, b) => a.map((x, i) => x - b[i]);
  const mul = (a, k) => a.map((x) => x * k),
    unit = (a) => mul(a, 1 / (Math.hypot(...a) || 1));
  const cross = ([a, b, c], [x, y, z]) => [b * z - c * y, c * x - a * z, a * y - b * x];
  const lerp = (a, b, t) => a + (b - a) * t,
    mix = (a, b, t) => a.map((x, i) => lerp(x, b[i], t));
  const clamp = (x) => max(0, min(1, x)),
    smooth = (x) => clamp(x) ** 2 * (3 - 2 * clamp(x));
  const random = (seed) => () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
  const colors = new Map();
  function rgb(c) {
    if (Array.isArray(c)) return c;
    if (!colors.has(c))
      colors.set(
        c,
        [(c >> 16) & 255, (c >> 8) & 255, c & 255].map((v) => v / 255),
      );
    return colors.get(c);
  }
  // Render-order-independent motion. Springs use seconds and radians per second.
  function spring(t, frequency = 10, damping = 0.7) {
    if (t <= 0) return 0;
    const x = frequency * t,
      d = damping,
      k = Math.sqrt(Math.abs(1 - d * d));
    if (k < 1e-5) return 1 - (1 + x) * exp(-x);
    if (d > 1) return 1 - ((d + k) * exp((k - d) * x) - (d - k) * exp((-k - d) * x)) / (2 * k);
    return 1 - exp(-d * x) * (cos(x * k) + (d / k) * sin(x * k));
  }
  function follow(track, t, response = 0.18, count = 10) {
    if (!response) return track(t);
    let sum = 0,
      result = null;
    for (let j = 0; j < count; j++) {
      const x = (5 * j) / count,
        w = exp(-x);
      const term = mul(track(t - response * x), w);
      result = result ? add(result, term) : term;
      sum += w;
    }
    return mul(result, 1 / sum);
  }
  // A chain of fixed-length links following a delayed target path.
  function chain(path, t, links, length, delay) {
    const points = [path(t)];
    // Measure each tangent on the sampled path, independently of link spacing.
    // Comparing the next sample to an already extended link can reverse a slow chain.
    let previous = points[0],
      direction = [-1, 0, 0];
    for (let i = 1; i <= links; i++) {
      const sample = path(t - i * delay),
        delta = sub(sample, previous);
      if (Math.hypot(...delta) > 1e-7) direction = unit(delta);
      points.push(add(points[i - 1], mul(direction, length)));
      previous = sample;
    }
    return points;
  }
  function spline(points, t) {
    const s = clamp(t) * (points.length - 1),
      i = Math.floor(s),
      x = s - i;
    const get = (k) => points[min(points.length - 1, max(0, k))],
      a = get(i - 1),
      b = get(i),
      c = get(i + 1),
      d = get(i + 2);
    return b.map(
      (v, j) =>
        v +
        0.5 *
          x *
          (c[j] - a[j] + x * (2 * a[j] - 5 * v + 4 * c[j] - d[j] + x * (3 * (v - c[j]) + d[j] - a[j]))),
    );
  }
  function camera(
    eye,
    target,
    { mm = 38, gate = 24, roll = 0, focus = Math.hypot(...sub(target, eye)), aperture = 0 } = {},
  ) {
    const front = unit(sub(target, eye));
    if (!Math.hypot(...front)) throw Error("Camera target must differ from eye");
    const x = unit(cross(front, Math.abs(front[1]) > 0.999 ? [0, 0, 1] : [0, 1, 0])),
      y = cross(x, front);
    const right = add(mul(x, cos(roll)), mul(y, sin(roll)));
    return { eye, front, right, up: cross(right, front), focal: (2 * mm) / gate, focus, aperture };
  }
  const materials = {
    paint: [0.39, 0.18, 0],
    steel: [0.27, 0.86, 0],
    rubber: [0.78, 0.02, 0],
    glass: [0.105, 0.24, 0],
    skin: [0.34, 0, 0],
    stone: [0.86, 0.03, 0],
    brass: [0.22, 0.78, 0],
    ceramic: [0.43, 0.02, 0],
    light: [0.24, 0, 1.8],
  };
  // Vertex layout: local XYZ, unit normal, RGB, UV, roughness/metallic/emission, custom id.
  class Mesh {
    constructor() {
      this.vertices = [];
      this.indices = [];
    }
    vertex(p, n, color, uv = [0, 0], material = "paint", id = 0) {
      const m = typeof material === "string" ? materials[material] : material;
      if (!m) throw Error("Unknown material: " + material);
      this.vertices.push(...p, ...n, ...rgb(color), ...uv, ...m, id);
    }
    grid(U, V, fn, color, m, id = 0, flip = false) {
      const start = this.vertices.length / 15;
      for (let j = 0; j <= V; j++)
        for (let i = 0; i <= U; i++) {
          const u = i / U,
            v = j / V,
            d = 0.0003;
          const du = sub(fn(min(1, u + d), v), fn(max(0, u - d), v));
          const dv = sub(fn(u, min(1, v + d)), fn(u, max(0, v - d)));
          const n = unit(flip ? cross(dv, du) : cross(du, dv));
          this.vertex(fn(u, v), n, color, [u, v], m, id);
          if (i && j) {
            const b = start + j * (U + 1) + i;
            if (flip) this.indices.push(b, b - U - 1, b - U - 2, b - U - 2, b - 1, b);
            else this.indices.push(b - U - 2, b - U - 1, b, b, b - 1, b - U - 2);
          }
        }
      return this;
    }
    sphere(center, r, c, m, id = 0, n = 28) {
      const radii = typeof r === "number" ? [r, r, r] : r;
      return this.grid(
        n,
        Math.ceil(n / 2),
        (u, v) => {
          const a = u * TAU,
            b = (v - 0.5) * (PI - 0.0002);
          return add(center, [radii[0] * cos(b) * cos(a), radii[1] * sin(b), radii[2] * cos(b) * sin(a)]);
        },
        c,
        m,
        id,
        true,
      );
    }
    tube(points, r, c, m, id = 0, N = 12) {
      let h = null,
        start = this.vertices.length / 15;
      const radius = (i) => (typeof r === "number" ? r : r[i]);
      for (let j = 0; j < points.length; j++) {
        const a = max(0, j - 1),
          b = min(points.length - 1, j + 1),
          d = sub(points[b], points[a]),
          t = unit(d);
        if (!h) h = Math.abs(t[1]) > 0.9 ? [0, 0, 1] : [0, 1, 0];
        const side = unit(cross(t, h));
        h = cross(side, t);
        const slope = (radius(b) - radius(a)) / max(0.00001, Math.hypot(...d));
        for (let i = 0; i <= N; i++) {
          const n = add(mul(h, cos((TAU * i) / N)), mul(side, sin((TAU * i) / N)));
          this.vertex(
            add(points[j], mul(n, radius(j))),
            unit(sub(n, mul(t, slope))),
            c,
            [i / N, j / (points.length - 1)],
            m,
            id,
          );
          if (j && i) {
            const k = start + j * (N + 1) + i;
            this.indices.push(k - N - 2, k - N - 1, k, k, k - 1, k - N - 2);
          }
        }
      }
      return this;
    }
    ring(o, axis, r, w, c, m, id = 0, n = 48) {
      const t = unit(axis),
        b = unit(cross(t, Math.abs(t[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0])),
        a = cross(b, t);
      return this.grid(
        n,
        10,
        (u, v) =>
          add(
            o,
            add(
              mul(add(mul(a, cos(u * TAU)), mul(b, sin(u * TAU))), r + w * cos(v * TAU)),
              mul(t, w * sin(v * TAU)),
            ),
          ),
        c,
        m,
        id,
      );
    }
    // Flat 1x1 planar quad from origin p0 spanning edge vectors u and v.
    quad(p0, u, v, color, material = "paint", id = 0, flip = false) {
      return this.grid(
        1,
        1,
        (a, b) => [
          p0[0] + u[0] * a + v[0] * b,
          p0[1] + u[1] * a + v[1] * b,
          p0[2] + u[2] * a + v[2] * b,
        ],
        color,
        material,
        id,
        flip,
      );
    }
    // Axis-aligned 6-face box centered at `center` with scalar or [sx, sy, sz] size.
    box(center, size, color, material = "paint", id = 0) {
      const [sx, sy, sz] = typeof size === "number" ? [size, size, size] : size;
      const hx = sx / 2,
        hy = sy / 2,
        hz = sz / 2;
      const [cx, cy, cz] = center;
      const x0 = cx - hx,
        y0 = cy - hy,
        z0 = cz - hz;
      // +Y top, -Y bottom, +Z front, -Z back, +X right, -X left (outward normals)
      this.quad([x0, y0 + sy, z0], [0, 0, sz], [sx, 0, 0], color, material, id);
      this.quad([x0, y0, z0], [sx, 0, 0], [0, 0, sz], color, material, id);
      this.quad([x0, y0, z0 + sz], [sx, 0, 0], [0, sy, 0], color, material, id);
      this.quad([x0, y0, z0], [0, sy, 0], [sx, 0, 0], color, material, id);
      this.quad([x0 + sx, y0, z0], [0, sy, 0], [0, 0, sz], color, material, id);
      this.quad([x0, y0, z0], [0, 0, sz], [0, sy, 0], color, material, id);
      return this;
    }
    // Flat circular disc centered at `center`, perpendicular to `axis`.
    disc(center, radius, color, material = "paint", id = 0, { axis = [0, 1, 0], segments = 16 } = {}) {
      const n = unit(axis);
      const ref = Math.abs(n[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0];
      const u = unit(cross(ref, n));
      const v = cross(n, u);
      const segs = Math.max(3, Math.round(segments));
      const base = this.vertices.length / 15;
      this.vertex(center, n, color, [0.5, 0.5], material, id);
      for (let i = 0; i <= segs; i++) {
        const a = (i / segs) * TAU;
        const ca = cos(a),
          sa = sin(a);
        const p = add(center, add(mul(u, ca * radius), mul(v, sa * radius)));
        this.vertex(p, n, color, [0.5 + 0.5 * ca, 0.5 + 0.5 * sa], material, id);
      }
      for (let i = 0; i < segs; i++) this.indices.push(base, base + 1 + i, base + 2 + i);
      return this;
    }
    // Static Wavefront OBJ positions, optional UV/normals/MTL material map, polygon fans, relative indices.
    obj(text, { material = "paint", color = 0xcccccc, materials = null, id = 0, scale = 1, offset = [0, 0, 0] } = {}) {
      const pos = [],
        uv = [],
        norm = [];
      let curColor = color;
      let curMat = material;
      const read = (list, key) => {
        if (!key) return null;
        const index = Number(key);
        const value = list[index < 0 ? list.length + index : index - 1];
        if (!value) throw Error("Invalid OBJ index: " + key);
        return value;
      };
      for (const line of text.split(/\r?\n/)) {
        const [type, ...parts] = line.split("#")[0].trim().split(/\s+/);
        if (type === "usemtl" && materials && parts[0]) {
          const entry = materials[parts[0]];
          if (entry) {
            if (entry.color !== undefined) curColor = entry.color;
            if (entry.material !== undefined) curMat = entry.material;
          }
          continue;
        }
        if (["v", "vt", "vn"].includes(type)) {
          const n = type === "vt" ? 2 : 3,
            coords = parts.slice(0, n).map(Number);
          if (coords.length !== n || !coords.every(Number.isFinite)) throw Error("Invalid OBJ coordinates");
          if (type === "v") pos.push(add(mul(coords, scale), offset));
          else (type === "vt" ? uv : norm).push(coords);
        }
        if (type !== "f") continue;
        if (parts.length < 3) throw Error("Invalid OBJ face");
        const face = parts.map((f) => {
          const [a, b, c] = f.split("/");
          if (!a) throw Error("Invalid OBJ position");
          return [read(pos, a), read(uv, b), read(norm, c)];
        });
        for (let i = 2; i < face.length; i++) {
          const tri = [face[0], face[i - 1], face[i]],
            k = this.vertices.length / 15;
          const n = unit(cross(sub(tri[1][0], tri[0][0]), sub(tri[2][0], tri[0][0])));
          for (const [p, st, sn] of tri) this.vertex(p, sn || n, curColor, st || [0, 0], curMat, id);
          this.indices.push(k, k + 1, k + 2);
        }
      }
      return this;
    }
    upload(gl) {
      const vao = gl.createVertexArray(),
        buffers = [gl.createBuffer(), gl.createBuffer()];
      gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, buffers[0]);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(this.vertices), gl.STATIC_DRAW);
      let offset = 0;
      [3, 3, 3, 2, 3, 1].forEach((n, i) => {
        gl.enableVertexAttribArray(i);
        gl.vertexAttribPointer(i, n, gl.FLOAT, false, 60, offset);
        offset += n * 4;
      });
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buffers[1]);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(this.indices), gl.STATIC_DRAW);
      const count = this.indices.length;
      gl.bindVertexArray(null);
      return {
        draw() {
          gl.bindVertexArray(vao);
          gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, 0);
          gl.bindVertexArray(null);
        },
        dispose() {
          gl.deleteVertexArray(vao);
          for (const b of buffers) gl.deleteBuffer(b);
        },
      };
    }
  }
  function program(gl, vertex, fragment) {
    const p = gl.createProgram();
    for (const [type, src] of [
      [gl.VERTEX_SHADER, vertex],
      [gl.FRAGMENT_SHADER, fragment],
    ]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, src);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
      gl.attachShader(p, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
    const uniforms = [];
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) {
      const u = gl.getActiveUniform(p, i);
      uniforms.push([gl.getUniformLocation(p, u.name), u.type, u.name]);
    }
    function use(values) {
      gl.useProgram(p);
      for (const [loc, type, key] of uniforms) {
        const x = values[key];
        if (x == null) continue;
        if (type === gl.FLOAT) gl.uniform1f(loc, x);
        else if (type === gl.FLOAT_VEC2) gl.uniform2fv(loc, x);
        else if (type === gl.FLOAT_VEC3) gl.uniform3fv(loc, x);
        else if (type === gl.FLOAT_VEC4) gl.uniform4fv(loc, x);
        else if (type === gl.FLOAT_MAT4) gl.uniformMatrix4fv(loc, false, x);
        else gl.uniform1i(loc, x);
      }
    }
    use.program = p;
    use.dispose = () => gl.deleteProgram(p);
    return use;
  }

  // Optional compact lighting pass. A caller can replace either shader or use just Mesh.upload.
  const standardVertex = `#version 300 es
precision highp float;
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec3 color;
layout(location=3) in vec2 uv;
layout(location=4) in vec3 material;
layout(location=5) in float id;
uniform vec3 eye,right,up,front,offset,rotation;
uniform float focal,aspect,scale;
out vec3 vNormal,vColor,vMaterial,vPosition;
out vec2 vUv;
mat2 turn(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
vec3 orient(vec3 v){
 v.yz=turn(rotation.x)*v.yz;
 v.zx=turn(rotation.y)*v.zx;
 v.xy=turn(rotation.z)*v.xy;
 return v;
}
void main(){
 vNormal=orient(normal);vMaterial=material;vColor=color;vUv=uv;
 vPosition=offset+orient(position)*scale;
 vec3 q=vPosition-eye;
 float z=dot(q,front);
 gl_Position=vec4(dot(q,right)*focal/aspect,dot(q,up)*focal,z*1.00008-.04,z);
}`;
  const standardFragment = `#version 300 es
precision highp float;
in vec3 vNormal,vColor,vMaterial,vPosition;
in vec2 vUv;
uniform vec3 eye,key,flux,sky,ground,haze;
uniform float density,exposure;
out vec4 frag;
void main(){
 vec3 n=normalize(vNormal),v=normalize(eye-vPosition);
 if(dot(v,n)<0.)n=-n;
 vec3 l=normalize(key),h=normalize(l+v);
 float nv=max(dot(n,v),.001),nl=max(dot(n,l),0.);
 float nh=clamp(dot(n,h),0.,1.),vh=clamp(dot(v,h),0.,1.);
 float rough=clamp(vMaterial.x,.06,1.),metal=clamp(vMaterial.y,0.,1.);
 float a2=pow(rough,4.);
 float d=a2/max(1.e-8,pow(nh*nh*(a2-1.)+1.,2.));
 float vis=.5/max(.00001,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
 vec3 base=vColor*vColor,f0=mix(vec3(.04),base,metal);
 vec3 f=f0+(1.-f0)*pow(1.-vh,5.);
 vec3 c=nl*flux*(base*(1.-metal)*(1.-f)+f*d*vis);
 vec3 diffuse=mix(ground,sky,.5+.5*n.y);
 vec3 r=reflect(-v,n);
 vec3 reflection=mix(ground,sky,smoothstep(-rough,.04+rough,r.y));
 c+=base*(diffuse*(1.-metal)+max(vMaterial.z,0.));
 c+=reflection*(f0+(1.-f0)*pow(1.-nv,5.))*(1.-.66*rough);
 c=mix(haze,c,exp(-density*length(eye-vPosition)))*exposure;
 frag=vec4(sqrt(clamp(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14),0.,1.)),1.);
}`;
  // Project a 3D world point to 2D canvas pixel coords matching `standardVertex`.
  function project(cam, point, width, height) {
    const q = sub(point, cam.eye);
    const z = q[0] * cam.front[0] + q[1] * cam.front[1] + q[2] * cam.front[2];
    const aspect = width / max(1, height);
    const rx = q[0] * cam.right[0] + q[1] * cam.right[1] + q[2] * cam.right[2];
    const uy = q[0] * cam.up[0] + q[1] * cam.up[1] + q[2] * cam.up[2];
    const invZ = z > 1e-5 ? 1 / z : 1 / 1e-5;
    const ndcX = ((rx * cam.focal) / aspect) * invZ;
    const ndcY = uy * cam.focal * invZ;
    return {
      x: (ndcX * 0.5 + 0.5) * width,
      y: (0.5 - ndcY * 0.5) * height,
      depth: z,
      visible: z > 0.04,
    };
  }

  function stage(canvas, models, { vertex = standardVertex, fragment = standardFragment, alpha = false } = {}) {
    const gl = canvas.getContext("webgl2", {
      alpha: Boolean(alpha),
      antialias: true,
      preserveDrawingBuffer: true,
    });
    if (!gl) throw Error("AMV3D.stage requires WebGL2");
    const bind = program(gl, vertex, fragment);
    const entries = Object.entries(models).map(([k, m]) => [k, m.upload(gl)]);
    function draw(view, actors = {}, lighting = {}) {
      const values = {
        key: [-0.46, 0.79, 0.55],
        flux: [1.6, 1.36, 1.12],
        sky: [0.32, 0.45, 0.61],
        ground: [0.08, 0.053, 0.043],
        haze: [0.1, 0.13, 0.19],
        density: 0.012,
        exposure: 1,
        aspect: canvas.width / canvas.height,
        ...view,
        ...lighting,
      };
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.enable(gl.DEPTH_TEST);
      const bg = lighting.background || [0.035, 0.052, 0.076];
      const bgAlpha = lighting.backgroundAlpha ?? (alpha ? 0 : 1);
      gl.clearColor(bg[0], bg[1], bg[2], bgAlpha);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      for (const [name, buffer] of entries) {
        const pose = actors[name];
        if (pose === false) continue;
        bind({ ...values, scale: 1, offset: [0, 0, 0], rotation: [0, 0, 0], ...pose });
        buffer.draw();
      }
    }
    draw.dispose = () => {
      bind.dispose();
      for (const [, buffer] of entries) buffer.dispose();
    };
    return draw;
  }

  window.AMV3D = {
    Mesh,
    program,
    stage,
    standardVertex,
    standardFragment,
    camera,
    project,
    spline,
    spring,
    chain,
    follow,
    materials,
    random,
    add,
    sub,
    mul,
    unit,
    cross,
    mix,
    lerp,
    smooth,
  };
})();
