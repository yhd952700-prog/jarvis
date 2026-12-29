# OpenAI Agents SDK 审计 2026-12-29

对象：openai/openai-agents-python，MIT（GitHub 元数据+多源核实），约3.1万星，0.x。
核心：Agents/Handoffs/Guardrails tripwire/Sessions/Tracing/HITL。

三堆：
- 已有更强：审批门、Space隔离、长期记忆、形状判定唯一权威、guard/handoff判定面。
- 缺且值得学（已落地）：追踪导出判定——对方 tracing 默认开且默认带敏感输入输出，贾维斯反着来：judged_trace_export 唯一权威，导出须 exact True，敏感须 exact True 且导出开，垃圾永不导出。
- 不学：tracing 默认开送云端、默认模型预选、guardrail 只查首尾、贡献关闭的节奏依赖。
登记触发：guardrail 并行 fail-fast、handoff 输入过滤、session 后端矩阵——待真运行面立项。
逐点嘲讽：人家一个 Runner 跑全程，贾维斯判定层一堆真运行没接——追踪导出本批还账，其余仍欠。
未验：CI终态、全量conftest、Windows真机、对方运行时。
