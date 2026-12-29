# PagerDuty 核查 20261228

判定归新唯一权威 `src/common/pagerduty_value.py`（布尔/日期/
Retry-After 委托 crm_value、secret 委托 distill_value、影子折叠
委托 principal_names、凭据委托 integration_value）。

真缺陷（探针临时目录实证，基线 da6be3e77）与修复：
1. base_url 任意主机：evil/http/metadata 照收、Authorization
   照发。现只认 https://api.pagerduty.com / api.eu.pagerduty.com，
   构造与发送前复判，篡改零发送；令牌篡改复判。
2. 空应答假连接：{} / 垃圾 user 照读 CONNECTED。现须真 id+name。
3. 读面崩/骑行：垃圾枚举崩整表、坏行崩、javascript: URL、
   secret 标题、api_key 进 extra 原对象别名、billed/active
   "false" 真值、incident_number bool/巨数。现全判定清洗，
   extra 有界副本，影子枚举读真词垃圾读默认。
4. 写面垃圾照发：secret/容器标题、空 service、裸字符串
   urgency/status 崩、assignments 裸串、body/resolution secret、
   kwargs 覆盖具名字段第二载荷、空服务更新、alert_creation/
   filter_type 垃圾、规则裸 dict、num_loops bool、时区垃圾、
   空备注、webhook javascript: endpoint。现全判定零调用拒绝，
   裸字符串列表一个值绝不逐字拆。
5. From 头注入：CRLF 邮箱照进请求头。现邮箱判定。
6. 列表参数：statuses 裸串逐字拆、limit 负数、sort 垃圾、
   kwargs api_key 照进查询。现判定，额外参数标量 only。
7. webhook 验签：多签名 v1=..,v1=.. 永不命中，裸 hex/v2=
   照收。现只认 v1= 列表逐个常量时间比对。
8. 传输：无界读、重复 JSON 键末行胜、NaN、空体 json 崩、
   错误体 secret 骑行、429 固定 60s。现 16MiB 有界、严格
   JSON、空体读 {}、错误只报码、Retry-After 委托 crm。

部署注意：非官方 base_url 今后构造拒绝（旧夹具 a.com/
example.invalid 已配套改官方，断言不降）；垃圾写形状零调用
拒绝；webhook endpoint 只认 https 公网形。
未验：CI 终态、全量 conftest、常驻旧树、真 PagerDuty 账号、
Windows 真机。存量坏行不回写不删。
