# agent-motion-video (`amv`)

[![CI](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml/badge.svg)](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1677FF.svg)](pyproject.toml)

**代码驱动的 30/60fps 产品演示视频自动剪辑与合成引擎**（Deterministic HTML5 Canvas + Headless Chromium/Edge + **无黑底方框 8.5px 外描边悬浮大字幕** + **原子级 48kHz 逐句零漂移对齐与中英混读去断续** + **1.65kHz 人声凹槽精混与 Vibe-Coding 侧链自动闪避**）。

告别传统屏幕录制的鼠标抖动、加载转圈、黑底字幕方框遮挡、红蓝细线发糊与音画错位——直接用声明式 `manifest.json` + 反 AI 腔 `studio.html` 画布，一条命令稳定直出 **1920x1080 30/60fps H.264 (`yuv420p`) + 48kHz/320kbps AAC (`+faststart`)** 赛事路演与开源产品大片。

---

## 核心特性（v0.2.0）

1. **双视觉主题：全屏暗黑爆款主舞台（`--theme cinema` 默认）+ 瑞士纯白双栏（`--theme split`）**
   - **`cinema` 全屏暗黑主题（默认）**：无左侧白栏干扰，全屏 `1920×1080` 暗黑精密主舞台 + 顶部悬浮 `STAGE` 标题与右上双巨幅等宽指标卡，配合**无黑底方框 `8.5px` 深色外描边悬浮大字幕（`paint-order: stroke fill`，笔画不缩水、底部画面零遮挡、支持 `.hl` 琥珀金与 `.hl-green` 翡翠绿关键词高亮）**。
   - **`split` 瑞士编辑双栏主题**：左栏 `630px` `#FFFFFF` 瑞士平面规格区 + 右栏 `1290px` `#0E1013` ISA-101 精密视口，同样升级为无底框悬浮外描边字幕。
2. **原子级 `48kHz PCM` 采样锁死与中英双语断续死区消除（`narration.py`）**
   - **彻底归零累积音画漂移（`0.000s`）**：不再按整段字数估算切点；每条字幕 `clauses` 独立合成语音，按 `48kHz` 真实采样数将每个章节量化至整数视频帧，并在句间呼吸气口中点精确切换字幕。
   - **纯 Python 句内死区收紧（`tighten_pcm_pauses_s16le`）**：自动识别并消除 `edge-tts`（`zh-CN-YunxiNeural`）在汉字切大写英文缩写（如 `很多` → `AI`、`原生` → `DRC`）时硬塞的 `250~300ms` 纯静音死区（经 `12ms` 余弦交叉淡化平滑收紧至 **`40ms`** 自然连读），并将短词逗号后的 `500~600ms` 拖沓停顿收紧至 **`140ms`** 舒适微气口。
3. **无损 RGB `4:4:4 PNG` 超采样、多进程并行压制与黄金倍速（`renderer.py`）**
   - 支持 `--capture png --supersample 1.5`（以 `2880×1620` 无损 PNG 管道捕获后经 `Lanczos` 缩回 `1080p CRF 15`），根除 `JPEG 4:2:0` 二次色度抽样导致的红色/蓝色细走线发糊。
   - 支持 `--workers N` 多进程按章节并行启动无头浏览器渲染后无损拼接，以及 `--speed 1.05`（或 `tts.rate = "+8%"`）一键复刻短视频黄金紧凑节奏。
4. **`1.65kHz -6dB` 人声凹槽 EQ + Vibe-Coding 节拍网格与侧链闪避（`beat_bgm.py`）**
   - 内置纯 Python 零版权立体声 Vibe 极简电子乐（`1.0628s` 单拍 / `4.2512s` 四拍小节），同时支持混入外部配乐。
   - 混音时自动在 BGM `1650Hz` 处挖出 **`-6dB` 人声清晰度凹槽** 并叠加 FFmpeg `sidechaincompress`（人声激活时压至 `-18dB`，章节气口柔和回升 `+5.5dB`），输出 `48kHz / 320kbps` 清澈母带。
5. **反 AI 腔视觉与抽帧质量门禁（`audit.py`）**
   - `amv audit` 自动扫描 HTML 拦截 `#0F172A` 霓虹深蓝底、`border-left >= 3px` 月牙条、蓝紫渐变、霓虹外发光与 Emoji，并对成片执行多时间点 PPM 抽帧亮度/方差检测拦截黑帧坏帧。

