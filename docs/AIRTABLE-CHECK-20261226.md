# AIRTABLE-CHECK 2026-12-26

Airtable 适配器本体核查。判定唯一权威
`src/common/airtable_value.py`（通用布尔/计数/深拷贝委托
`crm_value`，路径段转义归 `path_quote`，配置形状归
`integration_value` 既有权威未重做）。守卫
`tests/test_airtable_check_20261226.py`，离线 mock，
探针先实证、先红后修。

## 真缺陷与修复

1. **公式注入**：字段名 `Name}="x" OR {Admin` 直接拼出新
   条件；值中反斜杠未转义，`a\"; evil` 逃出字符串字面量。
   现字段名拒 `{}`/控制字符，值先转义反斜杠再转义引号，
   AND/OR 拼接逐条判定。
2. **kwargs 覆盖/审批单漏入**：`create_webhook` 的
   `notificationUrl` kwarg 覆盖具名通知地址，
   `approval_id` 经 **kwargs 原样进载荷；记录/列表 kwargs
   可覆盖具名参数。现白名单（列表只认 pageSize），
   approval_id 不进载荷，未知键零调用拒绝。
3. **假值旗标**：`typecast="false"`、
   `destructive="false"`（真值走 PUT 全量覆盖）、
   `return_fields_by_field_id="false"` 照发；
   `deleted="false"` 原样返回真值字符串读已删除；
   webhook `areNotificationsEnabled="false"` 读启用。
   现写面须真 bool，读面只有真 True。
4. **裸串逐字拆**：`delete_records("rec123")` 逐字删
   r/e/c/1/2/3，`fields="Name"` 逐字拆字段。现裸串是
   一个条目，去重保序，批量上限 10（Airtable 批上限）。
5. **形状垃圾照发/崩面**：list base/table/record id 被
   quote 成 repr 路径或缓存键 unhashable 崩；
   `limit="x"`/`max_records=-5`、sort direction 字符串
   `.value` 崩、fields/records/specification 垃圾照发、
   建表 name/fields/description 容器照发、空 update_table
   照发空 PATCH。现写面全判定零调用拒绝。
6. **读面崩整表/repr 骑行**：bases/tables/records/views/
   webhooks/attachments 坏行 AttributeError 崩整表，
   id/name/fields/offset/cursor 容器原样骑行，extra 浅
   别名。现坏行跳过、字段清洗、extra/fields 深拷贝，
   数据类直构同判定。
7. **附件/webhook URL**：`javascript:` 附件与通知地址、
   userinfo URL、filename 容器照收。现只认 http(s) 有
   host 无 userinfo，filename 单名判定。
8. **connect 身份**：whoami id/email 为 list 照样 CONNECTED
   并骑行进状态/日志。现身份清洗，无 id 读 ERROR 拒绝。

## 登记残留

- 存量坏行不回写清洗（删数据待 Hughes 批）。
- 真 Airtable 账号、CI 终态、全量 conftest、常驻旧树
  未验，终局证明仍是 CI。
