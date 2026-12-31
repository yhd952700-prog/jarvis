# authentik 审计（队列 98，2026-12-29）

对象：goauthentik/authentik，约 2.6 万星（队列快照），自托管身份提供方（OIDC/SAML/LDAP/SCIM/RADIUS、forward-auth 代理）。
许可证：核心 MIT 可直接用保留声明；`authentik/enterprise/` 为 Enterprise Edition 受限许可（生产用需订阅）只学不拿，`website/` CC BY-SA 不拿。本批只学设计未复制代码，未安装未运行未克隆未碰真实账号。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：无主人登录墙（localhost+审批门，authentik 是给多用户应用的登录墙正相反）、审批门/对外必问、Space 隔离、step-up 判定（Keycloak 批）、无默认模型、花费上限、遥测默认关、密钥后端加密。
- 缺且值得学（已落地）：流程阶段策略跳过判定 auth_value.judged_flow_stage/flow_stage_may_skip 唯一权威——学它 flow=stage 链、policy 绑定 stage 呈现前求值可跳过（如办公室网免 MFA）；贾维斯判定：策略单独永不跳过关键阶段（password/mfa/consent 须主人显式批准+审计记录），非关键阶段跳过也须审计，dry-run 策略永不跳过，未绑定/未求值照常跑阶段，垃圾读 None 永不跳过。
- 不学：整套 Django 身份服务器当第二身份权威、enterprise/ 代码、管理员控制台里写 Python 表达式策略在服务端进程执行（注入面）、给主人加登录墙、多用户目录/组同步整包。
- 登记触发：蓝图（blueprint）声明式配置判定、outpost 代理会话判定、应用可见性策略判定、恢复/注册流程指定判定，待真身份接线。

## 验证
守卫先红 ImportError 后绿 6 passed；窄回归 authentik+keycloak+gitleaks 17 passed（--noconftest 标注，终态以 CI 为准）。ruff F,E9 净。未验：CI 终态、全量 conftest、真 authentik 运行、Windows 真机、Hughes 目检。
