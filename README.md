# agent-motion-video (`amv`)

[![CI](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml/badge.svg)](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1677FF.svg)](pyproject.toml)

**代码驱动的 30/60fps 产品演示视频自动剪辑与合成引擎**（Deterministic HTML5 Canvas + Headless Chromium/Edge + 播音级中文呼吸断句 TTS + Vibe-Coding 节拍对齐与侧链自动闪避混音）。

告别传统屏幕录制的鼠标抖动、加载转圈、字号模糊与音画错位——直接用声明式 `manifest.json` + 反 AI 腔 `studio.html` 画布，一条命令稳定直出 **1920x1080 30/60fps H.264 (`yuv420p`) + AAC (`192kbps`, `+faststart`)** 赛事路演与开源产品大片。

---

## 核心特性

1. **零掉帧确定性逐帧步进（Frame-Exact Headless Stepping）**
   - 通过 Playwright 驱动本机无头 Microsoft Edge / Google Chrome / Chromium，不依赖实时录屏时钟，逐帧调用 `window.renderSceneFrame(sceneKey, tLocal, subtitle, globalProgress)` 并通过 `image2pipe` 直喂 `imageio-ffmpeg` 编码器，100% 杜绝掉帧与画面撕裂。
2. **播音级中英文呼吸断句与舒适语速（`narration.py`）**
   - 自动保护 `1920x1080`、`30fps`、`H.264` 等技术标识符不被切断，将密集技术长句拆分为 **10–16 字自然呼吸短句**（舒适语速约 `3.8–4.2 字/秒`）。
   - 默认接入微软 `edge-tts` 清爽自然男声 `zh-CN-YunxiNeural`（`+0%` 原生自然语速，避免变调失真，靠短句气口控制节奏），支持片头吸气留白（`lead_in_sec`）与句尾呼吸留白（`tail_pad_sec`），并提供 `--tts-mode silent` 离线无网构建模式。
3. **Vibe-Coding 音乐节拍网格与零版权程序化极简电子 BGM（`beat_bgm.py`）**
   - 内置经典 Vibe-Coding / `"We Never"` 极简电子黄金律动网格（**`1.0628s` 单拍 / `4.2512s` 四拍小节 / `0.092s` 起拍偏移**，亦支持任意自定义 `--bpm`），自动将每个章节转场吸附至节拍点。
   - 纯 Python 标准库（`wave` + `array`）程序化合成双声道立体声极简电子背景乐（`Am7 -> Fmaj7 -> Cmaj7 -> G6` 低频脉冲 + 温暖小七和弦铺底 + 反拍律动 + 小节首拍泛音），**100% 零版权风险、零外部音频素材依赖**。
   - 基于 FFmpeg `sidechaincompress` 实现**动态侧链自动闪避**：人声解说响起时 BGM 自动平滑压低至 **`-18 dB`** 不抢词，章节呼吸间隙自然回升约 `+5.5 dB`，首尾自动淡入淡出，并支持同步导出纯人声备份轨（`--voice-only-out`）。
4. **反 AI 腔高清晰双栏画布与自动化抽帧门禁（`templates.py` + `audit.py`）**
   - 开箱自带**左栏 630px 瑞士平面纯白（`#FFFFFF`）高清晰信息区 + 右栏 1290px ISA-101 精密工业深灰（`#0E1013`）动态画布**模板。
   - 内置 `amv audit` 静态与动态双重门禁：自动拦截 Tailwind 霓虹深蓝底（`#0F172A` 背景）、粗左边框月牙条（`border-left >= 3px`）、蓝紫渐变、霓虹外发光与装饰性 Emoji，同时对成片自动抽帧检测黑帧、纯色坏帧与音视频编码流规格。

---

## 系统架构

```text
manifest.json (章节文案 / 指标 / 节拍参数)
   │
   ├─► [1. narration.py]  10-16字呼吸断句 -> edge-tts (Yunxi +0%) -> 句首句尾呼吸留白
   │
   ├─► [2. beat_bgm.py]   1.0628s 节拍吸附 -> 纯Python合成 Vibe BGM -> FFmpeg sidechaincompress (-18dB 闪避)
   │
   ├─► [3. renderer.py]   Headless Edge/Chrome (1920x1080) 逐帧调用 renderSceneFrame(tLocal)
   │                      └─► JPEG image2pipe -> libx264 (yuv420p, CRF 19) + AAC 192k (+faststart)
   │
   └─► [4. audit.py]      HTML 反 AI 腔规范扫描 + 成片多时间点 PPM 抽帧亮度/方差门禁校验
```

---

## 快速上手（Quickstart）

### 1. 安装

推荐使用 `uv`（Python `>= 3.11`，自带 `imageio-ffmpeg` 静态编码器，无需手动配置系统 FFmpeg PATH）：

```bash
git clone https://github.com/linxi27667/agent-motion-video.git
cd agent-motion-video
uv sync --dev
```

检查本机 Python、FFmpeg、无头浏览器（Edge / Chrome）与中文字体就绪状态：

```bash
uv run amv detect
```

