# agent-motion-video

[![CI](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml/badge.svg)](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1677FF.svg)](pyproject.toml)

**让 AI Agent 像写代码一样编译高清技术教程与演示大片。**  
把口播文案、真实图纸/截图和可复用动画镜头编译成帧精确的 **1080p H.264 / AAC MP4 + 同名 SRT 字幕 + 纯人声母版**。改一句口播，全部镜头切点、按词高亮字幕、配乐闪避与提示音自动重算。

---

## 真实实战成片（v1.1 教程模式产出）

下方 6 帧直接截取自本引擎实战产出并公开发布的硬核教程成片《用 DeepSeek 画板，我为什么先让它只画原理图？》（3 分 10 秒 · 1080p30 · 5,701 帧 · 102 条按词同步字幕）：

![Real-world V6 tutorial showcase](docs/showcase-v6-real.jpg)

## 仓库内置 5 幕旗舰样片（一条命令本地复现）

不想找外部素材？仓库自带零隐私、零版权依赖的 **[5 幕 Codex 风格旗舰样片](examples/tutorial/)**（融合自定义 `shots.js` 动效与零代码 `ports.svg` 自动缩放框选）：

![Built-in 5-act tutorial sample](docs/showcase-tutorial.jpg)

---

## 为什么用代码编译视频，而不是录屏 / 手剪？

| 维度 | 传统录屏 + 手剪 | `agent-motion-video v1.1` |
| :--- | :--- | :--- |
| **改一句话的代价** | 重录、重对齐字幕、重切转场 | 改 `manifest.json` 一行文字，时间轴/字幕/提示音自动重算 |
| **画质与稳定性** | 鼠标抖动、界面杂乱、压缩发糊 | Chromium/Edge 逐帧 PNG 渲染，文字锐利、0 抖动 |
| **讲解图纸与界面** | 手动打关键帧缩放与画框 | `focus` / `mark` 填原图像素坐标即可平滑推镜框选 |
| **音频与二创交付** | 手工拉包络、字幕单独导出 | `amv soundtrack` 先试听再渲染，一键同出混音版、纯人声版与精确 SRT |
| **AI 协同** | 无法由编程 Agent 端到端交付 | 内置 [AGENTS.md](AGENTS.md) 与 `styleframes` / `audit` 门禁，Agent 自主写剧、审图、出片 |

---

## 两种创作模式怎么选？

| 模式 | 创建命令 | 适用场景 | 核心特色 |
| :--- | :--- | :--- | :--- |
| **教程模式（v1.1 主推）** | `amv author --profile tutorial` | 技术教程、原理图/代码/软件界面讲解、工程复盘 | 整段自然朗读按词切字幕、`**关键词**` 自动标黄、分幕配乐曲线 + 提示音、`amv soundtrack` 先试听、`figure` 声明式缩放与 `shots.js` 混排 |
| **原创电影模式（v1.0）** | `amv author --look <母体>` | 硬核科普、产品概念片、品牌故事 | 双层 **WebGL2 + 2D Canvas** 舞台、`amv_craft.js` 4 套电影母体（`studio_dark` / `editorial_paper` / `optical_macro` / `ink_gold`）与子帧运动模糊 |

---

## 两条最短上手路径

### 方式 A：直接让 AI Agent 帮你做（推荐）

把本仓库交给 **Codex / Claude Code / Cursor**，它会自动读取 [AGENTS.md](AGENTS.md) 遵循「写分镜 → `soundtrack` 试听 → `styleframes` 定妆审图 → `audit` 门禁 → `render` 出片」流水线。直接发这段指令即可起步：

```text
用 agent-motion-video 的 tutorial 模式，帮我做一支 60 秒横屏技术教程视频，主题是「<你的主题>」。
先把核心素材放到工程目录，遵循 5 幕结构（悬念开场 → 反例划掉与正确做法 → 表格/数据核对 → 图纸局部框选 → 诚实局限与互动提问）。
先输出 soundtrack 试听与 styleframes 定妆图给我验收，通过 audit 门禁后再渲染正式成片与纯人声版。
```

### 方式 B：3 步在本地跑通内置 5 幕旗舰样片

```powershell
uv sync --locked --dev
uv run amv author --profile tutorial --dir ./lesson --title "用 DeepSeek 画板，为什么先只画原理图？" --aspect 16:9
Copy-Item examples/tutorial/manifest.json,examples/tutorial/ports.svg,examples/tutorial/shots.js -Destination ./lesson

# 1) 不启动浏览器，先试听混音 / 纯人声并检查 SRT 字幕（离线可用 --tts-mode silent）
uv run amv soundtrack --manifest ./lesson/manifest.json --out-dir ./lesson/listen

# 2) 秒出定妆静帧与布局/动效门禁
uv run amv styleframes --manifest ./lesson/manifest.json --out ./lesson/style.jpg --samples-per-scene 2
uv run amv audit --manifest ./lesson/manifest.json --check-layout --check-motion

# 3) 正式渲染 1080p 成片 + 纯人声母版 + 关键帧抽检
uv run amv render --manifest ./lesson/manifest.json --out ./lesson/final.mp4 --voice-only-out ./lesson/dry.mp4 --capture png --workers 2
uv run amv contact-sheet --video ./lesson/final.mp4 --out ./lesson/frames.jpg --cols 3 --rows 2
uv run amv audit --video ./lesson/final.mp4 --expected-width 1920 --expected-height 1080
```

