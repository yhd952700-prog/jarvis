# ENTERPRISE-CHECK 2026-12-26

范围：企业应用生产面残留（enterprise_apps 分流/SSRF
守卫/出参/异常映射 + 网关模型）。Jira/HubSpot/Zendesk
适配器本体归各自权威（jira_value/crm_value/
zendesk_value）不重做，判定扩入既有唯一权威
`src/common/enterprise_value.py`。探针先实证：

1. **service 空白分流崩面**：`" jira "` 在 _adapter 内
   strip 成 jira，调用方仍按原串分流落到 Zendesk 分支，
   AttributeError 冒泡 500。现分流前 ent_service 归一，
   三面（test/list/create）同口径。
2. **base_url query/fragment 骑行**：`?x=1`/`#frag`
   照收且尾斜杠拼到残片后改写地址。现拒绝；DNS 解析
   垃圾地址 ValueError 冒泡现读 network_error，解析
   失败消息不再回显原文。
3. **query 静默忽略**：HubSpot/Zendesk 列表带 query
   照列全部冒充搜索结果。现真走 search_contacts/
   search_tickets（适配器既有面）；列表元数据清洗
   （total/pages 真整数非负、cursor 有界文字、has_more
   只认真 True），此前 cursor dict/has_more "false"/
   total 字符串原样骑行。
4. **connect 假成功 + detail 秘密原样**：connect 返回
   False 仍报 connected，extra 里 token/base_url
   userinfo 原样回显。现只认真 True，凭据键掩码、
   base_url userinfo 脱敏。
5. **异常冒泡与消息泄漏**：OSError/TypeError/
   AttributeError 原样冒泡 500，IntegrationError 消息
   带 token/userinfo 原样进网关。现分档 network/
   upstream 通用消息，ValueError/IntegrationError
   消息经 redaction 脱敏有界，审批拒绝消息同口径。
6. **ent_plain 不安全**：巨 int 原样进 JSON 触 4300 位
   上限崩面、nan/inf/巨 int 键 str() 化骑行、datetime/
   Decimal/UUID 读 None 丢数据。现 int 封顶 10^15 读
   None、只认字符串键、日期/Decimal/UUID 文字化、
   凭据键掩码。
7. **凭据与无关字段静默**：token 带空白/双向格式字符
   照收进请求头，HubSpot 填 username、创建填无关字段
   （hubspot project_key/body、zendesk project_key/
   email、jira email）静默忽略冒充生效。现 no_space
   判定 + 无关字段诚实拒绝（适配器构造前）。
8. **网关模型形状**：space_id 带换行、title 纯空白、
   approval_id 纯空白、token 带空白照收。现校验器
   strip + 拒绝内部空白，纯空白 approval 读 None
   （审批门 fail-closed），不漂移 openapi schema。

验证：守卫见 `tests/test_enterprise_check_20261226.py`；
终态以 CI 为准。

残留：存量坏行不回写（删数据待 Hughes 批）；真账号
未验；网关 token 上限 1024 与核心 4096 不一致为更严
口径保留，schema 化归 openapi 再生批。
