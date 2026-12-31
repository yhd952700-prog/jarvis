# FAISS 审计登记（2026-12-29）

对象：facebookresearch/faiss，队列第 70，约 4.2 万星（队列快照），Meta 的稠密向量相似搜索/聚类 C++ 库（Python 封装），是库不是数据库/服务器。
许可证：LICENSE 原文核实 MIT（Copyright Facebook, Inc. and its affiliates），可直接用代码保留声明；本批只学设计未复制代码。只静态审计公开 LICENSE/README，临时克隆已清理，未安装未运行未碰真实数据/账号。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离（Qdrant 批 payload must 精确钉 space_id）、无默认模型、花费上限、记忆溯源、遥测默认关。它是索引库无审批/租户权威；GPU/云默认面不学。
- 缺且值得学（已落地）：向量索引判定。FAISS 索引选择是召回/延迟/内存三方交易：Flat 精确免训练、IVF/PQ 必须先训练、nprobe 有界于 nlist（大 nlist 配 nprobe=1 召回悄悄塌）、PQ 子量化器须整除维度、HNSW ef 有界、cosine 只认归一化向量。贾维斯此前索引类型/度量/训练状态靠猜。落地 `vector_value.judged_vector_index/vector_index_may_search` 唯一权威：垃圾读 None；索引本身无租户过滤，搜索还须 Space 过滤精确钉住，未钉永不搜。
- 不学：整套 C++/GPU 引擎当第二向量权威（已有向量面，待真检索选型实测）、十亿级规模当默认形状、基准分当可靠性、无过滤裸索引搜索。
- 登记触发：recall@k 实测门判定、训练样本代表性判定、索引持久化版本判定、IDMap 删除/更新判定，待真向量检索接通。

## 嘲讽还账（60 法，每完成必带）
法2 人家真向量检索真索引十亿级，贾维斯判定本批还账、真检索没接主人日常仍欠；法1 约4.2万星真发布对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零全欠；法23 人家装上能搜，贾维斯下载点空气；法29 抽查记事找记忆——真记忆检索没接通，贸易同级不单列。黑粉顶死盯着。

## 验证
守卫先红 ImportError 后绿，ruff F,E9 净，--noconftest 标注终态以 CI 为准。未验：CI 终态、全量 conftest、真向量库/真检索、Windows 真机、对方运行时、Hughes 目检。
