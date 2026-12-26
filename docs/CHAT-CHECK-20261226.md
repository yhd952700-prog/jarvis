# 聊天核查 2026-12-26

范围：聊天消息落库/读回判定面——`ConversationStore`
append/append_turn/presave、load/load_recent/load_turns/
load_page/load_message_page、共享话题创建/发言/交接。
网关 ChatRequest 判定（消息 8000 字、session_id 128 字）、
派活桥（assign-fix）、档案/心情提示词伪造（profile/mood）、
草稿/问候（draft/greeting/welcome）已查安全未重做；
工作台界面未碰（界面单一负责人）。

## 真缺陷与修复

新唯一权威 `src/common/chat_value.py`：role 只认
user/assistant、status 只认
completed/truncated/interrupted/error/pending、turn 严格
正整数、principal 单行有界、正文多行判定（保留换行/制表，
拒其他控制字符/孤立代理/双向格式字符，上限 100000 字，
判定不改写间距）、limit 严格非负、存量坏行读面清洗。

1. **system role 可注入历史**：内部 store append 对 role
   原样落盘；导入（gateway a2b）与同步合并
   （sync merge_append_only）把外部 payload 的 role 直接
   传入，`system`/`tool` 行落库后经 load 喂回模型上下文，
   等于外部数据冒充系统指令。现写面只认 user/assistant，
   读面（load/load_recent 模型面）存量未知 role 行不喂
   模型；导出面（load_turns/load_page）如实保留 role
   标签不冒充。
2. **写面无判定**：list 正文崩 sqlite 绑参、bool/负 turn
   落盘、十万字以上正文无界、NUL 原样落盘、任意 status
   字符串（含换行）落盘、list principal 崩。现
   append/append_turn/presave 先判定，非法抛
   ConversationStoreError 不落半行；presave 的
   client_request_id 非字符串/超长拒绝，find/retract
   非字符串读无；mark_user_turn_status 坏 status/turn
   不翻转（best-effort 面不变）。
3. **limit 负数读全量**：`load(limit=-1)` 走 sqlite
   `LIMIT -1` 静默回全部行，字符串 limit 崩
   IntegrityError。现严格判定，垃圾/负数读空。
4. **存量坏行崩读面**：blob 正文经 load 原样回 bytes
   （进模型/JSON 崩）、load_turns 对垃圾 turn/created_at
   int()/float() 崩整表。现 `_turn_row` 统一清洗：
   非字符串正文读空、垃圾 turn 读 0、垃圾时间读 0、
   未知 status 读 completed；load_message_page 同走。
5. **共享话题 str() 化**：list 标题/参与者/发言存成
   repr `"['hi']"`、换行标题、NUL 发言原样落盘。现
   标题/参与者/发言 Bot/交接目标走单行判定，发言正文
   走正文判定（8000 字上限不变），参与者名单非序列
   拒绝；存量 participants 非字符串条目读面过滤，
   共享消息存量坏字段清洗不崩。
6. **索引失败连累已提交正文**：`_index_rows` 只捕
   sqlite Error，分词依赖缺失（ModuleNotFoundError）
   在正文已 commit 后抛出，调用方以为保存失败重试
   会重复落行。现索引面任何失败只记 `_fts_error`
   待 ensure_search_index 重建，正文成功即成功。

## 登记残留

- 存量 system/tool 行不回写删除（删数据待 Hughes 批），
  模型面已隔离、导出面如实标注。
- 附件 JSON 内容判定归附件面（_parse_attachments 既有
  宽容读），本批未动。
- 搜索面（search/_snippet）存量坏行与分词依赖缺失时
  的降级口径未在本批；索引重建仍靠 ensure_search_index。
- 会话标题/生命周期面归 Hermes session lifecycle
  既有权威，未重做。

如实未验：CI 终态、全量 conftest（主机高载
--noconftest）、常驻旧树未含修复、真模型。
