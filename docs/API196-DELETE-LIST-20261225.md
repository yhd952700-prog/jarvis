# API196 剩余候选删除清单证据包（2026-12-25 A/B/C 三片合并后复核）

基线：初版 integration/jarvis-2.0 @ ab96c32a5（C 片骨架）；
A/B/C 三片已合并（7c96c38c9），2026-12-25 后端残留 A 片在
integration @ 90b4cc677（较初版 +78 提交）逐项复核存活 4 +
cap-policy，结论填入本表（分支 backend-resid-A-20261225）。
铁律：Hughes 批前一条不删；加速门四件证据（静态零引用十查 +
运行时 api_usage 计数核对、测试流量不冒充 + 完整回归 +
Hughes 一次批准）齐备才可执行。本文件不构成删除授权。
**只有 R1a（2 ops）删除就绪可报批**（已批已删，ec21976e5）；
R1b 后端备面已完、界面迁移排队中（见批 R1b）、R1c 保留
待裁、R2–R4 为 retain 在用面（不自动转候选），均不报批删除。

## 现行对账（2026-12-25 实测 openapi.yaml）

- openapi.yaml：974 paths / 1136 ops（GET/POST/PUT/PATCH/DELETE），
  deprecated 37 ops = 196 候选 36 + 非 196 的
  POST /v1/knowledge/query 1（单列末节）。90b4cc677 复核：
  计数不变，存活 4 + cap-policy 均在位且 deprecated=True，
  owner 替代面 3 条在位无标记，/v1/upgrade/rollback-records
  仍缺席（备面未建）。
  2026-12-25 C 片备面后实测（grep）：973 paths / 1137 ops /
  deprecated 35（R1a 删 2 旧面 −2、R1b 新面 +1）；新面
  GET /v1/upgrade/rollback-records 在位无 deprecated 标记。
- 登记剩余 63 ops（retain 50 + deprecate 13，2026-12-20 口径）
  现行在位 38、已缺席 25；另 selfmod 确认链 6 ops 在位
  （已转正式面）。候选在位合计 44 ops。
  - retain 50：在位 34（deprecated 32 + selfmod 提案列表/创建 2
    正式面无标记），缺席 16。
  - deprecate 13：在位 4（全 deprecated），缺席 9。
  - HOLD 2（accounts/unassigned 两面）与旧
    POST /v1/a2b/tasks/{id}/material-supplied：openapi 缺席，
    与登记表已删记录一致。
- 缺席 25 ops（后续已批准清理已删，本清单不重复报批）：
  GET /v1/a2a/usage/bot/{bot_id}、POST /v1/a2a/usage/caps、
  GET /v1/a2a/usage/caps/{bot_id}、POST /v1/a2b/delegate、
  POST /v1/accounts、POST /v1/accounts/activate、
  POST /v1/accounts/recovery/reset、POST /v1/accounts/register、
  POST /v1/accounts/self-register、GET /v1/accounts/self-registration、
  PATCH /v1/accounts/self-registration、
  PATCH /v1/accounts/{principal}/status、GET /v1/auth/config、
  POST /v1/auth/login、POST /v1/slack/events、
  POST /v1/slack/interactive、GET /v1/a2a/overview、
  GET /v1/a3m/inbox、POST /v1/accounts/recovery/rotate、
  POST /v1/accounts/{principal}/activation-code、
  GET /v1/distill/examples、DELETE /v1/distill/examples/{example_id}、
  GET /v1/distill/examples/{example_id}、GET /v1/pet/settings、
  PUT /v1/pet/settings。
- api_usage 观察覆盖：CANDIDATE_PREFIXES 现为
  /v1/a2a、/v1/a3m、/v1/a3s、/v1/accounts、/v1/auth 五组，
  覆盖 deprecated 候选 36/36（a2a 13、accounts 10、auth 9、
  a3m 2、a3s 2）；a2b/distill/slack 三组 ops 删净已撤前缀。
  守卫测试 test_candidate_prefixes_cover_openapi_deprecated_ops
  钉死覆盖与无死前缀。selfmod 8 ops 正式面不观察（有意）。