---

## 系统架构

```text
manifest.json (章节 clauses[tts + sub] / 指标 / 渲染与配乐参数)
   │
   ├─► [1. narration.py]  逐句原子合成 (Yunxi +8%/+0%) -> 48kHz 中英死区收紧 (40ms/140ms) -> 帧级采样对齐
   │
   ├─► [2. beat_bgm.py]   纯Python合成或外部 BGM -> 1.65kHz -6dB 人声凹槽 EQ -> sidechaincompress (-18dB)
   │
   ├─► [3. renderer.py]   单进程 / 多进程 (--workers N) 无头 Edge/Chrome 逐帧驱动 renderSceneFrame(...)
   │                      └─► PNG 4:4:4 超采样 Lanczos (CRF 15) / 快速 JPEG -> H.264 + 48kHz 320k AAC
   │
   └─► [4. audit.py]      HTML 反 AI 腔 7 项红线扫描 + 成片 PPM 抽帧亮度均值/标准差与流规格终验
```

---

## 快速上手（Quickstart）

### 1. 安装与环境检测

```bash
git clone https://github.com/linxi27667/agent-motion-video.git
cd agent-motion-video
uv sync --dev
uv run amv detect
```

### 2. 一键初始化全屏暗黑无框字幕工程并渲染成片

```bash
# 生成默认全屏暗黑主题 (cinema) + 无黑底方框 8.5px 外描边悬浮字幕工程（如需纯白左栏双栏可加 --theme split）
uv run amv init --dir ./my_demo --title "My Open-Source Engine" --theme cinema

# 一键合成原子级零漂移解说 + 人声凹槽闪避 BGM + 1.5x 无损 PNG 超采样 1080p30fps 成片
uv run amv render \
  --manifest ./my_demo/manifest.json \
  --out ./my_demo/product_film.mp4 \
  --capture png \
  --supersample 1.5 \
  --workers 3 \
  --voice-only-out ./my_demo/product_film_voice_only.mp4

# 运行反 AI 腔 HTML 审计与成片抽帧质量门禁
uv run amv audit --video ./my_demo/product_film.mp4 --html ./my_demo/studio.html
```

> 离线无网或 CI 冒烟测试可加 `--tts-mode silent --capture jpeg --supersample 1.0`。

### 3. 为已有配音视频补加人声凹槽 + 动态侧链闪避配乐

```bash
uv run amv synth-bgm --out ./vibe_bgm.wav --duration 95 --beat-sec 1.0628
uv run amv mix-bgm \
  --video ./voice_video.mp4 \
  --bgm ./vibe_bgm.wav \
  --out ./final_with_bgm.mp4 \
  --under-voice-db -18.0 \
  --voice-only-out ./backup_voice_only.mp4
```

---

## CLI 命令参考

| 子命令 | 核心参数 | 用途说明 |
| :--- | :--- | :--- |
| `amv detect` | 无 | 检测 Python、内置 FFmpeg、Edge/Chrome 路径与中文字体 |
| `amv init` | `--dir <dir> [--theme cinema\|split] [--title <name>] [--force]` | 生成 `manifest.json` 与无框描边字幕 `studio.html` 脚手架 |
| `amv beat-grid` | `--duration <sec> [--beat-sec 1.0628] [--bpm <n>]` | 输出精确到毫秒的节拍点（Beats）与小节首拍（Bars）JSON |
| `amv synth-bgm` | `--out <wav> [--duration 30] [--beat-sec 1.0628]` | 纯 Python 生成零版权立体声 Vibe 极简电子背景乐 `.wav` |
| `amv mix-bgm` | `--video <in> --bgm <bgm> --out <out> [--no-vocal-pocket]` | 执行 `1.65kHz -6dB` 人声凹槽 EQ + FFmpeg 动态侧链闪避混音 |
| `amv render` | `--manifest <json> --out <mp4> [--capture png\|jpeg] [--supersample 1.5] [--workers N] [--speed 1.05]` | 原子级 `48kHz` 对齐与无头浏览器逐帧合成 H.264/AAC 成片 |
| `amv audit` | `[--video <mp4>] [--html <html>] [--samples 4]` | 校验成片流规格、抽帧排查黑帧坏帧，并扫描 HTML 反 AI 腔违规项 |

---

## 开发与测试

```bash
uv run ruff check .
uv run pytest -v
```

## License

Released under the [MIT License](LICENSE).
