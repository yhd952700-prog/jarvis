# API196 剩余候选删除清单证据包（2026-12-25 A/B/C 三片合并后复核）

> 执行更新（2026-12-26）：Hughes 批准「1好的」，R1b 旧面
> GET /v1/a3s/upgrade/rollback-records 与 cap-policy
> GET /v1/a3s/usage/cap-policy 已删除（CAP_POLICY 常量保留）；
> openapi ops 1137→1135、deprecated 35→33。下文为删除前历史证据。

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
  /v1/a2a、/v1/a3m、/v1/accounts、/v1/auth 四组（a3s 组 ops 已删净，2026-12-26 撤前缀），
  覆盖 deprecated 候选 32/32（a2a 13、accounts 8、auth 9、
  a3m 2）；a2b/distill/slack/a3s 四组 ops 删净已撤前缀。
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

### 批 R1c deprecate 保留待裁（1 op，不报批；补面方案已登记待批）

GET /v1/accounts/{principal}/usage/events（owner_data.py:663，
accounts router 整组 deprecated=True；main.py:4380-4381 与
owner_router 同挂载、无全局人类闸门，端点内
Depends(require_account_principal)）。
owner 面 GET /v1/owner/usage/events（:744）只查自己，成员
维度明细无等价替代；scripts/acceptance 两脚本 6 处 +
tests five16 查成员 principal。2026-12-25 B 片实查并登记
补面方案如下；本登记不实施新面、不删旧面，等 Hughes 裁定。

实查（integration eb45f1ab1，含 R1b b36365d74）：

- 旧面 handler account_usage_events(principal, correlation_id,
  actor, key_owner, since, until, limit=50, offset=0, context)；
  先 require_visible(context, principal)（目标不在调用者子树
  一律中性 404 防枚举），再分两支调
  account_usage.usage_events（account_usage.py:591）：
  根支 owners=subtree_principals(principal)（目标整棵子树，
  include_callers=True，可按 actor/key_owner 过滤，无 Space
  限域）；成员支 owners=(context.principal,)、
  include_callers=False（库内强制 actor=目标 principal 行）、
  visible_space_ids=viewer_visible_space_ids(context)
  （被移出 Space 的已归属行不进明细，space_guard 单权威）。
  since/until 非法 400 USAGE_TIME_INVALID；limit 库内钳
  1–200、offset 钳 >=0。返回 principal/scope(subtree|self)/
  callers_visible/filters/total/limit/offset/count/has_more/
  events[]（逐笔 actor/key_owner/model/token/space_id/
  global_legacy/cost/pricing_status 等）+ 合计计费字段。
  两面均不暴露 space_id 查询参数（库函数支持、handler 未传）。