- 运行时计数实态（如实，测试流量不冒充）：常驻观察网关
  （127.0.0.1:19052，pid 38353，2026-12-25 12:11 UTC 起）
  跑的是旧树 fc32644c8（2026-12-23，落后 integration 881 提交，
  api_usage.py 与现行版差异 288 行），不是现行代码；
  其 api_usage 库观察起点 2026-12-23T13:07:49Z、计数 0 行。
  ~/.local/share/jarvis 库起点 2026-12-21T20:24:42Z、亦 0 行。
  两库零行只证明观察网关未收到登记面流量，不构成零调用证据；
  常驻网关切现行树并有真实调用方流量后计数才开始积累。
  计数读取面：GET /v1/observability/api-usage（管理员门），
  snapshot 含零调用清单、dropped/pending、账本损坏 fail-closed。
  调用方分类含 automation（curl/python 等），测试流量若打到
  登记面会计入 automation 类、不会冒充零调用（保守方向），
  但报批时须按 by_caller 分列、不得把 automation 计数
  当真实调用方证据，也不得把零行当零调用证据。

## 分批与证据栏（A/B 结论已填；仅 R1a 报批）

| 批 | ops | ①静态零引用+十查 | ②api_usage 计数 | ③完整回归 | ④Hughes 一次批 |
|---|---|---|---|---|---|
| R1a deprecate 就绪 | 2 | 零调用方（A 片十查 + 90b4cc677 复核） | 未积累（见上） | 删除批内跑 | ☐ 报批 |
| R1b deprecate 备面 | 1 | 有真实调用方未迁 | 未积累 | 备面后 | 不报批 |
| R1c deprecate 保留待裁 | 1 | 成员维度无替代面 | 未积累 | 不适用 | 不报批 |
| R2 a2a retain（backup/notifications/settings） | 13 | B 片：在用（UI2 调用） | 未积累（见上） | 不适用 | 不报批 |
| R3 accounts/auth retain | 16 | B 片：在用 | 未积累（见上） | 不适用 | 不报批 |
| R4 a3m/a3s retain | 3 | B 片：2 在用 + cap-policy 零调用方候选 | 未积累（见上） | 不适用 | 不报批 |
| 不删：selfmod 正式面 | 8 | 不适用 | 不观察（有意） | 不适用 | 不报批 |

### 批 R1a deprecate 就绪（2 ops，可报批）

POST /v1/accounts/backup/import-existing、
GET /v1/accounts/cloud-backup。
证据（详 API196-DEPRECATE13-EVIDENCE-20261225.md #4/#5，
90b4cc677 复核不变）：两面均与 owner 面双挂同一 handler
（account_backup.py:5172/5173、cloud_backup.py:539/540），
替代面 POST /v1/owner/backup/import-existing、
GET /v1/owner/cloud-backup 在位；accounts 面真实调用方 0
（前端/后端/脚本/测试均 0，仅定义/注释/生成客户端/openapi；
five22 云备份清单 3 处 GET 已迁 owner 面，DELETE snapshots
为另一 op 不在本批）。执行口径：各删 accounts 装饰器一行 +
openapi/生成客户端重生 + 回归。计数未积累如实标注（见上），
批准即接受此实态。

### 批 R1b deprecate 备面（1 op，不报批）

GET /v1/a3s/upgrade/rollback-records（a3s.py，旧面保留不删）。
后端备面已完（2026-12-25 C 片，分支
backendC/rollback-records-upgrade-20261225）：新面
GET /v1/upgrade/rollback-records 与旧面同 handler 双挂
（a3s.py upgrade_records_router 叠装饰器，main.py 同
_require_human 闸门挂载），openapi.yaml + 生成客户端同步
登记（1137 ops），守卫测试
tests/test_api196_rollback_records_upgrade_surface.py 钉死
双挂同 handler / 旧 deprecated / 新正式面。
scripts/live_backend_e2e.py 探针已迁新面。
界面迁移登记排队（界面唯一负责人制，本片未改界面文件）：
ui2-clean/index.html:8135 与 ui2-workbench/index.html:8135
upgradeRollbackRecords 仍请求旧面，须界面负责人把该一处
URL 改为 /v1/upgrade/rollback-records（8587 适配层转发
不涉 URL）；迁完 + 运行时计数核对后，旧面才入删除批报批。

