# API196 剩余候选删除清单证据包（骨架，2026-12-25 C 片）

基线：integration/jarvis-2.0 @ ab96c32a5，分支 api196res/C-20261225。
铁律：Hughes 批前一条不删；加速门四件证据（静态零引用十查 +
运行时 api_usage 计数核对、测试流量不冒充 + 完整回归 +
Hughes 一次批准）齐备才可执行。本文件是证据包骨架，
不构成删除授权；A 片（deprecate 调用方/替代面）与 B 片
（retain 零引用复核）结论填入后才报 Hughes 一次批。

## 现行对账（2026-12-25 实测 openapi.yaml）

- openapi.yaml：974 paths / 1136 ops（GET/POST/PUT/PATCH/DELETE），
  deprecated 37 ops = 196 候选 36 + 非 196 的
  POST /v1/knowledge/query 1（单列末节）。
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

## 分批与证据栏（待 A/B 片填实后报 Hughes 一次批）

| 批 | ops | ①静态零引用+十查 | ②api_usage 计数 | ③完整回归 | ④Hughes 一次批 |
|---|---|---|---|---|---|
| R1 deprecate 残余 | 4 | 待 A 片 | 未积累（见上） | 待跑 | ☐ |
| R2 a2a retain（backup/notifications/settings） | 13 | 待 B 片 | 未积累（见上） | 待跑 | ☐ |
| R3 accounts/auth retain | 16 | 待 B 片 | 未积累（见上） | 待跑 | ☐ |
| R4 a3m/a3s retain | 3 | 待 B 片 | 未积累（见上） | 待跑 | ☐ |
| 不删：selfmod 正式面 | 8 | 不适用 | 不观察（有意） | 不适用 | 不报批 |

### 批 R1 deprecate 残余（4 ops）

GET /v1/a3s/upgrade/rollback-records、
POST /v1/accounts/backup/import-existing、
GET /v1/accounts/cloud-backup、
GET /v1/accounts/{principal}/usage/events。
证据栏：替代面（A 片填）/ 调用方迁移（A 片填）/
十查结果（待填）/ 计数读数（待常驻切新树后填）/
回归命令与结果（待填）。

### 批 R2 a2a retain（13 ops）

POST /v1/a2a/backup/drill、GET /v1/a2a/backup/list、
POST /v1/a2a/backup/restore、POST /v1/a2a/backup/restore-latest、
POST /v1/a2a/backup/run-now、GET /v1/a2a/backup/status、
GET /v1/a2a/notifications、POST /v1/a2a/notifications、
POST /v1/a2a/notifications/ack-all、
DELETE /v1/a2a/notifications/{notice_id}、
POST /v1/a2a/notifications/{notice_id}/ack、
GET /v1/a2a/settings、PUT /v1/a2a/settings。
证据栏：同 R1（B 片填调用方现状，retain 不自动转候选，
转候选须调用方迁完证据）。

### 批 R3 accounts/auth retain（16 ops）

POST /v1/accounts/backup/export、POST /v1/accounts/backup/import、
POST /v1/accounts/delete-my-data、POST /v1/accounts/export/all、
POST /v1/accounts/recovery/local、GET /v1/accounts/{principal}、
GET /v1/accounts/{principal}/usage、POST /v1/auth/device、
GET /v1/auth/idle-lock、PUT /v1/auth/idle-lock/settings、
POST /v1/auth/local-session、POST /v1/auth/lock、
POST /v1/auth/logout、GET /v1/auth/me、POST /v1/auth/refresh、
POST /v1/auth/unlock。
证据栏：同 R2。注：auth/accounts 多为身份与数据面，
凭证列删除仍走单独删除门，本清单不含凭证列。

### 批 R4 a3m/a3s retain（3 ops）

GET /v1/a3m/me/export、GET /v1/a3m/me/usage-policy、
GET /v1/a3s/usage/cap-policy。
证据栏：同 R2。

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

- [ ] 批 R1（4 ops）
- [ ] 批 R2（13 ops）
- [ ] 批 R3（16 ops）
- [ ] 批 R4（3 ops）
- 批准即接受证据栏实态（含运行时计数积累情况如实标注）；
  不批/暂缓批次留待下轮，不影响已批批次。
- 执行口径：每批一 PR，删路由与 handler、openapi.yaml 以
  scripts/verify_openapi_contract.py --write 重生并对账、
  生成客户端重生、api_usage 前缀随组删减、回归全套；
  任一批红即停该批回报，不叠补丁。
