# 连接应用中心后端契约（2026-12-17 后端线）

复用连接引擎 DB/vault(SecretStore)/connection_audit、
permission_center(RBAC/ABAC/Approval/Audit)、company_space(多公司
Space 隔离)。旧单账号 API `/v1/connection-center/*` 16 路由已于
2026-12-23 经 Hughes 批准删除（观察窗零调用），账号面为唯一
连接面；存量旧条目经 migrate-legacy 迁入账号。

## 八种状态
not_connected 未连接 / pending_authorization 待授权 / connected 已连接 /
degraded 异常降级(只读放行、写拒绝) / expired 已过期 /
invalid 凭证无效 / revoked 已撤销 / disabled 已停用。

## 多账号
同 service 多账号独立 label/凭据/归属/授权/撤销；凭据进 vault
`connctr/<service>/<account_id>`，DB 只存 ref+不可逆指纹。
撤销记录指纹：旧凭证重连被拒(403 revoked_credential_rejected)，
vault 塞回旧凭证取用亦拒并开异常单。

## 三级权限（fail-closed）
L1 用户账号：成员只见/只动自己账号，他人 404；成员建连须绑自己 Space。
L2 Space 授权：绑定 Space 或显式 space grant(max_access none/read/write
天花板+enabled)；跨 Space 无授权拒绝；员工须属该 Space。
L3 员工工具：tool grant access read/write × policy
allow/ask_each_time/read_only/deny；ask_each_time 未批不放行，
create_approval=true 时经 permission_center 建 Hughes 审批单；
同时叠加 permission_center evaluate(external_mcp)。
HTTP 只回裁定，永不回凭证；Runtime 内部取用
ConnectAppsService.credential_for_tool（无 HTTP 入口）。

## 健康检查 / 异常中心
默认本地探活(凭据存在/未过期/非撤销指纹)，不冒充上游探活；
失败转 degraded/expired/invalid 并开异常单，恢复自动关单。
异常中心聚合 degraded/expired/invalid/pending_authorization 账号
+ open/acknowledged 异常单 + 八状态动态计数。

## 端点 /v1/connect-apps
GET summary | GET/POST accounts | GET accounts/{id}(含 grants)
POST accounts/{id}/connect-api-key | oauth/start | revoke | disable
PUT accounts/{id}/space-grants | tool-grants
POST accounts/{id}/authorize | health-check
POST health-check-all | GET exceptions
POST exceptions/{id}/ack | resolve
GET oauth/callback/{service_id}（state+code，不挂人类鉴权）

外部阻塞：真 OAuth 需 Hughes 提供各服务 Client ID/Secret
（如 JARVIS_GOOGLE_OAUTH_CLIENT_ID/SECRET）与测试账号授权；
未配置时 begin_oauth 如实报错，不虚构已连接。
