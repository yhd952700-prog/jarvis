# PostHog 审计（队列 106，2026-12-29）

对象 PostHog/posthog 约 4.1 万星队列快照，产品分析/会话
回放/功能开关/实验/问卷/错误追踪一体。许可证核原文措辞：
根 LICENSE「All content that resides under the ee/ directory
... is licensed under ee/LICENSE」「Content outside ... is
available under the MIT Expat license」；ee/ 为 Enterprise
license 生产用须订阅，posthog-foss 为去 ee/ 的 MIT 镜像。
结论 ee/ 外 MIT 可直接用保留声明，ee/ 只学不拿。本批只学
设计未复制代码，未安装未运行未克隆未碰真实账号。105
Superset 活线未撞。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、
  花费上限、遥测默认关、localhost+审批保留、分析结果
  对账判定、实验可比判定。
- 缺且值得学（已落地）：会话回放采集准入判定
  analytics_value.judged_session_replay_capture/
  session_replay_may_capture 唯一权威——学 PostHog 回放
  默认遮罩输入，贾维斯更严：主人显式 opt-in 才采（默认
  关具名拒）、输入与文本全遮罩、网络请求体永不采、控制
  台永不采、Space 绑定、留存 1–30 天有界、垃圾读 None
  永不采集。
- 不学：整套 ClickHouse/Kafka 平台当第二分析权威、ee/
  企业代码、云托管默认外发、autocapture 全量默认开、
  回放不遮罩选项、问卷/实验整包第二权威。
- 登记触发：功能开关判定（主人显式/默认关/过期回收）、
  实验分组判定（同 Space/花费上限）、事件属性脱敏判定、
  回放留存到期删除证明，待真分析接线。

## 验证
守卫先红 ImportError 后绿 3，窄回归 posthog+analytics
10 passed（--noconftest 标注，终态以 CI 为准；telemetry
守卫 --noconftest 下 src.ai 导入错为既有环境问题非本批），
ruff F,E9 净。随机盲抽：retention bool/字符串/浮点、
opt-in 整数 1 均读 None 不采集（守卫覆盖）。
未验：CI 终态、全量 conftest、真回放/真分析接线、
Windows 真机、对方运行时、Hughes 目检。

## 嘲讽（60 法，每完成必带，含干活方式）
法2 人家分析回放开关实验真跑、真用户真数据，贾维斯
回放判定本批还账、真分析没接主人日常仍欠；法1 约 4.1
万星 ee/ 外 MIT 装上真发布，对 CI 红/真后端没接/
Windows 没验/正式包没有/Release 为零老四条全欠；
干活方式自嘲：施工队七帽戴齐交的还是一块判定砖，
判定堆山真接线没通，Superset 宽 claim 占满 value 面
靠无 write-path 绕行，派单防撞车防成绕路；法23 人家
云上免费档真跑贾维斯下载点空气；法29 分析看板与订
机票陪聊天贸易同级，哪件都没真接通。
