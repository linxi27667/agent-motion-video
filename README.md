# agent-motion-video

把逐句旁白和自己写的镜头编译成 MP4。Python 负责时间轴、配音与合成，Chromium 或 Edge 按帧调用 HTML/Canvas，FFmpeg 输出 H.264 / AAC。Agent 负责理解主题、写剧本、选择媒介和设计画面。

## 原创视频 · Original films

```powershell
uv sync --locked --dev
uv run amv detect
uv run amv author --dir ./film --title "你想讲清楚的问题" --aspect 9:16
```

`author` 创建空白工作室。可用 `--aspect 16:9` 输出 1920×1080 横屏，或用 `--aspect 9:16` 输出 1080×1920 竖屏，两者均为 30fps。默认用云希旁白（`zh-CN-YunxiNeural`），先把画面和口播按 1.05 倍同步调速，再按原速混入随项目附带的配乐。机器只有 Playwright 时，可用 `uv run playwright install chromium` 安装渲染浏览器。配音默认使用联网的 Edge TTS，离线排片可传 `--tts-mode silent`。

只有明确需要改听感时，才在 manifest 里设置 `tts.voice`、`tts.rate`、`render.speed` 或 `bgm`。已存在的项目参数按原值读取。要导出纯配音版，可用 `--voice-only-out`；单次关配乐可用 `--no-bgm`。

1. **先写分镜。** 用一句话写清观众看完会明白什么。逐幕定下观众先看见的动作、它要证明什么、切到下一幕的理由。可用实物特写、插画、实拍素材、实验过程或图解。需要比较时，用同一视觉参照物串起前后。
2. **把旁白和画面对齐。** 在 `manifest.json` 的 `scenes` 中为每幕写唯一的 `key`，并为每句填 `{"tts": "实际口播", "sub": "屏幕短字幕"}`。字幕使用纯文本。把具体动作安排在它对应的 `cueIndex`。画面能传达的细节可以少念一句。
3. **给每幕写画面。** 在 `shots.js` 的 `window.shots` 上添加与场景 `key` 同名的函数。可在 `studio.html` 调字幕或加入本地素材层。交付前看一遍成片，检查动作是否解释了口播、信息是否能读完、镜头是否有切换理由。

```js
window.shots = {
  opening({ ctx, width, height, t, cueIndex, cueProgress }) {
    ctx.fillStyle = "#202b25";
    ctx.fillRect(0, 0, width, height);
    ctx.fillStyle = cueIndex === 0 ? "#dfb96d" : "#d8ede3";
    ctx.beginPath();
    ctx.arc(width * (0.2 + 0.55 * t), height * 0.44, 46 + 12 * cueProgress, 0, 2 * Math.PI);
    ctx.fill();
  },
};
```

`t` 是幕内进度，`progress` 是全片进度，`cueIndex` 从 0 开始，`cueProgress` 是当前句的进度，`cueElapsed` 是当前句窗口内的秒数。`scene` 提供当前幕的 manifest 数据。画布上下文每帧重置。让每帧只依赖这些入参和已加载素材，才能随机抽帧及并行渲染。可用 `window.prepareStudio = async (manifest) => { … }` 预加载本地图片，例如等待 `image.decode()`。

```powershell
uv run amv audit --manifest ./film/manifest.json --check-layout --check-motion
uv run amv render --manifest ./film/manifest.json --out ./film/final.mp4 --workers 2
uv run amv contact-sheet --video ./film/final.mp4 --out ./film/frames.jpg --cols 4 --rows 2
uv run amv audit --video ./film/final.mp4 --expected-width 1080 --expected-height 1920
```

抽帧预检会试跑场景，识别 JavaScript 错误、字幕行数溢出、Canvas 文字越界或压住字幕，以及低运动量。文字检测基于抽样帧中的绘制边界。镜框遮文字、构图和动作与旁白的因果关系仍需用成片确认。横版视频用 `1920×1080` 参数验收。

### 复现样片

[《浴室镜子为什么会起雾？》](examples/mirror/) 横屏样片用浴室全景、冷镜面近景、反射对照和局部擦拭解释凝结，沿用默认云希和配乐。最后一幕用同一个倒影和逐步缩小的雾层验证擦拭效果。可把下列命令用于其他画幅的独立分镜项目。

```powershell
uv run amv author --dir ./mirror --title "浴室镜子为什么会起雾？" --aspect 16:9
Copy-Item examples/mirror/manifest.json,examples/mirror/shots.js -Destination ./mirror
uv run amv audit --manifest ./mirror/manifest.json --check-layout --check-motion
uv run amv render --manifest ./mirror/manifest.json --out ./mirror/final.mp4 --capture png --workers 2
```

此前的[电梯竖屏样片](examples/elevator/)保留自己的声音配置。

## 内置演示和现有项目

`amv init` 生成可直接渲染的内置演示。用 `--theme cinema|vibe|split` 选择现成画布，用 `amv spec` 查 AMVKit、色板和场景数据接口。`amv director-brief --topic "选题"` 提供基于关键词的构思建议。现有 manifest 可以直接交给 `amv render`。这些演示默认沿用内置配乐和 1.05 倍播放速度。

| 命令 | 用途 |
| --- | --- |
| `detect` | 检查 FFmpeg、浏览器和中文字体 |
| `author` / `init` | 创建空白工作室 / 内置演示 |
| `director-brief` / `spec` | 查看叙事建议 / 内置图元接口 |
| `render` | 合成视频。可选 PNG 抓帧、超采样、并行渲染和纯人声母版 |
| `audit` / `contact-sheet` | 抽检场景与成片 / 生成关键帧拼图 |
| `beat-grid` / `synth-bgm` / `mix-bgm` | 查节拍 / 合成配乐 / 为现有成片混音 |

参数以 `uv run amv <命令> --help` 为准。

## 开发

```sh
uv run ruff check .
uv run pytest -q
```

[MIT](LICENSE)
