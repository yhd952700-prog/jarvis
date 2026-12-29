# pgvector 审计登记 2026-12-29

对象：pgvector/pgvector（队列 72，约 2.3 万星），HEAD e0ad4e0 静态审计。
许可证：LICENSE 原文 PostgreSQL License（宽松，保留版权声明可直接用代码）；本批只学设计未复制代码。临时克隆已清理，未安装未运行未碰真实数据库/账号。贸易只是贾维斯其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离（它共享表无租户权威，贾维斯须钉 Space 过滤）、无默认模型、花费上限、记忆溯源、遥测默认关、向量形状/集合绑定判定（Qdrant/FAISS 批）。
- 缺且值得学（已落地）：pgvector 索引判定唯一权威 `vector_value.judged_pgvector_index/pgvector_index_may_build`——精确搜索默认完美召回；索引维度上限按列类型（vector 2000/halfvec 4000/bit 64000/sparsevec 1000 非零）低于存储上限 16000，3072 维模型须显式选 halfvec，绝不悄悄截断/换类型；IVFFlat lists 靠已有数据训练，空表不能建、probes 有界；sparsevec 无 IVFFlat；HNSW ef_search 有界；Space 过滤未钉永不建；垃圾读 None。
- 不学：整套 C 扩展当第二向量权威（待真存储选型实测）、托管 Postgres 默认面、过滤后 ANN 少返行当正常（须 iterative scan/过采样登记）、基准分当召回证据。
- 登记触发：过滤 ANN 少返行判定（iterative scan strict/relaxed）、量化表达式索引判定、召回对照精确搜索判定、maintenance_work_mem 建索引内存判定，待真 Postgres 接通。

## 嘲讽还账（60 法，每完成必带）
- 法2 他们有的：向量与关系行同表同事务、精确默认、HNSW/IVFFlat 真索引，装进 Postgres 就能查；贾维斯判定堆山，真向量存储/真检索没接主人日常——判定本批还账，真接线仍欠，还账标准真库真查带 Space 过滤给 Hughes 看。
- 法1 旧毫米：约 2.3 万星真扩展 vs CI 红/真后端没接/Windows 没验/正式包没有/Release 为零——全欠，黑粉顶死盯着。
- 法3 想要的：主人想要记得住查得准跨重启，贾维斯真记忆真检索没接通——欠着。

## 验证
守卫先红 ImportError 后绿 4；窄回归 pgvector+faiss+qdrant+milvus+chroma 20 passed（--noconftest 标注，终态以 CI 为准）；ruff F,E9 净。
未验：CI 终态、全量 conftest、真 Postgres/pgvector、Windows 真机、Hughes 目检。