- 现有 owner 面 owner_usage_events（:744）参数与旧面除
  principal 外逐一相同，函数体仅把 principal 固定为
  context.principal 后转调同一 account_usage_events；
  owner_usage（:738）同理转调 account_usage。缺口精确地
  只有「目标 principal 可指定」一维：根在 owner 面只能查
  自己整棵树，actor/key_owner 是单值过滤，表达不了
  「某成员子树的 key_owner 集合」；成员查自己 owner 面
  已等价。/v1/usage/*（usage_summary.py build_router，
  summary/metrics/report/by-task 等）是汇总面、无逐笔
  events 面，且 viewer 依赖与 _scope 判定与 owner_data
  不同源（approvals 助手 + space_id 口径），不是现成替代。
- 调用方（git grep 全仓）：前端 0（ui2-clean 与
  frontend/src 非生成代码均无 usage/events 调用，用量页走
  /v1/usage/summary 等汇总面）；后端真实调用 0；
  scripts/acceptance/usage_ledger_reconciliation.py 5 处
  （root1/child_a 明细、actor 越权探针、correlation_id
  对账）+ account_tree_e2e.py:748 1 处（member1），两脚本
  亦含已删 register/login、整体陈旧（证据文档 #8 已注）；
  tests/test_backend_five16_space_negtests.py:256 查 dave
  明细（成员被移出 Space 后甲行消失的负测语义）；
  tests/gateway/test_account_usage_events.py 测库函数
  usage_events 本身、不经 HTTP 路径。其余仅 openapi.yaml
  （旧面 deprecated:true、owner 面无标记）+ 生成客户端
  frontend/src/generated/api-client.ts 两条登记。

补面方案（四选一，推荐 A；均未实施）：

- A（推荐）扩现有正式面加可选查询参数：
  GET /v1/owner/usage/events?member=<principal>。
  member 缺省 = 现行查自己（零行为变化）；member 给出时
  owner_usage_events 改为转调
  account_usage_events(member, 其余参数原样, context)。
  参数映射：旧 path principal -> query member，
  correlation_id/actor/key_owner/since/until/limit/offset
  同名同义同缺省，返回形状逐字段不变。权限/Space 隔离
  不新写判定：require_visible、根子树支、成员支
  viewer_visible_space_ids、ViewAs 视角（context 即
  被查看者视角）全部由被转调的同一 handler 执行，
  与旧面逐项同构。不新增 path、不新增挂载；openapi
  仅 owner 面 +1 可选参数，scripts/generate_api_client.py
  重生客户端，verify_openapi_contract.py --write 对账
  同 diff。代价：目标用查询参数不如 path RESTful；
  参数名 member（产品语言）或 principal（与旧面/返回
  字段同名）二选一属命名裁定。
- B 新 path 同 handler 双挂：
  GET /v1/owner/members/{principal}/usage/events，
  在 account_usage_events 上叠 owner_router 装饰器
  （owner_router 前缀 /v1/owner + /members/{principal}/
  usage/events），旧面保留 deprecated。机械上与 R1b
  同为叠装饰器、零逻辑改动；但新增正式 path 即扩正式
  面，且与同缺口的兄弟面 GET /v1/accounts/{principal}/
  usage（R3 retain，owner/usage 同样只查自己）是否
  成对补 members/{principal}/usage 须一并裁定，否则
  members 子树只有 events 无 summary、形状半套。
  openapi +1 path、客户端 +1 条，同步口径同 A。
- C 新面 /v1/usage/events?member=：不推荐。/v1/usage
  路由的 viewer 依赖、_scope 与 space_id 口径与
  owner_data 不同源，在此新建 events 面须复制或重构
  require_visible/子树/Space 三判定，正是双权威风险；
  且该前缀另有 load_shed 等挂载语义，无收益。
- D 不补面、旧面转正式保留：摘 deprecated、登记表
  改 retain（selfmod 转正式先例）。若 Hughes 认定
  accounts 子树面本身是正式成员维度面，此为零改动
  选项；代价是 accounts 前缀长期保留一个正式 op，
  api_usage 观察前缀与守卫口径须同步改登记。

与 R1b 的区别（为何本批只登记不实施）：R1b
rollback-records 是纯改名、语义零缺口，同 handler
双挂零风险，故已备面落地（b36365d74）。R1c 缺口是
语义维（目标 principal），任一补法都新开「指定他人」
的正式入口，属权限面扩张 + 命名/成对范围的产品裁定，
且兄弟 summary 面同缺口；故先登记方案等批，批准后
才实施，实施时旧面仍保留 deprecated 不删。

批准实施后的迁移点与旧面删除门（缺一不删）：

1. 守卫测试先行（新面等价性）：根查成员子树与旧面
   逐字段等价、成员查自己、成员查树外/他人中性 404、
   actor 越权探针查不到、five16 移出 Space 负测迁
   新面、ViewAs 下 member 相对被查看者子树判定、
   correlation_id/分页/时间非法 400；openapi 守卫
   test_candidate_prefixes_cover_openapi_deprecated_ops
   保持绿（新面正式面不进观察前缀，旧面仍在
   /v1/accounts 观察前缀内）。
2. 调用方迁移：acceptance 两脚本 6 处改新面——但两
   脚本含已删 register/login 整体陈旧，须先裁定
   修脚本还是退役脚本，不得只换 URL 冒充迁移完成；
   five16 一处改新面；文档指引同步。界面迁移点为
   零（前端无调用）；将来若产品要成员用量明细页，
   由界面负责人用新面新建，不在本批。
3. openapi/client 同步：verify_openapi_contract.py
   --write 重生 + generate_api_client.py 重生同 diff；
   删旧面时 deprecated 计数 -1 并对账。
4. 运行时计数：旧面在 api_usage 观察前缀内，迁移后
   须在跑现行树的常驻网关上积累并按 by_caller 分列
   （automation 测试流量不冒充真实调用、零行不冒充
   零调用，现行计数未积累实态见本文件现行对账节）；
   旧面真实调用归零后才入删除批。
5. Hughes 对删除本身单独批准（本方案批准不等于
   删除批准）；删除执行口径同文件末批准栏。

待 Hughes 裁定点：①选 A/B/C/D 哪一案（推荐 A）；
②若 A，参数名 member 还是 principal；③补面范围
只 events，还是与兄弟 summary 面
GET /{principal}/usage 成对（成对则 R3 该条同步
改登记、另批实施）；④acceptance 两陈旧脚本修或
退役；⑤是否顺带暴露 space_id 查询参数（推荐不，
保持与旧面同构、避免范围膨胀）。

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

### 非 196 deprecated 单列（1 op，2026-12-29 线5推进）

POST /v1/knowledge/query：deprecated=True 但不在 196 登记内。
2026-12-29 实证：唯一真实调用方为 ui2-workbench 与 ui2-clean 两份
knowledgeQuery（index.html，knQuery 动作读 sources[].content），
另生成客户端 frontend/src/generated/api-client.ts 一条登记；
正式面 POST /v1/knowledge/search 已在位（hits[].text）。
本批已把 query 精确路由纳入 api_usage 观察（search 不计数），
运行时计数自常驻切现行树后积累。剩余两步：界面线把
knowledgeQuery 迁 search 并改读 hits[].text（界面单负责人，
本线不碰界面文件）；迁完静态零引用复核后随下一批
删除清单报 Hughes 一次批，批前不删。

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

### 批 R5 零调用方删除证明（2 ops，2026-12-29 线5下一批，报批不擅删）

POST /v1/accounts/backup/import、GET /v1/accounts/{principal}/usage。
认账：证明层非真删。实证（integration 508863cbe 全树扫描）：
32 deprecated ops 逐 op 查 ui2-workbench/ui2-clean/src/desktop/
sidecar/scripts 真实调用方，此 2 ops 零调用方（动态拼接片段
backup/import、auth/*、/usage 复查无命中；auth 五面零字面调用方
但无替代面属 retain 安全面，不入本批）；owner 正式替代面
POST /v1/owner/backup/import、GET /v1/owner/usage 在位。
守卫 tests/observability/test_oldapi_delete_proof2.py 钉死零调用方
+替代面在位防回潮。运行时计数未积累（常驻旧树）如实标注。
安全批直接删：无。须 Hughes 一次批：批后各删旧装饰器一行 +
openapi/生成客户端重生 + load_shed 旧路径行清理 + 回归。

### 批 R6 scripts 调用方迁移 + R5 纠正（2026-12-29 线5第三批）

认账：真迁移层非删面。纠正 R5：第二批 sparse 树缺 scripts，
零调用方守卫 rglob 空转假绿——accounts/backup/import 在
scripts/acceptance 有真实调用方，R5 零调用方结论作废。
本批：scripts 8 文件 50 处 accounts/backup/export、backup/import、
recovery/local 迁 owner 正式面（同 handler 双挂，owner_data.py
415/502/609），守卫 test_oldapi_delete_proof3 先断言调用方
目录存在非空再查零旧面，防 sparse 假绿复发。
剩余旧面调用方：ui2-clean/ui2-workbench 界面线（单负责人迁），
迁完 + 运行时计数后三旧面入删除批报 Hughes 一次批。
安全批直接删：无。须 Hughes 批：界面迁移后删三旧装饰器 +
openapi/生成客户端重生 + load_shed/http_limits 旧路径清理。

### 批 R7 backup/import 全零调用方（2026-12-29 线5第四批）

认账：证明层非真删，Hughes 批前不删。scripts 迁移后
POST /v1/accounts/backup/import 在 scripts/ui2-clean/
ui2-workbench/sidecar 四目录（先断言存在非空防 sparse 假绿）
零调用方，owner 正式面 POST /v1/owner/backup/import 在位，
此 1 op 已达报批条件。剩余旧调用方只剩界面线：
backup/export、recovery/local、knowledge/query 各 ui2-clean+
ui2-workbench 共 2 处，界面单负责人迁完后入批。
auth/a2a 旧面无替代面 retain 不入批。
安全批直接删：无。须 Hughes 一次批：backup/import 删旧装饰器
+ openapi/生成客户端重生 + load_shed 旧路径清理 + 回归；
运行时计数未积累（常驻旧树）如实标注。

### 批 R8 32 面全量调用方普查（2026-12-29 线5第五批）

认账：证明层非真删，证明不算完成不算还账。32 deprecated
ops 逐面扫 scripts/sidecar/ui2-clean/ui2-workbench（先断言
目录存在非空防 sparse 假绿，守卫
tests/observability/test_oldapi_delete_proof5.py 钉死）：
零调用方 4 面——accounts/backup/import（R7 已达报批，
owner 替代面在位）；auth/lock、auth/refresh、auth/unlock
零调用方但无替代面，属安全 retain（显式锁/会话面），
不入删批，删了等于砍能力。scripts 剩余调用方只剩 retain
面（a2a backup/status、notifications，auth device/
local-session/logout/me）；其余 16 面只剩界面线调用方
（ui2-clean+ui2-workbench，单负责人迁，本线不硬撞），
含已有 owner 替代面的 delete-my-data、export/all。
安全批直接删：无。须 Hughes 一次批：仅 R7 backup/import
1 op（批前不删）；界面迁完后 export/recovery/knowledge/
delete-my-data/export-all 入下一批。运行时计数未积累
（常驻旧树）如实标注。

### 批 R9 界面16面迁移准备分类（2026-12-29 线5第六批）

认账：迁移准备/证明层非真删非真迁，证明不算完成不算还账。
workbench-ui 单例被美化线占用，本线不硬撞界面文件。
16 面界面调用方逐面分类（守卫
tests/observability/test_oldapi_delete_proof6.py 钉死调用点
计数+目录非空防 sparse 假绿）：可迁 5 面已有 owner/正式
替代面在 openapi——accounts/backup/export→owner/backup/export、
accounts/delete-my-data→owner/delete-my-data（每界面 2 处）、
accounts/export/all→owner/export/all、
accounts/recovery/local→owner/recovery/local、
knowledge/query→knowledge/search（须改读 hits[].text，
原读 sources[].content）；界面单负责人迁完此 5 面后入
删除批报 Hughes 一次批。retain 11 面无替代面不入删批：
a2a backup 五面、a2a notifications/ack-all、a2a/settings、
a3m/me/export、a3m/me/usage-policy、auth/idle-lock 两面，
删了等于砍备份/通知/设置/空闲锁能力。
安全批直接删：无。须 Hughes 一次批：仍仅 R7
backup/import 1 op（批前不删）；界面迁完 5 面后追加。
运行时计数未积累（常驻旧树）如实标注。

### 批 R10 未扫目录扩查 + release-lock 锁定副本旧调用（2026-12-29 线5第七批）

认账：证明层非真删非真迁，证明不算完成不算还账。
workbench-ui 单例被美化 b309 占用，界面可迁 5 面不硬撞。
本批扩查此前未扫目录（sdk/plugins/examples/installer/
packaging/go-engine/eap/solutions/skills + frontend/src
非生成，git grep HEAD 全树防 sparse 假绿，守卫
tests/observability/test_oldapi_delete_proof7.py 钉死）：
旧 6 面零调用。真发现：release-lock 锁定副本
scripts/acceptance/local_attack_surface_e2e.py 仍 4 处旧调用
（accounts/recovery/local x3 + accounts/backup/export x1），
scripts 原件已迁 owner 面（owner/recovery/local x3 +
owner/backup/export x1）。锁定副本哈希盖章（policy lock_files），
不得手改；删 export/recovery 两旧面前须随正式包流程
同步锁定副本并重盖章，否则锁定验收副本断链。
FRONTEND-CANON.md 两处旧面为文档提及、load_shed/main 为
服务端定义、生成客户端为登记，均非调用方。
安全批直接删：无。须 Hughes 一次批：仍仅 R7
backup/import 1 op（批前不删）；界面迁完 5 面 +
release-lock 重盖章后追加。运行时计数未积累
（常驻旧树）如实标注。

### 批 R11 release-lock 同步准备全量漂移盘点（2026-12-29 线5第八批）

认账：同步准备/证明层，非真删非真迁非重盖章，证明不算
完成不算还账。workbench-ui 单例被美化线占用，界面可迁
5 面不硬撞。release-lock/FILES.json 共 44 项锁定副本与
源码逐项比对（git show HEAD 全树防 sparse 假绿，守卫
tests/observability/test_oldapi_delete_proof8.py 钉死）：
13 项源码已不存在——packaging/build_console.py、
console_provenance.py（console 退役已删）、installer/
liuhao.iss（已改名 jarvis.iss 映射未跟）、dist/release-gate
下 10 项（仓内无此路径，release-gate 源只剩锁定副本）；
26 项漂移（含 acceptance 锁定副本旧调用 4 处，锁定副本
仍是 LiuHao 时代旧版）；5 项一致。stamp-lock.py 须 Boss
手动 --approve 且缺源码即拒绝，现 13 项缺失即重盖章
前置未满足：须先修 FILES 映射（改名/退役/dist 源去向
逐项裁定）再由 Boss 重盖章，本线不代盖、不手改锁定副本。
安全批直接删：无。须 Hughes 一次批：仍仅 R7
backup/import 1 op（批前不删）；界面迁完 5 面 +
FILES 映射修复 + Boss 重盖章后追加 export/recovery 等。
运行时计数未积累（常驻旧树）如实标注。

### 批 R12 FILES 映射修复准备逐项定性（2026-12-29 线5第九批）

认账：映射修复准备/证明层，非真删非真迁非重盖章，证明
不算完成不算还账。workbench-ui 单例美化线占用，界面可迁
5 面不硬撞。proof8 的 13 项缺失源码逐项定性（守卫
tests/observability/test_oldapi_delete_proof9.py 钉死，
git show HEAD 全树防 sparse 假绿）：改名可修 1 项
installer/liuhao.iss -> installer/jarvis.iss（新源在位）；
退役应删条目 2 项 packaging/build_console.py、
console_provenance.py（console 退役源码已删）；无源只剩
锁定副本 10 项 dist/release-gate 下（锁定副本都在，删条目
等于放弃保护）。后两类处置——删 FILES 条目、恢复源码或
改自引用——须 Boss 裁定；改名项 source/target 同步亦随
重盖章一次做。本线不代盖、不手改锁定副本、不擅删条目。
安全批直接删：无。须 Hughes 一次批：仍仅 R7
backup/import 1 op（批前不删）；界面迁完 5 面 + FILES
映射裁定修复 + Boss 重盖章后追加 export/recovery 等。
运行时计数未积累（常驻旧树）如实标注。

### 批 R13 release-lock 26 项漂移逐项分类（2026-12-29 线5第十批）

认账：漂移分类/证明层，非真删非真迁非重盖章，证明不算
完成不算还账。workbench-ui 单例美化 b311 占用，界面可迁
5 面不硬撞。26 项漂移逐项分类（守卫
tests/observability/test_oldapi_delete_proof10.py 钉死，
git show HEAD 全树防 sparse 假绿）：锁定副本含 LiuHao
旧品牌 23 项、仅内容漂移 3 项（verify_openapi_contract、
lint_control_claims、env_guard）、含旧 accounts 调用 1 项
（acceptance/local_attack_surface_e2e，删 export/recovery
两旧面前须随重盖章同步锁定副本）。一致 5、缺失 13 不变。
处置须 Boss 裁定后重盖章，本线不代盖、不手改锁定副本。
安全批直接删：无。须 Hughes 一次批：仍仅 R7
backup/import 1 op（批前不删）；界面迁完 5 面 + FILES
裁定修复 + Boss 重盖章后追加 export/recovery 等。
运行时计数未积累（常驻旧树）如实标注。

### 批 R14 32 ops 总对账漏分类 4 面补齐（2026-12-29 线5第十一批）

认账：总对账/证明层非真删非真迁，证明不算完成不算还账。
workbench-ui 单例美化 b311 占用，界面可迁 5 面不硬撞。
真发现：此前分类按路径 26 面，openapi deprecated 实为
32 ops（30 路径），漏分类 4 ops（守卫
tests/observability/test_oldapi_delete_proof11.py 对账钉死，
git grep HEAD 全树防 sparse 假绿）：DELETE 与 ack 通知
两面每界面目录各 1 处调用、无 owner 替代，retain；
GET accounts/{principal} 与 {principal}/usage scripts
验收真调用（usage 25 处、模板 4 处）、成员维度不可迁
owner，retain。总对账：零调用 4 + scripts retain 7 +
界面 17 + 漏分类 4 = 32，两两不重叠与全集相等。
安全批直接删：无。须 Hughes 一次批：仍仅 R7
backup/import 1 op（批前不删）；界面迁完 5 面 + FILES
裁定修复 + Boss 重盖章后追加 export/recovery 等。
运行时计数未积累（常驻旧树）如实标注。

### 批 R15 界面可迁 5 面 owner 替代契约等价实证（2026-12-29 线5第十二批）

认账：等价实证/证明层非真删非真迁，证明不算完成不算还账。
workbench-ui 单例美化 b312 占用，界面可迁 5 面不硬撞。
实证（守卫 tests/observability/test_oldapi_delete_proof12.py，
openapi 非空防 sparse 假绿）：5 面旧/替代同为 POST、同请求
schema（BackupExport/DeleteMyData/ExportAll/SearchRequest，
recovery 两面均无 schema）、旧面 deprecated 替代面不
deprecated、schema 引用集全等。例外 knowledge/query→search
响应形状不同：旧 sources[].content、新 hits[].text，
openapi 响应无类型，界面迁须改读不可直换路径。
安全批直接删：无。须 Hughes 一次批：仍仅 R7
backup/import 1 op（批前不删）；界面迁完 5 面 + FILES
裁定修复 + Boss 重盖章后追加 export/recovery 等。
运行时计数未积累（常驻旧树）如实标注。

### 批 R16 界面可迁 5 面 handler 级等价实证（2026-12-29 线5第十三批）

认账：handler 级等价实证/证明层非真删非真迁，证明不算
完成不算还账。workbench-ui 单例美化 b312 占用，界面可迁
5 面不硬撞。proof12 只证 openapi 契约等价；本批 handler
级实证（守卫 tests/observability/test_oldapi_delete_proof13.py，
git show HEAD 全树防 sparse 假绿）：backup/export、
recovery/local、delete-my-data、export/all 4 面同一函数
双挂 owner/accounts 两 router，deprecated 只来自旧 router
前缀，界面迁路径零行为差。例外 knowledge/query 与 search
两独立 handler，响应 sources[].content 与 hits[].text 异，
迁须改读。load_shed 新旧双行在位（export/import 各两行），
删旧面须同步清 load_shed 旧行。安全批直接删：无。须
Hughes 一次批：仍仅 R7 backup/import 1 op（批前不删）；
界面迁完 5 面 + FILES 裁定修复 + Boss 重盖章后追加
export/recovery 等。运行时计数未积累（常驻旧树）如实标注。
盲抽：R7 backup/import 亦同函数双挂 owner/accounts，批删
只摘旧装饰器、owner 面行为不变。

### 批 R17 界面可迁 5 面真迁（2026-12-29 线5第十四批）

认账：真迁层非真删，迁完不算还账。
workbench-ui 单例空档 claim 取得，ui2-workbench 与
ui2-clean 双 index 同步真迁（md5 一致）：backup/export、
delete-my-data（每界面 2 处）、recovery/local、export/all
由 /v1/accounts 改 /v1/owner 同 handler 零行为差；
knowledge/query 改 /v1/knowledge/search，消费端改读
hits[].text（原 sources[].content）。守卫
tests/observability/test_oldapi_delete_proof14.py 先红 3
后绿，界面旧路径零残留。安全批直接删：无。须 Hughes
一次批：R7 backup/import 1 op 加本批迁完 5 面，待 FILES
裁定修复 + Boss 重盖章后一并报批，批前不删旧面。
运行时计数未积累（常驻旧树）如实标注。

### 批 R18 迁完 5 面 + R7 删除批准备（2026-12-29 线5第十五批）

认账：删除批准备/证明层，非真删，证明不算完成不算还账。
删除批共 6 面：backup/export、backup/import（R7）、
delete-my-data、recovery/local、export/all、knowledge/query。
实证（守卫 tests/observability/test_oldapi_delete_proof15.py，
git grep HEAD 全树防 sparse 假绿）：ui2 双 index 界面调用方
6 面零残留；release-lock 旧调用仅 backup/export 1 处 +
recovery/local 3 处（acceptance 锁定副本），其余 4 面为零，
export/recovery 两面批删前须 FILES 裁定修复 + Boss 重盖章
同步锁定副本，不代盖章、不手改锁定副本。其余残留均为
批删同步清理项：openapi.yaml 与生成客户端各 6 处再生、
load_shed 旧行 export/import、api_usage knowledge/query
观察行、main.py 文档串 2 处；FRONTEND-CANON 为历史记录
非调用方。安全批直接删：无。须 Hughes 一次批本 6 面，
批前不删。运行时计数未积累（常驻旧树）如实标注。

### 批 R19 删除批测试调用方盘点（2026-12-29 线5第十六批）

认账：测试调用方盘点/证明层，非真删，证明不算完成不算还账。
删除批 6 面生产调用方目录（scripts/sidecar/sdk/plugins/
examples/installer/packaging/frontend 非生成/ui2 双 index）
git grep HEAD 全树零命中钉死；动态拼接盲抽仅 recovery/reset
等 retain 面，非本批。tests/ 内非 proof 守卫仍有旧面命中
共 62 行（backup/export 15、backup/import 5、delete-my-data 4、
recovery/local 31、export/all 1、knowledge/query 6）：
gateway 行为测试须批删同批迁 owner 同 handler、knowledge
迁 search 改读 hits、adapter dedupe/load_shed/api_usage
断言随删面同步改，否则删面即红测试——此前删除批准备
未盘测试调用方，本批补齐。安全批直接删：无。须 Hughes
一次批 6 面，export/recovery 待 FILES 裁定 + Boss 重盖章，
批前不删、不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R20 tests 旧面 62 行真迁（2026-12-29 线5第十七批）

认账：真迁层非真删，证明不算完成不算还账。
第十六批盘点 tests/ 非 proof 守卫旧 6 面 62 行本批真迁：
gateway 行为测试直调 owner 同 handler（backup/export、
backup/import、recovery/local，审计 endpoint 配套改
/v1/owner/recovery/local）；knowledge 迁 search 改读
hits[].text 且无 mock answer；adapter dedupe/pages35/
owner6/core-migration 断言同步 owner 面；load_shed 示例
迁 owner（参数表保例数）；api_usage candidate 观察改
retain 面 a2a/settings、search 不计数不 deprecated。
守卫 tests/observability/test_oldapi_delete_proof17.py
先红后绿，非 proof tests 旧 6 面零残留防 sparse 假绿；
不删测试不降断言。安全批直接删：无。须 Hughes 一次批
6 面，export/recovery 待 FILES 裁定 + Boss 重盖章，
批前不删、不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R21 现行文档旧 6 面真迁（2026-12-29 线5第十八批）

认账：真迁层非真删，证明不算完成不算还账。
全树旧 6 面残留分类：生产/界面/非 proof tests 已零（R17/R20）；
现行文档 account-ui-ia、account-hierarchy、capability-map、
MEMORY-LAYERS 仍指 accounts 旧面，本批真迁 owner 同 handler 面；
knowledge_api 参考删已弃用 query 行，检索只列 search
（改读 hits[].text 口径不变）。守卫
tests/observability/test_oldapi_delete_proof18.py 先红 3 后绿，
现行文档旧 6 面零残留、防 sparse 空转（文档存在且非空断言）。
其余残留为批删同步项：历史/归档文档、release-lock 锁定副本
4 处、openapi.yaml 与生成客户端再生、load_shed 旧行、
api_usage 观察行、main.py 文档串——不手改生成物、不代盖章。
安全批直接删：无。须 Hughes 一次批 6 面，export/recovery
待 FILES 裁定 + Boss 重盖章，批前不删。运行时计数未积累
（常驻旧树）如实标注。

### 批 R22 main.py 文档串真迁 + 批删同步项盘点钉死（2026-12-29 线5第十九批）

认账：真迁层（文档串/注释）+ 同步项盘点证明层，非真删，
证明不算完成不算还账。main.py 2 处旧面指引（backup/export
文档串、delete-my-data 注释）真迁 owner 同 handler 面，
生产代码旧 6 面残留只剩批删同步项并精确钉死只许降
（守卫 tests/observability/test_oldapi_delete_proof19.py，
git show HEAD 全树防 sparse 假绿）：openapi.yaml 6 行、
frontend 生成客户端 6 行（批删再生）、load_shed 旧行 2
（export/import，批删同步清）、api_usage 观察行 2（含注释，
批删同步清）、release-lock 锁定副本 4 处（export 1 +
recovery 3，待 FILES 裁定 + Boss 重盖章同步，不手改不代
盖章）。安全批直接删：无。须 Hughes 一次批 6 面，批前不删。
运行时计数未积累（常驻旧树）如实标注。

### 批 R23 回潮真清 + 6 面删除彩排（2026-12-29 线5第二十批）

认账：真清层 + 彩排证明层，非真删，证明不算完成不算还账。
真发现：proof17 基线已红——ci50 在 tests/test_fe30_adapter_dedupe.py
注释回潮旧 delete-my-data 路径字面量，本批真清（改述旧面，
计数断言不动）；proof6 界面计数仍钉迁移前数值（R17 真迁后
过期），本批配套更新迁完 5 面调用点归零、retain 11 面不变，
不删测试不降断言。删除彩排（隔离树真删后还原，批前不删）：
摘 5 处旧装饰器（owner_data backup/export、backup/import、
recovery/local，account_erasure delete-my-data，
data_portability export/all）+ 删 knowledge/query handler
50 行 + load_shed 旧行 2 + api_usage query 前缀 5 行，
共 6 文件 62 行删除，owner/search 正式面全在位（盲抽
account_erasure owner 面 1、旧面 0）。彩排守卫 proof15/16/18/19
+ load_shed + api_usage 共 65 passed 1 failed
（--noconftest 标注）：唯一红为 openapi.yaml 未重生时
deprecated query 与已撤观察前缀不一致，实证批删必须同批
重生 openapi.yaml + 生成客户端，否则契约守卫红。彩排后
git checkout 还原，旧 6 面仍在位。安全批直接删：无。须
Hughes 一次批 6 面，export/recovery 待 FILES 裁定 + Boss
重盖章，批前不删、不代盖章。运行时计数未积累（常驻旧树）
如实标注。

### 批 R24 删除彩排第二幕 + 生成客户端重生阻塞真发现（2026-12-29 线5第二十一批）

认账：彩排证明层非真删，证明不算完成不算还账。
彩排第二幕（隔离树真删后还原，批前不删）：同 R23 清单真删
旧 6 面（6 文件 58 行）+ 同批重生 openapi.yaml
（scripts/verify_openapi_contract.py --write，965 路径，
恰删旧 6 路径零新增，正式 6 面全在位）；proof20 彩排唯一红
（openapi 未重生）已闭——同组守卫 proof15/16/18/19 +
load_shed + api_usage 共 66 passed（--noconftest 标注，
R23 为 65 passed 1 failed）。彩排后 git checkout 还原，
旧 6 面仍在位。真发现：生成客户端同批重生当前做不到——
scripts/generate_api_client.py 对 HEAD openapi.yaml 即
fail-closed（与旧 6 面无关的 5 条路径被 schema_value 路径
判定 secret 形状误拒：cross-device employee-bindings、
ops/token-efficiency ranking/weekly、
policy/host-command-confirmation、
voice/voiceprint/model/download），守卫
tests/observability/test_oldapi_delete_proof21.py 钉死只许降；
批删执行前须先修判定/生成器再重生 api-client.ts，
不手改生成物。安全批直接删：无。须 Hughes 一次批 6 面，
export/recovery 待 FILES 裁定 + Boss 重盖章，批前不删、
不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R25 生成客户端判定修复 + 真重生（2026-12-29 线5第二十二批）

认账：判定层真修非真删，证明不算完成不算还账。
根因实测：R24 的 5 条阻塞路径本身已过（ci50 收窄）；现阻塞为
7 条路径的 FastAPI 生成式 operationId（长 snake_case）被
labelled-secret 权威误判 secret 形状，generate_api_client.py
对 HEAD openapi.yaml fail-closed。修法只动 schema_value 的
operationId 面：纯生成式 snake id（段全字母或 v1/a2a 类、
段长有界、无 secret 前缀段/标签段对）且 redaction 与
distill 双判不拒时放行；sk_live_/ghp_/magic_link_<长尾>/
password_<值> 等真 secret 形状照拒，不降安全判定。
真重生 api-client.ts：API_OPERATION_COUNT 1134→1136，
补回 ops/lock clear-password/set-password 两路径，其余为
方法排序确定性 diff；旧 6 面仍在位（批前不删）。
安全批直接删：无。须 Hughes 一次批 6 面，export/recovery
待 FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
运行时计数未积累（常驻旧树）如实标注。

### 批 R26 删除彩排第三幕双重生 + egress 登记表真修（2026-12-29 线5第二十三批）

认账：彩排证明层 + 登记表真修，非真删，证明不算完成不算还账。
彩排第三幕（隔离树真删后还原，批前不删）：同 R23 清单真删
旧 6 面（6 文件 62 行）+ 同批双重生——openapi.yaml
（verify_openapi_contract.py --write，恰删旧 6 路径零新增，
正式 6 面全在位）+ 生成客户端 api-client.ts
（generate_api_client.py，API_OPERATION_COUNT 1136→1130
恰减 6，旧 6 面零残留）；同组守卫 proof15/16/18/19 +
load_shed + api_usage 共 66 passed（--noconftest 标注）。
盲抽 seed20261229 正式面 knowledge/search 双生成物在位。
彩排后 git checkout 还原，旧 6 面仍在位。
真发现+真修：ci46 egress wording guard 后登记表两条
（api.brevo.com fields「API Key」、api.twilio.com fields
「Account SID/Token」）被 registry_value sole authority 拒，
egress_registry 导入即 ValueError、gateway app 建不起来、
openapi 重生 fail-closed；改述为「API 密钥」「账号标识/令牌」
不降判定，全表 104 条可导入，守卫 proof23 钉死。
安全批直接删：无。须 Hughes 一次批 6 面，export/recovery
待 FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
运行时计数未积累（常驻旧树）如实标注。

### 批 R27 candidate 迁完 6 面观察 epoch 真接线（2026-12-29 线5第二十四批）

认账：运行时观察 epoch 真接线层，非真删，证明不算完成
不算还账。真发现：candidate196 零调用清单按全时 called
计算，旧 6 面调用方已全迁（界面 R17/测试 R20），迁移前
预期流量若曾落账将永久污染零调用清单、删除门永远归不了
零；legacy 面已有 SURFACE_EPOCHS 先例，candidate 面缺同
口径。本批 src/observability/api_usage.py 登记
CANDIDATE_OP_EPOCHS（迁完 6 面，epoch 2026-12-29 13:11
America/Tijuana）：zero_call 只计 epoch 后调用，epoch 前
调用单列 pre_epoch_called_ops 不隐藏，epoch 后调用照常
使零调用不成立，retain 面无 epoch 不受影响；账本不可读
时两清单同清空 fail-closed。守卫
tests/observability/test_oldapi_delete_proof24.py 先红 4
后绿。安全批直接删：无。须 Hughes 一次批 6 面，
export/recovery 待 FILES 裁定 + Boss 重盖章，批前不删、
不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R28 candidate196 观察门真接线（2026-12-29 线5第二十五批接续）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：candidate196 snapshot 此前无
observation_gate，dropped>0 时 zero_call_ops 照样列旧面，
与 api_usage 模块 docstring fail-closed 口径（账本损坏/
有 dropped/登记不全时零调用清单清空）不符；legacy 面有
gate、候选面没有，批删证据可被误读为零调用成立。本批
src/observability/api_usage.py 给候选面补同口径
observation_gate：账本不可读/观察未启动/dropped 丢写/
pending 待写未落盘/无登记 ops 任一成立，gate 无效且
zero_call_ops 与 pre_epoch_called_ops 同清空不冒充；
干净时 gate 有效、零调用清单照常。守卫
tests/observability/test_oldapi_delete_proof25.py 先红 4
后绿。安全批直接删：无。须 Hughes 一次批 6 面，
export/recovery 待 FILES 裁定 + Boss 重盖章，批前不删、
不代盖章。运行时计数未积累（常驻旧树）如实标注。
配套真修：proof19 同步项上限 api_usage 2 行已过期——R27
epoch 登记 6 行 + knowledge/query 前缀/注释 2 行共 8 行
均为批删同步撤的观察登记行，proof24 漏配套更新致守卫
在 HEAD 已红，本批上限改 8 并注明批删后降 0，不删测试
不降断言口径。

### 批 R29 删除门登记完整性 + legacy 零调用 fail-closed（2026-12-29 线5第二十六批）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：candidate196 gate 只查登记非空——迁完
epoch 6 面缺席（如 lazy 路由未补齐 registered_ops 只枚举
到子集）gate 照样有效、零调用清单照列，与模块 docstring
「登记不全时 gate 无效、零调用清单清空」不符；legacy 面
gate 无 pending_writes 口径，legacy_zero_call_ops 只在账本
不可读时清空，dropped>0 时 gate 已无效零调用清单却照列。
本批 src/observability/api_usage.py：候选面 epoch 6 面须全
在登记内否则 registered_ops_incomplete 且 zero_call_ops 与
pre_epoch_called_ops 同清空；legacy gate 补 pending_writes，
legacy 零调用清单在账本不可读/观察未启动/丢写/待写时清空
（calls_observed 不清其它面，调用面本身已排除）。配套更新
proof24/25 与 api_usage 观察守卫登记 epoch 6 面，不删测试
不降断言。守卫 tests/observability/test_oldapi_delete_proof26.py
先红 4 后绿。安全批直接删：无。须 Hughes 一次批 6 面，
export/recovery 待 FILES 裁定 + Boss 重盖章，批前不删、
不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R30 删除门登记分组核验（2026-12-29 线5第二十七批）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：snapshot 登记表不验分组——正式面
/v1/owner/*、/v1/knowledge/search 与 legacy 面混入
candidate_ops 时 gate 照样有效、zero_call_ops 照列正式面；
candidate 面混入 legacy_ops 时 legacy_zero_call_ops 同样
照列。生产调用方 registered_ops 虽已分类，但 gate 是删除
证据权威，不得信任调用方分组。本批
src/observability/api_usage.py：登记表按 classify_template
分组过滤，混入异组面 registered_ops_extraneous 使
candidate/legacy gate 无效且零调用/pre_epoch 清单清空，
registered_ops 只计本组真登记面。守卫
tests/observability/test_oldapi_delete_proof27.py 先红 3
后绿。安全批直接删：无。须 Hughes 一次批 6 面，
export/recovery 待 FILES 裁定 + Boss 重盖章，批前不删、
不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R31 删除门登记条目验形（2026-12-29 线5第二十八批）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：snapshot 登记表垃圾条目被 ops_or_empty
静默吞掉——candidate_ops 混入带 query 原始路径/坏方法/
None/短元组时 gate 照样有效、zero_call_ops 照列 6 面；
legacy_ops 同样照列。枚举坏掉的登记表与异组混入同为
证据污染，不得读成零调用成立。本批
src/observability/api_usage.py：登记条目逐条按
api_usage_value 形状口径验形，垃圾条目
registered_ops_malformed 使 candidate/legacy gate 无效且
零调用/pre_epoch 清单清空；重复/影子拼写仍去重不误杀，
干净登记照常有效。守卫
tests/observability/test_oldapi_delete_proof28.py 先红 3
后绿。安全批直接删：无。须 Hughes 一次批 6 面，
export/recovery 待 FILES 裁定 + Boss 重盖章，批前不删、
不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R32 删除门 dropped 跨重启保留（2026-12-29 线5第二十九批）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：dropped 丢写计数只在内存，网关重启后
新 store dropped 归零，candidate/legacy gate 重新有效、
零调用清单照列 6 面，丢掉的那次调用永久消失，与模块
口径「重启不归零，零调用证据跨重启成立」不符。本批
src/observability/api_usage.py：首次丢写落账本 meta
dropped_writes（落盘成功后后续丢写只记内存，不在队列满
时反复 commit 拖事件循环；落盘失败下次丢写重试），重启
_connect 读回 dropped 下限，gate 仍无效且零调用/
pre_epoch/legacy 清单清空；持久值形态坏掉 fail-closed
账本不可读；无丢写干净重启照常有效。守卫
tests/observability/test_oldapi_delete_proof29.py 先红 4
后绿。安全批直接删：无。须 Hughes 一次批 6 面，
export/recovery 待 FILES 裁定 + Boss 重盖章，批前不删、
不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R33 删除门 dropped 恢复补落（2026-12-29 线5第三十批）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：R32 只在 _note_dropped 当下尝试落盘，
账本当时不可建（目录被占/盘未就绪）落盘失败后，账本恢复、
start 成功也不补落；再重启 dropped 归零，candidate/legacy
gate 重新有效、零调用清单照列 6 面，丢写证据被洗白。
本批 src/observability/api_usage.py：_connect 成功后内存
dropped 高于账本持久值即补落 meta dropped_writes，补落
失败 fail-closed 不缓存连接；重启读回 gate 仍无效且零调用/
pre_epoch/legacy 清单清空，干净重启照常有效。守卫
tests/observability/test_oldapi_delete_proof30.py 先红 1
后绿 4。安全批直接删：无。须 Hughes 一次批 6 面，
export/recovery 待 FILES 裁定 + Boss 重盖章，批前不删、
不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R34 删除门账本文件身份核验（2026-12-29 线5第三十一批）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：账本连接缓存后文件被删/被换成空文件/
被换成另一份账本，snapshot 仍读缓存连接旧 inode，
candidate/legacy gate 照样有效、零调用清单照列 6 面，
磁盘证据已不存在/已不是同一份却读成零调用成立。
本批 src/observability/api_usage.py：建连捕获账本文件
身份 (st_dev, st_ino)，缓存连接每次使用前及 snapshot
读后核验文件仍是同一份，缺失/被换 fail-closed，gate
无效且零调用/pre_epoch/legacy 清单清空；干净同文件
重启照常有效。守卫
tests/observability/test_oldapi_delete_proof31.py 先红 3
后绿 4。安全批直接删：无。须 Hughes 一次批 6 面，
export/recovery 待 FILES 裁定 + Boss 重盖章，批前不删、
不代盖章。运行时计数未积累（常驻旧树）如实标注。

### 批 R35 删除门账本指纹核验（2026-12-29 线5第三十二批）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：R34 只验账本文件身份 (dev, ino)，同一
inode 原地外部改写——删计数行、回拨 observation_started_at
——snapshot 照样 gate 有效、零调用照列 6 面、观察天数虚增，
证据同文件改写洗白。本批 src/observability/api_usage.py：
指纹扩为 (dev, ino, size, mtime_ns)，自家每次 commit 后
锁内刷新，缓存连接使用前及 snapshot 读后核验，外部改写
fail-closed gate 无效清单清空；自家写后与干净重启照常有效。
proof24 历史流量模拟改重启读账本，断言不降。守卫
tests/observability/test_oldapi_delete_proof32.py 先红 3
后绿 4，邻居 proof19-24+32 共 27 passed、proof24-31+
api_usage 观察首跑 48 passed 1 红（proof24 外部插入，
已改重启）均 --noconftest 标注，盲抽 seed20261229 随机
keep/删行/回拨/meta/自家写 20 次全对，ruff F,E9 净。
安全批直接删：无。须 Hughes 一次批 6 面，export/recovery
待 FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
运行时计数未积累（常驻旧树）如实标注；mtime 同粒度内
外部改写且 size 不变仍可能漏检，如实标注。

### 批 R36 删除门账本内容哈希核验（2026-12-29 线5第三十三批）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：R35 指纹 (dev, ino, size, mtime_ns)
同 size 同 mtime_ns 等长外部改写漏检——探针实证外部把
observation_started_at 等长回拨 90 天并恢复 mtime_ns，
snapshot 照样 gate 有效、零调用照列 6 面、观察天数虚增。
本批 src/observability/api_usage.py：指纹扩 sha256 内容
哈希，自家每次 commit 后锁内刷新，缓存连接使用前及
snapshot 读后核验，外部改写 fail-closed gate 无效清单
清空；自家写后与干净重启照常有效。守卫
tests/observability/test_oldapi_delete_proof33.py 先红 3
后绿 4，邻居 proof24-33+api_usage 观察 57 passed
（--noconftest 标注），盲抽 seed20261229 随机
keep/回拨/删行/改计数/自家写 20 次全对，ruff F,E9 净。
安全批直接删：无。须 Hughes 一次批 6 面，export/recovery
待 FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
运行时计数未积累（常驻旧树）如实标注；commit 与哈希
捕获之间外部并发改写仍可能被捕获为自家指纹，如实标注。

### 批 R37 删除门账本 WAL 侧车核验（2026-12-29 线5第三十四批）

认账：删除门证据完整性真接线层，非真删，证明不算完成
不算还账。真发现：R36 内容哈希只核主文件——探针实证外部
切 WAL 在 -wal 覆盖层回拨 observation_started_at 90 天、
恢复主文件字节与 mtime_ns，主文件指纹全同而 snapshot 读到
覆盖层 gate 有效、零调用照列 6 面、观察天数虚增 90 天。
本批 src/observability/api_usage.py：本店 DELETE journal
模式永不合法产生 -wal/-shm，指纹捕获与核验见侧车即
fail-closed gate 无效清单清空，写路径不采纳覆盖层；自家
写后与干净重启照常有效。守卫
tests/observability/test_oldapi_delete_proof34.py 先红 3
后绿 4，邻居 proof24-34+api_usage 观察 61 passed
（--noconftest 标注），盲抽 seed20261229 随机侧车/干净
20 次全对，ruff F,E9 净。
安全批直接删：无。须 Hughes 一次批 6 面，export/recovery
待 FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
运行时计数未积累（常驻旧树）如实标注；重启首连 WAL 迁移
checkpoint 与 -journal 崩溃恢复面不在本批，commit 与捕获
之间外部并发改写仍可能被捕获，如实标注。

### 批 R38 旧6面真删（2026-12-29 线5第三十六批，Hughes批）

认账：真删层，半成品标欠账——未推公开、CI终态未验，
不算还账。Hughes 2026-12-29 批「1删了」：backup/export、
backup/import、delete-my-data、recovery/local、export/all
旧 accounts 装饰器真删（owner 正式面保留），knowledge/query
handler 真删（knowledge/search 保留），load_shed 旧前缀与
api_usage 观察行/epoch 登记同步撤。openapi.yaml 再生恰删
6 路径（965 paths），api-client 再生 COUNT 1136->1130 恰减6。
守卫 tests/observability/test_oldapi_delete_proof36.py 先红3。
发布锁44项 Hughes 批2处理法（改名/退役3更新清单、锁副本
10归档留底不删、26按现行代码重盖章清旧品牌，Boss批准已给）
下一批做，未做前 export/recovery 锁副本旧调用仍在，如实标注。

### 批 R39 发布锁44项真修重盖章（2026-12-29 线5，Hughes批2）

认账：真修真盖章层，半成品标欠账——合本地未推公开、
CI终态未验，不算还账。Hughes批2处理法落地：44项改名
退役3更新清单（liuhao.iss->jarvis.iss，build_console/
console_provenance退役删条目及锁定副本），只有锁副本10
归档留底不删（source自引用release-lock锁定副本），26漂移
按现行代码重盖章清旧品牌，Boss批准已给，stamp-lock
--approve真跑PASS seq=3 changed=30，清单42项。守卫
tests/observability/test_release_lock44_guard.py先红3后绿，
proof8/9/10配套改批后断言不弱化。未验CI终态/全量
conftest/Windows真机/Hughes目检/公开同步。

## proof37 (2026-12-29): formal auth ops un-deprecated
Router-level deprecated on auth/device_sessions falsely marked formal
local-session/me/logout/device as deletion candidates. Removed;
only retain refresh/lock/unlock/idle-lock stay deprecated.
Deprecated ops 26 -> 22. openapi regen exactly -4 lines;
client regen also picks up real-jobs catalog/run (1130 -> 1132).
Half-finished: local merge only, not pushed, CI unverified.
