# 全球扩展第二批分片 A 登记（2026-12-19）

基线 integration f432f7c1；分支 global2/activepieces-20261219。
口径：唯一权威、不要补丁重叠、双引擎、Space 后加最终负测、
工作台外观保护；许可证目录级审，AGPL/BSL/SSPL/ee 禁。

## 1. Activepieces B-20 收编：真接（已执行）

- 采用面：官方 `@activepieces/piece-http` 0.13.8 精确锁
  （`src/integrations/activepieces/runtime/package.json` +
  lockfile，npm ci 实测 1 package），上游路径
  `packages/pieces/core/http`，MIT core。`packages/ee` 与
  `packages/server/api/src/app/ee` 订阅许可目录禁碰、未装、
  未复制；`@activepieces/piece-cloud-oauth2` 未装；telemetry
  无（bundle 扫描 + 子进程 env DO_NOT_TRACK）。
  LICENSE/SBOM/NOTICE：`src/integrations/activepieces/`
  LICENSE.txt / SBOM-activepieces.json / THIRD_PARTY_NOTICES.md。
- 收编前现状（实测）：POC 死通道——env flag 默认关、生产零
  调用方、未进 connect_apps 账号/授权模型、审计直写绕账号
  坐标。
- 收编后唯一通道：connect_apps 账号
  `service_id="activepieces-piece-http"`，经
  `ConnectAppsService.connect_local_runtime` 连接（运行时
  probe 验版本锁才 connected，无凭据不存假 Key）；每次执行
  先 SpaceContext 服务端重验（跨 Space/非成员/viewer/伪造
  role 拒绝），再 `ConnectAppsService.authorize` 三级裁定
  （L1 owner / L2 Space 天花板 / L3 tool grant
  `activepieces.piece_http.send_request`，GET/HEAD=read、
  其余=write），审计落 `account:<id>` 坐标同一
  `connection_audit` 表。POC flag 与直调旧入口已删。
- 策略边界不变：loopback 目标 only、不跟随重定向、凭据头
  拒绝、auth 硬编码 NONE。出网放宽另行裁定（SSRF 面）。
- Activepieces 不作 Workflow/Tenant 权威：不引入其 flow
  引擎/项目体系/server/worker（需 Postgres/Redis）。

## 2. Browser Use：本体暂不采用，借页面理解模型（已执行）

- 许可证：MIT（库）。但现版架构与 JARVIS 唯一浏览器栈冲突：
  DOM serializer 与其自有 CDP `BrowserSession`（cdp-use）
  耦合，Playwright 不是其依赖；整包另带 Agent 循环、LLM
  provider adapters、posthog telemetry 必选依赖、约 36 个
  精确锁定依赖，首启下载浏览器扩展。只取原语无法与第二
  浏览器驱动/第二 Agent 循环切割，违唯一权威。
- 处置：不引入本体、不加依赖；在现 Playwright 工具层
  （`src/ai/tools/browser_tools.py`，唯一浏览器驱动）补
  indexed interactive elements 页面理解原语：
  `browser_read` 返回编号 `elements`（tag/type/text/label/
  href/selector/submit/disabled），`browser_click` /
  `browser_fill` 可按 index 动作，动作前按 URL+selector+
  描述复核快照，过期拒绝；提交控件 index 点击仍走既有
  approval_required 闸。插件工具 schema 同步
  （`src/ai/tools/plugin_tools.py`）。
- 触发重议条件：Browser Use 提供与 CDP session 解耦的
  纯 DOM 序列化库形态，或 JARVIS 浏览器栈整体重选型时，
  再逐依赖核 SPDX/NOTICE/SBOM 后评估。

## 3. OpenBao：暂不采用（评估登记，不动凭证）

- 许可证：MPL-2.0（文件级 copyleft：修改过的 MPL 文件须
  以 MPL 提供源码并保留声明；与自有代码同仓分发时逐文件
  履行）。HashiCorp Vault 本体 BSL，不在候选。
- 现 vault 面（实测）：`LocalEncryptedSecretStore`
  AES-GCM 文件加密（Argon2id/PBKDF2 派生或生成 KEK，
  chmod 0600，`src/security/secret_store.py`）；保险库条目
  经 `src/gateway/vault.py` 加密落本地 SecretStore，明示
  不依赖外部 Vault 服务器；Bot 使用经 permission_center
  保留边界审批 + `src/ai/vault_runtime.py` 一次性消费；
  connect_apps 凭据只进既有 vault、DB 只存 ref+指纹。
  `src/integrations/vault/` hvac 客户端为可选离线降级面
  （hvac 未装时降级），不是现行权威。
- 缺口评估：现面无实测缺口支持替换——单机 Windows 优先、
  无账号形态下，OpenBao 是常驻 Go 服务（Raft/PostgreSQL
  存储、seal/unseal 运维、TLS 8200、备份快照与 unseal
  材料保管），引入即新增常驻进程+凭证迁移+双保管面，
  收益（动态密钥/PKI/transit 多机共享）无当前需求实测。
- 处置：暂不采用；不引入、不迁移任何凭证、不删现 vault。
- 触发重议条件（任一）：多机/团队共享密钥需求立项；
  动态短期凭据或 PKI 签发需求立项；现 vault 安全审计出
  实测缺口且本地修复成本高于服务形态。重议时先做
  MPL-2.0 逐文件义务清单 + 迁移/回滚/备份方案，动凭证
  走删除门 + 备份 + Hughes 保留边界。
