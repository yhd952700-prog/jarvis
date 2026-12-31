# 连接路线（文字版）

各条连接路线走哪条路、做到哪一步、还差主人哪一步。口径与
`src/integrations/connections.py` 一致：官方接口 → 官方企业版 →
操作官方客户端 → 人机接力。

红线：冒充官方客户端、扒私有协议、批量自动操作、绕登录和限流，
全都不许用；宁可慢一点、绕远一点，也不用有封号风险的捷径。

> 注：本文档此前被多处引用但一直缺失，Gmail 一轮新建时只写 Gmail 一节；
> WhatsApp 一节由 Step 1 WhatsApp 小建造补齐；其余路线的文字版待后续补齐。

## Gmail（Google 官方 API）

- 路：Gmail API v1（`https://gmail.googleapis.com/gmail/v1`），OAuth 2.0 Bearer。
- 授权范围（先只读 + 发，不取 gmail.modify 全权）：
  `https://www.googleapis.com/auth/gmail.readonly`、
  `https://www.googleapis.com/auth/gmail.send`。
- 凭据存在连接中心（vault id `connctr/gmail`，与 Google Drive 的
  `connctr/google` 分开存，scope 不同不共用一份凭据）。

### 接入步骤（需主人动手的部分）

1. 在 Google Cloud Console 建一个 OAuth 客户端（Web 应用类型），打开
   Gmail API；redirect_uri 按部署地址填。
2. 把 client_id / client_secret 填进部署环境的
   `JARVIS_GOOGLE_OAUTH_CLIENT_ID` /
   `JARVIS_GOOGLE_OAUTH_CLIENT_SECRET`。
3. 在 Jarvis 设置页 → 连接 → Gmail 点“连接”，浏览器里点“允许”
   （info@ 账号）。授权页强制 `prompt=consent`，Google 才会返
   refresh_token（只在首次授权或强制 re-consent 时返）。
4. 之后长期可用：access token 约 1 小时过期，连接中心用 refresh_token
   自动换新；换新失败时连接状态置 invalid 并记审计，绝不静默返回过期
   token。

### 后备

也可以把 access token 直接填进部署环境的
`JARVIS_GOOGLE_ACCESS_TOKEN`，但它约 1 小时过期，长期用请走上面那条
连接中心路。

### 设计规则（不动）

- `/gmail/sync` 只读未读 + 按规则记待办草稿，绝不自动回信；
  回复永远要主人在操作台点确认。
- 邮件/日程内容只在内存里流转，不写日志、不进审计正文；
  token 内容永不写日志、永不进审计正文。

## WhatsApp（Twilio 官方 API）

- 路：Twilio WhatsApp API（收消息走 Twilio 签名 webhook 推送，
  发消息走 Twilio Messages API）。发信号码用 Twilio 自己的号码
  （沙箱 `whatsapp:+14155238886` 或自有生产号），不动用主人自己的
  +852 号码；决策见 `docs/channels-whatsapp-decision.md`。
- 凭据在部署环境变量：`JARVIS_TWILIO_ACCOUNT_SID`、
  `JARVIS_TWILIO_AUTH_TOKEN`、`JARVIS_TWILIO_WHATSAPP_NUMBER`；
  Owner 身份绑定 `JARVIS_WHATSAPP_OWNER_NUMBER`（`whatsapp:+86...` 形态）。

### 接入步骤（需主人动手的部分）

1. 注册 Twilio 账号，在控制台开通 WhatsApp 沙箱（先免费试）或正式号码。
2. 把 SID、Auth Token、发信号码填进上面三个环境变量；把自己手机号填进
   `JARVIS_WHATSAPP_OWNER_NUMBER`。
3. 在 Twilio 控制台把收消息 webhook 指向
   `https://<Jarvis 公网地址>/v1/channels/webhook/whatsapp`。
4. Owner 登录后调用 `POST /v1/channels/whatsapp/enable` 打开渠道。
   完整步骤见 `docs/channels-setup.md`。

### 设计规则（不动）

- 入站 webhook 不走人类登录，只认 Twilio 请求签名
  （`X-Twilio-Signature`，HMAC-SHA1）；签名验不过 401。
  2026-12-02 之前整组渠道路由挂在人类鉴权下，签名推送先被挡 401，
  本轮已修挂载（回归测试
  `tests/gateway/test_channels_webhook_mount_s3.py`）。
- 白名单：无白名单不开渠道；生效白名单 = 落盘存储 ∪ 环境变量
  Owner 种子（恒在场、删不掉）。非 Owner 消息只进聊天当参考，
  不建任务、不点审批；白名单外点审批拒绝并记 `whitelist_denied` 审计。
- 审批与审批中心同一套 `apply_approval_decision`，不留两套。
- 模板诚实拒绝：24 小时窗口外且无模板 SID 时如实返回
  `sent: false` + `template_required`，不假装发出；正式商用另走模板审核。

## GitHub（官方 REST API）

