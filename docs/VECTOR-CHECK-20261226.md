# VECTOR-CHECK 2026-12-26（向量核查）

范围：embedding provider 输入/返回批、维度、搜索阈值、超时、
index-meta、文档摘要字段、存量向量行加载。chunk 记录形状归
`chunk_value`、余弦归 `cosine`、分片判定归 TS 核心，未重做。
新唯一权威 `src/common/vector_value.py`（元素判定委托 chunk_value）。

## 真缺陷与修复

1. **provider 返回向量不判定**：OpenAI/Ollama/本地 ONNX 返回
   字符串/NaN/bool/空向量/批内维度不一致原样骑行，落库才崩或
   检索静默跳过；Ollama 非 dict 载荷 AttributeError 崩。现批
   判定（计数对齐、非空有限数、批内同维），垃圾
   EmbeddingUnavailableError；Ollama 200 错形仍走 legacy 回落，
   legacy 同判定。EmbeddingPipeline 同口径。
2. **裸字符串 texts 逐字嵌入**：`embed("abc")` 按字符出 3 个
   向量且计数自洽。现 texts 必须字符串序列，裸串拒绝；
   Mock/Hashing/ONNX 同口径。dimension 0/负数/垃圾曾出空向量
   或 ZeroDivision，现构造判定 1..65536。
3. **超时 NaN/inf/负数/巨值**：`JARVIS_EMBEDDING_TIMEOUT=nan`
   原样进 urlopen。现有限判定钳制 0.2..600，垃圾回默认；
   probe 同权威。config base_url/model 非字符串 str() 化 repr
   现回默认；APP_ENV 路径段垃圾回 development。
4. **搜索形状崩**：threshold 字符串 TypeError、NaN 静默空结果；
   持久化 hybrid top_k 字符串崩、负数返回 1 条；abstain="false"
   真值门控；rrf_k 垃圾。现 threshold 有限判定、top_k/rrf_k
   先判定、abstain 只认真 True。delete/get list id unhashable
   崩，现读 False/None。tokenize 非字符串崩、query_tokens
   limit 0 返回 1/字符串崩，现判定。
5. **写面身份垃圾**：upsert content_hash/document_id list 崩
   sqlite 绑参（内存面 unhashable）；replace_prefix 持久化
   prefix list 崩；rename new_id list 崩。现写前判定拒绝，
   零写入。set_index_meta None/list/dict str() 化存
   'None'/repr，现标量判定（embedding_dim int 保留），
   get 只读字符串行。
6. **存量坏向量行骑行**：`["a",NaN,true]`/空 doc_id 加载进
   内存，检索/维度分布/列表全带毒。现加载同写面判定跳过。
   list_documents/raw_documents 的 source/title/page_count
   垃圾原样对外，现清洗；ingested_at 非字符串不崩排序。
   search/get/hybrid 返回 metadata 副本，外部改不毒化库。
   FTS bm25 坏分/坏 id 行跳过不崩。

## 验证

新测 `tests/test_vector_check_20261226.py` 5 项先红后绿；
回归见 journal（`--noconftest` 主机高载如实标注，终态以
CI 为准；atomicity/dedup 8 红父树同红，共享默认库
index-meta 污染，非本批）。

## 登记残留

- 存量坏行加载跳过不回写清洗（删数据待 Hughes 批）。
- query 向量垃圾仍由 cosine 权威 fail-closed 0.0（既有口径）。
