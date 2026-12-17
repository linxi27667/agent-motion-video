# agent-motion-video

把逐句旁白和自己写的镜头编译成 MP4。Python 负责时间轴、配音与合成，Chromium 或 Edge 按帧调用 HTML/Canvas，FFmpeg 输出 H.264 / AAC。Agent 负责理解主题、写剧本、选择媒介和设计画面。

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

讲解一张原理图、一个界面或一张照片时，可以让同一段配音带动字幕、镜头和提示音。先用 [双接口示例](examples/tutorial/) 跑通，再换自己的素材。示例中的图只表示数据去向。

```powershell
uv sync --locked --dev
uv run amv author --profile tutorial --dir ./lesson --title "同样的接口，不同的去向" --aspect 16:9
Copy-Item examples/tutorial/manifest.json,examples/tutorial/ports.svg -Destination ./lesson
uv run amv soundtrack --manifest ./lesson/manifest.json --out-dir ./lesson/listen
uv run amv styleframes --manifest ./lesson/manifest.json --out ./lesson/style.jpg --samples-per-scene 2
uv run amv audit --manifest ./lesson/manifest.json --check-layout --check-motion
uv run amv render --manifest ./lesson/manifest.json --out ./lesson/final.mp4 --voice-only-out ./lesson/dry.mp4 --capture png --workers 2
uv run amv contact-sheet --video ./lesson/final.mp4 --out ./lesson/frames.jpg --cols 2 --rows 2
uv run amv audit --video ./lesson/final.mp4 --expected-width 1920 --expected-height 1080
```

`soundtrack` 不启动画面渲染器。试听目录包含 `mix.wav`、`voice.wav`、`captions.srt` 和按帧记录切点的 `timeline.json`。打开 `--no-bgm` 只输出旁白、字幕和时间轴。首次在线合成会把口播文本送给 Edge TTS，之后按音色、语速、整段台词缓存在工程的 `.amv_cache/paragraph`。断网时可用已有录音，或让试听和渲染都加 `--tts-mode silent` 估时排片。正式渲染自动导出同名 SRT。

### 写一幕教程

- 把连续说完的一段放进一个场景。引擎按原文拼接 `clauses[].tts`，请带上标点和必要的英文空格。用 `sub` 写更短的字幕，`*关键词*` 在画面中标黄，SRT 自动去掉星号。每句的 `cueIndex` 对应一次画面变化。
- 场景的 `figure` 指向项目目录内的图片。每句可用 `focus` 取景、`mark` 框出细节，用 `label` 和 `detail` 写说明。两个框都按原图像素填写 `[左, 上, 宽, 高]`。可在 `shots.js` 写同名回调接管画面。建议第一次看全貌，第二次放大能解释结论的细节。
- 教程默认用云希 `+5%` 整段合成，`render.speed=1.055` 在切字幕之前作用于语音，音乐保持原速。停顿压缩后会重算词位。普通片头片尾留白可用场景的 `lead_sec`、`tail_sec` 调整，`tight: true` 缩短句间停顿。末幕最多留 0.6 秒无字幕收尾。
- `bgm.gain` 为配乐线性增益，默认 0.315。用 `scene.music_gain` 在幕首打点，点间平滑过渡，结尾自动淡出。按需在幕或句上设 `accent`，`step` 用于换章，`cut` 用于切镜，`keys` 模拟输入，`confirm` 和 `ready` 分别用于立即或稍后确认。提示音只进入混音版。
- 已有录音可以给场景加 `"recording": {"file":"take.mp3","marks":"take.json"}`。标记文件为按时间排列的 `[["两个",0.10,0.28],["接口",0.38,0.32],["用途",0.92,0.30],["不同",1.22,0.40]]`，单位为原音频秒数。自动切分依据口播文字。读音转换或分词不一致时，在第二句起用 `word_index` 指定原始词表中从 0 开始的起点，例如此处“用途”为 2。越界或切点重叠会报错。

老项目继续使用原来的 `atomic` 或 `scene` 时间轴。教程模式需要 `amv author --profile tutorial` 创建的工作室与 `sync_mode: "paragraph"`。复用旧素材时另建目录，避免覆盖手写的工作室文件。

## 原创视频 · Original films

```powershell
uv sync --locked --dev
uv run amv detect
uv run amv author --dir ./film --title "你想讲清楚的问题" --aspect 16:9 --look optical_macro
```

`author` 创建原创工作室（自带双层 `WebGL2 + 2D Canvas` 舞台与零依赖美术引擎 `amv_craft.js`）。可用 `--aspect 16:9` 输出 1920×1080 横屏，或用 `--aspect 9:16` 输出 1080×1920 竖屏；可用 `--look` 选择四套电影级视觉母体：`studio_dark`（精密工业暗室）、`editorial_paper`（编辑部真纸感）、`optical_macro`（暗调光学微距）、`ink_gold`（东方水墨流金），也支持在单幕 `scenes[i].look` 覆写或在 `render.motion_blur_samples` 开启多子帧运动模糊。默认保留云希旁白（`zh-CN-YunxiNeural`、`1.05x`）与原速 `1.00x` 招牌配乐自动闪避混音。机器只有 Playwright 时，可用 `uv run playwright install chromium` 安装渲染浏览器；离线排片可传 `--tts-mode silent`。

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
uv run amv styleframes --manifest ./film/manifest.json --out ./film/styleframes.png
uv run amv audit --manifest ./film/manifest.json --check-layout --check-motion
uv run amv render --manifest ./film/manifest.json --out ./film/final.mp4 --capture png --workers 2
uv run amv contact-sheet --video ./film/final.mp4 --out ./film/frames.jpg --cols 4 --rows 2
uv run amv audit --video ./film/final.mp4 --expected-width 1920 --expected-height 1080
```

建议按「**先出 `styleframes` 定妆静帧审美术 → 再跑 `audit` 门禁 → 最后全片渲染**」节奏创作。`shots.js` 回调除 `ctx / width / height / t / cueIndex / cueProgress` 外，还可直接使用 `shader.preset('volumetric_fog' | 'studio_backdrop' | 'ink_wash' | 'caustics_optics', ...)`、`gl`（原生 WebGL2）、`craft.fx.*`（宣纸纹/玻璃板/焦散水滴/发光光束/飞白墨笔/2.5D 图层）与 `craft.type.*`（杂志级标题与引线标注）。抽帧预检兼容 WebGL2 + 2D 混合画布，识别 JS 报错、字幕行数溢出、Canvas 文字越界或压住字幕以及低运动量。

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
| `soundtrack` | 教程工程先试听，导出混音、纯人声、SRT 和逐幕时间轴 |
| `audit` / `contact-sheet` | 抽检场景与成片 / 生成关键帧拼图 |
| `beat-grid` / `synth-bgm` / `mix-bgm` | 查节拍 / 合成配乐 / 为现有成片混音 |

参数以 `uv run amv <命令> --help` 为准。

## 开发

```sh
uv run ruff check .
uv run pytest -q
```

[MIT](LICENSE)
