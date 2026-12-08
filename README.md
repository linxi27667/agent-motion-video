# agent-motion-video (`amv`)

[![CI](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml/badge.svg)](https://github.com/linxi27667/agent-motion-video/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1677FF.svg)](pyproject.toml)

**代码驱动的 30/60fps 科普图解与产品演示视频自动合成引擎**（Deterministic HTML5 Canvas + Headless Chromium/Edge + **四大语义主题色板** + **`AMVKit` 高阶科普图元库与安全区防撞门禁** + **无黑底方框外描边悬浮大字幕** + **原子级 `48kHz` 语音书签卡点与 `1.65kHz` 人声凹槽侧链精混**）。

专为人类开发者与大模型（Claude / Gemini / DeepSeek / GPT）一键出片设计：无需手算底层像素或忍受录屏抖动，直接用声明式 `manifest.json` + `AMVKit` 图元画布编译 **1920x1080 30/60fps H.264 (`yuv420p`) + 48kHz/320kbps AAC (`+faststart`)** 高清成片。

---

## 核心特性（v0.6.0 · 连续多站点电影运镜 + 活体电路/射频/PCB 动态演员库 + `amv spec` 编导契约）

0. **多站点电影运镜（`cueCamera`）+ 6 大活体硬件/射频/信号物理演员（`AMVActors v0.6.0`）**
   - **兼顾系统全局架构与局部微观动画**：支持将完整电路/架构铺在暖白纸感（`paper`）或深色画布上，随每句口播（`cueIndex`）由 `K.cueCamera` 自动推拉摇移跟焦并平滑跨幕过渡，支持 `frameless: true` 去外框轻盈排版或柔和悬浮阴影。
   - **新增 6 大活体硬件与信号物理演员**：`drawCrystalClock`（压电石英谐振子微振 + 双负载电容 + 锁相二分频双轨波形）、`drawFilterStage`（`lc_lowpass` / `ferrite_bead` / `rc_delay` 三模电路图元 + 高次谐波火花泄放接地 + 纯净输出波形）、`drawBalunStage`（`180°` 反相差分双臂 → `50Ω` LC 巴伦 → 天线磁力环辐射 → 卡片负载调制回波与 `RX/VMID` 检波）、`drawSpectrumBars`（实时频域 FFT 谐波衰减柱与二阶低通滚降包络线）、`drawPinBus`（SPI/I2C 多通道同步方波时钟与飞行比特包）、`drawPcbStackup`（四层板叠层剖面、散热地孔阵列与 `L1/L2` 镜像回流电流）。
   - **内置 `amv spec` 大模型/子 Agent 零幻觉编导契约 + `--min-camera-span` 运镜跨度门禁**：一键导出机器校验的 `AMVKit v0.6.0` 签名与安全区规范，并在无头审计时自动量化 `camera_zoom_span` 与 `camera_pan_px`，彻底杜绝静态死机位。
1. **`--theme vibe` 无框沉浸「Vibe 知识电影」模式 + `16:9 / 9:16` 双画幅原生支持**
   - 彻底剥离工业仪表盘顶栏/KPI 方框，采用 **100% 纯净无边电影画布 + 70% 负空间留白 + 思源宋体/衬线人文电影字幕**，并支持 `--aspect 16:9`（`1920×1080` 横屏剧场）与 `--aspect 9:16`（`1080×1920` 抖音竖屏全屏沉浸）。
   - 新增 **4 套百万赞知识大片氛围色板**：`theater`（45° 暖琥珀剧场聚光灯束 + 漂浮金尘 + 粉笔线稿小人/拟物试卷/3D 螺旋阶梯）、`cosmos`（深空傅里叶旋转本轮 + 加法辉光金色彗星笔尖）、`reticle`（精密旋转同心刻度雷达 + 巨幅动态主标题 + 英文字符乱码解码 `scrambleText`）、`warmnet`（暗褐发光时间轴断裂 + 背景巨字朱红印章 + 有机分叉星网）。
2. **融合 `Motion Canvas` + `Remotion` + `Manim` 的真动态图形内核（`AMVKit v0.6.0`）**
   - **虚拟摄像机自动跟焦与聚光灯（`cueCamera` + `drawSpotlight`）**：按台词 `cueIndex` 声明镜头推拉摇移轨迹（`focusX, focusY, zoom, spotlightR`），带平滑视差网格、呼吸运镜与焦点景深暗化，彻底消灭“死机位放 PPT 感”。
   - **真二阶阻尼弹簧物理与响应式信号（`spring` / `stagger` / `cueValue` / `rollingNumber`）**：内置解析解二阶微分弹簧（`bouncy / snappy / gentle`）、错峰入场与实时跳表计数器（同步刷新右上角 `40px` 巨幅指标）。
   - **具象物理与工程动态演员库（`AMVActors`）**：内置 `drawPhysicalMorph`（2.5D 等轴测三维铁芯/体积坍缩对比）、`drawTransformer`（螺旋绕组 + 安规隔离沟 + 扩散交变磁通波纹）、`drawOptocoupler`（红外 LED 发射飞行光子束触发光敏管）、`drawChipActor`（引脚脉冲功率/MCU 芯片）、`drawWaveScope`（动态相位/脉宽调制实时示波器）、`drawEvolvingPath`（一笔一划路径生长 + 沿线电荷粒子群）与 `drawCircumscribe`（流光绕框强调）。
2. **四大语义主题调色板（`--palette`，背景随题材自由定制，不绑死纯黑）**
   - `paper`（暖米白纸感 `#FAF8F5`：3b1b / 现代通识科普、物理数学、商业逻辑首选，顶栏深炭黑 + `9.5px` 纯白光晕外描边悬浮字幕）
   - `daylight`（清爽科技浅灰蓝 `#F3F6FA`：AI 算法、软件架构、机制对比科普）
   - `blueprint`（深海工程蓝图 `#0B192C`：通信协议、机械结构、网络工程科普）
   - `obsidian`（黑曜石暗底 `#080A0D`：芯片、PCB、代码终端与硬核硬件路演）
3. **`SafeZone` 零重叠防撞门禁 + `--check-motion` 帧间动态能量门禁**
   - 执行 `amv audit --html studio.html --manifest manifest.json --check-layout --check-motion` 即可无头遍历所有章节与台词帧，**同时拦截 JS 报错、框体互相重叠（`>16%`）、闯入顶栏/底部字幕禁区，以及像素活跃度过低的静态 PPT 画面（`low_motion_static_slide`）**。
4. **无黑底外描边悬浮字幕、原子级 `48kHz` 零漂移对齐与 `1.65kHz` 人声凹槽精混**
   - 移除黑色半透明字幕底框，采用 `paint-order: stroke fill` 后置外描边；自动把 `edge-tts` 中英切换硬塞的 `280ms` 死区平滑收紧至 `40ms` 自然连读；配乐轨自动挖 `1650Hz -6dB` 人声凹槽 + 侧链闪避，支持 `amv contact-sheet` 一键直出关键帧拼图。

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

## CLI 命令参考（9 子命令）

| 子命令 | 核心参数 | 用途说明 |
| :--- | :--- | :--- |
| `amv detect` | 无 | 检测 Python、内置 FFmpeg、Edge/Chrome 路径与中文字体 |
| `amv init` | `--dir <dir> [--palette paper\|obsidian\|...] [--theme cinema\|vibe\|split] [--aspect 16:9\|9:16]` | 生成 `manifest.json` 与内置 `AMVKit v0.6` 的 `studio.html` |
| `amv spec` | `[--theme cinema] [--palette paper]` | 导出大模型 / 子 Agent 零幻觉编导契约（完整 `AMVKit v0.6` 算子签名、运镜规范与门禁） |
| `amv beat-grid` | `--duration <sec> [--beat-sec 1.0628] [--bpm <n>]` | 输出精确到毫秒的节拍点（Beats）与小节首拍（Bars）JSON |
| `amv synth-bgm` | `--out <wav> [--duration 30] [--beat-sec 1.0628]` | 纯 Python 生成零版权立体声 Vibe 极简电子背景乐 `.wav` |
| `amv mix-bgm` | `--video <in> --out <out> [--bgm <bgm>] [--bgm-start 0] [--no-vocal-pocket]` | 默认内置项目招牌配乐（`assets/default_bgm.mp3`）按视频时长自动裁剪淡出 + `1.65kHz -6dB` 人声凹槽侧链闪避 |
| `amv render` | `--manifest <json> --out <mp4> [--bgm-start 0] [--capture png\|jpeg] [--supersample 1.5] [--workers N]` | 原子级 `48kHz` 对齐、内置配乐自动按片长裁剪淡出与无头浏览器逐帧合成 H.264/AAC 成片 |
| `amv audit` | `[--video <mp4>] [--html <html>] [--check-layout] [--check-motion] [--min-camera-span 0.04]` | 校验流规格、PPM 黑帧、反 AI 腔红线、框体重叠越界、动态活跃度与真实运镜跨度 |
| `amv contact-sheet` | `--video <mp4> --out <img.jpg> [--cols 4 --rows 4]` | 一键生成 `4×4` 全片均匀采样关键帧九宫格/十六宫格视觉速览图 |

---

## 开发与测试

```bash
uv run ruff check .
uv run pytest -v
```

## License

Released under the [MIT License](LICENSE).
