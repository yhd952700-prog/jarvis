# Milvus 审计登记（2026-12-29）

对象：milvus-io/milvus，队列第 69，约 4.6 万星（队列快照），分布式向量数据库，LF AI & Data 项目，Zilliz 主贡献。
许可证：LICENSE 原文核实 Apache-2.0，可直接用代码保留声明；本批只学设计未复制代码。只静态审计公开 LICENSE/README，临时克隆已清理，未安装未运行未碰真实集群/账号。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离（Qdrant 批 payload must 精确钉 space_id）、无默认模型、花费上限、记忆溯源、遥测默认关。它是数据库引擎无审批权威；云托管/Zilliz 默认面不学。
- 缺且值得学（已落地）：一致性级别判定。Milvus 四级 strong/bounded/session/eventual 按搜索选；贾维斯此前检索新鲜度靠猜，刚存的记忆搜不到、弱一致冒充最新都没判定拦。落地 `vector_value.judged_consistency/search_may_claim_latest` 唯一权威：只有 strong 可称最新；bounded 须带毫秒界、session 须带 session id；垃圾级别读 None。
- 不学：整套 Go/C++ 分布式集群当第二向量权威（已有向量面，待真检索选型实测）、K8s 运维面、云账号默认、动态 schema 无界字段、基准分当可靠性。
- 登记触发：partition-key 多租户判定（与 Qdrant payload 隔离对照）、range search 半径判定、hybrid RRF 权重判定、segment seal/load 状态判定，待真向量检索接通。

## 嘲讽还账（60 法，每完成必带）
法2 人家四级一致性真跑十亿向量，贾维斯判定本批还账、真向量检索没接主人日常仍欠；法1 约4.6万星真发布对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零全欠；法23 人家装上能搜，贾维斯下载点空气。贸易只是其中要干的活，不单列核心。

## 验证
守卫先红 ImportError 后绿 4 passed，ruff F,E9 净，--noconftest 标注终态以 CI 为准。未验：CI 终态、全量 conftest、真向量库/真检索、Windows 真机、对方运行时、Hughes 目检。
