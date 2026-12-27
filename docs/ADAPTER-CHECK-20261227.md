# ADAPTER-CHECK 2026-12-27

适配器残留核查续批：ClickUp 适配器本体。首批
adapter-check（20261226）已判定基类框架面未重做，具体
适配器未逐个做；ClickUp 此前无判定权威。本批新唯一权威
`src/common/clickup_value.py`（通用布尔/id/重试委托
crm_value、secret 键清洗委托 token_value，不另立副本），
守卫 `tests/test_adapter_check_20261227.py` 先红 6 后绿 7。

## 真缺陷与修复（探针先实证）

1. **假连接**：`connect()` 空应答 `{}` 照样 CONNECTED，
   user/teams 非 dict 崩且异常原文进错误。现 user id 须
   正整数才连接，username/workspace 判定清洗，异常只留
   类型名。
2. **读面崩整表/容器骑行**：status/list/tags/priority/
   creator/user 等嵌套非 dict 裸崩，due_date `"false"`
   int() 崩，priority bool 读紧急，id/name 容器原样进
   实体与缓存键，assignees/extra secret 原样骑行，
   admin/archived/required `"false"` 读真，tasks/teams/
   lists 裸串逐字拆崩。现全判定：坏行跳过、假值文字读
   假/空、extra 有界副本 secret 键丢弃、数字文字时刻
   照认（ClickUp 毫秒串）。
3. **写面照收**：assignees 裸串、due_date bool、priority
   文字、list_id 容器、kwargs 覆盖具名字段/approval_id
   进载荷、page 负数、order_by 容器、archived `"false"`、
   statuses 裸串逐字拆、delete unhashable id 假成功、
   工时 end<start 负 duration 照发。现全判定 fail-closed
   零调用，裸字符串标签/状态是一个条目，approval_id
   不进载荷。
4. **附件/_api_call**：filename 容器/路径、file_data 文字
   照收，应答无界读、非 dict JSON 直达调用方崩、空
   dict 载荷不发体、429 忽略 Retry-After、异常原文
   回吐、无凭据照发空 Authorization。现附件形状判定
   （50MiB 有界）、应答 16MiB 有界且须 dict 对象、空体
   照发 `{}`、Retry-After 判定、错误只留类型名。

## 登记残留

- 存量坏行/坏配置不回写不删（Hughes 已批删，须备份+
  清单+CI 绿轮，本线未删数据）。
- 其余具体适配器（figma/linear/monday/pagerduty/trello
  等）本体未逐个重做，另批。
- 本机缺 requests_toolbelt，守卫 stub 该依赖（multipart
  本体另有守卫，正式包随包锁）；test_integrations_more
  收集因此既有环境红，非本批引入。

## 未验

CI 终态、全量 conftest（`--noconftest` 高载标注）、
常驻旧树、真 ClickUp 账号、Windows 真机。
