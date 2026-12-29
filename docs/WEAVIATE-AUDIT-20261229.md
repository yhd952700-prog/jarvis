# Weaviate 审计登记（2026-12-29）

对象：weaviate/weaviate，队列第 73，约 1.7 万星（队列快照），向量数据库，混合检索（BM25+向量 alpha 融合）/多租户/模块化 vectorizer。
许可证：LICENSE 原文核实（前线静态核实）wl/ 目录外 BSD-3-Clause 可直接用保留声明；wl/ 内企业许可（namespaces/备份去重/自恢复等，许可键启用）受限只学不拿不绕键。本批只学设计未复制代码，未安装未运行未碰真实账号/数据，未克隆外部仓。

## 三堆
- 已有更强：审批门/硬底线、Space 隔离（Qdrant 批 payload must 精确钉 space_id）、集合绑定判定（Chroma 批）、一致性判定（Milvus 批）、无默认模型、花费上限、遥测默认关。它是数据库引擎无审批权威；云托管/企业许可键默认面不学。
- 缺且值得学（已落地）：混合检索 alpha 判定。alpha 0 纯关键词、1 纯向量、之间真融合须两边都在；贾维斯此前融合权重没有判定，越界/垃圾 alpha 猜融合、缺一边硬融、没 Space 过滤的混合召回跨 Space 更宽。落地 `vector_value.judged_hybrid_alpha/hybrid_may_search` 唯一权威：alpha 精确 0..1（bool/字符串/NaN/越界读 None 永不猜），Space 必带读 refuse_no_space，缺关键词/向量读 refuse_no_*，纯模式只须自己一边。
- 不学：wl/ 企业模块整包、云托管默认、整套 Go 向量库当第二检索权威、vectorizer 模块目录整包默认开、默认 embedding 预选。
- 登记触发：BM25 参数（b/k1）有界判定、融合方式（rankedFusion/relativeScoreFusion）判定、多租户租户状态（HOT/COLD）判定、生成式检索（RAG）出处判定，待真向量检索接通。

## 嘲讽还账（60 法，每完成必带）
法2 人家混合检索多租户真跑真发布，贾维斯判定本批还账、真向量检索没接主人日常仍欠；法1 约1.7万星对 CI 红/真后端没接/Windows 没验/正式包没有/Release 为零全欠；法22 人家企业目录划界清楚，贾维斯连正式包都没有；法23 人家装上就能搜，贾维斯下载点空气。贸易只是其中要干的活，不单列核心。

## 验证
守卫先红 ImportError 后绿 4 passed，窄回归 weaviate+chroma+milvus+qdrant 标注 --noconftest 终态以 CI 为准，ruff F,E9 净。未验：CI 终态、全量 conftest、真向量库/真检索、Windows 真机、对方运行时、Hughes 目检。
