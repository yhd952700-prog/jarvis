# CHAT-CHECK-D 2026-12-27

聊天残留续批 d。前批 chat a/b/c、thread-b、share、session-f 已判定面不重做；探针只临时目录假 secret 全中。判定仍归唯一权威 `src/common/chat_value.py`（附件路径/名委托 `attachment_value`），存量坏行读面清洗不回写不删。

## 真缺陷与修复

1. **附件 evil 容器**：evil dict `get` 钩子崩回吐、evil list `__len__` 谎报 1 迭代 5000 绕 10 上限。现 exact list/tuple/dict + unbound `dict.get`，size exact int。
2. **附件路径穿越照存**：`../../etc/passwd`、反斜杠穿越、`C:/...`、name `../x` 经直写 store 落盘回吐（网关面已拒、store 面漏）。现只认网关逻辑相对路径：拒 `..` 段/盘符/绝对，name 拒分隔符；正常 `accounts/alice/a.txt` 不受影响。
3. **存量附件 JSON 换路径**：重复键 last-wins 把 ok 路径换成穿越路径、NaN 照读、无界整读。现 64KiB 有界严格 JSON，重复键/NaN/Infinity 整值拒绝。
4. **存量正文无界喂模型**：篡改行 300k + bidi 经 `load` 原样进模型上下文，`stored_role` 换行/secret 形原样回吐。现正文截 100k 写界 + 删控制/bidi/代理字符（换行/tab 保留），role 有界标签、垃圾读空；`chat_principal` exact 类型（evil str strip 钩子不跑），snippet width exact int。
5. **摘要 blob repr 骑行**：`get_summary` 对 blob 行 `str()` 回吐进上下文；`summarize_overflow` keep 垃圾/bool 崩、存量 last_seq 垃圾崩、previous/rows `str()` 化。现 `stored_summary` exact 有界清洗、`chat_keep_or_none`、`stored_seq`、rows 走 stored_role/content。
6. **垃圾 principal/key 崩**：load/get_last_turn 容器 principal sqlite 绑定崩，find_presaved evil str strip 钩子崩回吐。现 principal/client_request_id 判定，垃圾读空/0/None；delete_last/clear/mark 同判定，turn/seq 存量垃圾不崩。

## 验证

- 守卫先红 3 后绿 **3 passed**（`tests/test_chat_check_d_20261227.py`）。
- 窄回归 chat a/b/c + thread-b + share + attachment **29 passed**，conversation_store + fe10 compact/undo **14 passed**（`--noconftest` 高载标注，终态以 CI 为准；前批文件抽临时目录跑）。
- ruff F,E9 净。

## 未验 / 残留

CI 终态、全量 conftest、常驻旧树、Windows 真机、真模型/真账号未验。存量坏行不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
