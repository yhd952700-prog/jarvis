# Langfuse 审计登记 2026-12-29（队列 47）

对象：langfuse/langfuse，约 3.9 万星（队列快照），HEAD `c4270b9e`。
LICENSE 原文核实：根 LICENSE Copyright (c) 2023-2026 ClickHouse, Inc.——`ee/`、`web/src/ee/`、`worker/src/ee/`、`packages/shared/src/server/ee/` 内容归 `ee/LICENSE` 企业许可（须有效 Enterprise License），其余内容 MIT Expat，可直接用保留声明。`ee/LICENSE` 原文核实同版权、核心不适用企业许可。本批只学设计未复制代码，`ee/` 一行未碰。只静态审计公开 LICENSE/README，临时克隆已清理，未安装未运行未碰真实账号。

它是什么：开源 AI 工程平台——tracing/观测、evals、提示词与技能版本管理（标签 production/latest 在不可变版本间移动）、数据集实验、标注队列，建在 OpenTelemetry 上；云托管与企业模块（SCIM/审计日志/保留策略）另收费。

## 三堆
- 已有更强：审批门/硬底线常开、Space 隔离、trace 导出默认关且敏感载荷 exact-True 才出（它云端默认面反着）、无默认模型、花费上限、记忆溯源。
- 缺且值得学（已落地）：**提示词标签晋升判定**——贾维斯此前只有提示词文本判定，没有版本标签权威，未批准或过期版本也能自称 production，手推 latest 能伪造新鲜。落地 `prompt_value.judged_prompt_promotion/prompt_label_may_promote` 唯一权威：production 须 exact True 批准否则 refuse_unapproved；latest 系统托管手推 refuse_latest_label；批准的旧版上 production 读 promote_rollback 明示回滚；垃圾（影子 bool/字符串版本/越界/未来版本）读 None 永不晋升。
- 不学：`ee/` 企业代码、云托管默认、遥测/数据外送默认面、整套平台当第二观测权威、基准分当可靠性。
- 登记触发：score 数据类型判定（numeric/categorical/boolean 值型匹配）、数据集实验 run-item 关联判定、trace 采样率判定、标注队列判定，待真观测/评测面接通。

## 逐点嘲讽还账（无禁区）
1. 人家提示词版本+标签晋升有规矩，贾维斯连判定都没有——本批还账，真提示词库接线仍欠。
2. 人家 tracing/evals/标注一整套真能自托管，贾维斯观测判定堆山、真后端没接——欠着。
3. 约 3.9 万星周更真发布 vs CI 红/真后端没接/Windows 没验/正式包没有/Release 为零——全欠，黑粉顶死盯着。
4. 人家企业模块收费划界清楚，贾维斯连正式包都没有谈不上收费——欠着。

## 验证
守卫先红 ImportError 后绿 4 passed；窄回归 langfuse+prompt-check-b 8 passed（prompt-check 收集红为稀疏树缺 `src.ai` 基线，diff 纯追加）；ruff F,E9 净；`--noconftest` 标注，终态以 CI 为准。未验：CI 终态、全量 conftest、真观测/真提示词库、Windows 真机、对方运行时、Hughes 目检。
