"""Build the optional Soundings example, its procedural stereo mix and offline viewer."""

import base64
import io
import json
import wave
from pathlib import Path

import numpy as np

OCEAN = Path(__file__).with_name("assets") / "ocean"
CUTS = [
    ("descent", "下潜", 3),
    ("signal", "回波", 2.5),
    ("passage", "相遇", 3.5),
    ("eye", "对视", 2.5),
    ("ascent", "上浮", 3.5),
]


def timeline():
    return [
        {"key": key, "label": label, "duration_sec": length, "cinema": {}} for key, label, length in CUTS
    ]


def score() -> bytes:
    """Synthesize in memory. Both the offline player and Studio use these same samples."""
    rate = 44100
    n = int(rate * sum(length for _, _, length in CUTS))
    t = np.arange(n) / rate
    rng = np.random.default_rng(813)
    mix = np.zeros((n, 2))
    tau = 2 * np.pi

    def voice(signal, pan=0):
        mix[:] += signal[:, None] * np.sqrt([1 - pan, 1 + pan])

    # Filtered underwater ambience, air and distant screws.
    for pan in (-0.73, 0.73):
        for hz, gain in [(93, 0.043), (466, 0.011), (2900, 0.003)]:
            steps = int(n * hz / rate)
            voice(gain * np.interp(t * hz, np.arange(steps), rng.normal(size=steps)), pan)
    voice(0.061 * np.sin(tau * 38 * t + 0.83 * np.sin(3 * t)) * (0.7 + 0.3 * np.cos(32 * t)))
    # Slowly beating fifths and an answering chord at the reveal.
    for start, notes in [
        (0, (55, 82.41, 110, 164.81)),
        (4.4, (36.71, 73.42, 110, 146.83, 220)),
        (9.9, (43.65, 65.41, 110, 130.81, 196, 329.63)),
    ]:
        x = np.maximum(t - start, 0)
        env = np.sin(np.pi * np.clip(x / 6.9, 0, 1)) ** 1.4
        for i, f in enumerate(notes):
            voice(
                0.13 * env * np.sin(tau * f * x + 0.67 * np.sin(x * 2.1 + i)) / (1 + i * 0.38),
                (-1) ** i * 0.46,
            )
    for start in (0.81, 3.12, 9.23):
        for j in range(5):
            x = np.maximum(t - start - 0.342 * j, 0)
            env = (1 - np.exp(-158 * x)) * np.exp(-5.9 * x)
            voice(0.152 * env * 0.53**j * np.sin(tau * 685 * x + 1.4 * np.sin(7 * x)), 0.48 * (-1) ** j)
    for start, f in [(4.77, 111), (8.81, 166), (11.24, 82)]:
        x = np.clip((t - start) / 3.28, 0, 1)
        phase = tau * f * 3.28 * (x + 0.27 * x * x - 0.24 * x**3) + 1.7 * np.sin(17 * x)
        voice(
            np.sin(np.pi * x) ** 2
            * (0.092 * np.sin(phase) + 0.038 * np.sin(phase * 2.003) + 0.012 * np.sin(phase * 3)),
            -0.28,
        )
        voice(0.31 * np.exp(-x * 11) * np.sin(tau * 3.28 * (32 * x + 0.69 * (1 - np.exp(-47 * x)))))
    fade = np.clip(np.minimum(t / 0.56, (n / rate - t) / 1.4), 0, 1)
    pcm = np.tanh(mix * 1.41) * fade[:, None]
    out = io.BytesIO()
    with wave.open(out, "wb") as track:
        track.setparams((2, 2, rate, 0, "NONE", ""))
        track.writeframes((pcm * 31500).astype("<i2").tobytes())
    return out.getvalue()


def export_ocean(out: Path) -> dict:
    if out.suffix.lower() != ".html":
        raise ValueError("Choose an .html output")
    scripts = [OCEAN.parent / "amv_3d.js", *(OCEAN / f"{k}.js" for k in ("models", "render", "shots"))]
    source = "\n".join(f.read_text("utf-8-sig") for f in scripts)
    html = (OCEAN / "player.html").read_text("utf-8-sig").replace("/*SCRIPTS*/", source)
    html = html.replace("/*CUTS*/", json.dumps(timeline())).replace(
        "/*AUDIO*/", base64.b64encode(score()).decode()
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf8") as stream:
        stream.write(html)
    return {"html": str(out), "scenes": len(CUTS)}
