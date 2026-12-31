# WHATSAPP-CHECK 2026-12-28

WhatsApp 残留新形状核查。判定唯一权威
`src/common/channel_value.py`（sender 委托 owner
`channel_sender_or_none`、标注委托 mascot
`_labelled_bad_text`，不另立副本），`src/ai/channels.py`
只接线。channel a-e、telegram a-b、slack a-c、discord
a-b、owner 已判定面未重做，探针只临时目录先实证全中。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
真 Twilio 入站全死、群 JID/变体照骑 sender、标注照发
外发/模板、evil 签名崩、错误回执假成功。

## 真缺陷与修复
1. 真入站全死、第二身份照骑：真 Twilio From
   `whatsapp:+...`/`+...`/`00...`/空格分组/`wa.me/...`/
   设备 JID 被通用 callback id 判定（拒电话形）读 None，
   入站全死；`12345@g.us` 群 JID、`alice•bob` 却照骑
   sender，JID 拼写与 canonical 身份并存，ProfileName
   被忽略、标签读空。现 sender 归一 canonical
   `whatsapp:+<digits>`、会话认 canonical 手机号或群
   JID（变体拼写回退 sender 会话）、标签认判定后
   ProfileName、变体 MessageSid 读空；群 JID 作 sender
   拒绝。配套 channel-d 夹具改真实号码 JID 形状。
2. 标注照发：`my pin is 1234`/`magiclink <值>`/
   `credit score 750` 照发 WhatsApp 正文与模板变量，
   Telegram 早已拒绝。现外发/模板拒绝；`token count 5`/
   `bank account explained` 散文保留。审批卡字段标注
   此前已回落，未重做。
3. evil 签名崩：evil dict 表单崩归一化、evil str
   signature/token 崩验签、evil dict/值/URL 静默通过。
   现 exact dict/str、token 归 credential 权威、参数
   有界。
4. 错误回执假成功：Twilio 错误 payload（code/message、
   failed/undelivered、error_code）与 evil dict 响应
   返回成功结果、标注 message 照骑调用方。现 exact
   dict、显式错误抛 RuntimeError、描述判定后回落
   unknown（Telegram 同形）。

## 验证
守卫 `tests/test_whatsapp_check_20261228.py` 先红 4
后绿 4。窄回归见 journal（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9；premerge 脚本不在稀疏树
未跑如实；tests 零删除。

## 残留/部署注意
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。入站 sender 今后 canonical
`whatsapp:+<digits>`，存量 JID 形 sender 与新形同判
一身份；标注外发今后拒绝，Twilio 显式错误今后抛错
不再返回成功结果。未验：CI 终态、全量 conftest、常驻
旧树、真 WhatsApp/Twilio 账号、Windows 真机。
