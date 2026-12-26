# QUERY-CHECK-B 2026-12-26 查询核查续

范围：query/filter/sort/pagination 既有 query_text/filter_value/limit_value/pagination 之外查询参数与查询构建面。探针先实证。

## 真缺陷与修复
1. **offset 无上限**：15 处列表端点 offset Query 无 le，offset=10**30 进 SQLite OFFSET OverflowError（500），切片面回声巨值。新唯一权威 `src/common/query_value.py::query_offset` 委托 pagination TS 判定钳 [0,1000000]（与 account_memory le=1000000 同口径），15 处端点（knowledge 文档/无归属、approvals、approvals-center、chat 会话/历史/搜索、inbox、knowledge-enterprise 文档/记忆、plans、tasks、usage by-task、workflow 定义/运行）同走。未改 Query 签名，openapi 不漂移。
2. **词项子句无界**：跨 Bot 记忆检索一词一 LIKE 子句，>1000 词项 expression tree too large 崩。`capped_query_terms` 封顶 32（与 knowledge MAX_QUERY_TERMS 同界）、去重、非字符串/超长项丢、裸字符串不逐字拆；needle 非字符串读空、封顶 2000；limit 走 clamped_limit 1..200（原 int(limit) 垃圾崩）。
3. **query_text 形状**：fold_text/fold_query 非字符串 str() 化 repr 可命中字面文本，现读空；like_escape 非字符串抛 TypeError（repr 模式误命中、空模式 contains 匹配全表）；find_folded 非字符串读空。
4. **filter_value 形状**：normalize_filter_text 非字符串/超 1024 抛 ValueError（原 repr 骑行、垃圾读无过滤会放大结果集）；split_filter_list 只收字符串项、单项超 256 丢、dict/bytes 不迭代键/字节、cap 垃圾回默认封顶 500；exact_tag_like_pattern 非字符串/超长拒绝。
5. **repos 列表无上限**：github digest repos 逐仓打上游 API，现 split_filter_list 封顶 50 项/单项 256。

## 登记残留
- 其余 Query 字符串参数（status/space_id 等）逐个 max_length 未收敛（改签名漂移 openapi，另批同轮再生）；未知 status 静默空列表口径未改（filter 权威 enum 面已覆盖主要端点）。
- 存量坏行不回写清洗。
