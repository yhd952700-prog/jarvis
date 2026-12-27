# ADAPTER-CHECK 2026-12-26

适配器基类残留核查。integration-check 已覆盖
registry/approval_gate/base_adapter config+status 框架面，
enterprise/crm/hubspot/jira/zendesk/salesforce/bulk 适配器
本体归各自权威，本批不重做。判定扩入既有唯一权威
`src/common/integration_value.py`（不另起 adapter_value
第二权威），守卫 `tests/test_adapter_check_20261226.py`
先红 8 后绿。

## 真缺陷与修复（探针先实证）

1. **config 地址/凭据照收**：`javascript:`/`file:`/
   userinfo/query/fragment 的 base_url、双向格式字符与
   空格令牌此前照收，线性 `url = config.base_url` 的适配器
   可直通。现 base_url 只认 http(s) 绝对地址或空串（自声明
   默认），令牌类拒空白/控制/格式字符，extra 容器递归拷贝
   防别名毒化（注入对象按引用保留），RateLimitState 构造
   清洗，基类构造拒非 IntegrationConfig 并复判适配器填的
   自声明默认。
2. **异常形状骑行**：list 消息 repr、秘密 response_body
   无界原样、status_code/adapter_name 垃圾照收；
   RateLimitError retry_after bool/字符串 float() 强转。
   现消息/response_body 脱敏有界、状态码只认真整数
   100–599、等待只认真有限数。
3. **状态身份与声明面**：`_status="connected"` 字符串因
   str Enum 相等读已连接、repr 崩；disconnect 不清
   _connected_at、共享 list/dict reset 跨实例毒化、label
   list repr 进日志；`_token()` 回 "false" 照样 CONNECTED、
   崩时卡 CONNECTING；探活 `{"id": 0}` 读健康；
   `_probe_via_token="false"` 真值走 token 路。现身份判定、
   reset 容器拷贝、token 真值判定、探活数值 >0、声明面
   形状判定 fail-closed。
4. **假成功与签名**：`_call_bool` 对 False/
   `{"ok": false}`/`{"success": false}`/`"false"` 照样报
   删除成功。现同判 False（空 dict 仍成功）。HMAC 原始
   bytes body/secret 此前一律 False、大写 hex 与
   `sha256=` 前缀不认；现同判，签名仍须真匹配、长度有界。
5. **build_url/auth 头**：bytes/list/int path str() 化 repr
   拼 URL、fragment 藏匿、`%2e%2e%2f` 与 `..;` 穿越段
   放行、base_url 篡改垃圾崩；篡改 list/CRLF 凭据 repr/
   注入进头、空 Basic 照发、auth_type="none" 字符串绕
   凭据预检。现全判定 fail-closed。
6. **日志/错误/状态/repr**：凭据头只认三名（X-Api-Key-2/
   Api-Key/X-Auth-Token 原样）、URL 查询令牌与方法换行
   原样进日志、非字符串头名崩、status_code 字符串崩；
   _handle_error 秘密原样存 _last_error；_connected_at
   字符串崩 _build_status；repr 状态/附加字段垃圾崩。
   现段判定脱敏、单行有界、形状清洗。
7. **限流/重试/path-json**：限流状态字符串计数/retry_after
   崩、cooldown bool/字符串强转、global_limit="false"
   设全局冷却、重试计数/retry_after 篡改崩掩盖 429；
   _path_json_api_call method/label/params/data 形状照收、
   空 dict 不发体、path 已带 query 再拼 `?`、非 JSON/
   非 dict 应答裸崩、应答无界读。现全判定、空体照发
   `{}`、query 合并、应答有界且须 dict 对象。
8. **写方法描述符绕门**：`@staticmethod`/`@classmethod`
   写方法不入 write_registry 登记表、直接绕中央审批门
   （现存 27 适配器无此类，属未来绕过面）；WRITE/READ
   名单裸串逐字拆；审批门注入垃圾照收、require 回 False
   被忽略。现三形同包守卫（无实例走默认门）、名单只认
   容器内字符串、注入判定、False  verdict fail-closed。

## 登记残留

- 存量坏行/坏配置不回写清洗（删数据待 Hughes 批）。
- connection_center/connect_apps/storage 本体另批；
  具体适配器本体（airtable/asana/box 等）未逐个重做。
- _call_bool 只判 ok/success 明确 False 与 False/"false"
  载荷；厂商 error 字段形态各异，不冒充统一判定。

## 未验

CI 终态、全量 conftest、常驻旧树未含修复、真适配器账号。
