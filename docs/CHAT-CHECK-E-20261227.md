# CHAT-CHECK-E 2026-12-27

聊天残留续批 e（重派）：前批 chat a/b/c/d、participant-c 已判定面不重做。
探针只临时目录假值先实证全中；判定归唯一权威
`src/common/chat_value.py`（附件路径委托 `attachment_value`，
principal/thread 形状委托 session-token 权威）。
存量坏行读面清洗，不回写不删。

## 真缺陷与修复

1. **影子身份分裂**：principal 写面 trim、读面用 raw，NBSP/多空格/NFD
   拼写是两份历史；`role :admin`/`principal:`/`global_legacy`、
   非字符、纯组合标记、拆分 secret 照作 principal。现 NFC +
   session-token 判定 + 保留拒绝，消费面全改用 judged 值；
   stats 影子行求和不覆盖。thread_id 同为单 token 判定。
2. **幂等键不一致**：presave cap 128、find/retract cap 512，NBSP
   拼写双执行。现统一 `chat_client_request_id_or_none` cap 128
   canonical 拼写，presave 同权威（空键仍为无键形状）。
3. **标签拆分 secret/非字符**：`sk- <token>` 绕 exact 脱敏进
   title/id，非字符/Zl/Zp/CGJ 照骑，NBSP/NFD 双拼写。现 canonical
   折叠 + compact secret 判定 + 隐形拒绝，扫描有界。
4. **未来/巨戳与无界 limit**：stored_epoch 巨 int 崩 `float()`、
   2100 年戳钉死行永鲜、-0.0 非规范；天文 limit 无界页。现未来
   （>now+300s）读 0、巨值读 0、-0.0 归一，limit 钳 100000。
5. **递归/evil 键崩**：participants 深嵌 JSON `RecursionError`
   崩读面；附件/nav verdict evil str 子类键 lookup 跑 eq 钩子。
   现递归拒绝、exact-str-key 视图，page_order exact 容器。
6. **附件 ADS/保留名**：`a.txt:stream`、`CON.txt`、`dir/CON`
   照存（Windows 别名设备/隐藏流）；重复 path 双存。现附件权威
   段判定拒绝，写面重复拒绝、存量读面去重。
7. **正文非字符/共享消息**：非字符照进正文与存量读面；
   stored_shared_message 短行崩 unpack、bot_name 标签面让
   `role:admin`/NBSP 影子骑行。现正文非字符拒绝/读面剥离，
   垃圾行读空消息，bot 委托 shared-bot 权威。

## 验证

守卫 `tests/test_chat_check_e_20261227.py` 先红 6 后绿 6 passed；
窄回归 chat a/b/c/d/e + participant-c 28 passed，attachment
a/b 12 passed（`--noconftest` 高载标注，终态以 CI 为准）；
presave 1 红 stash 基线同红（AUDIT_DB_PATH 环境），5 error 为
`--noconftest` fixture 缺失；ruff F,E9 净；tests 零删除。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/真模型。
存量坏行不删（Hughes 已批删，须备份+清单+CI 绿轮）。