- 路：GitHub 官方 REST API（`https://api.github.com`），OAuth 2.0 授权码流 + 个人访问令牌两条凭据路。
- 连接中心 OAuth App 路：provider `github`，authorize `github.com/login/oauth/authorize`，默认 scope `repo` + `read:org`（主线裁定保持 `repo`：适配器全功能开 Issue、合 PR、评审确实需要；写操作在产品层有审批门控，守门员是审批不是 scope）；凭据存 vault `connctr/github`。GitHub OAuth App 的 token 默认不过期、无 refresh_token，中心见此标志按“不过期”处理，不判过期、不置 invalid（Gmail 路无此标志，行为不动）。
- 只读摘要 PAT 路：`GET /github/digest`，环境变量 `JARVIS_GITHUB_TOKEN` 优先；PAT 未配时落到连接中心 github 连接。摘要只读：能查仓库、issue、PR 状态，不能代开 issue、合 PR、推代码。
- 接线：`GitHubAdapter`（967 行全功能）以前无生产调用方，唯一实例化点是只读摘要；本轮起摘要的默认客户端按 PAT → 中心 token 顺序取 token（vault 里存的是整段 token JSON，接线方一律先解析取 `access_token`，绝不直接当 Bearer 发）。

### 接入步骤（需主人动手的部分）

1. （二选一，A 快）只读摘要先通：GitHub → Settings → Developer settings → Personal access tokens 建一个只读令牌（repo:read / issues:read），填进部署环境的 `JARVIS_GITHUB_TOKEN`。
2. （二选一，B 全）OAuth 全功能：GitHub → Settings → Developer settings → OAuth Apps → New OAuth App（Authorization callback URL 填 Jarvis 的回调地址），拿 Client ID 和 Client Secret 填进部署环境的 `JARVIS_GITHUB_OAUTH_CLIENT_ID` / `JARVIS_GITHUB_OAUTH_CLIENT_SECRET`。
3. 在 Jarvis 设置页的连接中心点 GitHub 连接，点允许（B 路）。

### 设计规则（不动）

- OAuth 回调不走人类登录：浏览器重定向不带 bearer，鉴权靠 state + code 一次性交换（state 是服务端内存随机值、回调时校验）。2026-12-02 之前整个连接中心路由组挂在人类鉴权下，回调先被挡 401，GitHub、Google Drive、Gmail 三家全中；本轮已把回调小路由单独挂载（回归测试 `tests/gateway/test_connection_center_callback_mount_s3.py`）。其余账号面端点继续要求人类鉴权。旧 /v1/connection-center 面已于 2026-12-23 删除，OAuth 回调为 /v1/connect-apps/oauth/callback/{service_id}。
- state 在进程内存：网关在 begin_oauth 与回调之间重启会丢 state、回调变 400；持久化待 R7 再定，本轮只记录。
- 知识库那篇 GitHub App 指南（webhook、Checks API、自动代码审查）是未实现 aspiration，主树没有任何 GitHub webhook 接收端代码；实际接通走上面两条路，不建 GitHub App、不需要 webhook。

## Notion（官方 REST API，内部 Integration token）

- 路：Notion 官方 REST API（`https://api.notion.com/v1/`），内部 Integration 的 secret token（Bearer），不走 OAuth。适配器 `NotionAdapter`（982 行全功能：数据库/页面/块/搜索/用户）以前无生产调用方，只活在注册表一行映射里；本轮起由连接中心 + 网关只读入口接线。
- 连接中心 API Key 路：provider `notion`，auth_method `api_key`，凭据存 vault `connctr/notion`（格式与 GitHub 同款 `{"access_token": token}` JSON，接线方一律走 `owner_access_token` / `access_token_for_bot` 取裸 token，绝不直接把整段 JSON 当 Bearer 发）。Notion token 默认不过期（只可撤销），provider 标 `token_non_expiring`，中心见此标志按“不过期”处理。连接入口账号面 `POST /v1/connect-apps/accounts/{account_id}/connect-api-key`（先建 notion 账号再填 token；提交时上游校验 GET users/me 实测：token 无效 → 400）。状态口径 `not_connected` / `connected` / `invalid` 与其余 provider 一致；撤销删凭据 + 置 invalid + 审计。
- 网关只读入口：`GET /v1/connections/notion/search?query=…&page_size=…`（搜已分享的页面与数据库）、`GET /v1/connections/notion/pages/{page_id}`（取单个页面）。没接通时 409，不编数据；页面不存在或没分享给 Integration 时 404；上游其他错误 502。写操作（建页/改属性/写块）本轮不暴露——随审批门控后通。
- 权限模型（不是故障）：Integration 只能看到明确分享给它的页面/数据库。不分享的页面 Jarvis 看不到；搜索结果为空时先查分享，不先查代码。

### 接入步骤（需主人动手的部分）

