# 聊天核查续批 2026-12-27

范围：聊天残留面——附件写/读 JSON、搜索存量坏行与摘要、
会话字典存量行、分词依赖缺失降级。chat-check 20261226
消息落库判定、search-check-b 搜索入口、网关 ChatRequest/
_validated_attachments 未重做；存量坏行不回写不删
（Hughes 已批删坏行，须备份+清单+CI 绿轮）。

## 真缺陷与修复

判定扩唯一权威 `src/common/chat_value.py`
（`chat_attachments_or_none`/`stored_attachments`/
`stored_label`/`stored_flag`/`chat_snippet_width`）：

1. **附件写面无判定**：裸串附件逐字拆存、dict 存键名、
   secret 键原样落盘并经 load_turns 回吐前端、无界数量/
   字段、NaN 写非法 JSON、不可序列化崩写。现
   append/append_turn/presave 写前判定，只存网关规范
   path/name/size 三字段（path≤1024、name≤255、size 真
   int、≤10 个），多余/secret 键丢弃，垃圾抛
   ConversationStoreError 零写入。
2. **附件读面骑行**：存量 JSON 的 secret/嵌套键原样回吐、
   十万条照收。现 `stored_attachments` 清洗封顶，
   坏行读空不崩。
3. **搜索坏行崩/骑行**：存量垃圾 turn `int()` 崩整表、
   blob role `str()` repr、摘要容器/blob repr 含 secret、
   width 垃圾崩/负数乱截/天文无界。现 stored_turn/
   stored_role/stored_content 清洗，width 判定钳 [0,500]；
   tantivy body 清洗、垃圾 doc_id 跳过。
4. **会话字典坏行崩/假归档**：垃圾 epoch `float()` 崩
   列表、archived `"false"` 读 True、容器 title/session/
   space repr 骑行。现全字段清洗，archived 只认真
   True/DB 1，垃圾读空/0/jarvis。
5. **分词依赖缺失崩搜索**：regex 缺失时 _fts_query/
   _query_terms/_fts_index_text 直接抛。现降级逐行扫描/
   空格切分/原文小写索引，不崩写面与搜索。

## 验证

守卫先红 4 后绿 4 passed（`--noconftest` 高载标注）；
回归 chat-check 20261226 + vault-chat 19 passed；
search-check-b + chat-connect 9 passed、1 红
test_inmemory_search_garbage stash 前后同红既有
（memory 面）；ruff F,E9 净。

如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真模型/真账号、tantivy 真索引
（本地缺 regex/tantivy 环境）。
