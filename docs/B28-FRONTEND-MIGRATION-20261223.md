# B28 前端迁移就绪清单 + 旧 16 路由观察（2026-12-23，B5 续轮分片 B28）

基线 ddcc5e5f8（14b63d3bb 已核销 27 适配器 + catalog + WP/Slack
账号面）。界面单一负责人：本片不碰 ui2-clean/index.html、
frontend/src/workbench/*、ui2-workbench、console-src、固定名/
staging/releases/latest；只做非界面部分——旧路由实盘清单、前端
调用方全量登记、观察计数守卫。旧 16 路由不假删：界面队列迁完 +
api_usage 观察归零（gate 有效）才删。

## 旧 16 路由实盘清单（源码装饰器实查，守卫逐条钉住）

gateway/connection_center.py 13 路 + gateway/e11_capabilities.py
3 路；登记单源 src/observability/api_usage.py
CONNECTION_CENTER_OPS，守卫
tests/observability/test_b28_connection_center_observation.py
与源码逐条比对，增删路由不同步即红。

| # | 旧路由 | 前端调用方 | connect-apps 等价 | 缺口 |
|---|---|---|---|---|
| 1 | GET /v1/connection-center | ui2+console | GET catalog + GET accounts 客户端合并 | 无 |
| 2 | POST /v1/connection-center/test-field/run | 无 | 无 | 测试场功能迁账号面或退役，待界面/产品裁定 |
| 3 | GET /v1/connection-center/test-field/runs | ui2 | 无 | 同上（ui2 在用，不可先删） |
| 4 | GET /v1/connection-center/google-drive/files | 无 | 无 | 零前端调用，同受观察门 |
| 5 | GET /v1/connection-center/{service_id} | ui2+console | GET accounts?service_id= / accounts/{id} | 无 |
| 6 | POST /v1/connection-center/{service_id}/revoke | ui2+console | POST accounts/{id}/revoke | 无 |
| 7 | PUT /v1/connection-center/{service_id}/ownership | ui2+console | 建账号绑 Space + PUT accounts/{id}/space-grants | 账号改绑归属无等价端点 |
| 8 | PUT /v1/connection-center/{service_id}/visible-bots | ui2+console | PUT accounts/{id}/tool-grants 逐员工授权 | 授权模型变化，界面文案须确认 |
| 9 | POST /v1/connection-center/{service_id}/oauth/start | ui2+console | POST accounts + POST accounts/{id}/oauth/start | 无 |
| 10 | GET /v1/connection-center/oauth/callback/{service_id} | console（redirect_uri 构造） | GET /v1/connect-apps/oauth/callback/{service_id} | 无（服务商侧已登记回调改址随迁移） |
| 11 | POST /v1/connection-center/wordpress/connect | ui2+console | 建账号 + POST accounts/{id}/connect-wordpress | 无（14b63d3bb 落地） |
| 12 | POST /v1/connection-center/notion/connect | ui2+console | 建账号 + POST accounts/{id}/connect-api-key | 无 |
| 13 | POST /v1/connection-center/slack/connect | ui2+console | 建账号 + POST accounts/{id}/connect-slack | 无（14b63d3bb 落地） |
| 14 | GET /v1/connection-center/channels | 无 | GET catalog（channel 标记） | 无 |
| 15 | POST /v1/connection-center/{service_id}/revoke-with-provider | ui2 | POST accounts/{id}/revoke（本地） | 服务商侧吊销未迁账号面 |
| 16 | POST /v1/connection-center/{service_id}/verify | 无 | POST accounts/{id}/health-check | 无 |

## 前端调用方全量清单（git grep HEAD 全仓实查）

### ui2-clean/index.html — 11 处（界面负责人线迁移，2026-12-23 片A 已迁）

| 行 | 函数 | 旧路由 |
|---|---|---|
| 4040 | listTestFieldRuns | GET test-field/runs |
| 4044 | revokeConnectionWithProvider | POST {id}/revoke-with-provider |
| 4838 | setConnectionOwnership | PUT {id}/ownership |
| 5015 | connectionDetail | GET {id} |
| 5020 | startConnectionOAuth | POST {id}/oauth/start |
| 5025 | revokeConnection | POST {id}/revoke |
| 5031 | setConnectionVisibleBots | PUT {id}/visible-bots |
| 5035 | connectWordpress | POST wordpress/connect |
| 5038 | connectNotion | POST notion/connect |
| 5041 | connectSlack | POST slack/connect |
| 5237 | loadConnections | GET （列表） |

注：14b63d3bb 登记「ui2 旧调用 9 处」已过时——test-field/runs 与
revoke-with-provider 两处当时未登记，本清单纠正为 11 处。

片A 落地（基线 95a6cb32a，分支 patch/b28-ui2-20261223，只改
ui2-clean/index.html + 守卫/测试/本清单）：11 处全迁账号面——
loadConnections=catalog+accounts 客户端合并（行形态
service_id/name/status/ownership/source=connect_apps 不变，
多账号归属不一标 mixed）；connectionDetail=catalog+
accounts?service_id=；test-field/runs 直迁；revoke/
revoke-with-provider/ownership/visible-bots 先按 service_id
解析唯一活账号再调 accounts/{id}/…，同服务同范围多活账号
诚实报错请逐账号操作（不猜）；oauth/start 与 wordpress/
notion/slack connect 先建（或复用同归属既有）账号再
oauth/start、connect-wordpress、connect-api-key（notion
token）、connect-slack，visible_bots 随迁 PUT visible-bots。
定版三区/菜单/文案不变，凭据只进请求体不回显，失败上抛
不假成功。git grep ui2-clean 旧前缀零命中（注释亦清）。
守卫同步：test_pages35_migration / test_secret_space_ui
mock 与期望改账号面；test_fe30 census 登记本片字面变化
（旧字面删除、catalog/connect-api-key/visible-bots 新增、
accounts 计数更新）——注 fe30 census 与 ui2-clean 全量
实查已先行漂移（重复字面 173 vs 登记约 65，ui2-workbench
同步产物落后所致），同步重建后须全量重登记，本片不冒充
fe30 全绿。ui2-workbench 同步产物随协调员合并后重建。

### console-src/src/pages/ConnectionsPage.tsx — 10 处

64 GET 列表；110 GET {id} 详情；140 POST {id}/oauth/start；
142 redirect_uri 构造 GET oauth/callback/{id}；161 POST
wordpress/connect；183 POST notion/connect；203 POST
slack/connect；221 POST {id}/revoke；234 PUT {id}/visible-bots；
253 PUT {id}/ownership。等价映射同上表；console 请求漂移守卫
tests/test_console_request_drift_gate.py 566–572 行登记同批请求
形态，迁移时同步更新该守卫登记。

### 生成/构建产物（随源迁移重生，不手改）

- frontend/src/generated/api-client.ts:240–255 共 16 条旧路由
  条目（openapi 派生）；frontend/src 非生成源码零调用。删路由时
  openapi 手术移路径 + api-client 重生。
- ui2-workbench/index.html 9 处（4637/4814/4819/4824/4830/4834/
  4837/4840/5036）：同步产物且已落后 ui2-clean（缺
  test-field/runs、revoke-with-provider 两处），随界面线重建。
- console/assets/ConnectionsPage-*.js：console 构建产物，同
  ConnectionsPage 10 处调用压缩版，随 console 重建消失。

### 非前端引用（十类依赖查，删路由时逐项处置）

- 外部兼容：skill_packages/connctr-{github,google-drive,
  wordpress}/manifest.json 共 6 处（callback/revoke/connect
  端点声明）——插件清单改址或退役，删路由前必须处置。
- 脚本：scripts/acceptance/connect_apps_catalog_audit.py:184
  审计脚本识别旧前缀，删后同步。
- 路由挂载：src/gateway/main.py:4483–4491 include 旧 router +
  callback_router（回调不挂人类鉴权）；idempotency.py:7 注释
  提及 connect 幂等面。
- 动态/反射/配置/插件/事件/Worker/定时/构建：git grep
  connection-center 全仓，config/configs/.github/packaging/
  sidecar 零命中；事件面无旧路由订阅；迁移面
  migrate-legacy 已落地（旧条目迁多账号，材料复制校验）。
- 测试：tests/connection_center/、gateway callback/notion/
  slack mount、console drift gate、space ownership 等多文件
  引用旧面，删路由批同步改测（本片未删，故未动）。

## 观察计数（已有 api_usage 机制，本片补 fail-closed 守卫）

- 计数已接线：网关 logging 中间件 record_api_usage 同点喂入，
  lifespan start_observation 启动即建库写起点；SQLite 持久化
  （resolve_store_path，重启续计不归零），只记路由模板四元组，
  不记原始路径/凭证。管理员读数 GET
  /v1/observability/api-usage。
- 本片补齐（console 账本先例）：账本损坏/表形态不对/计数行
  非法时 snapshot 不抛错、不把不可读读成零——
  observation_ledger_error 在位、observation_persisted=false、
  零调用清单清空；每 legacy 面 observation_gate
  {zero_call_evidence_valid, reasons[]}，reasons 含
  observation_ledger_unreadable / observation_not_started /
  dropped_writes / calls_observed / registered_ops_incomplete
  （connection-center 登记须覆盖全部 16 路）/
  no_registered_ops。gate 有效且零调用才算归零证据；仍不构成
  删除授权（静态十查 + 回归 + Hughes 批准，删除门原文在
  snapshot.deletion_gate）。
- 当前观察状态：前端 11+10 处仍调用旧面，真实流量下
  calls_observed 必然在位，gate 无效属预期；本机无常驻网关跑
  新代码，账本实态未在本片冒充（测试流量不冒充观察证据）。

## 删除前置（剩余，不报假零）

1. 界面队列：ui2 11 处已迁（片A，见上）；console 10 处迁
   账号面（片B），ui2-workbench/console 产物重建，drift
   gate 登记同步。
2. 等价缺口已处置（2026-12-23 B28 缺口轮）：账号面新增
   PUT accounts/{id}/ownership 改绑、PUT accounts/{id}/visible-bots
   整表（落 tool-grants '*'）、POST accounts/{id}/revoke-with-provider
   服务商侧吊销、POST/GET test-field/run|runs 账号面（同表记录）、
   POST accounts/{id}/connect-whatsapp Twilio 成对（无真验
   saved_unverified）。界面文案随界面队列确认。
3. skill_packages 三清单改址/退役；服务商侧 OAuth 回调改址。
4. 迁移后观察窗内 gate 有效且 16 路零调用，再删路由 +
   openapi/api-client 重生 + 单条目写面退役，B28 转级复审。

## console 迁片 B 核销（2026-12-23，patch/b28-console-20261223）

基线 integration/jarvis-2.0=95a6cb32a。console 10 处旧调用已
全迁账号面（git grep console-src 旧路由零命中，console 产物
同零）：

- 列表：GET /v1/connect-apps/catalog + GET
  /v1/connect-apps/accounts 客户端合并（有账号逐账号一行、
  无账号目录服务未连接占位；状态标签用账号 status_label）。
- 详情：GET /v1/connect-apps/accounts/{account_id}，可用名单
  由 tool_grants '*' 行派生；归属由 space_id/company_id 派生。
- OAuth：先建/复用同归属活账号，再 POST
  accounts/{id}/oauth/start，redirect_uri 回调改
  /v1/connect-apps/oauth/callback/{service_id}。
- WordPress/Notion/Slack：先建/复用账号，再分别 POST
  connect-wordpress / connect-api-key（api_key）/
  connect-slack。保持归属复用既有账号重连；显式选不同空间
  新建该空间账号（多账号），不静默改绑。
- revoke / visible-bots / ownership：POST|PUT
  accounts/{id}/revoke|visible-bots|ownership。账号面无
  agent 归属字段，连接表单所选员工落 visible-bots 名单
  （未选名单不动/为空，fail-closed）；详情员工选择器随之
  移除，可用名单字段即员工可用性真源。
- drift gate 登记同步：旧 7 写点换账号面 8 写点
  （tests/test_console_request_drift_gate.py）。
- skill_packages 三清单改址：github/google-drive callback
  改 /v1/connect-apps/oauth/callback/{service_id}，三清单
  on_revoke 改 POST /v1/connect-apps/accounts/{account_id}/
  revoke，wordpress connect_endpoint 改 POST
  /v1/connect-apps/accounts/{account_id}/connect-wordpress
  （均须先有账号 id）；清单解析测试断言同步一处。
- 产物：console-src 构建（tsc --noEmit 过；vite build 过，
  stage.mjs 的 tsc -b 一步在本机内存下被 OOM 杀，改分步
  lint+vite+theme 复制+主题链接注入，等价 stage 产物）
  提升 console/（rsync --delete 排除签章），sw.js
  VERSION=B28-CONSOLE-20261223、PRECACHE_ASSETS 按新
  40 资产重登记（console-src/public/sw.js 与 dist 同步）。
  重签脚本因本 worktree sidecar 未就绪未能跑，指纹按
  src/upgrade/console_contract.py 正典算法重算（先以旧
  dist 复算与旧签章逐字吻合验证算法），新指纹
  c486b98d…、68 文件；合并线有 sidecar 环境时可复跑
  scripts/resign_console.py 复核。

剩余（本片未动）：ui2-clean 11 处（界面负责人线）、
ui2-workbench 同步产物、服务商侧 OAuth 回调登记改址、
观察窗 gate 有效且 16 路零调用后删旧路由。console 面
已不再产生旧路由流量。
