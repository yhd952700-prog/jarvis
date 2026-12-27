# CHUNKING-CHECK 2026-12-26（分片适配核查）

范围：Python 分片适配层入口形状（`knowledge/chunker.py`
四入口 + `TextChunk` 直构、`ai/knowledge/text.py`
split_chunks/excerpt、`common/chunking.py` 批大小上限）。
分片判定归 TS 核心、chunk 记录形状归 chunk-check、
Pipeline 参数归 embedding-check，均不重做。
新唯一权威 `src/common/chunking_value.py`。

## 真缺陷与修复

1. **非字符串文本 repr 骑行/裸崩**：`chunk_text(["a"*600])`
   返回 list 切片、`chunk_text(b"...")` 返回 bytes chunk，
   进嵌入/落盘；int 裸 `len()` TypeError；sentences/
   structured/split_chunks 非字符串 AttributeError。
   现入口判定：None 读空（既有行为），非字符串 TypeError。
2. **分页页码垃圾骑行**：page="x"/True/-3 原样进
   `TextChunk.page/pages` 与元数据 page_label；pages 裸串/
   三元组 unpack 裸崩。现分页输入全判定（正整数页码+
   字符串正文），拒绝零产出。
3. **TextChunk 直构照信**：heading_path 裸串逐字拆成
   「a / b / c」面包屑、text 整数 repr 进 embed_text、
   index bool/负数照存。现 `__post_init__` 全判定，
   list 归一 tuple。
4. **excerpt 上限垃圾**：limit 字符串比较裸崩、负数产出
   无意义窗口、bool 读 1；text list 裸崩。现 limit 正
   整数判定，文本/查询形状判定（None 读空）。
5. **批大小超上限裸崩**：`chunked_batches(xs, 10**30)`
   TS 判定放行后 islice ValueError。现超 sys.maxsize
   干净 ChunkingError 拒绝。

## 验证

新测 `tests/test_chunking_check_20261226.py` 先红 5 后绿 5；
回归 chunk/embedding/structured/more-itertools/document
133 passed + 10 红（document_import 维度 3 vs 1536，
父树 stash 同红实证，--noconftest 环境红非本批）；
终态以 CI 为准。

## 登记残留

- `chunk_text(separator=...)` 参数被校验但不参与判定
  （固定窗口），非默认分隔符静默忽略——语义归 TS
  判定批处理，本批不改行为不假报。
- 存量坏 chunk 记录不回写（删数据待 Hughes 批）。
