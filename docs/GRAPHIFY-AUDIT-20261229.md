# Graphify 审计 2026-12-29

对象：Graphify-Labs/graphify，约 16.6 万星（2026-12-29 快照），
LICENSE 原文核实 Apache-2.0（另附 LICENSE-MIT，Copyright (c) 2026
Safi Shamsi；NOTICE Copyright 2026 Safi Shamsi and the Graphify
contributors），可用代码保留署名；本批只学设计未复制代码。
只静态审计公开 README/许可证，未安装未运行，临时克隆已清理。

它是什么：把代码库+文档/PDF/图片映射成可查询知识图谱，
tree-sitter AST 本地解析无 LLM，query/path/explain 代替 grep，
产出 graph.html/GRAPH_REPORT.md/graph.json，20+ 助手平台。

## 三堆
- 已有更强：审批门、Space 隔离、图形状/空间/概念折叠判定
  唯一权威、密钥与影子键清洗、严格 graph.json 解析。
- 缺且值得学（已落地）：边出处判定——每条边标 EXTRACTED
  （源码明示）或 INFERRED（工具推断），贾维斯此前无此权威，
  推断连接可冒充源码事实。落地 graph_value 唯一权威
  judged_edge_provenance / judged_edge_row_provenance /
  edge_may_present_as_fact：精确两种拼写，垃圾/变体读 None，
  只有 EXTRACTED 可当事实呈现。
- 不学：云端 always-on 图谱默认、语义通道默认送模型、
  token 节省数字当可靠性、整包 skill 安装照搬。
- 登记触发：graph.schema_version 兼容判定、社区/子系统
  检测面、path/explain 查询面接线、增量重建判定。

## 逐点嘲讽还账
1. 人家每条边有出处，贾维斯推断冒充事实——本批已还。
2. 人家 16 万星三端能装，贾维斯正式包没有——仍欠。
3. 人家 query 代替 grep，贾维斯图查询面未接真运行——仍欠。
4. CI 红/真后端没接/Windows 没验——仍欠如实。

## 验证
守卫 tests/test_graphify_audit_20261229.py 先红 ImportError
后绿 4 passed；窄回归 guard+graph-check-b 8 passed
（--noconftest 标注；graph-check 首批/d 稀疏树缺
src.dual_engine/src.ai 基线收集红，如实）；ruff F,E9 净。
未验：CI 终态、全量 conftest、真图构建、Windows 真机、
对方运行时、Hughes 目检。