### 批 R1c deprecate 保留待裁（1 op，不报批）

GET /v1/accounts/{principal}/usage/events（owner_data.py:663）。
owner 面 GET /v1/owner/usage/events（:744）只查自己，成员
维度明细无等价替代；scripts/acceptance 两脚本 6 处 +
tests five16 查成员 principal。保留或先建 owner 子树面，
待 Hughes 裁定。

### 批 R2 a2a retain（13 ops）

POST /v1/a2a/backup/drill、GET /v1/a2a/backup/list、
POST /v1/a2a/backup/restore、POST /v1/a2a/backup/restore-latest、
POST /v1/a2a/backup/run-now、GET /v1/a2a/backup/status、
GET /v1/a2a/notifications、POST /v1/a2a/notifications、
POST /v1/a2a/notifications/ack-all、
DELETE /v1/a2a/notifications/{notice_id}、
POST /v1/a2a/notifications/{notice_id}/ack、
GET /v1/a2a/settings、PUT /v1/a2a/settings。
证据栏：B 片复核 13/13 在用（UI2 调用，详
API196-RETAIN50-RECHECK-20261225.md）；90b4cc677 openapi
复核 13/13 在位。retain 不自动转候选，不报批。

### 批 R3 accounts/auth retain（16 ops）

POST /v1/accounts/backup/export、POST /v1/accounts/backup/import、
POST /v1/accounts/delete-my-data、POST /v1/accounts/export/all、
POST /v1/accounts/recovery/local、GET /v1/accounts/{principal}、
GET /v1/accounts/{principal}/usage、POST /v1/auth/device、
GET /v1/auth/idle-lock、PUT /v1/auth/idle-lock/settings、
POST /v1/auth/local-session、POST /v1/auth/lock、
POST /v1/auth/logout、GET /v1/auth/me、POST /v1/auth/refresh、
POST /v1/auth/unlock。
证据栏：B 片复核 16/16 在用；90b4cc677 openapi 复核
16/16 在位。不报批。注：auth/accounts 多为身份与数据面，
凭证列删除仍走单独删除门，本清单不含凭证列。

### 批 R4 a3m/a3s retain（3 ops）

GET /v1/a3m/me/export、GET /v1/a3m/me/usage-policy、
GET /v1/a3s/usage/cap-policy。
证据栏：前 2 条 B 片在用（UI2 调用）；cap-policy
（a3s.py:1394）零调用方候选——90b4cc677 复核：前端/后端/
脚本真实调用 0，仅定义 + tests/test_api196_retain50_recheck.py
守卫断言其在位 + 历史文档提及。只登记，删除须另走加速门
+ Hughes 批准，不随本清单报批。

### 不删：selfmod 正式面（8 ops，不报批）

GET/POST /v1/selfmod/proposals 及确认链 6 ops
（详情/confirm-test/run-on-copy/confirm-promote/finalize/rollback）：
自改提案唯一正式面、无替代面，2026-12-20 已转 retain 并摘
deprecated 与观察前缀；除非 Hughes 另行裁定，不进删除清单。

### 非 196 deprecated 单列（1 op，待另行处置）

POST /v1/knowledge/query：deprecated=True 但不在 196 登记内、
不在 api_usage 观察面。处置（补观察/迁调用方/删面）须单独
登记走同一加速门，不混入本清单批次。

## Hughes 一次批准栏

- [x] 批 R1a（2 ops，Hughes 2026-12-25 已批准并执行删除：
  POST /v1/accounts/backup/import-existing、
  GET /v1/accounts/cloud-backup 旧面已删，owner 新面保留；
  openapi 972 paths / 1134 ops、deprecated 35，生成客户端已重生）
- R1b/R1c/R2/R3/R4 不报批（备面/保留待裁/retain 在用，
  见分批表；旧骨架 R1 四条打包报批口径作废）
- 批准即接受证据栏实态（含运行时计数积累情况如实标注）；
  不批/暂缓批次留待下轮，不影响已批批次。
- 执行口径：每批一 PR，删路由与 handler、openapi.yaml 以
  scripts/verify_openapi_contract.py --write 重生并对账、
  生成客户端重生、api_usage 前缀随组删减、回归全套；
  任一批红即停该批回报，不叠补丁。
