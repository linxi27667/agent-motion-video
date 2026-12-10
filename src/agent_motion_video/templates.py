"""Manifest defaults and HTML scaffolds for built-in video demos."""

from __future__ import annotations

import json
from pathlib import Path

from .beat_bgm import (
    DEFAULT_BEAT_OFFSET_SEC,
    DEFAULT_BEAT_SEC,
    DEFAULT_BREATHER_LIFT_DB,
    DEFAULT_UNDER_VOICE_DB,
)
from .narration import DEFAULT_PLAYBACK_SPEED, DEFAULT_RATE, DEFAULT_VOICE

SUPPORTED_PALETTES = (
    "obsidian",
    "paper",
    "daylight",
    "blueprint",
    "studio_teal",
    "nordic",
    "theater",
    "cosmos",
    "reticle",
    "warmnet",
)
SUPPORTED_THEMES = ("vibe", "cinema", "split")
SUPPORTED_ASPECTS = ("16:9", "9:16")


def default_audio_settings() -> dict:
    """Return the shared signature narration and mix settings for a new film."""
    return {
        "tts": {
            "voice": DEFAULT_VOICE,
            "rate": DEFAULT_RATE,
            "lead_in_sec": 0.20,
            "tail_pad_sec": 0.48,
        },
        "bgm": {
            "enabled": True,
            "mode": "bundled",
            "start_sec": 0.0,
            "beat_sec": DEFAULT_BEAT_SEC,
            "offset_sec": DEFAULT_BEAT_OFFSET_SEC,
            "under_voice_db": DEFAULT_UNDER_VOICE_DB,
            "breather_lift_db": DEFAULT_BREATHER_LIFT_DB,
            "vocal_pocket_eq": True,
        },
    }


def build_default_manifest(
    title: str = "Code-Driven Product Demo",
    theme: str = "cinema",
    palette: str = "obsidian",
    aspect: str = "16:9",
) -> dict:
    """Build a ready-to-render demo manifest.json dictionary."""
    if palette not in SUPPORTED_PALETTES:
        raise ValueError(f"Unsupported palette '{palette}' (expected one of {SUPPORTED_PALETTES})")
    if aspect not in SUPPORTED_ASPECTS:
        raise ValueError(f"Unsupported aspect '{aspect}' (expected one of {SUPPORTED_ASPECTS})")
    width, height = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    is_fullstage = theme in {"cinema", "vibe"}
    return {
        "title": title,
        "brand": title,
        "theme": theme,
        "palette": palette,
        "aspect": aspect,
        "tag": f"{width}x{height} 30fps {palette.capitalize()} Stage"
        if is_fullstage
        else "1080p 30fps Code-Driven",
        "footer": "MIT 开源：github.com/linxi27667/agent-motion-video",
        "viewport_title": f"{palette.upper()} STAGE · 1.00x"
        if is_fullstage
        else "PRECISION CANVAS VIEWPORT — 1920x1080 30FPS",
        "studio_html": "studio.html",
        "width": width,
        "height": height,
        "fps": 30,
        "sync_mode": "atomic",
        "subtitle_motion": "glide" if theme == "vibe" else "crisp",
        "render": {
            "capture": "png" if is_fullstage else "jpeg",
            "supersample": 1.5 if is_fullstage else 1.0,
            "crf": 15 if is_fullstage else 18,
            "workers": 1,
            "speed": DEFAULT_PLAYBACK_SPEED,
        },
        **default_audio_settings(),
        "scenes": [
            {
                "key": "intro_architecture",
                "step_label": "STAGE 01 / 03",
                "title": "满幅主题舞台 · AMVKit 科普图元与无框字幕",
                "description": "内置黑曜石、暖白纸感、科技浅灰与深海蓝图四套语义色板，自动避让顶栏与无框描边字幕。",
                "code": f"$ amv init --dir ./demo_video --theme {theme} --palette {palette}\n$ amv render --manifest ./demo_video/manifest.json --out ./demo.mp4",
                "metrics": [
                    {"label": "输出规格", "value": "1080p 30fps", "tone": "gold" if is_fullstage else "blue"},
                    {"label": "音画累计漂移", "value": "0.00 ms", "tone": "green"},
                    {"label": "色彩采样", "value": "PNG 4:4:4", "tone": ""},
                    {"label": "排版防撞", "value": "SafeZone", "tone": "green"},
                ],
                "narration": "告别生硬侧栏与黑底方框遮挡，四套语义主题色板搭配高阶科普图元库，用纯代码稳定直出超清科普与产品大片。",
                "clauses": [
                    {
                        "tts": "告别生硬侧栏与黑底字幕方框遮挡，",
                        "sub": '告别生硬侧栏与 <span class="hl">黑底字幕方框</span> 遮挡',
                    },
                    {
                        "tts": "四套语义色板搭配高阶科普图元库，直接编译超清动态大片。",
                        "sub": '四套语义色板 + <span class="hl-green">AMVKit 科普图元库</span> 直出超清大片',
                    },
                ],
            },
            {
                "key": "tts_and_beat_grid",
                "step_label": "STAGE 02 / 03",
                "title": "原子级 48kHz 采样锁死 · 台词句号驱动动画",
                "description": "逐句独立合成并消除中英切换 280ms 空白死区，每一句台词开口瞬间自动卡点触发对应图解动画。",
                "banner": "cueIndex 语音书签卡点 + 中英切换 280ms 空白收紧至 40ms",
                "code": "$ amv render --manifest manifest.json --out film.mp4 --capture png --supersample 1.5",
                "metrics": [
                    {"label": "中英衔接气口", "value": "40 ms", "tone": "gold" if is_fullstage else "blue"},
                    {"label": "采样对齐精度", "value": "48 kHz", "tone": "green"},
                    {"label": "节拍周期", "value": "1.0628 s", "tone": ""},
                    {"label": "四拍小节", "value": "4.2512 s", "tone": ""},
                ],
                "narration": "每条字幕独立合成音频并消除中英文切换停顿，通过句号索引把口播节奏与画面动作精确锁死在同一帧。",
                "clauses": [
                    {
                        "tts": "每条字幕独立合成48千赫兹音频，自动消除AI中英切换死区，",
                        "sub": '原子级 <span class="hl">48kHz</span> 逐句合成 · 消除 <span class="hl">AI 中英切换</span> 断续死区',
                    },
                    {
                        "tts": "通过台词句号书签，把口播与图解动画精确锁死在同一帧。",
                        "sub": '<span class="hl-blue">cueIndex</span> 语音书签 · 口播与图解动画 <span class="hl-green">帧级同步卡点</span>',
                    },
                ],
            },
            {
                "key": "sidechain_signoff",
                "step_label": "STAGE 03 / 03",
                "title": "1.65kHz 人声凹槽精混与 4×4 拼图防撞门禁",
                "description": "配乐自动挖出负 6 分贝人声中频凹槽，渲染前后一键执行布局碰撞检测与 16 宫格关键帧拼图终验。",
                "banner": "amv audit --check-layout 零重叠门禁 + amv contact-sheet 16 宫格速览",
                "code": "$ amv audit --html studio.html --manifest manifest.json --check-layout\n$ amv contact-sheet --video final.mp4 --out sheet.jpg",
                "metrics": [
                    {"label": "人声凹槽 EQ", "value": "-6.0 dB", "tone": "green"},
                    {"label": "框体重叠数", "value": "0 处", "tone": "gold" if is_fullstage else "blue"},
                    {"label": "AI 腔违规项", "value": "0 项", "tone": "green"},
                    {"label": "流媒体快启", "value": "+faststart", "tone": ""},
                ],
                "narration": "配乐自动挖出负六分贝人声凹槽，配合无头浏览器框体碰撞门禁与十六宫格拼图自检，确保大模型一次出片即精品！",
                "clauses": [
                    {
                        "tts": "配乐自动挖出负六分贝人声中频凹槽，叠加动态侧链闪避，",
                        "sub": '配乐 <span class="hl">1.65kHz -6dB</span> 人声凹槽 + <span class="hl-green">动态侧链闪避</span>',
                    },
                    {
                        "tts": "配合框体防撞门禁与十六宫格拼图自检，一次出片即精品！",
                        "sub": '框体防撞门禁 + <span class="hl-green">4×4 关键帧拼图自检</span> · 一次出片即精品！',
                    },
                ],
            },
        ],
    }


