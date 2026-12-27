# INGEST-CHECK 20261226

范围：入库执行残留面。queue-check 已覆盖入库队列声明形状
（上限/id/submit 字段/snapshot 主字段），未重做；本批查
worker 执行与文档入库入口，探针先实证。

判定唯一权威 `src/common/ingest_value.py`，委托
queue_value/knowledge_value。

真缺陷（探针先实证）：
1. snapshot created/started/finished/error/error_code/note
   变异垃圾原样骑行（含 token dict）。现文本/错误码判定。
2. _cleanup_source 容器 source TypeError 崩，done 信号
   被挡。现源判定，容器不崩不删。
3. submit 容器 text 照进服务假 succeeded、容器 file
   source 崩清理。现同步 ValueError fail-closed。
4. 服务 outcome chunks="banana"/非 dict 在 succeeded
   已置后崩、计数不全、token 骑行；on_progress 容器
   崩入库。现 outcome 清洗判定计数、progress 判定。
5. 提取结果垃圾（quality.summary 崩、page_count
   banana、metadata 列表对、title 容器）在 try 外崩，
   job 永挂 running。现字段判定、摘要安全、metadata
   剥敏感键、pages 判定，终态必达。
6. documents.ingest 容器 owner/space str() repr 成
   身份命名空间、metadata 列表对 token 入店、pages/
   回调/cancel 垃圾崩、store outcome removed="banana"
   写入后崩、deduplicated="false" 真值读、坏向量
   照写入。现入口判定、敏感键剥离、outcome 判定、
   向量表判定（条数/同维/有限）坏表不写入。

验证：守卫先红 6 后绿 6；回归 queue+ingest-queue-limit
+knowledge 守卫 10 passed（1 error 为 --noconftest 缺
auth_headers）；documents-admin ingest 子集 8 红为
--noconftest 共享 store 维度污染，stash 父提交对照同红，
非本批。ruff F,E9 净。--noconftest 高载标注，CI 终态
为准。存量坏行不回写（删数据待 Hughes 批）。
