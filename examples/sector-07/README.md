# SECTOR 07 · 断电

13 秒第一人称三维样片。维修通道突然断电，远处的东西开始追赶。片中有短暂闪光和突然靠近的怪物。请用支持 WebGL2 的浏览器观看。

## 直接播放

在项目根目录执行 `node examples/sector-07/build.cjs Sector-07.html`，双击生成的单文件 HTML 即可离线播放。Node.js 仅用于这条打包命令。画面来自 JavaScript 网格和 GLSL 着色器，声音由 Web Audio 播放本地合成的双声道波形。播放文件不加载模型、照片、视频或远端库。

按空格暂停，左右键逐帧，按 W 检查线框。拖动画面偏转观察方向。点“画面调校”打开滑杆，点“查看项目参数”读取可用于 `manifest.json` 的 `cinema` 对象。把它放进对应的 `scenes[]` 镜头对象即可用于导出。浏览器调节只影响当前预览。

| 镜头参数 | 控制内容 |
| --- | --- |
| `wetness` | 水洼覆盖面积、镜像反射和水面扰动 |
| `haze` | 空气消光和光束散射强度 |
| `flashlight` | 手电的直接光照和雾中光束 |
| `handheld` | 落脚、呼吸和惊吓传到镜头和手腕上的幅度，设为 0 仍保留行进路线和有意转头 |

四项取值均为 0 到 2，默认 1。可以暂停在 1.8 秒检查火花、5.8 秒检查反射、8.2 秒检查手电光斑、10.3 秒检查触须支撑、11.97 秒检查突袭时的侧光。

## 检查与出片

在仓库根目录运行下列命令。仓库已附 `sector.wav`，只有修改 `sound.js` 后才需要运行 `node examples/sector-07/audio.cjs` 重新生成音轨。

```powershell
uv run amv audit --manifest examples/sector-07/manifest.json --check-layout --check-motion
uv run amv render --manifest examples/sector-07/manifest.json --quality fine --out Sector-07.mp4
uv run amv audit --video Sector-07.mp4 --expected-width 1920 --expected-height 1080
```

默认 30 fps，390 帧。独立 HTML 使用 1600 × 900 单次实时采样，在较慢的显卡上可能跳帧。检测到 SwiftShader 等软件渲染器时，实时预览内部缓冲区的长边上限为 800 像素，导出尺寸不受影响。精修模式在 2592 × 1458 绘制，每帧在 1/60 秒的曝光窗口内取三次样，缩小并合成为 1920 × 1080。改成 `--quality draft` 可以快速检查节奏。

## 渲染与动作

- `shots.js` 内的 `corridor`、`torchModel`、`creature` 根据几何参数创建网格。噪声纹理、划痕、蚀坑、标牌都在浏览器内生成。片元着色器用高度梯度修正法线，按粗糙度、金属度和视角计算 GGX 高光。
- 墙顶七盏灯与手电共用深度图集。手电的光源位置、朝向和阴影由同一个手腕姿态驱动。先画镜像，再结合积水掩码和涟漪，最后在低分辨率下沿观察射线计算雾中散射。墙侧警示灯使用简化衰减。水面是平面反射，触须支撑来自参数曲线及指定落点。
- `pose(t)` 使用确定的脚步时刻计算重心、落地缓冲和手腕回弹。头部先后缩再突袭，八条支撑肢交替换点，外围触须有延迟。所有动作可以跳帧重算。改变片长时，需要一起调整 `shots.js`、`sound.js` 和事件帧。
