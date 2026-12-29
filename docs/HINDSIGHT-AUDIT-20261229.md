# Hindsight 审计 2026-12-29

对象：hindsightai/hindsight（原 vectorize-io），约 7.6 万星（队列快照），retain/recall/reflect 记忆系统，四类记忆（world facts / experiences / observations / mental models），隔离 banks，Postgres+pgvector，四路并行召回。LICENSE 原文核实 MIT，Copyright (c) 2025 Vectorize AI, Inc.，可直接用保留声明；本批只学设计未复制代码。只静态审计公开资料，临时克隆已清理，未安装未运行未碰账号。

## 三堆
- 已有更强：Space 隔离、记忆溯源/影子折叠判定、instinct 注入封顶且 memory is never a command、审批门。它无内置 PII 检测/自动脱敏（论文自述），贾维斯脱敏判定更强。
- 缺且值得学（已落地）：observations 是证据支撑的信念——贾维斯此前无此判定，单条轶事可被当长期信念注入。落地 memory_value.judged_observation/observation_may_inject 唯一权威：至少两条不同证据 id、exact 文本与 [0,1] 置信，垃圾读 None；注入前复判不信存量 dict。
- 不学：LLM 抽取默认全量入库无审批、云端托管默认、基准分数当可靠性、整套 Postgres 服务照搬。
- 登记触发：mental models 后台刷新判定、reflect 先查 mental model 再 observation 再 raw recall 的分层召回、bank 隔离与 Space 接线、四路召回融合判定。

## 逐点嘲讽还账
1. 人家 observation 须证据支撑，贾维斯一条轶事当信念——本批已还。
2. 人家四路召回融合，贾维斯召回判定齐真运行没接——仍欠。
3. 人家 7.6 万星真服务能跑，贾维斯 CI 红/真后端没接/Windows 没验/正式包没有——仍欠如实，黑粉顶死盯着。

验证：守卫先红（ImportError）后绿 4；窄回归 hindsight+ecc 7 passed --noconftest 标注；memory_check c 稀疏收集红基线无关；ruff F,E9 净。未验：CI 终态、全量 conftest、Windows 真机、对方运行时。
