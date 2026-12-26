# INDEX-CHECK 2026-12-26（索引核查）

范围：产物写入观测索引（`src/artifacts/index.py` record/反查/
verify/rewrite/journal 与 goal 对账）与隔离域全文索引
（`src/common/fulltext_search.py` scope/文档/meta/指纹/search
limit）。分词归 search_tokens、chunk/vector 形状归
chunk_value/vector_value、路径包含归 ai.workspace，本批不重做。
新唯一权威 `src/common/index_value.py` 只判索引记录形状。

## 真缺陷与修复

1. **产物写面无判定**：list execution_id/source 崩 sqlite
   绑参、journal_seq 字符串/bool 原样落盘、巨值 OverflowError、
   task_name 十万字换行骑行。现逐字段判定拒绝 ValueError，
   零写入。
2. **存量坏行毒化整索引**：version 文本行让 history 崩
   int()、且 ORDER BY version DESC 文本行排最前毒化下一次
   record 与 goal 对账（整批 skipped）。现读面清洗跳坏行，
   record 按有效行最大 version 续写。
3. **verify 读工作区外文件**：存量 abs_path 指向 /etc/passwd
   时 verify 真去哈希并回报 exists。现 abs_path 必须落在
   记录 workspace 内（realpath），越界读 unverifiable、
   exists=False、不读文件。
4. **rewrite 路径穿越**：存量 path_key `../escape.txt` 被
   改写到工作区外。现 path_key 先判定，穿越/垃圾行跳过
   不计数，commonpath 二次核对。
5. **反查/对账形状崩**：list id 绑参崩、latest_only
   `"false"` 真值误读、goal 文件 list correlation_id 崩
   整批、journal 裸字符串逐字迭代。现坏 id 读空集、
   只有真 False 关 latest_only、坏行计 skipped 继续。
6. **哈希整文件进内存**：大产物 record/verify 全量 read。
   现流式哈希，非普通文件（fifo/设备）不打开防阻塞。
7. **全文 scope repr 骑行**：list scope_id str() 化成
   `"['alice']"` 隔离域、None 与空串同目录。现 scope 只认
   字符串（存量空串桶保留），垃圾拒绝。
8. **指纹分隔符碰撞**：`['a|b','c']` 与 `['a','b|c']`
   同指纹，账本变了索引不重建留幽灵命中；裸字符串 parts
   逐字哈希。现长度前缀类型编码，裸串/垃圾 part 拒绝。
   指纹值变化使旧派生索引下一次检索整域重建（派生索引
   可弃，账本不变）。
9. **meta 覆盖冒充**：meta_extra 可覆盖 fingerprint/
   scope_id/schema/documents。现保留键不可覆盖，meta
   只收有界标量。
10. **全文文档形状**：list doc_id/body str() 化 repr 进
    索引、重复 doc_id 双命中、裸字符串 docs 逐字迭代、
    search limit 字符串崩/巨值无界。现全部文档先判定再
    动索引（tantivy 不可用也先拒垃圾），批内重复 doc_id
    只留首条，limit 只认真整数钳 1..1000，title/body
    有界截断。

## 验证

新测 `tests/test_index_check_20261226.py` 6 项先红后绿；
回归见 journal（`--noconftest` 主机高载如实标注，
终态以 CI 为准）。tantivy 本机未安装，引擎内真检索
未验，形状判定在引擎加载前完成。

## 登记残留

- 存量坏行不回写清洗（读面 fail-closed，删数据待 Hughes 批）。
- add_documents 与既有索引内 doc_id 重复仍靠调用方水位
  保证（批内重复已去重）。
- stats 计数含存量坏行（总量如实，不冒充有效行数）。
