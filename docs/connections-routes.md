# 连接路线（文字版）

各条连接路线走哪条路、做到哪一步、还差主人哪一步。口径与
`src/integrations/connections.py` 一致：官方接口 → 官方企业版 →
操作官方客户端 → 人机接力。

红线：冒充官方客户端、扒私有协议、批量自动操作、绕登录和限流，
全都不许用；宁可慢一点、绕远一点，也不用有封号风险的捷径。

> 注：本文档此前被多处引用但一直缺失，本次新建，只写 Gmail 一节；
> 其余路线的文字版待后续补齐，不在本轮范围。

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
