# 杏桃小猪 V6

[游戏角色 GLB](Apricot_V6.glb) · [Blender 工程](Apricot_V6.blend) · [实测数据](checks/metrics.csv)

![V6 游戏低模使用原镜头与动态材质](checks/Garden_001.png)

## 打开与导出

在 Blender 4.5.1 LTS 中打开 `Apricot_V6.blend`，保留旁边的 `Audio` 和 `Apricot.png`。按小键盘 0 查看镜头，进入材质预览或 EEVEE。1–840 帧，24 fps。使用右上角场景选择器。

| 场景 | 角色三角面 | 用途 |
| --- | ---: | --- |
| Skin | 15,768 | 默认低模，原动态远腿分色、弯眼、鼻孔补偿、花园和四轨声音 |
| Film | 73,416 | 动画预览，V5 身体关闭细分，耳瓣细分降到一级 |
| GLB | 16,792 | 独立角色，包含额外的 1,024 个三角面眼片与内嵌色板 |

Skin 和 Film 共用 Apricot_Rig。GLB 使用独立的 Apricot_Game 对象，共享骨架数据和 FK 动作，避免把其他场景的子物体导出。编辑后需给骨骼插入关键帧。保留 Bind 和 Armature 的修改器顺序。身体原有 26 个形态键，游戏导出将 16 个含负值的通道拆为正反两路，共 42 个。带 `(-)` 的通道表示反向变形，原始有符号权重等于正向减反向。此动作是独立副本，改动原形态键曲线后需同步重建。

重新导出时限制为 GLB 当前场景，启用蒙皮、形态键、动画和自定义属性，按场景逐帧采样。游戏网格采用 10,424 面头身与四肢、1,656 面鼻子、1,152 面双耳缘、1,760 面双耳瓣、776 面卷尾及双眼。已合并耳尖重合顶点，把厚度烘入耳瓣的基础和变形状态。UV 使用共用色板，存在有意重叠。

## Three.js 动态材质

单独加载 GLB 可得到 KHR_materials_unlit 色板、眨眼和骨骼动画。若需要跟随镜头变化的眼睛、鼻孔和远腿色块，使用随附的 [Three.js 组件](ApricotNPR.mjs) 和 [逐帧光照参数](Apricot_Light.bin)。适用于 WebGLRenderer、原始 GLTFLoader 层级及属性。每个实例单独挂载。以下示例假定已经加载 gltf、THREE 和 camera。

```js
import { attachApricotNPR } from './ApricotNPR.mjs'
const track = await (await fetch('./Apricot_Light.bin')).arrayBuffer()
const mixer = new THREE.AnimationMixer(gltf.scene)
const action = mixer.clipAction(gltf.animations[0]).play()
const npr = attachApricotNPR(THREE, gltf.scene, track)
function update(dt) {
  mixer.update(dt)
  npr.update(camera, action.time)
}
```

在渲染前调用 update，卸载时调用 npr.dispose()。组件隐藏备用眼片，读取 Smile、头骨、鼻骨、身体和两个腿部属性。原机位的腿心与交叠修正按 24 fps 使用，大幅改动步态后需要重新计算。已用 Three.js r180 校验加载、姿态更新及材质参数，未进行游戏设备实机画面对比。通用引擎单独导入 GLB 时仍使用简化材质。

## 验证范围

对照 V5 默认蒙皮场景，以相同正交相机、1920 × 1080、EEVEE 12 次采样，隐藏布景和地面投影，比较第 1、54、161、300、485、609、758、790 帧。Alpha ≥ 128 的像素构成剪影，计算交集与并集面积之比，按帧等权平均。Skin 为 99.772%，Film 为 99.912%，GLB 回导为 99.771%。每帧至少 95% 的轮廓点到参考边界的双向最近距离不超过 1 像素。第 485 帧原耳缘一个像素的小孔闭合，导致局部最大距离 22.63 像素。重合度只衡量几何剪影，颜色和动态材质仍有差别。

| 画面 | Skin 动态材质 | GLB 回导基础材质 |
| --- | --- | --- |
| 斜前方 | [第 1 帧](checks/V6_001.png) | [第 1 帧](checks/GLB_001.png) |
| 拱花 | [第 485 帧](checks/V6_485.png) | [第 485 帧](checks/GLB_485.png) |
| 蹬腿 | [第 790 帧](checks/V6_790.png) | [第 790 帧](checks/GLB_790.png) |

## 复建

在仓库根目录执行，先备份手工编辑结果。前两条命令覆盖 V6 生成文件，依赖同仓 V5 和现有的 V6/Audio 与色板。校验需要 NumPy，静帧测量另需 SciPy 与 Pillow。

```powershell
blender -b --factory-startup --disable-autoexec V5/Apricot_V5_Skin.blend --python-exit-code 1 --python V6/tools/build.py
blender -b --factory-startup --disable-autoexec V6/Apricot_V6.blend --python-exit-code 1 --python V6/tools/lighting.py
python V6/tools/verify.py
blender -b --factory-startup --disable-autoexec V5/Apricot_V5_Skin.blend --python-exit-code 1 --python V6/tools/stills.py -- Renders
blender -b --factory-startup --disable-autoexec V6/Apricot_V6.blend --python-exit-code 1 --python V6/tools/stills.py -- Renders
python V6/tools/measure.py Renders
```

四轨声音沿用 V5，部分参考音效的对外分发授权尚未核实。
