# CHUNK-CHECK 2026-12-26（分片核查）

范围：知识库 chunk 记录形状与向量库写/读面
（`VectorStore`/`PersistentVectorStore` insert、replace_prefix、
upsert、rename、search top_k、get_document_chunks、owner/space
可见性、chunk_index）。分片判定本身归 TS 核心
（knowledge-chunk / batch.chunked，双引擎已搬），本批不重做。
新唯一权威 `src/common/chunk_value.py` 只判记录形状。

## 真缺陷与修复

1. **owners 裸字符串子串可见**：`owners="alice"` 时 owner
   `"a"` 可见（`in` 子串）；owner 为 list 时 str() 化 repr
   可被同 repr 命中。现裸串是一个 owner、垃圾 owner 读空、
   include_unowned 只认真 True、space 非字符串 fail-closed。
2. **chunk_index bool/负数骑行**：`True` 读 1、负数原样，
   排序与改名键毒化。现只认 0..1e7 真整数，坏值回落
   key 后缀。
3. **rename 索引碰撞静默丢 chunk**：两 chunk 同 index
   改名后只剩一、回报 chunks=2。现碰撞拒绝
   `index_collision` 零改动（内存+持久化两面）。
4. **replace_prefix 非原子**：先删旧再逐项写，坏项崩在
   中途旧 chunk 已丢（与 docstring 原子承诺相悖）；重复
   id 静默覆盖。现全项先判定（id/embedding 有限数/
   metadata dict/重复 id）再删，拒绝零改动。
5. **insert/search 形状**：list id 崩 TypeError、字符串/
   NaN/bool embedding 落盘、list metadata 落盘后读面崩；
   top_k 负数切片丢尾、字符串崩。现写面判定拒绝
   ValueError，top_k 只认非负真整数封顶 1000。
6. **get_document_chunks 存量垃圾**：text list 读 repr、
   heading_path 字符串逐字拆、page bool、pages 字符串
   产出「第 x-y 页」。现读面清洗：文本只认 str、
   heading 只认 str 列表、page/pages 只认正整数。

## 验证

新测 `tests/test_chunk_check_20261226.py` 5 项；回归见 journal
（`--noconftest` 主机高载如实标注，终态以 CI 为准）。

## 登记残留

- 存量坏行不回写清洗（读面已 fail-closed，删数据待 Hughes 批）。
- 双 CostManager/PluginRegistry 类本体合并不在本批。
