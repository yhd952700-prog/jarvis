# MAIL-CHECK-B 20261226 — Brevo 邮件适配器核查

范围：Brevo 事务邮件/联系人/名单/文件夹/SMS/模板/活动/
webhook/统计面（mail_imap 与 Gmail 已由 email-sweep2、
enterprise-check-b 覆盖，未重做）。探针先实证，新唯一权威
`src/common/mail_value.py`（通用判定委托 `crm_value`）。

## 真缺陷与修复
1. **extra 覆盖/审批单漏入**：`send_email` 的 `extra` 覆盖
   to、注入 bcc、`approval_id` 进载荷；各面 kwargs 同类
   （create_contact 审批单漏入、updateEnabled 覆盖、
   limit/offset 覆盖）。现保留键拒绝、零调用。
2. **形状垃圾照发**：无效地址、CRLF 主题（信头注入）、
   裸串 to、空 to、list subject、字符串 template_id、
   裸串 tags、CRLF headers 全照发。现写面全判定，
   数据类直构同判定（收件人/发件人/请求）。
3. **假值旗标**：`email_blacklisted="false"` 照发；
   update_enabled/list status 同类。现只认真 bool。
4. **读面崩/骑行**：联系人坏行（list email）unhashable
   崩整表，`emailBlacklisted="false"` 读真、listIds 裸串
   骑行、javascript: webhook 读回。现坏行清洗、旗标只
   认真 True、URL 只认 https 无 userinfo。
5. **webhook 垃圾照注册**：javascript:/http URL、events
   裸串、未知事件照收。现 https+事件枚举判定。
6. **connect 身份**：垃圾 email（list）照样 CONNECTED。
   现身份清洗，无效邮箱 ERROR 不置身份。
7. `_api_call` 非 dict 应答现报错不骑行。

## 验证
守卫 `tests/test_mail_check_b_20261226.py` 先红 6 后绿；
回归 mail+email_sweep2+enterprise_b+enterprise_mail
29 passed（`--noconftest` 高载如实标注，终态以 CI 为准）。
`test_integrations_more.py` 收集缺 `requests_toolbelt`
环境红，非本线。

登记残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；
attachment/params 内部形状只做有界 JSON。
如实未验：CI 终态、全量 conftest、常驻旧树、Brevo 真账号。
