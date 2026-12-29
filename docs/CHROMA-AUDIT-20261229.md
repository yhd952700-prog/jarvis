# Chroma 审计登记（2026-12-29）

对象：chroma-core/chroma，队列第 71，约 2.9 万星（队列快照），嵌入式向量数据库，集合/元数据过滤/where_document，Cloud 托管面。
许可证：LICENSE 原文核实 Apache-2.0，可直接用代码保留声明；本批只学设计未复制代码。只静态审计公开 LICENSE/README，临时克隆已清理，未安装未运行未碰真实账号/数据。克隆触发执行风险提示后只纯文本读、未运行其内容。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离（Qdrant 批 payload must 精确钉 space_id）、一致性判定（Milvus 批）、无默认模型、花费上限、记忆溯源、遥测默认关。它是数据库引擎无审批权威；Cloud 账号/免费额度默认面不学。
- 缺且值得学（已落地）：集合绑定判定。Chroma 集合绑定创建时的 embedding function/维度/距离度量（l2/ip/cosine）；贾维斯此前换嵌入模型查旧向量没有判定拦，同维度换模型会返回自信的垃圾结果不报错。落地 `vector_value.judged_collection_query/collection_may_query` 唯一权威：模型/维度/度量三者精确一致才 match，任一不一致读 refuse_*（换模型须重嵌入新集合），垃圾绑定读 None 永不放行。
- 不学：整套 Rust/Python 引擎当第二向量权威（已有向量面，待真检索选型实测）、Cloud 托管默认、默认 embedding function 预选（与无默认模型冲突）、get_or_create 静默复用旧集合形状、基准分当可靠性。
- 登记触发：where 元数据算子判定（与 Qdrant payload 对照）、where_document contains/regex 有界判定、upsert 批量 id 唯一/对齐判定、集合 fork/重嵌入迁移判定，待真向量检索接通。

## 嘲讽还账（60 法，每完成必带）
法2 人家集合绑定真跑、pip 装上就能存能搜，贾维斯判定本批还账、真向量检索没接主人日常仍欠；法1 约2.9万星周更真发布对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零全欠；法23 人家 30 秒建库，贾维斯下载点空气；法30 它默认 embedding 方便是软肋，贾维斯无默认模型立场更强但没包可发照嘲。贸易只是其中要干的活，不单列核心。

## 验证
守卫先红 ImportError 后绿 4 passed，窄回归 chroma+milvus+qdrant 标注 --noconftest 终态以 CI 为准，ruff F,E9 净。未验：CI 终态、全量 conftest、真向量库/真检索、Windows 真机、对方运行时、Hughes 目检。
