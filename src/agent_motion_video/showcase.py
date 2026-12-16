"""Export the three bundled films as a single local, seekable HTML program."""

import base64
import json
from pathlib import Path

from .modes import ASSETS, MODE_GUIDES, starter


def export_showcase(out: Path) -> dict:
    if out.suffix.lower() != ".html":
        raise ValueError("Choose an .html output")
    engines = []
    films = {}
    for key, guide in MODE_GUIDES.items():
        film = starter(key, guide["example"], 1600, 900)
        if key == "explainer":
            # Subtitle boundaries measured from this bundled Yunxi narration mix.
            film["cuts"] = [0, 2.8, 6.27, 8.83, 12.38]
            film["mix"] = "data:audio/mpeg;base64," + base64.b64encode(
                (ASSETS / "explainer.mp3").read_bytes()
            ).decode("ascii")
        film["label"] = guide["label"]
        films[key] = film
        script = (ASSETS / f"{key}.js").read_text("utf-8-sig")
        if key != "explainer":
            script += "\n" + (ASSETS / f"{key}-sound.js").read_text("utf-8-sig")
            sound = "sectorSound" if key == "cinematic" else "fireflySound"
            script += f"\nwindow.score = {sound};"
        engines.append(f"{key}: () => (function(window){{\n{script}\nreturn window;\n}})({{}})")
    template = (ASSETS / "showcase.html").read_text("utf-8-sig")
    html = template.replace("/*ENGINES*/", ",\n".join(engines)).replace(
        "/*FILMS*/", json.dumps(films, ensure_ascii=False).replace("<", "\\u003c")
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as output:
        output.write(html)
    return {"out": str(out), "modes": list(films)}