> 机器仅安装 Playwright 而未安装本地 Edge/Chrome 时，先执行 `uv run playwright install chromium`。

---

## CLI 命令一览

| 命令 | 用途 |
| :--- | :--- |
| `detect` | 检查 FFmpeg、渲染浏览器与中文字体 |
| `author` / `init` | 创建教程或原创工作室 / 内置主题演示 |
| `soundtrack` | 教程工程先试听，导出 `mix.wav`、`voice.wav`、`captions.srt` 与 `timeline.json` |
| `styleframes` | 秒级导出各幕定妆静帧，先审美术再花时间全片渲染 |
| `audit` / `contact-sheet` | 检查 JS 报错、字幕行数、文字压框、低动效与成片流规格 / 导出关键帧拼图 |
| `render` | 逐帧渲染 1080p H.264 + AAC 成片，支持 `--voice-only-out` 纯人声母版与多进程并行 |
| `director-brief` / `spec` | 导出编导叙事建议 / 内置 `AMVKit` 图元接口契约 |
| `beat-grid` / `synth-bgm` / `mix-bgm` | 查节拍 / 合成配乐 / 为已有成片无损混音 |

---

<details>
<summary><b>进阶手册：教程模式参数（配音缓存、原生图纸取景、已有录音词表与提示音）</b></summary>

- **整段连读与字幕标黄**：把连续说完的一段放进同一个场景，引擎按原文拼接 `clauses[].tts`（请保留标点与英文空格）；`sub` 写更短的屏幕字幕，用 `*关键词*` 包裹自动标黄（导出的 `.srt` 自动去除星号）。
- **声明式图纸取景 + 手写镜头混排**：场景设置 `figure` 指向项目目录内图片/SVG，每句用 `focus`（镜头窗口）和 `mark`（高亮框）填原图像素 `[左, 上, 宽, 高]`；只需对复杂幕在 `shots.js` 编写同名回调，未写回调的幕自动走 `tutorial.js` 原生取景（详见 [examples/tutorial/](examples/tutorial/)）。
- **语音节奏与缓存**：默认使用 `zh-CN-YunxiNeural`（`+5%` 整段合成，`render.speed = 1.055` 仅作用于语音，内置配乐保持原速）。合成结果按音色/语速/台词缓存于 `.amv_cache/paragraph`，只调 `music_gain` 或字幕无需重跑 TTS；断网排片可传 `--tts-mode silent`。
- **分幕配乐与提示音**：`bgm.gain` 默认 `0.315`，支持在幕首通过 `scene.music_gain` 平滑过渡；在幕或句上设 `accent`（`step` / `cut` / `keys` / `confirm` / `ready`）自动叠加提示音（仅混入带配乐版，不污染纯人声版）。
- **导入已有实录人声**：给场景配置 `"recording": {"file": "take.mp3", "marks": "take.json"}`，词表格式为 `[["两个", 0.10, 0.28], ["接口", 0.38, 0.32]]`（原音频秒数）；分词不一致时可在对应句指定 `word_index`（从 0 计）。

</details>

<details>
<summary><b>进阶手册：原创电影模式（WebGL2 / Look-Dev / 其他内置示例）</b></summary>

```powershell
uv run amv author --dir ./film --title "你想讲清楚的问题" --aspect 16:9 --look optical_macro
```

- **四套视觉母体**：`studio_dark`（精密工业暗室）、`editorial_paper`（编辑部纸感）、`optical_macro`（暗调光学微距）、`ink_gold`（东方水墨流金），可在单幕 `scenes[i].look` 覆写，或在 `render.motion_blur_samples` 开启子帧运动模糊。
- **内置创作工具**：`shots.js` 回调除 `ctx / width / height / t / cueIndex / cueProgress` 外，可直接调用 `shader.preset('volumetric_fog' | 'studio_backdrop' | 'ink_wash' | 'caustics_optics', ...)`、`gl`、`craft.fx.*` 与 `craft.type.*`。
- **其他内置对照示例**：
  - [《浴室镜子为什么会起雾？》](examples/mirror/)：原创 16:9 科普样片（`atomic` 模式 + 默认云希与配乐）。
  - [《电梯明明在上升，为什么你反而变轻？》](examples/elevator/)：9:16 竖屏科普参考样片。
  - 旧版 `amv init --theme cinema|vibe|split` 及既有 `manifest.json` 保持 100% 向后兼容。

</details>

## 开发与测试

```powershell
uv run ruff check .
uv run pytest -q
```

[MIT](LICENSE)
