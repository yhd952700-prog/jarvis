# B28 连接器适配器契约核销 + 前端迁账号面队列（2026-12-23，B5 分片 B）

基线 integration/jarvis-2.0=c13505f7。界面单一负责人：实查在途
worktree YHD-iface586-20261223 正改 ui2-clean 资产，本片不碰
ui2-clean/index.html、frontend/src/workbench/*、console-src；前端
迁移登记为界面队列（下表），后端等价面先行落地。

## 核销结论（实查，非估算）

- 适配器文件 27 个（src/integrations/*_adapter.py，除 base）与
  registry.ADAPTER_CLASS_NAMES 预注册表、包懒加载导出
  （_LAZY_ATTRS/__all__）三方一一对应，无重复登记、无漏登记。
- 27 类全继承 BaseIntegrationAdapter、抽象方法全实现；写方法
  337 个全带中央审批门标记，coverage_report bypass=0。
- PROVIDERS 9 个服务（github/google-drive/gmail/wordpress/notion/
  slack/whatsapp/telegram/x）与适配器重叠 4 个，目录合计 32 个
  服务逐个登记一次：`GET /v1/connect-apps/catalog`
  （src/integrations/adapter_contract.py 单一派生，不另起登记表）。
- 实查缺陷已修：IntegrationConfig 默认 auth_type=API_KEY 使 27 个
  适配器 `if auth_type == NONE` 自声明默认 auth 全成死代码，默认
  构造一律错报 api_key。根因修：默认改 NONE（未指定），子类默认
  真生效；生产构造点本就显式传 auth，不受影响。守卫：
  tests/test_b5_b28_adapter_contract.py（先红 4 败后绿 6 过）。
- 账号面等价补齐：WordPress（站点+用户名+应用密码）与 Slack
  （Bot Token+Signing Secret）多字段凭据新增
  POST /v1/connect-apps/accounts/{id}/connect-wordpress、
  /connect-slack（上游真验才 connected、明确拒绝不保存、无法
  确认 saved_unverified、幂等回放、响应不回明文、存储格式与旧
  条目同键、slack_account_credentials 同格式读取）。Notion 单
  token 本就等价 connect-api-key（上游 users/me 真验）。

## 逐服务清单（catalog 实盘）

| service_id | 适配器类 | 写方法 | auth | 账号面连接路径 | OAuth可用 | 单Key可验 |
|---|---|---|---|---|---|---|
| airtable | AirtableAdapter | 10 | bearer_token | connect-api-key | 否 | 否 |
| asana | AsanaAdapter | 14 | bearer_token | connect-api-key | 否 | 否 |
| box | BoxAdapter | 15 | bearer_token | connect-api-key | 否 | 否 |
| brevo | BrevoAdapter | 18 | api_key | connect-api-key | 否 | 否 |
| clickup | ClickUpAdapter | 20 | api_key | connect-api-key | 否 | 否 |
| confluence | ConfluenceAdapter | 11 | basic_auth | connect-api-key | 否 | 否 |
| discord | DiscordAdapter | 12 | bearer_token | connect-api-key | 否 | 否 |
| dropbox | DropboxAdapter | 8 | bearer_token | connect-api-key | 否 | 否 |
| figma | FigmaAdapter | 4 | bearer_token | connect-api-key | 否 | 否 |
| github | GitHubAdapter | 12 | oauth_authorization_code | oauth | 是 | 是 |
| gitlab | GitlabAdapter | 12 | bearer_token | connect-api-key | 否 | 否 |
| gmail | — | 0 | oauth_authorization_code | oauth | 是 | 是 |
| google-drive | — | 0 | oauth_authorization_code | oauth | 是 | 是 |
| google_sheets | GoogleSheetsAdapter | 1 | oauth | connect-api-key | 否 | 否 |
| hubspot | HubSpotAdapter | 18 | bearer_token | connect-api-key | 否 | 否 |
| jira | JiraAdapter | 10 | basic_auth | connect-api-key | 否 | 否 |
| linear | LinearAdapter | 5 | api_key | connect-api-key | 否 | 否 |
| medium | MediumAdapter | 4 | bearer_token | connect-api-key | 否 | 否 |
| meta_social | MetaSocialAdapter | 4 | bearer_token | connect-api-key | 否 | 否 |
| monday | MondayAdapter | 12 | api_key | connect-api-key | 否 | 否 |
| notion | NotionAdapter | 8 | api_key | connect-api-key | 否 | 是 |
| pagerduty | PagerDutyAdapter | 9 | api_key | connect-api-key | 否 | 否 |
| salesforce | SalesforceAdapter | 14 | bearer_token | connect-api-key | 否 | 否 |
| shopify | ShopifyAdapter | 21 | bearer_token | connect-api-key | 否 | 否 |
| slack | SlackAdapter | 8 | bot_token | connect-slack | 否 | 是 |
| stripe | StripeAdapter | 15 | bearer_token | connect-api-key | 否 | 否 |
| telegram | — | 0 | bot_token | connect-api-key | 否 | 是 |
| trello | TrelloAdapter | 36 | api_key | connect-api-key | 否 | 否 |
| whatsapp | — | 0 | api_key | connect-api-key | 否 | 否 |
| wordpress | WordPressAdapter | 21 | application_password | connect-wordpress | 否 | 否 |
| x | — | 0 | oauth_authorization_code | connect-api-key | 否 | 是 |
| zendesk | ZendeskAdapter | 15 | basic_auth | connect-api-key | 否 | 否 |

注：connect-api-key 且单 Key 不可验的服务保存后为
saved_unverified，不冒充 connected；whatsapp 需 Twilio SID+Token
成对（UPSTREAM_VERIFIABLE 注释在案），多字段等价已落地 connect-whatsapp（2026-12-23 缺口轮）。

## 界面队列（ui2 片A 已迁 2026-12-23，console 片B 在途）

ui2-clean/index.html 旧调用 9 处 → 账号面映射（2026-12-23 B28
续轮纠正：实为 11 处，另 test-field/runs 与 revoke-with-provider
两处，全量清单见 docs/B28-FRONTEND-MIGRATION-20261223.md）：
loadConnections → GET /v1/connect-apps/catalog + GET
/v1/connect-apps/accounts 客户端合并；connectionDetail →
GET accounts?service_id=；startConnectionOAuth → POST accounts
建账号 + POST accounts/{id}/oauth/start（回调
/v1/connect-apps/oauth/callback/{service_id}）；revokeConnection
→ POST accounts/{id}/revoke；connectWordpress/connectNotion/
connectSlack → 建账号 + connect-wordpress/connect-api-key/
connect-slack；setConnectionVisibleBots → PUT
accounts/{id}/tool-grants 逐员工授权（授权模型变化，须界面确认
文案）；setConnectionOwnership → 建账号时绑 Space + PUT
accounts/{id}/ownership（2026-12-23 缺口轮落地改绑端点）。
console-src ConnectionsPage 同映射（另 ownership/visible-bots
两处）。ui2-workbench 同步产物随界面线重建。

## 旧路由删除（2026-12-23 已删）

旧 /v1/connection-center 共 16 路由：gateway/connection_center
13 路（列表/详情/revoke/ownership/visible-bots/oauth start+
callback/wordpress/notion/slack/test-field run+runs/google-drive
files）+ e11_capabilities 3 路（channels/revoke-with-provider/
verify；等价=catalog channel 标、账号 revoke-with-provider（2026-12-23 缺口轮落地）、
accounts/{id}/health-check）。删除已执行：界面三面迁完 + 观察 epoch
2026-12-23T12:54:22Z 后常驻网关账本零调用 + Hughes 批准，
16 路由与单条目 HTTP 写面已删，openapi/api-client 同步，
api_usage 登记随删，守卫改断言旧路由不存在+账号面等价在位。

## 剩余

1. 旧 16 路由已删（2026-12-23）；B28 转级复审待协调员合并后。
2. visible-bots 整表等价端点已落地（落 tool-grants '*'），界面文案随界面队列确认；ownership 改绑端点已建。
3. whatsapp Twilio 成对 connect-whatsapp 已落地；e11 服务商侧吊销已迁账号面 revoke-with-provider。
4. B28 仍 B 级：适配器契约核销清单已落地，旧条目兼容面退役后转级复审。
