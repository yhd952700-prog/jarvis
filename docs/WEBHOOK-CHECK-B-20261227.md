# 回调核查续批 b 2026-12-27

范围：回调残留面——出站投递 `deliver/replay/counts/sign`
形状、例程 webhook 触发入口、渠道 webhook body 解析。
callback-check 已判定面（Telegram/Twilio 归一化与验签、
enqueue URL/payload、302 不算送达、replay 状态门、SSRF
真实发送）未重做。探针只临时目录先实证。判定扩唯一
权威 `src/common/callback_value.py`，严格 JSON 委托
`atomic_value.strict_json_loads`。

## 真缺陷与修复

1. **投递 id 形状照投/崩**：`deliver(True)` 投递 id=1、
   `deliver("2")` 照投、容器 id sqlite ProgrammingError
   裸崩。现 `delivery_id_or_none` exact int，垃圾读
   not_found 零发送。
2. **已投递重复发送**：`deliver` 不看状态，delivered
   再 deliver 再发一次，dead 直调绕过 replay 门，并发
   deliver 双发。现只有 pending 可投递，原子 claim
   pending→delivering 单赢家，delivered 如实报已投递
   不重发，dead 只走 replay（崩溃遗留 delivering 可
   replay 恢复）。
3. **空白 secret 照签名**：`" "` 成为可猜签名密钥；
   `sign` str payload 裸崩。现 `delivery_secret_or_none`
   空白/控制/超长拒绝，sign 只认 exact bytes。
4. **错误原文骑行**：sender 异常原文（含签名头）进
   `last_error` 与返回，evil status repr 进 error。
   现 `delivery_error_label` 只留异常类型名/判定后
   状态码。
5. **计数篡改骑行**：存量篡改 status 作键进前端状态
   面，counts 容器 space_id 裸崩。现
   `delivery_counts_or_empty` 只认已知 status，space
   exact 判定。
6. **重试参数照收**：max_attempts/backoff 字符串/bool
   照收，Retry-After bool 读 1 秒、evil headers 可崩。
   现 attempts/backoff/retry-after 全判定，垃圾读默认。
7. **payload NaN 落盘**：`{"a": NaN}` 不是合法 JSON
   照入队，接收方必解析失败。现 `allow_nan=False`
   入队拒绝。
8. **入站 body 重复键翻转**：Telegram body 重复
   `message` 键 last-wins、NaN 照收、异常原文回吐；
   Twilio 表单重复字段静默取后者（签名面与归一化面
   看到不同消息）、文件字段 `str()` repr 骑行。现
   `webhook_json_or_none` 严格解析、`form_params_or_none`
   重复/非 str/超量拒绝，400 中性文案。
9. **例程 webhook 回吐与假投递**：404 原样回吐未判定
   routine_id，payload 静默忽略调用方以为内容已达。
   现 404 中性文案、审计只认判定后 id、响应如实标注
   `payload_received/payload_forwarded=false`，enabled
   只认真 True，secret 头有界。

## 验证

守卫 `tests/test_webhook_check_b_guards.py` 先红 8 后绿
8（本地 tools venv 缺 tenacity，探针/守卫用临时 stub
跑投递逻辑，CI 有真包——终态以 CI 为准）。窄回归
`--noconftest` 高载标注。存量坏行不回写不删（Hughes
已批删，须备份+清单+CI 绿轮，本线未删数据）。

如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 Telegram/Twilio 推送、真 tenacity 重试时序。
