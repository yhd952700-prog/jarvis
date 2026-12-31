# 吉祥物 3D 建模开源评估登记 2026-12-27

Hughes 2026-12-27 04:23「想办法处理」+ 04:25「优先评估直接用
成熟开源勿自研，逐个核许可证/维护/体积，能直接用就用、轻适配
保留上游、删旧，报告用了谁没用谁为什么」。

## 用了谁（本批落地）

- **Three.js 0.188（MIT）**——已在用且是办公室唯一渲染权威：
  WebGLRenderer / GLTFLoader / OrbitControls / RoomEnvironment /
  Sky。本批新增其 **AnimationMixer** 骨骼动画槽位：宿主给
  `modelUrl`（作者 GLB）时播放 walk/sit-work/raise-hand/
  celebrate/idle 等 clip；无 GLB 时程序化模型兜底。体积：
  three 核心约 178KB gzip（已在 living-3d chunk 内，本批不
  新增运行时依赖）。
- **程序化软蛋模型**（`mascot-3d-model.ts`，Three 几何原语）：
  不是自研引擎，是 Three 场景图上的角色建模——家族无现成
  3D 资产、成员可增（注册表动态），程序化是唯一能让新成员
  自动进 3D 的路线。原头像作胸牌 sprite，不重绘 Hughes 作品。

## 评估未用（为什么 + 触发条件）

- **React Three Fiber + drei（MIT，pmndrs，活跃）**：living3d
  是宿主懒加载的 vanilla ES chunk，引入 React renderer 多
  约 65–120KB gzip 且与宿主状态权威重复；无收益。触发：3D
  面改 React 岛时再评。
- **three-vrm（MIT，pixiv，v3.7.0 2026-12-22 活跃）**：VRM
  人形骨骼/表情/弹簧骨成熟，但吉祥物是软蛋非人形、仓库无
  VRM 资产；硬上要先造人形资产且丢家族轮廓。触发：Hughes
  批准 VRM 形象资产时，作 modelUrl 的 VRM 变体接入。
- **CharacterStudio（MIT，M3-org，2026-08 更新）**：人形 VRM
  捏脸平台，资产在独立仓库、许可需另核；只作建模参考，
  不进运行时。
- **Mesh2Motion（代码 MIT / 资产 CC0，2026-11 Update 14
  活跃）**：自动绑骨+动画库导出 GLB 的成熟离线工具——定为
  作者资产管线：Blender/Blockbench 建模 → Mesh2Motion 绑骨
  导出 clip → 本批 AnimationMixer 槽位播放。不是运行时依赖，
  本批无作者 GLB 资产可绑，未假装已绑。
- **SkinTokens（MIT，VAST-AI 研究发布）**：AI 自动绑骨，
  需 NVIDIA ≥14GB VRAM + CUDA，本机无此硬件、无正式
  release；不硬上。触发：有 14GB+ GPU 且作者资产量产时。
- **glTF-Transform（MIT，donmccurdy，活跃）**：GLB 压缩/
  优化构建期工具；本批无新增 GLB 资产，办公室 GLB 已随包
  发布，不为用而用。触发：作者吉祥物 GLB 入仓时进构建管线
  （optimize + Draco/meshopt 二选一实测）。
- **Recast & Detour（zlib）/ recast-navigation-js（MIT+WASM）**：
  导航网格寻路成熟，但单层办公室现有网格 A*（绕家具）已
  满足走路避障，WASM 增体积与第二寻路权威。触发：多层
  办公室/人群避让成为真需求时替换 A* 并删旧。
- **Rapier（Apache-2.0，dimforge）**：物理引擎成熟，但
  WASM 约 1.17MB gzip，办公室无碰撞/布娃娃需求。触发：
  可交互物理物件进办公室时。
- **Blender（GPL 工具）/ Blockbench（GPL-3.0 工具）**：工具
  本身 GPL，导出 GLB 归我们（Blockbench 明示作品归作者）；
  定为作者建模工具，不进运行时、不分发工具本体。
- **TRELLIS.2（MIT 代码+权重，Microsoft）**：图生 3D 质量
  领先，但需 ≥24GB VRAM + Linux，且原管线含 NVIDIA 非商用
  库的许可坑；只评估不硬上。触发：有 24GB GPU 且许可链
  核清后，离线生成候选模型再人工修。

## 删旧

- living3d 吉祥物 2.5D Sprite billboard 渲染路径已删
  （Agent.sprite 全量替换为 Group 3D 模型 + 胸牌 + 标签），
  无双权威并存。
