# agent-motion-video

[![CI](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml/badge.svg)](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml)
[![Release v2.2.0](https://img.shields.io/badge/Release-v2.2.0-0E6B47.svg)](https://github.com/linxi27667/agent-motion-video/releases/tag/v2.2.0)
[![Pages Showcase](https://img.shields.io/badge/Showcase-GitHub%20Pages-9A5B13.svg)](https://linxi27667.github.io/agent-motion-video/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1677FF.svg)](pyproject.toml)

**让 AI Agent 像写代码一样编译高清技术教程与演示大片。**  
把口播文案、真实图纸/截图、实拍素材、3D 模型和 26 套可复用动画镜头编译成帧精确的 **1080p H.264 / AAC MP4 + 同名 SRT 字幕 + 纯人声母版**。改一句口播，全部镜头切点、按词高亮字幕、配乐 RMS 侧链闪避与立体声提示音自动重算。

> **在线离线双用展示页（Zero-CDN GitHub Pages）**：[https://linxi27667.github.io/agent-motion-video/](https://linxi27667.github.io/agent-motion-video/)（源码见 [`docs/index.html`](docs/index.html)，内含交互式混合时间轴拖动器、RMS 闪避包络曲线、3D 投影演示与 26 套镜头配方检索目录）。

## v2.2.0 Incremental Scene Render Cache · Multi-Aspect Auto-Reframe · 13 Stdio MCP Tools

详见 [`docs/AGENT_DIRECTOR_CHARTER.md`](docs/AGENT_DIRECTOR_CHARTER.md) 与 [`AGENTS.md`](AGENTS.md)。默认入口彻底去模板化，把构图、色彩、运镜、Shader、节奏和声音 100% 交还给 AI 导演，引擎只提供 **真舞台 · 真时钟 · 真混音 · 真眼 · 真闸**，并在 **v2.2.0** 攻克日常高频迭代与多平台分发两大瓶颈：

1. **内容寻址增量场景渲染缓存（`scene_cache.py` / `--cache-dir` / `--no-cache`）**：按每幕 Manifest 切片、音频/字幕时序、词法隔离的 `shots.js` 单幕函数体、`studio.html` 及引用素材计算 SHA-256 指纹；10 幕大片修改 1 幕后重渲染仅重跑脏幕，其余干净幕直接通过 FFmpeg `-c:v copy` 无损拼接，并在 CLI / MCP JSON 输出完整 `scene_cache` 命中率与省帧遥测。
2. **一稿多端自适应重构图与封面提取（`reframe.py` / `amv reframe` / `amv_reframe`）**：从同一份 Open Director `manifest.json` 零拷贝直出 **`16:9`（1920×1080 B站/YouTube）**、**`9:16`（1080×1920 抖音/Shorts，含顶栏/右侧交互列/底部文案安全区与可选 `--safe-zone-overlay` 预览辅助线）**、**`1:1` 方形** 及 **`3:4` / `4:3` / `16:9` 高清封面静帧**，无需复制工程目录。

```powershell
uv sync --locked --dev
uv run amv doctor
uv run amv mcp --schema-stats
uv run amv spec
uv run amv author --dir film --title "片名"
uv run amv timeline --manifest film/manifest.json --out film/timeline.json --tts-mode silent
uv run amv probe --manifest film/manifest.json --scene opening --samples 4 --out film/probe_open.jpg
uv run amv render --manifest film/manifest.json --scene opening --out film/opening.mp4 --tts-mode silent
uv run amv soundtrack --manifest film/manifest.json --out-dir film/listen --tts-mode edge
uv run amv audit --manifest film/manifest.json --check-layout --check-motion
# 增量场景缓存渲染（自动跳过未改动幕，可指定 --cache-dir 或 --no-cache 强制全渲）
uv run amv render --manifest film/manifest.json --out film/final.mp4 --voice-only-out film/dry.mp4 --capture png
# 一稿多端自适应重构图（16:9 + 9:16 抖音安全区 + 3:4 / 4:3 封面静帧）
uv run amv reframe --manifest film/manifest.json --out-dir film/exports --profiles bilibili_16x9,douyin_9x16,cover_3x4,cover_4x3
uv run amv audit --video film/final.mp4
```

### 1) 零依赖 Stdio MCP Server（`amv mcp` · 13 工具）

基于纯 Python 标准库实现的 JSON-RPC 2.0 Stdio MCP 服务（协议版本 `2024-11-05`），暴露 **13 个精选 Open Director 工具**，总 Schema 仅 **9,132 B（8.92 KB / ~2,283 tokens）**，可直接接入 Claude Code / Cursor / Codex / Antigravity：

```json
{
  "mcpServers": {
    "agent-motion-video": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/agent-motion-video", "amv", "mcp"]
    }
  }
}
```

- **13 个精选工具**：`amv_doctor`、`amv_spec`、`amv_author`、`amv_timeline`、`amv_probe`、`amv_soundtrack`、`amv_audit`、`amv_render`（支持 `use_cache`/`cache_dir` 增量缓存遥测）、`amv_reframe`（多比例视频与封面一键导出）、`amv_recipes`、`amv_reverse_plan`、`amv_styleframes`、`amv_render_3d`。
- 运行 `uv run amv mcp --schema-stats` 可随时查验工具列表与 Schema 字节预算。

### 2) Open Director 核心底座与 26 套高工艺镜头配方

- **极简开放工程（`profile: "open"`）**：仅生成 `manifest.json`、`studio.html`、`amv_3d.js`、`shots.js`（零强制进度条、零强制后期、默认 `speed=1.0` / `rate="+0%"`），`#gl-canvas` 直接开放给 `AMV3D.stage` / 原生 WebGL2。
- **混合自由时间轴（`sync_mode: "timeline"`）**：同一部片内自由混排纯视觉无口播幕（仅 `duration_sec`）、逐词配音幕（`clauses`）、有口播无字幕（`sub: ""`）与纯字幕无口播（`tts: ""`），并向 `shots[key]` 注入 `timeSec`、`durationSec`、`globalSec`、`totalSec`、`frame`、`fps`、`cuts`。
- **真混音与自定义音效**：内置真实人声 RMS 侧链闪避（`bgm.ducking`）、可配 `audio.limiter`（`transparent`/`soft_clip`/`none`）、`bgm.outro_fade_sec`、`tts.tighten_pauses` / `tts.voice_eq` 开关，以及支持声像定位的声明式 `sfx` 轨道（任意本地 `.wav`/`.mp3`）。
- **定点探针与单幕快渲**：`amv probe` 支持 `--frames`、`--scene`、`--at`、`--grid`；`amv render --scene <key>` 秒级导出单幕切片预览。
- **分层门禁与 3D 尺子**：`canvas_text_audit.js` 支持 `ctx.clip()` 裁剪栈与单幕 `audit` 豁免；`open` 模式下 CSS 审美正则与静态停顿降级为 `advisories`（技术硬闸仅拦 JS 报错、音画漂移与损坏帧）；`AMV3D` 增补 `Mesh.quad`/`Mesh.box`/`Mesh.disc`、`AMV3D.project()` 与透明 `stage(..., { alpha: true })`。
- **32 套 Canvas 2D 镜头配方库（v2.2.0 硬件/EDA 发布会扩容 +6 套）**：在 26 套通用电影配方基础上新增 6 套硬核嵌入式与 EDA 发布会镜头——`pcb_layer_peel_compare`（四层板铜层剥离对照）、`mcu_register_bitfield`（MCU 32 位寄存器位域高亮）、`logic_analyzer_trace`（多通道逻辑分析仪/示波器波形与协议解析追踪）、`waterfall_cost_perf`（BOM 成本/性能瀑布对比图）、`architecture_dataflow_pulse`（多总线架构数据流脉冲）与 `terminal_stream_typewriter`（双栏终端命令与实时 RTT 日志打字机面板），全部零 CDN 并支持 `amv recipes categories|list|show|arc`。
- **渲染前静态脚本与音画质检（`amv audit --check-script` / `amv_audit check_script=true`）**：零浏览器、零 TTS 毫秒级预检字幕时长与配音语速匹配（CPS 过快/停顿过长/闪屏）、2 行安全区与窄屏文本溢出预算、长无标点气口预警以及总/单幕音画时长偏差（含 `timeline.json` 帧量化、SFX 越界、裁剪素材与本地 BGM 长度核验）。
- **向后兼容**：既有 `--profile tutorial|launch`、`--blank`、`--mode`、`--theme/--palette` 与 `amv spec --legacy-amvkit` 均保留按需显式调用。

## 从一句话开始原创电影 · v1.3

给能操作本地项目的模型一句话即可。示例提示词如下。

> 用 AgentVideo 从空白项目创作一部原创游戏电影，题材、美术、素材、动作、镜头和声音由你决定，看完关键帧后自行改进，交付成片和可编辑工程。

`amv spec --blank` 只介绍接口，不带示例剧情、色板或分镜。`amv author --blank` 创建空白固定时间轴，不放入示例角色、旁白或配乐。每个场景在 `manifest.json` 提供 `key` 和 `duration_sec`，再在 `shots.js` 定义对应的函数。用 `audio.voice_track` 指向项目内的完整混音即可配乐。原来的三种模式仍可使用。

```powershell
uv sync --locked --dev
uv run amv spec --blank --topic "自定主题"
uv run amv author --blank --dir film --title "片名"
# 编写 film/manifest.json 和 film/shots.js 后预览
uv run amv styleframes --manifest film/manifest.json --samples-per-scene 3 --out review.jpg
uv run amv audit --manifest film/manifest.json --check-cinema
uv run amv render --manifest film/manifest.json --capture png --out film.mp4
```

### 自选素材与渲染

新项目可选用 `window.AMV3D`。可以只借用摄影或动作函数，也能直接使用 Canvas、WebGL2、自定义 GLSL 或自带渲染库。使用本地资产时，在清单顶层添加 `"studio_assets": {"shell": "art/shell.obj", "albedo": "art/surface.png"}`，渲染器会在 `prepareStudio` 前读取显式声明的项目内文件。用 `amvAssets.get("albedo").url` 加载图片，用 `.bytes` 获取二进制，用 `.text()` 读文本。自带加载器可解析其他格式。请使用有权使用的素材。

例如在空白项目添加 `"scenes": [{"key":"orbit","duration_sec":4}]`。下面的 `shots.js` 可独立运行。若已声明模型，便会选用它。

```js
let draw;
window.prepareStudio = m => {
  const mesh = new AMV3D.Mesh();
  const shell = window.amvAssets?.get("shell");
  if (shell) mesh.obj(shell.text(), { material: [.24, .76, 0], color: 0xd97c46 });
  else mesh.ring([0,0,0], [0,0,1], 1, .22, 0xd97c46, "brass");
  const surface = document.createElement("canvas");
  surface.width = m.width;
  surface.height = m.height;
  const render = AMV3D.stage(surface, { shell: mesh });
  draw = (ctx, t) => {
    const lens = AMV3D.camera([0, .6, 5], [0,0,0], { mm: 39 });
    render(lens, { shell: { rotation: [.6, t * Math.PI, .1] } });
    ctx.drawImage(surface, 0, 0);
  };
};
window.shots = { orbit({ctx, t}) { draw(ctx, t); } };
```

- `Mesh` 支持曲面、球体、变径管、环与静态 OBJ。OBJ 支持 UV、法线、负索引与凸多边形扇形剖分，复杂凹面请先三角化。材质可用名称或自定粗糙度、金属度、发光强度。默认光照不解析 MTL、骨骼或贴图。
- `stage(canvas, models, {vertex, fragment})` 可替换着色器。绘制时第三个参数可调 `key, flux, sky, ground, haze, density, exposure, background`，结束可调用 `draw.dispose()`。镜头的 `focus` 和 `aperture` 可供自定义景深处理使用。默认材质使用近似环境光和微表面高光，不含阴影贴图。
- `spline`、`spring`、`follow` 和 `chain` 按时间求值。跟随函数和链条可能采样负时间，按需将轨迹起点前的值设为初始姿态。避免依赖上一帧的可变状态，以便乱序定位和并行导出。
- `--check-cinema` 对画布中心区域抽样，记录亮度分位数与相邻样本变化。低对比度、明暗极端、可能静止及大幅变化仅供回看。抽样无法判断解剖、穿模、创意或真实感，也不覆盖所有 DOM 元素。单独使用时，缺少浏览器、执行错误等技术故障仍会报错。显式追加旧的严格检查选项可沿用原判定。

### 深海样片《听潮》

```powershell
uv run amv showcase --example ocean --out Soundings.html
uv run amv author --example ocean --dir ocean --title "听潮"
uv run amv render --manifest ocean/manifest.json --out Soundings.mp4 --capture png
```

单文件 HTML 可离线播放、拖动、开关声音和全屏，需要 WebGL2。可编辑项目分为造型 `models.js`、水体与光照 `render.js`、摄影与时间轴 `shots.js`。可在各镜头 `cinema` 对象调整 `density`、`power`、`exposure` 或 `tint`。混音由 [ocean.py](src/agent_motion_video/ocean.py) 合成。示例专属的镜头、形变和材质规则只存在于该样片中。改编《断电》时，删除清单中的 `"example": "sector-07"` 即可自行定义同名的场景参数。离线播放页使用内置原版，改编工程通过自己的清单预览及导出。


## 三种视频模式 · v1.2

先运行 `uv sync --locked --dev`，再运行 `uv run amv showcase --out AgentVideo.html`。用浏览器打开 HTML 即可离线切换三部样片。播放页会按窗口宽高重新构图，默认静音。三维片有灯光闪烁和突然靠近的怪物，需要 WebGL2。

| 选项 | 样片 | 怎样改编 |
| --- | --- | --- |
| `--mode explainer` | 日食是怎样发生的？ | 用 `clauses` 编写配音和字幕，按 `cueIndex` 与 `cueProgress` 驱动图示，默认云希配音及原有音乐。 |
| `--mode animation` | 逐萤 | 为狐狸设计跳跃轨迹、落地缓冲、前后景视差和萤火运动，按事件帧对齐配乐。 |
| `--mode cinematic` | [断电](examples/sector-07/) | 用代码构建空间、材质、投影和人体视角运动。可实时调节地面积水、雾气、手电和手持幅度。 |

```powershell
uv run amv modes
uv run amv spec --mode cinematic --topic "断电"
uv run amv author --mode cinematic --dir ./sector --title "断电"
uv run amv styleframes --manifest ./sector/manifest.json --out ./sector/frames.jpg --samples-per-scene 3
uv run amv audit --manifest ./sector/manifest.json --check-layout --check-motion
uv run amv render --manifest ./sector/manifest.json --out ./sector/final.mp4 --quality fine
uv run amv audit --video ./sector/final.mp4 --expected-width 1920 --expected-height 1080
```

指定模式会创建一套可编辑样片，默认横屏，支持 `--aspect 9:16`。标题只设置项目名，创作新题材时请同步改编分镜、脚本和音轨。省略 `--mode` 时保留原来的空白工作室和默认竖屏。教程仍使用单独的 `--profile tutorial`。放映室展示内置示例，自己的工程用 `styleframes` 和 `render` 查看。

动画和三维样片采用 `sync_mode: "fixed"`。每幕按 `duration_sec` 计算帧数，`events[].frame` 为从 0 开始的幕内帧号，审片时检查该帧及前后相邻帧。项目内的 `audio.voice_track` 可放完整声音，导出自动截断或补静音。两条样片音轨由配套的 JavaScript 合成。讲解片正式导出默认需要联网合成语音，可以用 `--tts-mode silent` 离线排片。

`--quality draft` 使用 JPEG 传帧，`--quality fine` 使用 PNG 传帧，显式指定的 `--capture` 优先。三维样片在草稿档按 0.67 倍边长绘制，精修档用 1.35 倍和三次快门采样。自定义镜头可读取 `render.scene_scale` 和 `render.shutter_samples`。已经使用镜头内快门采样时，建议保持工作室层的 `motion_blur_samples` 为 1，避免重复采样。

## 教程视频 · v1.1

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
| `detect` / `doctor` | 检查 FFmpeg、渲染浏览器、中文字体、Voicebox、Blender、配方数与 MCP Schema 预算 |
| `mcp` | 启动零依赖 Stdio JSON-RPC 2.0 MCP 服务（13 个精选工具，`--schema-stats` 查字节预算） |
| `reframe` | 一稿多端自适应重构图（`16:9` B站/YouTube、`9:16` 抖音安全区、`1:1`、`3:4`/`4:3` 封面静帧，支持 `--safe-zone-overlay` / `--plan-only` / `--stills-only`） |
| `timeline` / `probe` | 无浏览器解析混合时间轴 / 定点抽帧预览（`--frames`、`--scene`、`--at`、`--grid`） |
| `author` / `init` | 创建教程、空白电影、三模式样片或原创工作室 / 内置主题演示 |
| `modes` / `showcase` | 列出电影模式 / 导出离线可切换放映室 HTML |
| `soundtrack` | 教程工程先试听，导出 `mix.wav`、`voice.wav`、`captions.srt` 与 `timeline.json` |
| `styleframes` | 秒级导出各幕定妆静帧，先审美术再花时间全片渲染 |
| `audit` / `contact-sheet` | 检查 JS 报错、字幕行数、文字压框、低动效与成片流规格（支持 `--check-cinema` 软提示）/ 导出关键帧拼图 |
| `render` | 逐帧渲染 1080p/4K H.264 + AAC 成片，内置内容寻址增量场景缓存（`--cache-dir` / `--no-cache`），支持 `--voice-only-out`、`--quality draft\|fine`、`--tts-mode edge\|voicebox\|auto\|silent` 与多进程并行 |
| `footage` | 实拍素材剪辑原语（`probe` / `trim` / `concat` / `grade` / `align-audio` / `compose` / `render-edl`），支持变速、30ms 防爆音淡入淡出、自动调色、代码动效叠加与 `-14 LUFS` 响度规范 |
| `reverse` | 参考视频逐镜头逆向拆解（纯 FFmpeg + NumPy），输出可编辑的 `amv-studio-1` `manifest.json` 骨架、节奏报告与可选 `shots.js` |
| `recipes` | 浏览内置 26 套零依赖 Canvas 2D 镜头配方与参数 Schema，以及 4 段 `promo-energy-arc` 节奏模板（`list` / `show` / `arc` / `categories`） |
| `tts` | 探测本地 Voicebox 服务健康与可用音色（`probe` / `voices`），离线自动优雅回退至 `edge` 或 `silent` |
| `director-brief` / `spec` | 导出编导叙事建议 / 内置 `AMVKit` / `AMV3D` / 融合能力接口契约 |
| `beat-grid` / `synth-bgm` / `mix-bgm` | 查节拍 / 合成配乐 / 为已有成片无损混音 |

---

## 满屏发布会导演模式 · 原生视频轨 · Blender 3D 棚拍桥（v1.4）

摆脱固定“左文右框”限制，直接把 60fps 实机录屏、Blender 3D 镜头、高清 SVG 推镜与 Before/After 滑动对比做成 100% 满屏电影大片：

```powershell
# 1) 创建无约束满屏发布会工程（默认 16:9，支持 9:16）
uv run amv author --profile launch --dir ./launch_film --title "My Product Launch"

# 2) （可选）自动 3D 棚拍渲染出 1080p MP4（无 Blender 可加 --dry-run 或 --fallback-webgl）
uv run amv render-3d --model board.glb --out ./launch_film/orbit.mp4 --camera turntable --material pcb_dark_gold --duration 5 --fps 30

# 3) 秒出定妆帧、检查布局动效、渲染成片与验流
uv run amv styleframes --manifest examples/launch/manifest.json --out ./launch_style.jpg --samples-per-scene 2
uv run amv audit --manifest examples/launch/manifest.json --check-layout --check-motion
uv run amv render --manifest examples/launch/manifest.json --out ./launch.mp4 --tts-mode silent --capture png
```

- **原生 `scene.video` 真实视频轨**：支持本地 `.mp4/.webm/.mov`，配置 `trim: [start, end]`、`speed`（`0.25x–8.0x`）、`fit: "cover"|"contain"`、`crop: [x,y,w,h]`、`loop` 与 `audio_gain`（默认静音；大于 `0` 时混入成片且不污染纯人声母版）。底层由 FFmpeg 合成视频，顶层由 Chromium 透明 PNG 无损叠加矢量标注与电影字幕。
- **4 种全屏算子（`window.AMVLaunch`）**：`full_bleed`（满屏视频/图 + 悬浮 `callout` 红圈引线与 HUD 角标）、`split_wipe`（Before / After 满屏滑动对比）、`cinema_pan`（全屏图纸推镜 + 聚光灯压暗）、`hero_kpi`（`obsidian_gold` / `apple_white` / `cobalt_tech` 发布会大字数据卡）。
- **平滑跨幕转场（`scene.transition`）**：支持 `cut`、`crossfade`、`zoom_through`、`wipe`（`left|right|up|down`），自动补齐尾帧重叠，总时长与音轨保持零误差锁帧。
- **内置可跑示例**：[examples/launch/](examples/launch/)。

## 融合工作流：实拍剪辑 · 逆向拆解 · 镜头配方 · 本地配音

1. **实拍素材 + 代码动效混排（源自 `video-use`，MIT）**
   ```powershell
   uv run amv footage probe --input raw.mp4
   uv run amv footage trim --input raw.mp4 --out seg1.mp4 --start 2.0 --end 8.5 --speed 1.25 --grade auto --width 1920 --height 1080 --fps 30
   uv run amv footage concat --inputs seg1.mp4 broll.mp4 --out joined.mp4 --width 1920 --height 1080 --fps 30
   uv run amv footage compose --base joined.mp4 --overlay title.mp4 --out mixed.mp4 --start 1.0 --subtitles captions.srt --loudnorm
   uv run amv footage render-edl --edl edl.json --out final.mp4
   ```
   支持旋转感知、HDR 探测、无音轨自动补立体声静音、混合分辨率/采样率自动归一化拼接、`signalstats` 自动调色（`subtle` / `neutral_punch` / `warm_cinematic` / `auto`）、PTS 偏移叠加与 UTF-8 中英文字幕置顶烧录。

2. **参考视频逐镜头逆向拆解（源自 `rea-video`，Apache-2.0）**
   ```powershell
   uv run amv reverse --video ref.mp4 --out ./remake/manifest.json --breakdown-out ./remake/breakdown.json --write-shots
   uv run amv styleframes --manifest ./remake/manifest.json --out ./remake/style.jpg --samples-per-scene 2
   ```
   纯 `imageio-ffmpeg + numpy`（零 OpenCV 依赖）识别硬切、跳切、等亮度换色切点（isoluminant color swap）、黑/白淡入淡出（自动消除渐变斜坡误报）、叠化、擦除与闪白，并扫描容器元数据签名与 GB 45438-2025 隐式 AIGC 标识。启用 `--write-shots` 时同步补齐 `studio.html` / `amv_craft.js` / `amv_recipes.js` / `amv_3d.js`，拆解完即可直接预览与审图。

3. **26 套电影级 Canvas 2D 镜头配方库（原 16 套源自 `video-shotcraft`，v2.1 扩容 +10 套 Open Director 配方）**
   ```powershell
   uv run amv recipes categories
   uv run amv recipes list --category hardware
   uv run amv recipes show pcb_trace_signal_flow
   uv run amv recipes arc --duration 45 --fps 30
   ```
   `studio.html` 与 `stage.py` 双重加载 `window.AMVRecipes`（v2.1.0），且每套配方均在 `recipes.py` 中声明结构化参数 Schema。覆盖开场与标题（`launch_monolith_opener`、`letterspace_materialize`、`paper_title_card`、`marker_underline_title`、`kinetic_word_slam`）、硬件拆解与 PCB/3D 展示（`hardware_teardown_callout`、`pcb_trace_signal_flow`、`turntable_3d_pedestal`）、技术讲解与代码终端（`code_diff_walkthrough`、`architecture_node_graph`、`terminal_command_cascade`）、数据对比与仪表（`benchmark_bar_race`、`split_screen_verdict`、`before_after_slider`、`oscilloscope_stream`、`axis_rescale_shock`、`gauge_needle_selftest`）以及运镜/特效/转场（`crash_zoom_punch`、`spotlight_hero_card`、`scanline_annotate_focus`、`spotlight_sweep_reveal`、`impact_hit_feedback`、`type_and_filter`、`deck_deal_flyin`、`product_card_assemble`、`circle_match_iris`）。

4. **可插拔本地 Voicebox TTS 适配（源自 `voicebox`，MIT）**
   ```powershell
   uv run amv tts probe
   uv run amv soundtrack --manifest ./lesson/manifest.json --out-dir ./lesson/listen --tts-mode auto --tts-fallback silent
   uv run amv render --manifest ./lesson/manifest.json --out ./lesson/final.mp4 --tts-mode auto --tts-fallback edge
   ```
   默认探测 `http://127.0.0.1:17493`（可通过 `AMV_VOICEBOX_URL` 或 `--voicebox-url` 或 `manifest.tts.voicebox` 覆盖），兼容 OpenAI 协议 `POST /v1/audio/speech`（完整透传 `speed` 与 `instructions` 缓存键）。每次运行仅探测一次服务健康度，未部署或离线时按 `--tts-fallback` 秒级优雅回退，不中断渲染。

5. **端到端最小验收清单（Wave 2 实测）**
   ```powershell
   uv run amv reverse --video ref.mp4 --out ./remake/manifest.json --write-shots
   uv run amv styleframes --manifest ./remake/manifest.json --out ./remake/style.jpg --samples-per-scene 2
   uv run amv audit --manifest ./remake/manifest.json --check-layout --check-motion
   uv run amv soundtrack --manifest ./lesson/manifest.json --out-dir ./lesson/listen --tts-mode auto --tts-fallback silent
   uv run amv render --manifest ./lesson/manifest.json --out ./lesson/final.mp4 --voice-only-out ./lesson/dry.mp4 --tts-mode auto --tts-fallback silent --capture png --workers 2
   uv run amv contact-sheet --video ./lesson/final.mp4 --out ./lesson/frames.jpg --cols 4 --rows 2
   uv run amv audit --video ./lesson/final.mp4 --expected-width 1920 --expected-height 1080 --samples 6
   ```
   `amv audit --video` 除分辨率、编码、帧率与抽样帧检测外，同步输出 `video_duration_sec` / `audio_duration_sec` / `av_sync_diff_sec`、`audio_mean_volume_db` / `audio_max_volume_db` 与 `black_intervals`（黑帧区间）供一键验收。

### v1.2 融合能力发布说明（Wave 1 + Wave 2）
- 新增实拍剪辑原语 (`footage.py`)、零 OpenCV 逐镜头逆向拆解 (`reverse.py`)、16 套 Canvas 2D 镜头配方 (`recipes.py` + `amv_recipes.js`) 与可插拔本地 Voicebox TTS 适配 (`tts_provider.py`)。
- Wave 2 端到端实战修复：等亮度换色硬切检测、黑场渐变斜坡误标 `cut` 修正、`reverse --write-shots` 补齐运行时文件、`paragraph`/`narration`/`renderer` 单次健康探测与 `speed`/`instructions` 转发、`concat_clips` 音频采样率/声道一致性检查、`paper_title_card`/`marker_underline_title` 深色背景对比度自适应、`letterspace_materialize` 首帧可视与动效达标、`studio.html` 原生加载 `amv_recipes.js`，以及 `audit_video_file` 音视频同步/音量峰值/黑帧诊断。

详见第三方协议与来源说明：[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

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
