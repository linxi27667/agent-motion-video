// All coordinates in metres. Local +X is forward, +Y is up, +Z is starboard.
(() => {
  const { Mesh, random, spline } = AMV3D;
  const { sin, cos, PI, sqrt, abs, max, pow } = Math,
    T = 2 * PI;
  function vessel() {
    const a = new Mesh(),
      gold = 0xf2a938,
      ivory = 0xe5dac4,
      dark = 0x1c2a33,
      steel = 0x78969c;
    const ring = (x, r, w, c, m = "steel") => a.ring([x, 0, 0], [1, 0, 0], r, w, c, m);

    a.sphere([-0.17, 0, 0], [1.27, 0.678, 0.68], gold, "paint", 1, 64);
    // Enclosed hemispherical pressure dome with double retaining collars.
    a.sphere([0.5, 0, 0], [0.61, 0.563, 0.563], 0x102c35, "glass", 2, 64);
    for (const [x, r, w, c] of [
      [0.516, 0.555, 0.052, dark],
      [0.573, 0.548, 0.026, steel],
      [0.591, 0.538, 0.014, ivory],
      [-0.32, 0.668, 0.018, dark],
      [-0.367, 0.668, 0.012, steel],
      [-0.87, 0.568, 0.03, dark],
      [-1.05, 0.483, 0.022, steel],
    ])
      ring(x, r, w, c);
    for (let i = 0; i < 24; i++) {
      const y = 0.565 * cos((i * T) / 24),
        z = 0.565 * sin((i * T) / 24);
      a.sphere([0.565, y, z], 0.015, 0xb3b1a3, "brass", 0, 8);
    }
    for (const s of [-1, 1]) {
      const z = 0.619 * s,
        bar = (path, r, c = steel, m = "steel") => a.tube(path, r, c, m);
      a.sphere([-0.375, -0.184, z], [0.813, 0.174, 0.176], ivory, "ceramic", 0, 36);
      for (const x of [-0.83, -0.28, 0.075]) {
        a.ring(
          [x, -0.184, z],
          [1, 0, 0],
          0.18 * sqrt(1 - ((x + 0.375) / 0.813) ** 2),
          0.014,
          dark,
          "rubber",
        );
      }
      bar(
        [
          [-1.11, -0.485, z * 0.85],
          [-1.014, -0.66, z * 0.85],
          [0.56, -0.66, z * 0.85],
          [0.772, -0.524, z * 0.85],
        ],
        0.034,
        dark,
      );
      for (const x of [-0.842, 0.324]) {
        bar(
          [
            [x, -0.33, z],
            [x, -0.66, z * 0.85],
          ],
          0.026,
        );
        bar(
          [
            [x, -0.35, z],
            [x - 0.18, -0.653, z * 0.85],
          ],
          0.014,
        );
      }
      bar(
        [
          [-1.11, 0.263, z * 0.58],
          [-0.92, 0.34, z * 0.83],
          [0.04, 0.34, z * 0.88],
          [0.24, 0.241, z * 0.83],
        ],
        0.023,
      );
      for (let j = 0; j < 4; j++)
        bar(
          [
            [-0.84 + j * 0.216, 0.335, z * 0.85],
            [-0.84 + j * 0.216, 0.238, z * 0.86],
          ],
          0.013,
        );
      a.sphere([-0.972, 0.084, z], [0.295, 0.188, 0.188], dark, "steel");
      a.ring([-1.189, 0.084, z], [1, 0, 0], 0.151, 0.046, steel, "steel");
      a.ring([-1.218, 0.084, z], [1, 0, 0], 0.132, 0.009, 0x8cffff, "light");
      a.sphere([-1.229, 0.084, z], 0.067, 0x161c1e, "rubber");
      for (let j = 0; j < 5; j++) {
        const q = (T * j) / 5;
        a.tube(
          [
            [-1.234, 0.084, z],
            [-1.256, 0.084 + 0.122 * cos(q), z + 0.122 * sin(q)],
          ],
          0.021,
          steel,
          "steel",
          4,
        );
      }
      const lamp = [0.776, -0.242, 0.452 * s];
      a.tube([[0.4, -0.231, 0.423 * s], lamp], 0.12, dark, "rubber");
      a.ring(lamp, [1, 0, 0], 0.102, 0.026, steel, "steel");
      a.sphere(lamp, [0.034, 0.092, 0.092], 0xdffaff, [0.1, 0.35, 6]);
      for (let i = 0; i < 2; i++)
        a.sphere([0.147 - i * 0.13, 0.078, 0.65 * s], 0.026, i ? 0xf99a29 : 0x7de4ff, "light");
      for (let j = 0; j < 9; j++) {
        const x = -0.759 + 0.041 * j,
          rr = 0.691 * sqrt(1 - ((x + 0.17) / 1.27) ** 2);
        a.tube(
          [
            [x, 0.025, rr * s],
            [x, 0.167, (rr - 0.02) * s],
          ],
          0.012,
          dark,
          "rubber",
        );
      }
    }
    a.sphere([-0.186, 0.626, 0], [0.421, 0.147, 0.299], gold, "paint");
    a.ring([-0.186, 0.727, 0], [0, 1, 0], 0.192, 0.022, dark, "rubber");
    a.tube(
      [
        [-0.512, 0.59, 0],
        [-0.53, 0.99, 0],
      ],
      0.022,
      steel,
      "steel",
    );
    a.sphere([-0.534, 0.99, 0], 0.052, 0xff481b, "light", 5);
    a.tube(
      [
        [0.066, 0.619, 0],
        [0.18, 0.833, 0],
      ],
      0.053,
      dark,
      "rubber",
    );
    a.sphere([0.18, 0.83, 0], [0.149, 0.081, 0.1], ivory, "paint");
    return a;
  }
  // Cubic cross sections through the peduncle, rib cage, skull and rostrum.
  function leviathan() {
    const a = new Mesh(),
      r = random(682),
      skin = 0x365366,
      belly = 0x87a0a0;
    const profile = [
      [-9, 0.03, 0.024, 0.06],
      [-8.5, 0.19, 0.21, 0],
      [-7, 0.32, 0.41, -0.115],
      [-5.3, 0.63, 0.76, -0.085],
      [-3.4, 1.19, 1.16, 0.006],
      [-1, 1.65, 1.56, 0.13],
      [1.2, 1.913, 1.85, 0.14],
      [2.55, 1.81, 1.86, 0.165],
      [3.811, 1.5, 1.65, 0.216],
      [4.85, 1.06, 1.29, 0.232],
      [5.56, 0.52, 0.749, 0.29],
      [5.81, 0.01, 0.01, 0.3],
    ];
    function surface(u, v) {
      const [x, h, w, y] = spline(profile, u),
        angle = T * v;
      const fold = 1 + 0.012 * sin(13 * angle + x * 0.28) + 0.006 * sin(27 * angle + sin(x));
      return [x, y + cos(angle) * h * fold, sin(angle) * w * fold];
    }
    a.grid(176, 112, surface, skin, "skin", 10, true);
    for (let s of [-1, 1]) {
      function side(t, angle, f = 1) {
        let [x, y, z] = surface(t, angle / T);
        return [x, y * f, z * f * s];
      }
      function curve(fn, n = 54) {
        return Array.from({ length: n + 1 }, (_, i) => fn(i / n));
      }
      // Sweeping lip, tapering throat folds and a curved eyelid.
      a.tube(
        curve((u) => side(0.609 + 0.376 * u, 1.875 + 0.159 * sin(u * PI) - 0.319 * u, 1.007)),
        curve((t) => 0.046 * sin(PI * t) ** 0.4),
        0x08181f,
        "skin",
        11,
      );
      a.tube(
        curve((u) => side(0.63 + 0.353 * u, 1.954 + 0.146 * sin(u * PI) - 0.329 * u, 1.012)),
        curve((t) => 0.042 * sin(PI * t) ** 0.4),
        belly,
        "skin",
        10,
      );
      for (let j = 0; j < 16; j++) {
        const angle = 2.154 + 0.061 * j;
        a.tube(
          curve((u) => side(0.38 + 0.55 * u, angle + 0.129 * sin(u * PI) - 0.083 * u, 1.006)),
          0.019,
          0x708991,
          "skin",
          10,
          7,
        );
      }
      const eye = side(0.67, 1.576, 1.012);
      const [x, y, z] = eye;
      a.sphere(eye, [0.337, 0.214, 0.128], 0x07161a, "glass", 11, 36);
      a.sphere([x + 0.018, y, z + 0.103 * s], [0.139, 0.135, 0.052], 0xb48748, "brass", 12, 44);
      a.sphere([x + 0.022, y, z + 0.146 * s], [0.087, 0.096, 0.03], 0x030907, "glass", 16, 24);
      a.sphere([x + 0.075, y + 0.059, z + 0.163 * s], [0.012, 0.012, 0.008], 0xe4ffff, "light", 16, 12);
      for (let k of [-1, 1]) {
        a.tube(
          curve((u) => [
            x + 0.39 * cos(PI * u),
            y + 0.213 * k * sin(PI * u) + 0.058 * cos(PI * u),
            z + s * (0.012 - 0.049 * cos(PI * u)),
          ]),
          curve((u) => 0.006 + 0.084 * sin(PI * u) ** 0.72),
          skin,
          "skin",
          10,
        );
      }
      // Scattered calcified nodules and natural light organs along the flank.
      for (let j = 0; j < 370; j++) {
        const u = 0.405 + 0.551 * r(),
          angle = 0.49 + 0.782 * r(),
          k = 0.004 + 0.027 * r() ** 3;
        a.sphere(side(u, angle, 1.004), [k * 1.74, k, k], j % 6 ? 0x627f82 : 0x989c85, "skin", 10, 7);
      }
      for (let i = 0; i < 97; i++) {
        let u = 0.133 + (0.742 * i) / 97,
          v = 1.27 + 0.113 * sin(u * 14) + 0.023 * r();
        const rad = 0.005 + 0.027 * r() ** 3;
        a.sphere(side(u, v, 1.009), [rad * 1.44, rad, rad], 0x62efd6, [0.25, 0.1, 1.53], 13, 15);
        if (i % 2 === 0)
          a.sphere(side(u, v - 0.076 - r() * 0.069, 1.007), rad * 0.44, 0x95fafa, "light", 13, 7);
      }
      // Paired hydrofoils with closed, elliptical sections, not flat ribbons.
      a.grid(
        65,
        27,
        (u, v) => {
          const t = v * T,
            r = (1 - u) ** 0.54;
          return [
            1.1 - 3.72 * u + 0.821 * r * cos(t),
            -0.56 - 1.86 * sin(1.97 * u) + 0.149 * r * sin(t),
            s * (1.29 + 3.53 * u + 0.115 * sin(PI * u)),
          ];
        },
        skin,
        "skin",
        14,
        s < 0,
      );
      a.grid(
        62,
        25,
        (u, v) => {
          let a = v * T,
            r = 0.93 * (1 - u) ** 0.66;
          return [
            -8.35 - u * 0.96 + 0.59 * sin(PI * u) + cos(a) * r,
            0.125 * r * sin(a) + 0.355 * u * u,
            s * (u * 2.94 + 0.021),
          ];
        },
        skin,
        "skin",
        15,
        s < 0,
      );
    }
    a.grid(
      36,
      22,
      (u, v) => [
        -3.2 - u * 1.04 + 0.91 * cos(v * T) * (1 - u) ** 0.84,
        0.83 + 0.927 * u,
        0.147 * sin(v * T) * (1 - u),
      ],
      skin,
      "skin",
      10,
    );
    return a;
  }
  function reef() {
    const a = new Mesh(),
      r = random(9613);
    const height = (x, z) => -4.9 + 0.52 * sin(x * 0.46) * cos(z * 0.64) + 0.23 * sin(z * 1.86 + x * 0.45);
    a.grid(
      144,
      120,
      (u, v) => {
        let x = u * 64 - 23,
          z = v * 42 - 30;
        return [x, height(x, z), z];
      },
      0x365057,
      "stone",
      20,
      true,
    );
    for (let i = 0; i < 188; i++) {
      const x = r() * 56 - 19,
        z = r() * 26 - 21,
        h = z < -11 ? 1 + r() ** 2 * 6.4 : 0.15 + 1.66 * r() ** 3;
      const rad = 0.24 + r() * 2.63,
        base = height(x, z);
      a.grid(
        22,
        16,
        (u, v) => {
          const t = T * u,
            w =
              rad *
              (1.14 * (1 - v ** 2) ** 0.56) *
              (0.95 + 0.103 * sin(t * 5 + x) + 0.13 * sin(t * 3 + v * 5));
          return [
            x + w * cos(t) + v * h * 0.16,
            base + h * (v - 0.09) + 0.13 * sin(t * 5 + v),
            z + w * sin(t),
          ];
        },
        0x2f454b,
        "stone",
        20,
      );
    }
    for (let i = 0; i < 51; i++) {
      const x = r() * 31 - 6,
        z = r() * 13 - 8,
        y = height(x, z) - 0.11;
      for (let j = 0; j < 8; j++) {
        const X = x + r() * 0.84,
          Y = 0.23 + r() * 0.77,
          Z = z + 0.16 * r();
        a.tube(
          [
            [X, y, Z],
            [X + 0.047, y + Y * 0.68, Z],
            [X + 0.16, y + Y, Z + 0.107],
          ],
          [0.032, 0.032, 0.007],
          0x326863,
          "skin",
          22,
          6,
        );
      }
    }
    for (let i = 0; i < 131; i++) {
      const x = r() * 14 - 3,
        y = r() * 2.8 + 3.52,
        z = -4 - r() * 7;
      a.sphere([x, y, z], [0.163, 0.049, 0.039], 0x579296, "skin", 23, 8);
      a.tube(
        [
          [x - 0.12, y, z],
          [x - 0.22, y + 0.059, z],
        ],
        0.012,
        0x335364,
        "skin",
        23,
        5,
      );
    }
    return a;
  }
  window.OceanModels = { vessel, leviathan, reef };
})();
