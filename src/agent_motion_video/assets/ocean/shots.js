// One world clock across the cuts. All positions are functions of seconds.
(() => {
  const { unit, add, camera, follow } = AMV3D;
  const { sin, cos } = Math;
  const vessel = (t) => [
    -5 + 1.12 * t,
    -0.54 + 0.26 * sin(t * 0.88),
    1 + 0.32 * sin(0.48 * t) + Math.max(0, t - 9) * 0.57,
  ];
  const animal = (t) => [
    -16 + 2.1 * t,
    1.54 + 0.31 * sin(0.82 * t) + Math.max(0, t - 11) * 0.71,
    -6 + 0.64 * sin(t * 0.53),
  ];
  function shot(time, cut, t, settings = {}) {
    const boat = vessel(time),
      whale = animal(time),
      track = follow(vessel, time, 0.18);
    const lens = (pos, target, mm, roll = 0, aperture = 4) => camera(pos, target, { mm, roll, aperture });
    const B = (v) => add(track, v),
      W = (v) => add(whale, v);
    let view;
    switch (cut) {
      case "descent":
        view = lens(B([-4.2 + t * 4.2, 1.1 - t * 1.76, 8.3 - 2 * t]), B([1.3, 0.04, 0]), 36, -0.03 * t);
        break;
      case "signal":
        view = lens(
          B([3.72 - t * 0.87, -0.62 + t * 0.8, 1.42 + t]),
          B([0.56, 0.02, 0]),
          45,
          0.05 - 0.09 * t,
          11,
        );
        break;
      case "passage":
        view = lens(B([2.1 - 6 * t, 1.2 - t * 1.18, 9.4 + 2 * t]), B([t - 1.1, 1.52, -2.6]), 32, -0.05);
        break;
      case "eye":
        view = lens(
          W([4.04 - 1.55 * t, 0.28 + 0.46 * t, 6.22 - 1.5 * t]),
          W([3.09 - 0.36 * t, 0.16, 1.94]),
          49,
          0.04,
          9,
        );
        break;
      case "ascent":
        view = lens(
          B([-9 - 1.3 * t, 1.8 - 3.6 * t, 7 + t * 5]),
          W([-3.3 + 1.25 * t, -1.1 + 1.84 * t, 3.6]),
          28,
          0.03,
        );
        break;
    }
    return {
      ...view,
      time,
      phase: time * 2.11,
      boat,
      whale,
      pitch: 0.065 * cos(0.88 * time),
      roll: 0.042 * sin(time),
      key: unit([0.25, 0.86, -0.48]),
      tint: [1, 0.57, 0.086],
      power: 1,
      exposure: 1,
      density: 1,
      ...settings,
    };
  }
  function setup(canvas) {
    const models = Object.fromEntries(Object.entries(OceanModels).map(([name, make]) => [name, make()]));
    const draw = OceanLight.create(canvas, models);
    return (time, key, t, settings) => draw(shot(time, key, t, settings));
  }
  window.Soundings = { setup, shot };
  const starts = {};
  let layer, render;
  window.prepareStudio = (m) => {
    layer = document.createElement("canvas");
    const scale = m.render?.scene_scale ?? 1;
    layer.width = Math.round(m.width * scale);
    layer.height = Math.round(m.height * scale);
    for (const s of m.scenes) s.motion_blur_samples ??= m.render?.shutter_samples ?? 1;
    render = setup(layer);
    let start = 0;
    for (const s of m.scenes) {
      starts[s.key] = start;
      start += s.duration_sec;
    }
  };
  function frame({ ctx, scene, t, width, height }) {
    render(starts[scene.key] + scene.duration_sec * t, scene.key, t, scene.cinema);
    ctx.drawImage(layer, 0, 0, width, height);
  }
  window.shots = { descent: frame, signal: frame, passage: frame, eye: frame, ascent: frame };
})();
