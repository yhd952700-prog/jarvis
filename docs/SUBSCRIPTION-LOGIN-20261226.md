# 订阅登录成熟开源核查 + 单一入口接线（2026-12-26，beauty6-b20）

Hughes 定版：一个「订阅登录」入口，所有订阅都在里面选家、登录、
看状态、断开；装好直接可操作；成熟开源先；真授权 Hughes 自己点，
Muse 不碰密码。本批核查结论与接线如下，未验项如实标注。

## 成熟开源候选（许可核原文/登记）

| 候选 | 许可 | 处置 |
|---|---|---|
| Authlib（authlib/authlib） | BSD-3-Clause（或商业） | **已采用**：随包锁 authlib==1.9.5，PKCE S256 计算唯一权威 `src/common/pkce.py` 委托 `authlib.oauth2.rfc7636`；OAuth/OIDC client 全量替换手写流程为后续替换批（须等价证明+删旧，不双写） |
| oauthlib / requests-oauthlib | BSD-3-Clause / ISC | 拒：与 Authlib 同职责重复，第二套权威 |
| openid-client（panva） | MIT | 拒（现阶段）：JS 运行时件，token 兑换/刷新权威在后端 Python；引入即双权威。触发：sidecar 真承担 OAuth 时复审 |
| oidc-client-ts（authts） | Apache-2.0 | 拒：浏览器端 token 管理，凭证只进后端加密存储，不进浏览器存储 |
| MSAL / google-auth-oauthlib | MIT / Apache-2.0 | 触发门控：单厂商件，Copilot/Gemini 无官方订阅流程时不引入 |
| 非官方订阅代理/借用第一方 client_id 的开源件 | 各异 | **拒**：借用 Claude Code/Gemini CLI/Codex 的 client_id 路由订阅凭证，厂商明文禁止、有封号风险，绝不接 |

## 八家订阅真相（2026-12-26 核官方文档）

- **ChatGPT**：唯一有官方第三方订阅流程——Sign in with ChatGPT
  plan usage（developers.openai.com/siwc/token-sharing-open-source）：
  授权 `https://auth.openai.com/api/accounts/authorize`、令牌
  `https://auth.openai.com/api/accounts/oauth/token`、scopes
  `openid profile email offline_access resource.invoke
  chatgpt.tokens.use.direct` + `resource=https://api.openai.com/v1`，
  PKCE S256。开源/本地应用可动态注册（`dynamic_agent_client` +
  `agent_name_hint` + 稳定 `ext_agent_host_id`，回调发回 issued
  client_id，loopback `127.0.0.1/auth/callback`）；本批预设端点/
  scopes 已按官方改正，动态注册全流程（host_id 持久化、nonce、
  id_token JWKS 校验、issued client_id 落库、refresh 带 resource、
  revoke）为后续后端批，未完成前仍须自备 client_id，未验真账号。
- **Claude**：Sign in with Claude 只做身份；Linked billing 按组织
  计费、须 Console 建 app + 客户端认证；Anthropic 明文禁止第三方
  路由 Free/Pro/Max 凭证。预设改 `pending_official`，回退 API Key。
- **Gemini**：Google AI 订阅无官方第三方额度流程，借用 Gemini CLI
  登录已被明文禁止。预设改 `pending_official`，回退 AI Studio /
  Vertex API Key。
- **Grok / Copilot / Qwen / Kimi / GLM**：无官方第三方订阅授权，
  `pending_official` 不变，回退各自 API Key。

## 本批接线（单一入口全家列）

- 后端预设 8 家全列（b19 已全列，本批诚实化状态/端点/scopes）。
- 前端订阅卡：每家状态文字可见（官方授权/暂无官方订阅授权，
  先用 API Key/已登录），pending 家禁用不再假装可点；应用 ID
  字段从高级设置提出到卡内可见并说明官方授权需要；已登录状态
  在入口内可见，刷新/断开只留供应商卡一处（删订阅卡内重复键）。
- 自定义 OAuth/OIDC（其他订阅）保留：自备端点/client_id 的真流程。

## 如实未验

真账号授权/断开/刷新、ChatGPT 动态注册全流程、连后端真保存、
CI 终态。存量 Claude/Gemini 预设 provider 的刷新会因预设转
pending 被拒（诚实报错，不假装），改走 API Key 或自定义 OAuth。