def scaffold_project(
    target_dir: Path,
    title: str = "Code-Driven Product Demo",
    theme: str = "cinema",
    palette: str = "auto",
    aspect: str = "16:9",
    force: bool = False,
) -> dict:
    """Scaffold a runnable manifest.json + anti-AI-slop studio.html project directory.

    Supports `palette='auto'` to automatically choose the best-fitting studio palette for `title`.
    """
    from .director import resolve_auto_palette

    if theme not in SUPPORTED_THEMES:
        raise ValueError(f"Unsupported theme '{theme}' (expected one of {SUPPORTED_THEMES})")
    palette = resolve_auto_palette(palette=palette, title=title, theme=theme)
    if palette not in SUPPORTED_PALETTES:
        raise ValueError(f"Unsupported palette '{palette}' (expected one of {SUPPORTED_PALETTES} or 'auto')")
    if aspect not in SUPPORTED_ASPECTS:
        raise ValueError(f"Unsupported aspect '{aspect}' (expected one of {SUPPORTED_ASPECTS})")

    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = target_dir / "manifest.json"
    html_path = target_dir / "studio.html"

    for p in (manifest_path, html_path):
        if p.exists() and not force:
            raise FileExistsError(f"Refusing to overwrite existing file without --force: {p}")

    manifest_data = build_default_manifest(title=title, theme=theme, palette=palette, aspect=aspect)
    template_path = Path(__file__).with_name("assets") / "templates" / f"{theme}.html"
    html_template = template_path.read_text(encoding="utf-8")
    manifest_path.write_text(
        json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    html_path.write_text(html_template, encoding="utf-8")

    return {
        "project_dir": str(target_dir),
        "theme": theme,
        "palette": palette,
        "aspect": aspect,
        "manifest": str(manifest_path),
        "studio_html": str(html_path),
        "scene_count": len(manifest_data["scenes"]),
    }
