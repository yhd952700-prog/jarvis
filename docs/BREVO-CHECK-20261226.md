# BREVO-CHECK 20261226 — Brevo 残留面核查

mail-check-b（f28691d7d）已覆盖主面，未重做。本线探针
实证残留，扩展唯一权威 `src/common/mail_value.py`。

## 真缺陷与修复
1. **附件内部形状照发**：javascript:/内网 http URL（服务端
   抓取 SSRF 面）、垃圾 content/name、双来源/无来源全过。
   现附件判定：键白名单、content 与 url 恰一、content
   真 base64、name 无路径分隔、url 只认 https 且拒
   localhost/.local/非全局 IP 字面。
2. **嵌套敏感键漏出**：params/extra/attributes/附件内
   approval_id/token 原样发往 Brevo。现递归敏感键拒绝。
3. **日期/电话形状**：scheduledAt="banana"、报表 banana/
   倒置日期、SMS banana 号码、5000 字内容照发。现真
   ISO 日期时间/日期+范围、E164 形号码、SMS 1600 字封顶。
4. **空写照发**：导入无文件/双文件、空更新 PUT、空 html
   活动照发。现零调用拒绝。
5. **读面别名/NaN**：account plan 活别名、remainingCredits
   NaN 骑行。现深拷贝清洗、非有限读 0。

登记残留：存量坏行不回写（删数据待 Hughes 批）；附件
域名解析后内网（DNS rebinding）归 Brevo 服务端。
如实未验：CI 终态、全量 conftest、常驻旧树、Brevo 真账号。
