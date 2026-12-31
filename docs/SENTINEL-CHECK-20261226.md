# SENTINEL-CHECK 20261226

范围：凭据哨兵残留面（`portable_export/sentinel` 形态表 +
错误信息字段）。portable-check 已覆盖哨兵不可扫描形状与
category/relpath 容器 repr、export/import 已覆盖组包/回导，
未重做；本批查形态覆盖、编码绕过与错误回显，探针先实证。

判定：扫描视图归唯一权威
`src/common/portable_value.py:judged_scan_texts`（原文 +
UTF-8 去不可见 + NUL 去除 + `\uXXXX`/`\xXX` 转义解码多视图）；
形态表仍归哨兵本体一处，不另立副本。

真缺陷（探针先实证）：
1. 编码绕过全漏：UTF-16LE/BE、UTF-32LE 文本里 ASCII Key
   夹 NUL、零宽字符插进 Key、JSON `\u0073k-…` 转义拼 Key，
   原文 latin-1 视图全看不见。现多视图逐一扫描。
2. 无引号凭据赋值全漏：`.env` 形 `DEEPSEEK_API_KEY=…`、
   YAML `password: …`、连接串 `Password=…;`、JSON
   `{"token": "…"}`（纯 token/secret 名）、反引号值、带空格
   口令短语。现赋值形态扩围（占位示例 your-/changeme/
   example/redacted 等不命中，普通叙述不命中）。
3. Authorization Bearer/Basic 头、URL 内嵌口令
   （`scheme://user:pass@…`，占位 password 不命中）全漏。
   现高特异性形态入表。
4. 厂商/钥匙形态缺：Stripe sk_live/whsec、xAI/Groq/
   HuggingFace/npm/PyPI/GitLab/Vault/Doppler 前缀、
   SendGrid SG.、Twilio SK+32hex、Telegram Bot Token、
   age 私钥、ENCRYPTED PEM、PuTTY 私钥文件。现入表。
5. 错误信息回显凭据：category/relpath 本身是 Key 形、
   或 CredentialHit.pattern 被塞入 Key 时，原样进错误
   信息（进日志即泄漏）。现字段本身过哨兵扫描、形态名
   只认已知表，命中/未知一律读通用名。

验证：守卫先红 5 后绿 5；回归 sentinel+portable 守卫 +
gateway portable_export 32 passed，export/import 守卫 +
data_portability 19 passed（--noconftest 高载如实标注，
终态以 CI 为准）。
存量坏行不回写（删数据待 Hughes 批）。
