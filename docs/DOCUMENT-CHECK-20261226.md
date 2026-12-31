# DOCUMENT-CHECK 20261226

范围：文档残留面。ingest-check 已覆盖 documents.ingest 入口、
knowledge-check 已覆盖 scope/id/命中文本，未重做；本批查
文档生成（PDF/XLSX/PPTX）+ 网关文件名/space + 知识文档
管理读面（list/unassigned/chunks/owner/delete），探针先实证。

判定唯一权威 `src/common/document_value.py`，委托
sanitize/knowledge/upgrade；限额判定仍归 TS document-limits
核心，提取错误标记回放与先后序不变。

真缺陷（探针先实证）：
1. 容器标题/段落/要点/表名/单元格 str() repr 骑行进文件
   （token dict 原样印进文档）。现形状判定拒绝，绝不 repr。
2. 裸串段落/要点/表格/行逐字拆（"hello" 变 5 段、
   rows="ab" 变两行 a/b）。现序列只认 list/tuple。
3. XLSX NaN/inf 单元格静默写成空（假成功丢数）；非法 XML
   字符崩 openpyxl IllegalCharacterError（网关 500）。
   现判 ValueError，网关回 400 人话；公式单元格保留。
4. 网关 _filename 容器 ext TypeError 崩；_validated_space_id
   容器 space repr 成 id。现判 ValueError，绝不静默降全局。
5. 管理读面垃圾行/total="banana"/敏感键 metadata 原样骑行、
   unassigned preview_chars="banana" 崩、容器 document_id
   repr 匹配、heading_path 裸串逐字拆、delete outcome
   deleted="false" 真值读已删且 chunks_removed="banana" 崩。
   现行/块清洗、id 判定、计数判定、只有真 True 算已删。

验证：守卫先红 7 后绿 7；回归 documents+dual-limits 15
passed、knowledge/ingest/queue 守卫 15 passed（--noconftest
高载如实标注，终态以 CI 为准）。ruff F,E9 净。
存量坏行不回写（删数据待 Hughes 批）。
