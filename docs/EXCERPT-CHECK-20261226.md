# EXCERPT-CHECK 2026-12-26

判定收归新唯一权威 `src/common/excerpt_value.py`；knowledge
excerpt/chunking、evidence、research 已覆盖面未重做。探针先实证。

## 真缺陷与修复
1. **句界截断 repr 骑行**：`_shorten_text({"a":1})` 读成
   `"{'a': 1}"`，limit 负数/True 怪截、字符串崩。现委托
   `shorten_excerpt`，非文本读空、上限须正整数。
2. **编排简报 repr 骑行**：任务描述/接手原因/上游结果/汇总
   目标容器 str() 进简报。现全经 `excerpt_text`，只认真文本。
3. **WordPress 摘录形状**：裸串 excerpt/title `.get` 崩；
   rendered 容器、sticky="false"、categories 裸串照存；
   extra approval_id 骑行。现 `rendered_text` 裸串/rendered/raw
   只认文本，WPPost/WPPage 直构同判定，extra 剔敏感键。
4. **Confluence 搜索摘录**：title/excerpt/url 容器照存，
   results 垃圾行崩。现直构清洗、坏行跳过。
5. **files snippet repr**：知识库/企业库 title/snippet/doc_id
   str(容器) 骑行。现 `excerpt_text` 清洗封顶 200。

## 残留
存量坏行读面清洗不回写（删数据待 Hughes 批）；真
WordPress/Confluence 账号未验。
