# ADAPTER-CHECK-C 2026-12-28（Trello 适配器残留面）

范围：Trello 具体适配器本体（首批基类、ClickUp、Figma 已判定面未重做，
Trello 此前无判定权威）。探针只临时目录先实证全中；判定归唯一权威
`src/common/trello_value.py`（布尔/id/重试委托 crm_value、secret 键清洗
委托 token_value、webhook URL 委托 callback_value），不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：key+token 发任意
主机、空应答假连接、错误信封假删除、附件文件静默忽略假成功、
api_key 冒充 webhook secret 验签。

## 真缺陷与修复

1. **base_url 任意主机**：evil/http 此前照收，key 与 token 以查询参数
   发给任意主机。现只认 `https://api.trello.com/1/`（空串默认、根路径
   归一），篡改 config 发送前重判定；params 凭据键拒绝、容器 secret
   绝不 repr 进 URL；缺 key 或 token 零发送。
2. **connect 假连接**：空应答/容器 id 此前 CONNECTED，member_id 容器
   骑行。现须判定 id，username 判定文字，get_status 篡改读空。
3. **读面崩整表/假值骑行**：dict 应答迭代键崩、坏行崩整表、
   `closed="false"` 真值、`pos` 容器/NaN 崩或骑行、javascript:/file:
   URL、extra/prefs/labels/checkItems/attachments/actions 原样带
   secret 键。现坏行跳过、假值读假、pos 有界有限、URL 只认 http(s)、
   extra 递归清洗凭据键与嵌套 URL；单体/创建应答无 id 拒绝假成功。
4. **写面垃圾照发**：fields/idMembers/filter 裸字符串逐字拆
   （`name`→`n,a,m,e`）、kwargs 覆盖具名 desc/权限、key/token 进
   载荷、default_lists/checked/complete 假值字符串、permission/type/
   color/cards/filter 垃圾、due/urlSource/pos 容器与 javascript:、
   limit bool/0/负数、双 scope 静默取一、move 空更新假成功、
   comment 容器。现全判定零调用拒绝；裸字符串是一个 id/字段；
   approval_id 不进载荷；update 已知键同口径判定、空更新拒绝。
5. **删除/附件假成功**：`{"error":...}` 读删除成功；附件
   file_content/mime 静默忽略只发 URL、javascript: URL 照发。
   现错误信封读失败（合法 `{"_value":null}` 仍成功）；文件上传
   不支持明说拒绝，URL 只认公网 http(s)。
6. **webhook**：list 坏 callback/active 假值/consecutiveFailures
   容器骑行、update callbackURL javascript: 照发、token 路径进
   日志、验签以 api_key 冒充 app secret、巨 body 照算。现坏行
   跳过、update 同判定、日志 token 段脱敏、只认 webhook_secret
   有界 exact 文字。
7. **传输面**：应答无界读、重复键 last-wins 换 id、NaN 照收、
   错误信封读假成功、Retry-After 垃圾崩 float()、异常原文回吐。
   现 16MiB 有界、strict JSON（裸列表/标量合法应答保留）、
   错误信封拒绝、Retry-After 委托 crm 判定、异常只留类型名。

## 验证

守卫 `tests/test_adapter_check_c_20261228.py`（见 journal 红绿记录）；
窄回归与 ruff/premerge 见 journal。存量坏行不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。

部署注意：base_url 只认 Trello 官方 https；附件文件上传明说不支持
（传公网 URL）；webhook 验签须配 webhook_secret（api_key 不再冒充）；
update 空字段、双 scope、垃圾枚举/日期/位置今后拒绝。

如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Trello 账号。
其余具体适配器（discord/gitlab/linear/monday/pagerduty/shopify 等）另批。
