"""Editable, self-contained film starters for the common Studio frame API."""

from pathlib import Path

from .narration import DEFAULT_PLAYBACK_SPEED
from .templates import default_audio_settings

ASSETS = Path(__file__).with_name("assets") / "modes"
MODE_GUIDES = {
    "explainer": {
        "label": "讲解",
        "example": "日食是怎样发生的？",
        "sync_mode": "atomic",
        "direction": "逐句写 tts 和 sub，按 cueIndex 和 cueProgress 驱动图示，配音决定镜头长度。",
    },
    "animation": {
        "label": "角色动画",
        "example": "逐萤",
        "sync_mode": "fixed",
        "direction": "先标出动作重音和落地帧，再写角色姿态、运动轨迹和分层背景，按动作编配声音。",
    },
    "cinematic": {
        "label": "三维电影",
        "example": "断电",
        "sync_mode": "fixed",
        "direction": "按故事自由设计场景、表演、材质、光影和声音，可用自制模型、导入素材或自写渲染器。断电样片的 scene.cinema 参数仅用于该样片。",
    },
}


def starter(mode: str, title: str, width: int, height: int) -> dict:
    if mode not in MODE_GUIDES:
        raise ValueError(f"Unsupported mode: {mode}")
    manifest = {
        "format": "amv-studio-1",
        "mode": mode,
        "title": title,
        "width": width,
        "height": height,
        "fps": 30,
        "sync_mode": MODE_GUIDES[mode]["sync_mode"],
    }
    if mode == "explainer":
        scenes = []
        for key, chapter, heading, lines in [
            (
                "eclipse",
                "01   /   地面视角",
                "日食是怎样发生的？",
                ["从地球上看，月球慢慢挡住太阳。", "当太阳的圆面被完全遮住，就出现了日全食。"],
            ),
            (
                "shadow",
                "02   /   太空视角",
                "为什么只有部分地区能看到？",
                ["从太空看，月球的影子落在地球上。", "只有月球本影扫过的地方，才能看到日全食。"],
            ),
        ]:
            scenes.append(
                {
                    "key": key,
                    "chapter": chapter,
                    "heading": heading,
                    "clauses": [{"tts": line, "sub": line} for line in lines],
                }
            )
        return {
            **manifest,
            **default_audio_settings(),
            "render": {"speed": DEFAULT_PLAYBACK_SPEED},
            "scenes": scenes,
        }

    render = {"speed": 1, "capture": "png", "workers": 1, "crf": 16}
    if mode == "animation":
        scene = {
            "key": "cross",
            "label": "逐萤",
            "duration_sec": 12,
            "style": {"fur": "#ef6228", "light": "#ffcf65"},
        }
        beats = [("初落", 72), ("再跃落地", 128), ("越过深水", 194), ("抵岸", 245), ("萤火散开", 290)]
    else:
        manifest["example"] = "sector-07"
        scene = {"key": "run", "label": "维修暗廊", "duration_sec": 13, "camera": {"yaw": 0, "pitch": 0}}
        scene["cinema"] = {"wetness": 1, "haze": 1, "flashlight": 1, "handheld": 1}
        render.update(scene_scale=1, shutter_samples=1)
        beats = [("侧视", 71), ("闪断", 217), ("停电", 251), ("显形", 274), ("突袭", 354)]
    scene["events"] = [{"name": name, "frame": frame} for name, frame in beats]
    return {
        **manifest,
        "render": render,
        "audio": {"voice_track": "score.wav", "trim_to_timeline": True},
        "bgm": {"enabled": False},
        "scenes": [scene],
    }