### 2. 一键初始化演示工程并渲染成片

```bash
# 生成包含 3 个章节的 manifest.json 与反 AI 腔双栏画布 studio.html
uv run amv init --dir ./my_demo --title "My Open-Source Engine"

# 一键合成 TTS 解说 + Vibe 卡点电子 BGM + 1080p 30fps 成片（并保留纯人声备份）
uv run amv render \
  --manifest ./my_demo/manifest.json \
  --out ./my_demo/product_film.mp4 \
  --voice-only-out ./my_demo/product_film_voice_only.mp4

# 运行反 AI 腔 HTML 审计与成片抽帧质量门禁
uv run amv audit --video ./my_demo/product_film.mp4 --html ./my_demo/studio.html
```

> 离线无网环境或 CI 快速冒烟测试可加 `--tts-mode silent`，按舒适阅读语速自动估算各章节时长并对齐节拍网格。

---

## Vibe-Coding 节拍网格与外部视频自动闪避混音

除了从头渲染画布视频，`amv` 还可作为独立的 **Vibe-Coding 配乐合成器与智能侧链混音器** 为任意已有录屏或配音视频加配乐：

```bash
# 1. 计算 60 秒视频的 1.0628s 黄金节拍点与 4.2512s 小节时间表
uv run amv beat-grid --duration 60 --beat-sec 1.0628 --offset-sec 0.092

# 2. 纯 Python 合成 65 秒零版权 Vibe-Coding 极简电子立体声 BGM
uv run amv synth-bgm --out ./vibe_bgm.wav --duration 65 --beat-sec 1.0628

# 3. 为任意已有解说视频混入自动侧链闪避 BGM（人声下自动压至 -18dB，无损复制视频流）
uv run amv mix-bgm \
  --video ./voice_video.mp4 \
  --bgm ./vibe_bgm.wav \
  --out ./final_with_bgm.mp4 \
  --under-voice-db -18.0 \
  --voice-only-out ./backup_voice_only.mp4
```

---

## 反 AI 腔高清晰视频视觉规范（Anti-AI-Slop Rules）

工程内置的 `studio.html` 与 `amv audit --html` 严格执行以下 6 条高信噪比视觉红线：

| 维度 | 强制标准 | 严禁出现的 AI 腔特征 |
| :--- | :--- | :--- |
| **左栏规格区** | 瑞士平面纯白 `#FFFFFF` + `1px solid #E5E7EB` 细线网格 | Tailwind `#0F172A` 深蓝霓虹底、毛玻璃发光卡片 |
| **右栏主舞台** | ISA-101 精密仪器中性深灰 `#0E1013` + `#15181D` 顶栏 | 蓝紫粉斜向渐变背景、满屏大面积刺眼荧光色 |
| **强调色控制** | 全局单一主功能色 `#1677FF` + 语义绿 `#059669` / 琥珀 `#D97706` | 彩虹渐变字、超过 2 种竞争高饱和装饰色 |
| **边框与卡片** | `1px` 极细分割线，`2x2` 紧凑指标矩阵 | `border-left: 4px solid` 粗左边框月牙引用条 |
| **数字与排版** | 全局开启 `font-variant-numeric: tabular-nums` 等宽数字 | 动态帧计数时数字宽度跳动、装饰性 Emoji 图标轰炸 |
| **帧步进契约** | 纯函数 `window.renderSceneFrame(sceneKey, tLocal, sub, gp)` | 依赖 `setInterval` / `requestAnimationFrame` 不可复现实验时钟 |

---

## CLI 命令参考

| 子命令 | 核心参数 | 用途说明 |
| :--- | :--- | :--- |
| `amv detect` | 无 | 检测 Python、内置 FFmpeg、Edge/Chrome 路径与中文字体 |
| `amv init` | `--dir <dir> [--title <name>] [--force]` | 生成可直接渲染的 `manifest.json` 与 `studio.html` 脚手架 |
| `amv beat-grid` | `--duration <sec> [--beat-sec 1.0628] [--bpm <n>]` | 输出精确到毫秒的节拍点（Beats）与小节首拍（Bars）JSON |
| `amv synth-bgm` | `--out <wav> [--duration 30] [--beat-sec 1.0628]` | 纯 Python 生成零版权立体声 Vibe 极简电子背景乐 `.wav` |
| `amv mix-bgm` | `--video <in> --bgm <bgm> --out <out> [--under-voice-db -18]` | 对任意音视频执行 FFmpeg 动态侧链压缩闪避混音与淡入淡出 |
| `amv render` | `--manifest <json> --out <mp4> [--fps 30] [--tts-mode edge\|silent]` | 无头浏览器逐帧驱动 Canvas 合成 1080p H.264/AAC 成片 |
| `amv audit` | `[--video <mp4>] [--html <html>] [--samples 4]` | 校验成片流规格、抽帧排查黑帧坏帧，并扫描 HTML 反 AI 腔违规项 |

---

## 开发与测试

```bash
uv run ruff check .
uv run pytest -v
```

## License

Released under the [MIT License](LICENSE).
