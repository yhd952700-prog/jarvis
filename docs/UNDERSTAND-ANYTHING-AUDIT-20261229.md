# Understand Anything 审计（队列 137）2026-12-29

对象：Understand Anything（Lum1104/Understand-Anything，现 Egonex-AI org），约 9.7 万星（队列快照），把代码库/知识库变成可探索、搜索、提问的交互知识图谱：多 agent 管线扫描文件/函数/类/依赖，tree-sitter 确定性提取 + LLM 语义层，图谱 JSON 入仓团队共享免重跑，dashboard 按架构层着色，diff 影响分析，云发布为付费服务。

许可证：MIT（公开源多源核实，LICENSE 原文逐字未验如实标注），可直接用保留声明；云服务不拿。本批只学设计未复制代码，未安装未运行未克隆未碰真实账号。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、遥测默认关、localhost 绑定、边溯源判定（EXTRACTED/INFERRED）、代码索引新鲜度判定、影响查询判定。
- 缺且值得学（已落地）：代码库图谱构建准入判定 `graph_value.judged_codebase_graph_build/codebase_graph_may_build` 唯一权威——上游首跑把整个代码库送 LLM 且 token 消耗大；贾维斯更严：具名 Space（通配拒）、范围主人批准且秘密排除、LLM 外发须批准、花费上限有界（≤100 美元）、确定性提取必备、LLM 摘要必须标注、节点 ≤100000、发布图谱须主人批准、垃圾读 None 永不构建。
- 不学：整套插件/dashboard 当第二控制台/图谱权威、整库无界送 LLM、云发布默认面、图谱 JSON 无新鲜度声称、curl|bash 安装。
- 登记触发：图谱新鲜度指纹对账、增量更新判定、导览/问答引用溯源、图谱体积/LFS 判定，待真图谱接线。

## 验证
守卫先红 ImportError 后绿 5，窄回归本批+GitNexus+Graphify 13 passed（`--noconftest` 标注，终态以 CI 为准），ruff F,E9 净。盲抽：节点 100000 构建、通配 Space/未批发布具名拒绝、垃圾 None。

七帽自嘲：判定一块砖不是图谱，付费客户不掏钱，野狗看得出没装。承诺：真后端估计 2026-12-31 至 2027-01-02 挂墙不变，本批不算还。未验：LICENSE 原文逐字、CI 终态、全量 conftest、真图谱接线、Windows 真机、对方运行时、Hughes 目检。
