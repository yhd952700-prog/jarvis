# REDACTION-CHECK 2026-12-26 脱敏核查登记

判定扩入既有唯一权威 `src/common/redaction.py`（脱敏/自检/PII，
两层各自独立补规则，不共用正则）；leak-check 已覆盖的
Basic/Digest/私钥/形状崩/redact_secrets 嵌套/间隔手机号、
scan-check 的 scan_value 占位符夹带不重做。
REDACTION_VERSION 8→9，升版触发旧日志按新规则重扫一轮。

## 真缺陷与修复（探针先实证）
1. **占位符前缀夹带真秘密自检假干净**：`password=***真秘密`、
   `password=<真秘密>`、`?key=***真秘密`、`Cookie: ***会话值`、
   URL userinfo `***真口令@`、recovery_code 同形，`leak_violations`
   因 `(?![\*<])` 整段放行读干净。现只有精确占位符
   （`***REDACTED***`/`[REDACTED]`/纯星号/具名 `<邮箱>` 等）才良性，
   前缀后跟真值一律报泄漏。
2. **凭据形态漏脱敏且自检漏判**：Azure `AccountKey=`/
   `SharedAccessSignature=`、中文标签 `密码：`/`口令=`、全角分隔符
   `api_key：`/`password＝`、空格分隔头 `x-api-key <value>` 原样落盘。
   现脱敏与自检两层同补。
3. **Webhook/Telegram 令牌原样**：Slack/Discord webhook URL 本身即
   凭据、Telegram bot token `<id>:<令牌>` 两层均无规则。现整段遮
   并自检命中。
4. **redact_secrets 容器与键名骑行**：set/frozenset 值不递归、
   秘密/邮箱作 dict 键名原样、`bearer`/`otp`/`pin`/`dsn` 字段不遮。
   现 set 递归、键名过 redact_text、词表补齐（monkey 仍不误伤）；
   `log_fingerprint` bytearray/memoryview 与 bytes 同指纹。
5. **日志绝对路径与带空格用户名**：`redact_log_text` 不折叠
   `/etc`、`/private`、`/Volumes`、`/proc`、`/sys`；
   `/Users/John Smith/` 只遮 John、Smith 残留；UNC
   `\\server\share\<user>\` 用户段原样。现全补。
6. **PII 港号/间隔身份证/整数键**：`+852 9871 8421` 不脱敏不自检、
   身份证 6-8-4 间隔写法漏、手机号作 int dict 键原样。
   现港号（须 +852 前缀）与间隔身份证（校验位验证）同判，
   int 键过 PII 文本层。

## 验证
守卫 `tests/test_redaction_check_20261226.py` 先红 6 后绿 6；回归见 journal。
`--noconftest` 主机高载如实标注，终态以 CI 为准。

## 残留
存量坏行不回写清洗（删数据待 Hughes 批）；无国家码的 8 位港号
不判（歧义）；SSN/座机未纳入 PII 词表；真机诊断包/Windows 未验。
