# Living Rig（Space 舞台吉祥物分层绑定）

自研 2.5D 分层 + WebGL1 网格变形引擎（`rig-engine.js`，零第三方依赖），
吉祥物定版 PNG 程序切分（`segment.py`，离线 OpenCV/Pillow，不进运行时），
不重绘。14 款员工吉祥物 + 00 Jarvis 本体各 5 层（base/accessory/eyeL/eyeR/mouth）+ `rig.json`，
在 `assets/rig-00` … `assets/rig-14`，由网关 StaticFiles 同源挂载在
`/ui2/rig/…`，舞台按员工 `avatar_id` 按需加载（约 250KB/款）。

重新切分：`python segment.py <吉祥物源图目录> <输出目录> [03,04,…]`
（源图 `jarvis-family-NN.png` 512×512；配饰 HSV 带逐款配置在 segment.py
CONFIGS，依据剪影内色相直方图实测）。

## 切分质量（诚实标注，2026-12-16 爆炸图目检门）

- 静置合成 vs 原图（剪影内均差）：01 0.92、02 0.27、03–14 全部 ≤0.28；
  >10 差像素占比 ≤0.70%（03–14）。
- 11 珍珠守护：珍珠发饰近白低饱和，无可靠 HSV 带，配饰层退化为空
  （留在 base，无弹簧滞后）；眨眼/视线/嘴/身体变形照常。
- 13 星际领航：透明宇航头盔不可切分，留在 base；只切青色火箭臂章，
  金星徽留在 base。眼层在头盔玻璃下移动。
- 04 星徽队长：金星徽留在 base、藏青帽为配饰层，帽滞后时星徽与帽
  有 ≤0.03uv 相对偏移。
- 05/08/12/14 等：配饰下 base 为列插值补绘，配饰滞后会露淡色幽灵带
  （小幅滞后可接受；消除需人工绘遮挡层=重绘，与定版约束冲突）。
- 家族原图无手臂/腿：无肢体骨骼，工作靠前倾+bob 表达；转身为
  压缩+视差 2.5D 伪转身。
- 00 Jarvis 本体（realfix2-C 切分）：源图 380×391 非 512，segment.py
  `fit_h=460` 等比缩放+边框中位色垫边到 512 画布（放大 1.18×，略软于
  512 家族图；舞台纹理 256 显示无可见差）。无配饰层（金点/蓝边留在
  base，accessory 退化为空，同 11 珍珠先例）；静置差均 0.055、
  >10 差 0.030%。背景中性平灰与白色高光同色，GrabCut 分不开
  （首切剪影整矩形），改 flood-fill+closing 剪影（segment.py
  flat_bg_alpha）：爆炸图目检耳朵/蓝边/金点无损，耳尖/头顶有
  小缺口、脚下残一线地板影，base 脸心有一粒嘴部补绘微点。00 固定绑 Jarvis 本体（舞台+列表 rig），员工不可选
  （后端 422、创建表单只列 01–14）。

## 降级

WebGL 不可用、`prefers-reduced-motion`、自定义头像、无 avatar_id、
rig 加载失败：该员工（或全舞台）降级为整图 + CSS 动画，不空白。

## 性能分级（fe-suggest-d 分片C）

唯一判定在宿主 `window.JarvisPerf`（ui2-clean/index.html）：减少动画
（系统 `prefers-reduced-motion` 或设置手动开关）> 设置手动强制全动态
（`jarvis-perf-mode=full` 持久化，不覆盖减少动画）> 自动分级
（`hardwareConcurrency`/`deviceMemory`/移动端/省流量/帧率实测打分，
score>=2 低配）。高配全动态；低配只降帧率（CSS 主循环放慢约 1.8 倍、
次级动画关、rig 限 30fps）/粒子（产品无粒子层，config 关）/阴影与
backdrop（CSS 去 backdrop-filter 与气泡阴影、rig 跳地面阴影）；
14 款形象、13 状态与真实事件不变。页面隐藏暂停（CSS
`animation-play-state:paused` + rig 循环查 `document.hidden`）。
rig 独立使用无宿主模块时回落媒体查询判定。

## 单实例舞台（realfix2-C）

桌面/手机双 wrap 共用单个 RigStage + 单 canvas 跨 wrap 迁移，同一 rig
资产只上传一份 GPU 纹理（旧版两 wrap 各一份、隐藏者双份）。列表本体
小 rig（128 纹理）同样单实例在 roster/phList 间迁移。引擎
`textureStats()` 报活纹理数/估算字节（RGBA+mipmap）。
