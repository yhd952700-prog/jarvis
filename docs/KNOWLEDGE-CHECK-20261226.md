# KNOWLEDGE-CHECK 2026-12-26
唯一权威 src/common/knowledge_value.py（通用判定委托 upgrade_value）。
- KnowledgeScope 旗标 "false" 不放行无归属、owners 裸串不子串匹配、容器 principal/space 不 repr 匹配、global_legacy 空 Space 保留。
- scoped_document_id/content_hash 容器 owner/space/text 拒绝，不铸 repr 命名空间。
- 命中文本容器不 repr 骑行、页码 bool/倒置拒绝；对外 metadata 敏感键递归剥离、容器文本丢弃。
- S2 平台模型直构枚举/标识/内容/metadata 同判定；PlatformService mock 发送 sent=False+mock=True，未连账号/空内容拒绝，message_id uuid。
存量坏行不回写（删数据待 Hughes 批）。真账号/CI 终态未验。
