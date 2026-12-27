# 吉祥物全处动效盘点 2026-12-27

Hughes 2026-12-27 04:27：除 3D 办公室外，凡出现吉祥物处都按
真状态动；13 状态真驱动不假动画，低配降帧率。逐处核实如下
（状态权威：后端 avatar SSE / statusOf / lsStateOf，同一份）。

## 本来就动（核实通过，未重做）

- 开机动画 boot-v5：粒子重组 + 每成员自身工作动作，注册表
  动态，低配/Reduced Motion 降级。
- Living 舞台（空间页）：13 状态 mascot-anim-* 全覆盖 +
  perf-low 降速 + perf-hidden 暂停。
- 左栏员工名册 Avatar：av-anim-<status> + 选中跳一下
  （真实点击反馈）。
- 聊天页头 #chatAv：av-anim-<statusOf>。
- 电脑页 bigav、手机端 face：av-anim-<status>。
- 托盘：真状态图标 idle/working/waiting/error/stopped
  （tray_state 读网关真实执行态，读不到明说不猜；OS 托盘
  图标按状态切换，不做假动画）。快捷方式为静态品牌图标，
  无状态语义，不动（诚实标注）。

## 本批补齐（此前静态）

- 聊天消息头像 .mav → av-anim-<employee.status>。
- 工作空状态头像 → av-anim-<status>。
- 组织架构节点（org-stage + org-flow 两处）→ av-anim-<status>。
- 空间成员列表 sp-member → av-anim-<status>（岛侧可选字段，
  宿主 companySnapshot 需补 status=statusOf，见下）。
- 通知 toast 头像 → av-anim-<status>（岛侧可选字段，宿主
  jcNotifyToast 需带发送者 status，见下）。
- 个人资料头头像 → av-anim-<status>（岛侧可选字段，宿主
  profileSnapshot 需补 status=statusOf(e)，见下）。
- 创建 Bot 预览：选中吉祥物呼吸预览（av-anim-listening 的
  breathe）；Bot 未创建、无员工状态，这是预览不是假状态，
  未选中保持静止。
- 3D 办公室：真 3D 模型按状态姿势（坐姿打字/举手/庆祝/
  思考/聚集/离线垂头）+ 走路摆腿转向 + hover 名+状态 +
  点击进聊天；低配降像素比/阴影/帧率（12fps），常态 30fps
  上限，隐藏页不渲染。

## 待宿主接线（workbench-ui 线持有 index.html，协调中）

岛侧已兼容可选 status，缺字段时读 idle 静止不假装。宿主
三处补一行 status 即可全亮（与界面线合并时同轮）：
companySnapshot groups.members、profileSnapshot、jcNotifyToast
调用处。固定名工作台重建同理由界面线单例执行，本线不抢。

## 未验

真浏览器截图对照（本地无 Chromium、Playwright 缓存空，
见 journal）、Windows 真机托盘、GPU 帧率、Hughes 视觉验收。

## beauty6-b53 收尾（workbench-ui 线）
- 宿主接线已由 host-wire 批补齐（空间成员/通知/profile）。
- 本批补最后静态处：团队电脑行 av-anim-<status>（宿主 team
  快照补 status）、资料头像选择器选中 idle 预览、
  av-anim-idle 呼吸（原 animation:none）、
  prefers-reduced-motion 全停。守卫
  test_beauty6_b53_mascot_motion 先红3后绿。
