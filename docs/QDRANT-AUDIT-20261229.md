# Qdrant 审计 2026-12-29

对象 qdrant/qdrant，Rust 向量数据库，约3.6万星（队列快照），v1.21.0。
许可证 LICENSE 原文核实 Apache-2.0，可直接用保留署名；本批只学设计未复制代码。
浅克隆触发执行风险检查后清理临时克隆，只用公开资料，未安装未运行。

三堆：
- 已有更强：Space隔离、审批门、向量形状唯一权威、RRF判定、记忆溯源。
- 缺且值得学（已落地）：payload过滤是搜索的一部分不是后过滤，租户隔离只认must精确space_id。落地 vector_value.judged_payload_filter/payload_filter_may_search：must/should/must_not精确子句、条件有界64、垃圾拒绝、space只在should/must_not不算隔离。
- 不学：独立向量库服务器整套引入（贾维斯本地优先、单机规模未到）、云托管默认、任意payload无判定直查。
登记触发：filterable HNSW/量化/混合融合待向量规模实测、payload索引类型矩阵、快照备份恢复演练。

逐点嘲讽：人家过滤进图遍历贾维斯连payload判定都没有——已落地；人家量化省97%内存贾维斯磁盘配额天天满——登记未还；三万星真发布 vs CI红/真后端没接/Windows没验/正式包没有——仍欠。

验证：守卫红ImportError后绿4；窄回归 vector/embedding 收集红为稀疏树缺src.knowledge基线，--noconftest标注；ruff F,E9净。未验CI终态/全量conftest/Windows真机/对方运行时。

> superseded（面12，2026-12-31）：judged_payload_filter 判定已删，payload 过滤真相归官方 qdrant-client Filter/FieldCondition，见 docs/OSS-FACE-REPLACEMENT-20261231.md 面12。
