"""Autonomous Screenwriter & Scene-Adaptive Visual Director (`v0.7.0`).

Empowers any AI Agent or LLM to design bespoke scripts, select or transition across
10 studio-calibrated scene palettes (never locked into warm-white `paper`), choose the
best narrative archetype for the topic, and freely combine `AMVKit` actors with custom
procedural HTML5 2D Canvas animations.
"""

from __future__ import annotations

PALETTE_SCENE_CATALOG: dict[str, dict[str, str]] = {
    "obsidian": {
        "mood": "High-contrast nocturnal hardware & terminal stage (#080A0D)",
        "best_for": "PCB layouts, power semiconductors, CLI/terminal benchmarks, bare-metal firmware",
    },
    "blueprint": {
        "mood": "Deep-ocean RF & engineering schematic blueprint (#0B192C)",
        "best_for": "RF/antenna matching, communication protocols, radar/aerospace, network topology",
    },
    "studio_teal": {
        "mood": "Precision oscilloscope & dark-teal physics lab (#07181E)",
        "best_for": "Analog waveforms, DSP filtering, sensors, acoustics, medical/physics experiments",
    },
    "nordic": {
        "mood": "Matte Nordic graphite software & AI systems stage (#131820)",
        "best_for": "LLM/Agent architectures, OS kernels, compilers, databases, distributed cloud systems",
    },
    "daylight": {
        "mood": "Crisp cool-mist modern product & SaaS daylight (#F3F6FA)",
        "best_for": "Product launches, algorithm comparisons, system throughput benchmarks, business logic",
    },
    "paper": {
        "mood": "Warm editorial paper & textbook clarity (#FAF8F5)",
        "best_for": "Mathematical derivations, classical physics, educational handouts, first-principles notes",
    },
    "theater": {
        "mood": "45-degree warm volumetric spotlight stage (#120F0C)",
        "best_for": "Cognitive science, human decision stories, historical turning points, philosophical hooks",
    },
    "cosmos": {
        "mood": "Deep-space additive-bloom harmonic canvas (#05070E)",
        "best_for": "Fourier series, astrophysics, quantum mechanics, scale-of-the-universe visualizations",
    },
    "reticle": {
        "mood": "Precision concentric degree-ring & suspense HUD (#050609)",
        "best_for": "High-stakes opening hooks, microsecond/millimeter tolerances, dramatic mystery reveals",
    },
    "warmnet": {
        "mood": "Warm umber glowing constellation network (#100B09)",
        "best_for": "Graph networks, emergent ecosystems, evolutionary trees, resonant closing syntheses",
    },
}

NARRATIVE_ARCHETYPES: dict[str, dict[str, object]] = {
    "mystery_hook": {
        "name": "反常识悬念揭秘剧 (Counter-Intuitive Mystery Reveal)",
        "beats": [
            "Act 1 — Sharp counter-intuitive hook or everyday paradox (zoom into focal anomaly)",
            "Act 2 — Peel back the surface misconception & expose hidden physical/logical conflict",
            "Act 3 — Reveal the core mechanism in live animated motion (aha-moment climax)",
            "Act 4 — Crisp engineering/life takeaway & memorable closing metric",
        ],
    },
    "panoramic_teardown": {
        "name": "全景鸟瞰+微距拆解剧 (Panoramic System Teardown)",
        "beats": [
            "Act 1 — Wide establishing shot of the complete system & core mission",
            "Act 2..N-1 — Virtual camera (`cueCamera`) glides subsystem by subsystem with live signal physics",
            "Act N — Full-system synthesis & battle-tested design rules",
        ],
    },
    "signal_odyssey": {
        "name": "一粒信号/请求的奇幻漂流 (End-to-End Signal Odyssey)",
        "beats": [
            "Act 1 — Birth of the raw signal/packet/wave at the source oscillator or client",
            "Act 2 — Filtering, modulation, or transformation across noisy hazards & bottlenecks",
            "Act 3 — Boundary crossing (balun, isolation trench, kernel boundary, network hop)",
            "Act 4 — Clean arrival, demodulation, and closed-loop feedback lock",
        ],
    },
    "architecture_duel": {
        "name": "新旧世代架构对决剧 (Legacy vs Next-Gen Duel)",
        "beats": [
            "Act 1 — Visualize why the legacy approach hits a physical or scaling wall",
            "Act 2 — Introduce the structural breakthrough (morphing geometry / live side-by-side simulation)",
            "Act 3 — Quantitative benchmark sweep & real-world deployment boundary",
        ],
    },
    "incident_detective": {
        "name": "硬核排障侦探剧 (Incident & Bug Postmortem)",
        "beats": [
            "Act 1 — Reproduce the baffling failure symptom on scope/terminal",
            "Act 2 — Eliminate red herrings & zoom into the smoking-gun waveform or race condition",
            "Act 3 — Apply the surgical fix, verify clean telemetry, and codify the guardrail",
        ],
    },
    "first_principles": {
        "name": "第一性原理生长剧 (First-Principles Emergence)",
        "beats": [
            "Act 1 — Start from one irreducible physical law, constraint, or equation",
            "Act 2 — Grow the mechanism layer by layer on screen as each new constraint appears",
            "Act 3 — Arrive at the complete real-world design that now feels inevitable",
        ],
    },
}

