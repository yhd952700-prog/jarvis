# Chart.js 审计登记（队列 131，2026-12-29）

对象：chartjs/Chart.js 约 6.7 万星（队列快照），canvas 八图型
（line/bar/doughnut/pie/radar/polarArea/bubble/scatter）+ 混合图，
动画/提示/图例/响应式默认开。许可证 MIT（GitHub 组织页、官网、
LICENSE 副本多源核实，Copyright Chart.js Contributors），可直接
用保留声明；本批只学设计未复制代码，未安装未运行未克隆。
贸易只是其中要干的活，不单列核心。129 ECharts/130 D3 活线未撞。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、
  遥测默认关、形状锁定、吉祥物家族、文本图/白板判定、看板查询判定。
- 缺且值得学（已落地）：canvas 图表准入判定
  `render_value.judged_canvas_chart/canvas_chart_may_draw` 唯一权威。
  学它 canvas 避开上千 DOM 节点、大数据仍流畅；canvas 对读屏不可见、
  画布复用前须 destroy 旧实例。贾维斯更严：具名 Space、注册图型、
  数据集 ≤16、点 ≤100000、超 10000 点必抽稀、文本替代必备、
  减少动态时禁动画、卸载必 destroy、插件须注册、垃圾读 None 永不画。
- 不学：整套 Chart.js 当第二图表权威（ECharts/D3 同类只许一家真接线）、
  社区插件整包、CDN 不钉版、canvas 无文本替代裸上。

登记触发：钉版升级判定、数据标签/缩放插件准入、时间轴适配器准入、
导出图片溯源，待真图表接线。

## 七帽/自嘲/承诺/盲抽
七帽：主人分身/对手作者附体/证据法官自审/一年后维护者/红队攻击者/
付费客户/路边野狗。自嘲：交判定不是图，七帽戴齐也救不了没接通。
承诺：真后端估计 2026-12-31 至 2027-01-02 挂墙不变，本批不算还。
盲抽：10000 点 draw、20000 点无抽稀具名拒绝、减少动态+动画具名拒绝，
守卫覆盖。

## 验证/未验
守卫先红 ImportError 后绿 5，窄回归 chartjs+mermaid+excalidraw
15 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。
未验：CI 终态、全量 conftest、真图表接线、Windows 真机、
对方运行时、Hughes 目检、LICENSE 原文逐字。
