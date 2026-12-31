# codebase-memory-mcp 审计 2026-12-29

对象：DeusData/codebase-memory-mcp，约 5.05 万星，2026-02 建仓，纯 C 本地代码图谱 MCP（17 工具、SQLite、tree-sitter、Hybrid LSP、detect_changes、index freshness/coverage）。
许可证：LICENSE 原文核实 MIT，Copyright (c) 2025 DeusData，可直接用保留声明；本批只学设计未复制代码。只静态审计公开资料+临时克隆（已清理），未安装未运行。

## 三堆
- 已有更强：审批门、Space 隔离、记忆溯源、形状判定唯一权威、SSRF/egress。它 installer 写 agent 配置+hooks 默认装，贾维斯审批常开更强。
- 缺且值得学（已落地）：代码图谱索引新鲜度判定。落地 graph_value.judged_code_index_state/code_index_may_answer 唯一权威：索引提交与 HEAD 精确全等且覆盖 complete 才 fresh，stale/partial 拒绝当现状回答，垃圾永不 fresh。
- 不学：curl|sh 安装、hooks 自动装、团队共享图谱默认、遥测/云端（它本无，贾维斯保持）。
- 登记触发：detect_changes 爆炸半径判定、trace_path 跳数上限判定、覆盖缺口清单面，待代码图谱真接通。

## 逐点嘲讽还账
①人家索引新鲜度有判定，贾维斯代码图谱连新鲜不新鲜都不判——本批还账。②人家 17 工具真跑三端原生，贾维斯正式包没有/CI 红/真后端没接——仍欠。③人家 5 万星 51 个 release，贾维斯 Release 为零——仍欠，顶死盯着。

验证：守卫先红后绿 4 passed，ruff F,E9 净，--noconftest 标注。未验：CI 终态、全量 conftest、Windows 真机、对方运行时。
