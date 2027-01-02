# ？！群猪！？

[V8 腿部阴影对比](V8/README.md) · [V8 Blender 模型](V8/Apricot_V8.blend)

[V6 游戏角色 GLB](V6/Apricot_V6.glb) · [V6 蒙皮工程](V6/Apricot_V6.blend) · [V6 操作与验证](V6/README.md)

![杏桃小猪站在雏菊和草叶之间，V6 低模动态材质第 1 帧](V6/checks/Garden_001.png)

小猪绕着草地小跑，低头拱花，翻身落地。动画长 35 秒，共 840 帧，24 fps。工程在 Blender 4.5.1 LTS 中制作和检查。

## V6 游戏版

使用 Blender 打开 `V6/Apricot_V6.blend`。默认 Skin 场景保留原动画的视角分色和五官，Film 供动画预览。游戏端使用 `V6/Apricot_V6.glb`，共 16,792 个三角面、11 根骨骼。Three.js 可选配 [动态材质](V6/README.md#threejs-动态材质)。[八帧验证数据](V6/checks/metrics.csv)

## V5 存档

[V5 蒙皮工程](V5/Apricot_V5_Skin.blend) · [V5 角色 GLB](V5/Apricot.glb) · [六帧画面对照](docs/Comparison.png)

以下说明适用于 V5。

### 查看动画

1. 克隆仓库，或在 GitHub 选择 **Code → Download ZIP** 后完整解压。保留 `V5/Audio/` 的相对位置。
2. 打开 [Apricot_V5_Skin.blend](V5/Apricot_V5_Skin.blend)，使用默认的 **V5 • Skin** 场景。
3. 按小键盘 **0** 切换到动画相机，按 **Z** 选择「材质预览」或「渲染」，再按空格播放。实体模式下看不到着色器绘制的眼睛和鼻孔。

### 选择工作场景

| 场景 | 用途 |
| --- | --- |
| V5 • Skin | 用 11 根骨骼控制 7 个角色网格。保留花园、镜头、音效和动态材质。 |
| V4 • Reference | 在同一工程里对照原版表演、视角分色和五官。 |
| V5 • GLB | 只保留角色和可迁移的色板材质。与 Skin 共享骨架，导出时限制为当前场景。 |

[Apricot_V5.blend](V5/Apricot_V5.blend) 是保留的初版，供追溯绑定过程。日常编辑请使用文件名带 `_Skin` 的工程。工程内早期文字说明也记录了旧版帧数和控制器，V5 的操作以本页为准。

### 调整角色

选中 `Apricot_Rig`，切入姿态模式。四条腿使用单段 FK，原步态由身体的 26 个形态键配合骨架运动完成。可转动 `Fore.L`、`Fore.R`、`Hind.L`、`Hind.R` 叠加动作。编辑烘焙动作前先另存副本。

保留 **Bind • Rest space → FK • Skin** 的修改器顺序。头骨控制脸部坐标与眼睛朝向，鼻骨控制鼻孔的局部坐标。远腿会随视角分色，原镜头另有烘焙的腿心轨迹和交叠修正。大幅修改步态或运镜后需复核这些修正。

### 导出与声音

[Apricot.glb](V5/Apricot.glb) 内含骨架、形态键动画和无光照贴图。若导入工具忽略 `KHR_materials_unlit`，请将 [色板贴图](V5/Apricot.png) 按 sRGB 接入无光照材质，使用第一套 UV。GLB 使用简化的眼睛和鼻孔，不包含 Blender 的实时视角补偿、远腿分色、布景和声音。

四条 WAV 均从第 1 帧开始。可在视频序列编辑器里分别调节 `Voice` 猪叫与呼吸、`Steps` 脚步、`Action` 动作音效和 `Garden` 环境声。部分音效取自制作时的参考视频 04、06、09、10，另有合成音效。对外发布或再分发前需核实素材授权。

### 画面检查

[对照图](docs/Comparison.png) 和 [逐帧数据](docs/pixels.csv) 来自 V4 与 V5 蒙皮场景的同机位 EEVEE 静帧，分辨率 960 × 540，12 次采样。第 1、485 帧完全一致。第 54、300、758、790 帧各有 6、5、11、4 个像素不同。结果仅覆盖这六帧。

本地交付目录另含 V4 有声和无声视频。GitHub 仓库保留 V5 和 V6 工程、所需素材和文档。