_TOPIC_ROUTING_RULES: list[tuple[tuple[str, ...], str, str, list[str], str]] = [
    (
        ("bug", "排障", "故障", "死锁", "翻车", "崩溃", "排查", "复盘", "泄漏", "告警"),
        "cinema",
        "reticle",
        ["reticle", "studio_teal", "nordic"],
        "incident_detective",
    ),
    (
        ("射频", "天线", "巴伦", "balun", "rf", "nfc", "pn532", "阻抗", "50Ω", "50欧", "蓝牙", "wifi", "4g", "gnss", "电磁"),
        "cinema",
        "blueprint",
        ["reticle", "blueprint", "studio_teal", "blueprint"],
        "signal_odyssey",
    ),
    (
        ("示波", "滤波", "采样", "adc", "dac", "fft", "谐波", "信号", "传感器", "pid", "电机", "foc", "声学"),
        "cinema",
        "studio_teal",
        ["studio_teal", "studio_teal", "blueprint"],
        "signal_odyssey",
    ),
    (
        ("pcb", "单片机", "mcu", "stm32", "esp32", "芯片", "电源", "buck", "ldo", "氮化镓", "gan", "mos", "硬件", "电路"),
        "cinema",
        "obsidian",
        ["obsidian", "blueprint", "obsidian"],
        "panoramic_teardown",
    ),
    (
        ("ai", "agent", "llm", "大模型", "操作系统", "linux", "内核", "编译", "数据库", "分布式", "架构", "代码", "并发", "rust", "python"),
        "cinema",
        "nordic",
        ["nordic", "nordic", "daylight"],
        "architecture_duel",
    ),
    (
        ("傅里叶", "宇宙", "量子", "相对论", "天文", "星系", "混沌", "分形", "fourier"),
        "vibe",
        "cosmos",
        ["reticle", "cosmos", "warmnet"],
        "first_principles",
    ),
    (
        ("心理", "认知", "努力", "人生", "哲学", "历史", "思维", "成长", "焦虑", "习惯", "容错"),
        "vibe",
        "theater",
        ["reticle", "theater", "warmnet"],
        "mystery_hook",
    ),
    (
        ("产品", "商业", "saas", "增长", "对比", "评测", "效率", "工作流"),
        "cinema",
        "daylight",
        ["daylight", "nordic", "daylight"],
        "architecture_duel",
    ),
    (
        ("数学", "几何", "公式", "定理", "概率", "微积分", "科普", "为什么"),
        "cinema",
        "paper",
        ["paper", "paper", "daylight"],
        "mystery_hook",
    ),
]


def recommend_scene_direction(topic: str = "", aspect: str = "16:9") -> dict:
    """Recommend a tailored theme, primary palette, multi-scene palette arc, and narrative archetype.

    Note: These are intelligent starting points — the authoring Agent has full creative authority
    to mix palettes per scene (`scenes[i].palette`), pick any archetype, and write bespoke HTML5
    Canvas procedural animations alongside `AMVKit` primitives.
    """
    low = (topic or "").strip().lower()
    rec_theme = "cinema"
    rec_palette = "nordic"
    rec_arc = ["reticle", "nordic", "daylight"]
    rec_archetype = "mystery_hook"

    for keywords, theme, primary_pal, arc, archetype in _TOPIC_ROUTING_RULES:
        if any(kw in low for kw in keywords):
            rec_theme = theme
            rec_palette = primary_pal
            rec_arc = list(arc)
            rec_archetype = archetype
            break

    if aspect == "9:16" and rec_theme == "split":
        rec_theme = "cinema"

    return {
        "topic": topic or "(unspecified — open creative brief)",
        "aspect": aspect,
        "recommended_theme": rec_theme,
        "recommended_primary_palette": rec_palette,
        "suggested_scene_palette_arc": rec_arc,
        "recommended_archetype": rec_archetype,
        "archetype_blueprint": NARRATIVE_ARCHETYPES[rec_archetype],
        "creative_freedom_principles": [
            "NEVER default blindly to warm-white (`paper`); pick the palette (or per-scene `sc.palette` arc) whose mood best serves the subject.",
            "Write an original screenplay tailored to the topic: choose 3 to 6 scenes with natural rhythmic pacing, concrete metaphors, and zero filler.",
            "`AMVKit` actors (`drawCrystalClock`, `drawFilterStage`, `drawBalunStage`, `drawWaveScope`, `drawPhysicalMorph`, etc.) are modular building blocks — freely mix them with custom HTML5 2D Canvas procedural drawings, vector fields, particle flows, and state machines inside `K.cueCamera(...)`!",
            "Every project automatically inherits the bundled signature BGM (`assets/default_bgm.mp3`) trimmed to exact video duration with smooth fade-in/out and 1650Hz vocal-pocket ducking.",
        ],
        "palette_catalog": PALETTE_SCENE_CATALOG,
        "all_narrative_archetypes": NARRATIVE_ARCHETYPES,
    }


def resolve_auto_palette(palette: str, title: str = "", theme: str = "cinema") -> str:
    """Resolve `palette='auto'` into the best-matching concrete palette name for `title`."""
    if palette != "auto":
        return palette
    rec = recommend_scene_direction(topic=title)
    chosen = str(rec["recommended_primary_palette"])
    if theme == "vibe" and chosen in {"nordic", "daylight"} and not title.strip():
        return "theater"
    return chosen
