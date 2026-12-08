# agent-motion-video (`amv`)

[![CI](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml/badge.svg)](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1677FF.svg)](pyproject.toml)

**代码驱动的 30/60fps 科普图解与产品演示视频自动合成引擎**（Deterministic HTML5 Canvas + Headless Chromium/Edge + **四大语义主题色板** + **`AMVKit` 高阶科普图元库与安全区防撞门禁** + **无黑底方框外描边悬浮大字幕** + **原子级 `48kHz` 语音书签卡点与 `1.65kHz` 人声凹槽侧链精混**）。

专为人类开发者与大模型（Claude / Gemini / DeepSeek / GPT）一键出片设计：无需手算底层像素或忍受录屏抖动，直接用声明式 `manifest.json` + `AMVKit` 图元画布编译 **1920x1080 30/60fps H.264 (`yuv420p`) + 48kHz/320kbps AAC (`+faststart`)** 高清成片。

---

## 核心特性（v0.3.0）

1. **四大语义主题调色板（`--palette`，背景随题材自由定制，不绑死纯黑）**
   - `paper`（暖米白纸感 `#FAF8F5`：3b1b / 现代通识科普、物理数学、商业逻辑首选，顶栏深炭黑 + `9.5px` 纯白光晕外描边悬浮字幕）
   - `daylight`（清爽科技浅灰蓝 `#F3F6FA`：AI 算法、软件架构、机制对比科普）
   - `blueprint`（深海工程蓝图 `#0B192C`：通信协议、机械结构、网络工程科普）
   - `obsidian`（黑曜石暗底 `#080A0D`：芯片、PCB、代码终端与硬核硬件路演）
   - 同时支持在 `manifest.json` 中传入 `palette_overrides` 自定义任意品牌色令牌。
2. **`window.AMVKit` 高阶科普图元标准库 + `SafeZone` 框体防撞门禁**
   - 内置零依赖高阶图元：平滑推拉镜头 `withCamera`、圆角信息卡片 `drawCard`、带流光粒子的矢量箭头 `drawFlowArrow`、自动钳位脉冲引线标注 `drawCallout`、动态波形示波器 `drawSignalPlot`、对比条形图 `drawCompareBars` 与描边文字 `drawCrispText`。
   - 所有图元自动注册屏幕包围盒；执行 `amv audit --html studio.html --check-layout` 即可无头遍历所有章节与台词帧，**自动拦截 JS 报错、框体互相重叠（`>16%`）以及闯入顶栏/底部字幕禁区（`y < 130` 或 `y > 952`）**。
3. **无黑底方框外描边悬浮大字幕 + `cueIndex` 台词句号驱动动画**
   - 移除笨重且遮挡画面的黑色半透明字幕底框，采用 Chromium 原生后置外描边（`paint-order: stroke fill`），笔画饱满不缩水。
   - 逐帧传入 `(sceneKey, tLocal, subHtml, globalProgress, cueElapsedSec, cueIndex, cueProgress)`——大模型只需按 `if (cueIndex === 0 / 1 / 2)` 编写各步图解，**每一句口播开口瞬间，画面动画自动同步卡点**。
4. **原子级 `48kHz` 零漂移对齐、中英去断续与 `1.65kHz` 人声凹槽精混**
   - 每条 `clauses` 独立合成并量化至整数视频帧（`0.000s` 漂移），自动把 `edge-tts` 在汉字切大写英文（如 `很多|AI`）硬塞的 `280ms` 死区平滑收紧至 `40ms` 自然连读。
   - 配乐轨自动挖出 `1650Hz -6dB` 人声齿音凹槽 + 动态侧链闪避（`-18dB`），并新增 `amv contact-sheet` 一键秒出 `4×4` 全片关键帧拼图。

---

## 快速上手（Quickstart）

```bash
git clone https://github.com/linxi27667/agent-motion-video.git
cd agent-motion-video
uv sync --dev
uv run amv detect

# 1. 初始化暖白纸感科普工程 (--palette paper；可选 obsidian / daylight / blueprint)
uv run amv init --dir ./science_demo --title "Science Explainer" --theme cinema --palette paper

# 2. 渲染前无头预检：扫描反 AI 腔红线 + 检查全片所有台词帧有无框体重叠或越界
uv run amv audit --html ./science_demo/studio.html --manifest ./science_demo/manifest.json --check-layout

# 3. 1.5x 无损 PNG 超采样 + 多进程并行合成 1080p30fps 成片与纯人声母版
uv run amv render \
  --manifest ./science_demo/manifest.json \
  --out ./science_demo/explainer.mp4 \
  --capture png \
  --supersample 1.5 \
  --workers 3 \
  --voice-only-out ./science_demo/explainer_voice_only.mp4

# 4. 一键生成 4x4 (16 宫格) 全片关键帧拼图与流规格终验
uv run amv contact-sheet --video ./science_demo/explainer.mp4 --out ./science_demo/contact_sheet.jpg
uv run amv audit --video ./science_demo/explainer.mp4 --html ./science_demo/studio.html
```

---

## CLI 命令参考（8 子命令）

| 子命令 | 核心参数 | 用途说明 |
| :--- | :--- | :--- |
| `amv detect` | 无 | 检测 Python、内置 FFmpeg、Edge/Chrome 路径与中文字体 |
| `amv init` | `--dir <dir> [--palette obsidian\|paper\|daylight\|blueprint] [--theme cinema\|split]` | 生成 `manifest.json` 与内置 `AMVKit` 的 `studio.html` |
| `amv beat-grid` | `--duration <sec> [--beat-sec 1.0628] [--bpm <n>]` | 输出精确到毫秒的节拍点（Beats）与小节首拍（Bars）JSON |
| `amv synth-bgm` | `--out <wav> [--duration 30] [--beat-sec 1.0628]` | 纯 Python 生成零版权立体声 Vibe 极简电子背景乐 `.wav` |
| `amv mix-bgm` | `--video <in> --bgm <bgm> --out <out> [--no-vocal-pocket]` | 执行 `1.65kHz -6dB` 人声凹槽 EQ + FFmpeg 动态侧链闪避混音 |
| `amv render` | `--manifest <json> --out <mp4> [--capture png\|jpeg] [--supersample 1.5] [--workers N] [--speed 1.05]` | 原子级 `48kHz` 对齐与无头浏览器逐帧合成 H.264/AAC 成片 |
| `amv audit` | `[--video <mp4>] [--html <html>] [--check-layout]` | 校验流规格、PPM 抽帧黑帧、反 AI 腔红线与 `AMVKit` 框体重叠越界 |
| `amv contact-sheet` | `--video <mp4> --out <img.jpg> [--cols 4 --rows 4]` | 一键生成 `4×4` 全片均匀采样关键帧九宫格/十六宫格视觉速览图 |

---

## 开发与测试

```bash
uv run ruff check .
uv run pytest -v
```

## License

Released under the [MIT License](LICENSE).
