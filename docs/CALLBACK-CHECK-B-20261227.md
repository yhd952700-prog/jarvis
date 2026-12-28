# 回叫核查续批 b 2026-12-27

范围：回叫残留面——监听器/hook 注册（合规、限流、管线
hooks/builder 快照）与 Trello 回叫 URL 探活/创建形状。
callback-check 首批（Telegram/Twilio 归一化验签、enqueue、
302、replay、SSRF 发送）与 webhook-check-b（投递 id/状态/
secret/计数/重试、渠道 body、例程 webhook）已判定面未重做。
探针只临时目录先实证。判定扩唯一权威
`src/common/callback_value.py`（judged_callbacks/
register_callback/unregister_callback/hook_name_or_none/
callback_timeout_or_default，封顶 256）。

## 真缺陷与修复

1. **监听器非 callable 照收、无界重复**：合规/限流
   add_listener 收字符串/None、同一监听器重复 5000 次照
   通知 5000 次。现 register_callback 非 callable/超封顶
   ValueError，重复身份 no-op。
2. **篡改监听器表崩业务**：`_listeners="abc"/None` 时
   add 崩、限流 check 崩（限流器被篡改表掀翻）、合规
   日志崩。现 judged_callbacks exact list 清洗快照，
   篡改读空不崩。
3. **通知期注册放大**：监听器在通知中再注册自己，
   本轮通知被放大连环调用。现通知拿判定快照迭代。
4. **合规监听器改写活动日志**：监听器拿到日志条目本
   体，可改 action 并往 details 注 api_key，日志被
   篡改落盘。现每监听器拿深拷贝，日志本体不可改。
5. **管线 hook 空格名 KeyError 裸崩**：register
   `" on_start "` 判定通过却按原名查表崩；篡改
   `_hooks=None`/桶为字符串时 register/fire 崩；
   evil-eq unregister 删错他人 hook；重复无界。现
   hook_name_or_none 判定后用判定名、桶全判定、
   注销只认身份、封顶去重；builder 快照走判定
   snapshot() 不直读篡改表。
6. **Trello 回叫探活容器崩+凭据入日志**：
   verify_webhook_callback 容器/数字 URL AttributeError
   裸崩，凭据 URL 与五千字 URL 原样进警告日志，
   timeout 垃圾崩比较。现 webhook_url_or_none 判定
   （http/https、无 userinfo/fragment、字面 IP 公网、
   ≤2048），timeout 判定封顶 10s，日志只留异常类型。
   create_webhook 同判定 callback_url/id_model/
   description（中央审批门先行 fail-closed，判定为
   带单号后的第二道闸，垃圾零调用）。

## 验证

守卫 `tests/test_callback_check_b_guards.py` 先红
（权威缺失）后绿 5。窄回归守卫+callback 首批+
webhook-b+pipeline 两批+pipelines+compliance+
ratelimit 共 160 passed / 6 红，6 红全为本机 tools
venv 缺 tenacity（stash 对照同红，`--noconftest`
高载标注，终态以 CI 为准）。ruff F,E9 净。

存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。

如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 Trello 推送/探活网络。
