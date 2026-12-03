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
