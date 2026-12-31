# Phoenix 审计登记 2026-12-29

对象：Arize-ai/phoenix，约 1.3 万星（队列快照），AI 观测/评测平台：
OpenTelemetry/OpenInference 追踪、评测、版本化数据集与实验、
提示词迭代、人工标注。贸易只是贾维斯其中一个功能，本审计按
通用观测/评测能力看。

许可证核原文：主体 Elastic License 2.0（ELv2，source-available，
非 OSI 开源，禁止向第三方提供托管/管理服务、禁止绕许可键、
保留声明）；client/OpenTelemetry 包 Apache-2.0，本批未用。
受限：只学设计，未复制代码。只静态审计公开资料，未安装
未运行，未碰真实账号/追踪数据，无外部克隆。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离、追踪导出默认关与
  敏感内容判定、评测断言集判定、提示词标签晋升判定
  （Langfuse 批）、无默认模型、遥测默认关。
- 缺且值得学（已落地）：实验可比判定——版本化数据集上跑的
  实验，只有同数据集同版本、同评测器集、同完成样本数才可比，
  新版本数据绝不悄悄和旧运行比，未完成运行永不参与比较。
  落地 eval_value 唯一权威
  judged_experiment_run/experiments_may_compare，垃圾拒绝。
- 不学：ELv2 主体整套引入（第二套观测权威+托管限制）、
  云托管默认、追踪数据默认外发、整包 OpenInference 当核心。
- 登记触发：trace 转数据集候选判定、人工标注覆盖模型评测
  判定、span 回放判定，待真观测面接通。

## 逐点嘲讽还账（无禁区）
1. 人家实验同版本才可比，贾维斯连可比判定都没有——本批还账。
2. 人家 pip 装上就有追踪 UI，贾维斯真后端没接——欠着。
3. 约 1.3 万星真发布 vs CI 红/Windows 没验/正式包没有/
   Release 为零——全欠，黑粉顶死盯着。
4. ELv2 不是真开源还自称 open-source——人家软肋，贾维斯
   MIT 真开源，立场更强；但贾维斯没包可发，嘲讽照单全收。

验证：守卫先红 ImportError 后绿 4，窄回归含 promptfoo 守卫
8 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。
未验：CI 终态、全量 conftest、Windows 真机、对方运行时、
真观测接线、Hughes 目检。
