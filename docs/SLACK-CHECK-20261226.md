# SLACK-CHECK 2026-12-26

Slack 适配器本体核查。判定唯一权威
`src/common/slack_value.py`（通用计数/游标/邮箱/深拷贝
委托 `crm_value`，配置形状归 `integration_value` 既有
权威未重做）。守卫 `tests/test_slack_check_20261226.py`，
离线 mock，探针先实证、先红后修。

## 真缺陷与修复

1. **extra 覆盖/审批单漏入**：`SlackMessage.extra`
   覆盖 channel/text，`approval_id` 经 extra 进
   chat.postMessage 载荷。现保留键拒绝、未知键标识形
   判定，零调用拒绝；ephemeral 无 user 拒绝（此前
   静默降级普通消息）。
2. **形状垃圾照发/崩面**：list channel、dict text、
   dict ts、limit="x"/True、cursor list、oldest dict
   照发；channel_type/message_type 字符串冒充
   AttributeError 崩。现写面全判定，枚举只认本体。
3. **upload_file 必崩**：`_api_call(..., method="POST")`
   与签名 `http_method` 冲突 TypeError；channels 裸串
   join 逐字拆、字符串 file_data 照收。现参数名修复，
   裸串是一个频道，file_content 须非空 bytes。
4. **读面崩整表/repr 骑行**：members 坏行崩整表，
   id/name/real_name 容器骑行、email 123、
   is_bot/is_admin="false" 读真、javascript: avatar
   骑行、channels/messages 坏行原样、cursor 123
   骑行、extra 浅别名。现坏行/无 id 行跳过、字段
   清洗、旗标只有真 True、extra 深拷贝，数据类直构
   同判定。
5. **webhook 形状**：list webhook 名 unhashable 崩、
   javascript:/http webhook URL 照注册。现名字判定、
   URL 只认 https 无 userinfo；send_via_webhook
   text/blocks/attachments 判定。
6. **入站解析崩面/骑行**：payload list/event 字符串
   崩，channel/text/user/ts 容器原样进 SlackMessage，
   actions 坏行崩、response_url javascript: 骑行、
   raw 浅别名。现垃圾读 None/[]、字段清洗、raw 深
   拷贝；验签 timestamp 只认数字串（浮点串拒绝）。
7. **connect 身份**：ok="false" 照样 CONNECTED、
   list user_id 骑行。现 ok 须真 True 且 user_id
   合法，否则 ERROR 拒绝，team 清洗；_api_call
   应答非 dict 报错、Retry-After 垃圾走有界判定。

## 残留

- 存量坏行不回写（删数据待 Hughes 批）。
- upload_file 仍不真传 file_content（既有 multipart
  未实现注释保留，不假报已上传内容）。
- blocks/attachments 内部只判 list-of-dict 有界
  JSON，不逐块判 Block Kit schema（服务端权威）。
- CI 终态、全量 conftest、常驻旧树、Slack 真账号
  未验，终局证明仍是 CI。