1. Notion → 设置 → 连接/Integration → 新建一个内部 Integration（Internal integration），复制它的 secret token（`ntn_…`，只显示一次），不要发进聊天、不要写进代码。
2. 在 Jarvis 设置页的连接中心填 token 连 Notion（提交时实测校验）。
3. 把要给 Jarvis 用的页面/数据库分享给这个 Integration（页面右上角 Share → 选该 Integration）。

### 烟测方案（live，待修复入主树 + 主人 token 与分享页就绪后跑）

1. 状态：连接中心 notion = connected；`GET /v1/connections/notion/search?query=` 返回已分享页（空分享时空列表，不编数据）。
2. 取页：`GET /v1/connections/notion/pages/{已分享页 id}` 返回标题与链接，与 Notion 网页端一致。
3. 未分享页：搜不到、取页 404（权限模型在生效）。
4. 撤销：连接中心 revoke 后搜索/取页 409；token 不再可用。
5. 版本钉点：适配器钉 `Notion-Version: 2022-06-28`；若上游已不接受，烟测会报 400/版本错误，届时在小建造里升版。

### 设计规则（不动）

- Notion 不走 OAuth：全树无任何 Notion OAuth 代码，也不新建 OAuth 流；不要给它建 OAuth App。
- 知识库插件指南与 FAQ 里“Notion 插件稳定/预置集成”的说法是未实现 aspiration：`jarvis-notion-plugin` 这个插件不存在，`notion.search_pages` 这个工具不存在，插件目录也不得把它标成已安装；实际接通走上面这条 API Key 路。
## Slack（官方 Web API + Events API）

- 路：Slack 官方 Web API（`https://slack.com/api`），Bot Token（`xoxb-`）Bearer 鉴权；入站走 Events API + 交互回调（`POST /v1/slack/events`、`POST /v1/slack/interactive`）。
- 连接中心 Bot Token 路：provider `slack`，auth_method `bot_token`，默认 scope `channels:history`、`channels:read`、`chat:write`、`users:read`、`files:write`、`app_mentions:read`；凭据（Bot Token + Signing Secret）存 vault `connctr/slack`，不走 OAuth、不走环境变量。Bot Token 默认不过期、无 refresh_token，中心见 `token_non_expiring` 标志按“不过期”处理，不判过期、不置 invalid（与 GitHub 同款口径）。
- 接线：`SlackAdapter`（775 行全功能）以前无生产调用方，只活在 registry 一行映射里；本轮起网关调它发消息（`POST /v1/connections/slack/send`）与读频道历史（`GET /v1/connections/slack/history`），入站接收端调它的验签/解析原语（HMAC-SHA256 v0 + 5 分钟防重放、`parse_webhook_payload`、`parse_interactive_payload`）。
- 发消息是写操作：须带一张已批准的审批单号（`approval_id`），经 `approval_context` 进中央审批门；没带单号或单号未批准时 403，方法体不执行。读频道历史是只读，不用审批。
- 入站只验签、只解析、不代发：事件解析后只回解析结果；要回消息须另走审批过的发消息端点。聊天回路（按事件自动回消息）与频道白名单是第二步跟进项，本轮不做。

### 接入步骤（需主人动手的部分）

1. 在 api.slack.com/apps 建一个 Slack App（从零新建，不用任何模板），在 OAuth & Permissions 里给 Bot Token 加权限：`channels:history`、`channels:read`、`chat:write`、`users:read`、`files:write`、`app_mentions:read`，把 App 装进工作区。
2. 把 Bot User OAuth Token（以 `xoxb-` 开头）和 Basic Information 里的 Signing Secret 填进 Jarvis 设置页 → 连接中心 → 连接 Slack（或调账号面 `POST /v1/connect-apps/accounts/{account_id}/connect-slack`（先建 slack 账号））。
3. 入站要再配：Slack App → Event Subscriptions → Request URL 填 Jarvis 的 `https://<公网地址>/v1/slack/events`，订阅要收的事件；Interactive Components → Request URL 填 `https://<公网地址>/v1/slack/interactive`。URL 验证时 Jarvis 回 challenge 即可。
4. 发消息先在审批中心拿一张已批准的审批单，再调发消息端点并带上 `approval_id`。

### 设计规则（不动）

- 入站接收端不走人类登录：Slack 推送不带 bearer，鉴权靠 `X-Slack-Signature` + `X-Slack-Request-Timestamp` 在端点内验（与 channels webhook / connect-apps 回调同款做法；回归测试 `tests/gateway/test_slack_mount_s3.py`）。管理面（账号面连接、发消息、读历史）继续要求人类鉴权。
- 验签失败或时间戳超过 5 分钟一律 401；Slack 未连接（无 Signing Secret）时入站 409，不假装在线。
- 知识库那篇 Slack 集成指南里的 NATS 事件总线、api-gateway 插件挂载与 slash 命令是未实现 aspiration，主树没有任何 NATS 代码与 slash 命令接收端；实际接通走上面这条路。slash 命令与聊天回路是第二步跟进项。
