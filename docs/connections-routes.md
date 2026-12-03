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
   `LIUHAO_GOOGLE_OAUTH_CLIENT_ID` /
   `LIUHAO_GOOGLE_OAUTH_CLIENT_SECRET`。
3. 在 Jarvis 设置页 → 连接 → Gmail 点“连接”，浏览器里点“允许”
   （info@ 账号）。授权页强制 `prompt=consent`，Google 才会返
   refresh_token（只在首次授权或强制 re-consent 时返）。
4. 之后长期可用：access token 约 1 小时过期，连接中心用 refresh_token
   自动换新；换新失败时连接状态置 invalid 并记审计，绝不静默返回过期
   token。

### 后备

也可以把 access token 直接填进部署环境的
`LIUHAO_GOOGLE_ACCESS_TOKEN`，但它约 1 小时过期，长期用请走上面那条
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
- 凭据在部署环境变量：`LIUHAO_TWILIO_ACCOUNT_SID`、
  `LIUHAO_TWILIO_AUTH_TOKEN`、`LIUHAO_TWILIO_WHATSAPP_NUMBER`；
  Owner 身份绑定 `LIUHAO_WHATSAPP_OWNER_NUMBER`（`whatsapp:+86...` 形态）。

### 接入步骤（需主人动手的部分）

1. 注册 Twilio 账号，在控制台开通 WhatsApp 沙箱（先免费试）或正式号码。
2. 把 SID、Auth Token、发信号码填进上面三个环境变量；把自己手机号填进
   `LIUHAO_WHATSAPP_OWNER_NUMBER`。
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
- 只读摘要 PAT 路：`GET /github/digest`，环境变量 `LIUHAO_GITHUB_TOKEN` 优先；PAT 未配时落到连接中心 github 连接。摘要只读：能查仓库、issue、PR 状态，不能代开 issue、合 PR、推代码。
- 接线：`GitHubAdapter`（967 行全功能）以前无生产调用方，唯一实例化点是只读摘要；本轮起摘要的默认客户端按 PAT → 中心 token 顺序取 token（vault 里存的是整段 token JSON，接线方一律先解析取 `access_token`，绝不直接当 Bearer 发）。

### 接入步骤（需主人动手的部分）

1. （二选一，A 快）只读摘要先通：GitHub → Settings → Developer settings → Personal access tokens 建一个只读令牌（repo:read / issues:read），填进部署环境的 `LIUHAO_GITHUB_TOKEN`。
2. （二选一，B 全）OAuth 全功能：GitHub → Settings → Developer settings → OAuth Apps → New OAuth App（Authorization callback URL 填 Jarvis 的回调地址），拿 Client ID 和 Client Secret 填进部署环境的 `LIUHAO_GITHUB_OAUTH_CLIENT_ID` / `LIUHAO_GITHUB_OAUTH_CLIENT_SECRET`。
3. 在 Jarvis 设置页的连接中心点 GitHub 连接，点允许（B 路）。

### 设计规则（不动）

- OAuth 回调不走人类登录：浏览器重定向不带 bearer，鉴权靠 state + code 一次性交换（state 是服务端内存随机值、回调时校验）。2026-12-02 之前整个连接中心路由组挂在人类鉴权下，回调先被挡 401，GitHub、Google Drive、Gmail 三家全中；本轮已把回调小路由单独挂载（回归测试 `tests/gateway/test_connection_center_callback_mount_s3.py`）。其余连接中心端点继续要求人类鉴权。
- state 在进程内存：网关在 begin_oauth 与回调之间重启会丢 state、回调变 400；持久化待 R7 再定，本轮只记录。
- 知识库那篇 GitHub App 指南（webhook、Checks API、自动代码审查）是未实现 aspiration，主树没有任何 GitHub webhook 接收端代码；实际接通走上面两条路，不建 GitHub App、不需要 webhook。
