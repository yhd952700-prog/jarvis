# 任务统一六项破坏性待批证据包（草案，2026-12-25）

状态：**草案待 Hughes 逐项批准，未批准一项都不执行。**
基线：integration/jarvis-2.0 `2745c883b` 实盘核（file:line 均为该基线）。
上游：`docs/TASK-UNIFY-PLAN-20261223.md` 六期方案与 2026-12-24 残留盘点；
只读对账入口 `src/gateway/task_unify_residual.py::residual_report`
（五节 + alarms + structural_gaps，SQLite mode=ro，缺失不建库）。
本包由 C 片汇总；①②③④ 的深核以 A/B 片同轮报告为准，冲突以新证据为准。

通用前置（每项都适用，不再逐项重复）：
- 执行前对涉及的每个库/文件做整库备份（SQLite 用 backup API 或停写后
  拷贝，备份文件 0600），备份可恢复性先在临时目录演练一遍再动手。
- 先跑 residual_report 存档执行前报告；执行后同参数再跑，两份 diff
  作为对账证据（目标节 alarms 归零或只剩已登记项）。
- 迁移脚本幂等可重跑；失败不删源、不半删；代码与数据分两步：
  先停写/改读并观察，再删本体。
- 回滚 = 停服务 → 还原备份 → 回退代码 commit → residual_report 复核
  回到执行前计数。旧版程序读新数据的安全性逐项注明。
- 验收含：相关 E2E/守卫测试、跨 Space 负测（非成员中性 404）、
  residual_report 目标节 consistent、台账旧编号仍可查。

---

## 残留⑤复核新证据：task_queue / local_jobs（C 片，2026-12-25）

现状（基线实盘）：
- `local_jobs` DDL（src/tasks/local_scheduler.py:236-262）无 task_id
  列；旧库补列机制 `_NEW_COLUMNS`（:292-304）已存在，加列技术上是
  一行登记 + DDL 同步，但属 schema 迁移，仍待批（见待批⑤）。
- **生产入队 payload 没有 task_id/goal_id 写入方**：全部
  `scheduler.enqueue` 调用点 payload 只有 routine_id
  （src/tasks/routines.py:2608-2615）、reminder_id
  （src/tasks/reminders.py:1699-1707 等）或系统键/空
  （src/tasks/system_jobs.py:692-715、intel/scheduling.py:179-184、
  local_handlers.py:1347-1348）。即 residual_report 原「靠 payload
  task_id/goal_id 对账」在生产上覆盖率为零，孤儿检查是空转。
- routine 触发 job 带 routine_id（例程定义 id），台账挂的是
  run_id（routines.py record_run 以 run_id 作 task_id、
  source=routine 同步台账，同步失败只记日志）；触发未跑时无 run，
  本就无法与台账对账——不是缺陷，是结构。
- residual_report **无生产调用方**（src 内仅定义，调用只有测试）：
  观察窗证据目前没人定期产出，删旧门「观察零 + 对账零差」缺
  定期执行者。接线（定时跑 + 报警落审计）是非破坏性的，建议
  随任一项批准时一并做，或单独派单。

本轮非破坏性收口（已做，只读报告补盲区，先红后绿）：
- 坏 payload 原静默当无引用 → `bad_payloads` 计数 +
  `queue_bad_payload` 报警（与墙节 bad_payloads 同口径）。
- 终态对账补上：job completed 而台账 failed/cancelled、或 job
  dead/cancelled 而台账 completed → `queue_terminal_mismatch`。
  活动 job 对终态台账可能是重跑，不猜、不报警。
- job space_id 与台账 space_id 双非空不一致 →
  `queue_space_mismatch`（隔离相关）。
- 未知 job 状态（已知六态 pending/running/retry_wait/completed/
  dead/cancelled 之外）→ `unknown_statuses` + 报警，不静默归类。
- 覆盖率可见：jobs_total / jobs_with_task_ref /
  jobs_without_task_ref / by_job_name / payload_ref_keys
  （task_id/goal_id/routine_id/reminder_id 分键计数；routine_id、
  reminder_id 只计数，绝不拿去对台账报孤儿）。
- payload_task_refs 改唯一引用计数（列引用与 payload 同 id 原
  重复计）。
- 台账文件/表缺失原与台账为空不可区分、全部引用误报孤儿 →
  新增 `ledger_present` + `ledger_missing` 报警，consistent
  必须 ledger_present。
- routine_runs 原二次开库取 source_ids（竞态小窗）→ 单遍收集。
- structural_gaps 的 local_jobs 条更新为上述实盘口径。

未验：生产存量库实盘计数（无生产库样本在本机）、residual_report
正式 pytest harness（sparse worktree 缺 conftest 依赖，直跑
--noconftest 4/4 过，CI 为准）、Windows 真机。

---

## 待批① 第三期：删 space_records 任务墙写路径 + 存量记录

现状证据：
- 墙写先落 company_space.db `space_records(kind='space_task')`
  JSON（src/spaces/adapter.py TASK_KIND :34，add/update/delete_task），
  网关再 `_sync_wall_task_to_ledger` 同步台账 source=space_wall
  （src/gateway/spaces.py:166-196），同步失败只记日志、下次触达
  GET 空间全量幂等补同步（_sync_space_wall :198-200）。
- 删单条墙任务会删台账行（spaces.py:330-352 delete_view_task）；
  **删整个空间不删台账 space_wall 行**（spaces.py:247-256 只调
  adapter.delete_space）——孤儿来源，residual 墙节
  orphan_in_ledger 报警。
- 墙读面仍读 space_records（adapter），台账是投影不是读源。

执行步骤（批准后）：
1. 墙读写改走台账（按 space_id 查 source=space_wall），
   space_records 任务记录降为只读迁移源；观察窗内 residual
   墙节 missing/orphan/mismatch 归零。
2. 删空间时台账 space_wall 行处置定版（随空间删或归档标记，
   二选一写死）并补存量孤儿清理（逐条清单先报后删）。
3. 观察窗零写入后删 adapter 任务墙写路径与存量
   kind='space_task' 记录（记录本体删除即本项破坏性部分）。

备份/回滚：company_space.db + jarvis_tasks.db 整库备份；
回滚还原两库 + 回退代码。删记录后旧版程序墙读面为空——
回滚必须同时回退代码与数据，不可只回一头。
验收：墙增改删与台账一致 E2E、删空间无孤儿、residual 墙节
consistent、跨 Space 负测、旧 item_id 在台账仍可查。
风险：同步失败只记日志的历史欠账（墙有台账无）在改读台账
瞬间变「任务消失」——步骤 1 前必须先全量补同步并对账归零；
存量孤儿清理误删仍在用任务（逐条清单 + 空间存在性复核）。

## 待批② 第四期：goals_json 降执行句柄 + 冲突规则反转

现状证据：
- jarvis_goals.json 存 goal 全实体（state/tasks/artifacts/
  owner/space），`sync_goal`（src/gateway/task_ledger.py:1087 起）
  全量投影覆盖台账；冲突 goal 胜，仅 human_hold（非
  running/completed/cancelled 时保人工态）与无 priority 时
  台账保留。第四期目标「冲突台账胜、JSON 只留执行句柄」未动。
- goals_json 读者多处：bot_patrol、artifacts/index、
  account_backup（备份名单含 jarvis_goals.json :668、恢复合并
  :3324）、ai_management 等——降格要逐读者改读台账/句柄。

执行步骤（批准后）：
1. 先反转冲突规则：sync_goal 改状态回写（单向、幂等、台账胜），
   goal 执行态变更经台账七态校验；观察期 residual goals 节
   mismatch 归零、manual_override 口径复核。
2. 读者逐个迁台账（巡逻/产物/备份/管理面），goals_json 字段
   收缩为 run 句柄（run_id/进度/日志指针），旧字段先停写观察、
   再删字段（数据面收缩即本项破坏性部分）。
3. 备份/恢复面改认台账 + 句柄文件，旧备份包恢复兼容路径保留
   一版并演练。

备份/回滚：jarvis_goals.json + 台账库备份；字段删除前留
全量快照。回滚还原 JSON + 台账 + 代码；新句柄格式被旧版读
会丢执行态——回滚须整套回。
验收：goal 建/跑/完成/失败四态与台账一致、重启恢复状态不
回退、审批门负测不变、residual goals 节 consistent、
旧备份包恢复演练过。
风险：执行中 goal 的状态回写与台账人工操作竞态（human_hold
语义须原样保留）；读者漏迁导致巡逻/产物面读到空字段；
归档 JSONL 与台账独有 goal 的口径（residual 已单列不报警）
在收缩后须有归宿。

## 待批③ 第五期：删 legacy 只读面 + spaces.db 本体 + store.py 写本体

现状证据：
- legacy spaces.db 写面已无生产调用：adapter 恒只读、未回填
  409 legacy_space_read_only（src/gateway/spaces.py:110），
  首次触达 migrate_legacy_spaces 幂等回填权威 Space +
  legacy_space_map（adapter.py:334 起，gateway/spaces.py:82-95）。
- 但 src/spaces/store.py 写语句本体仍在（INSERT/UPDATE/DELETE
  共 10 处 grep 实测），legacy 读面仍在，**无调用观察计数**
  （residual legacy 节 observation_counter_present=False
  如实登记）——删面前「观察窗零调用」尚无证据来源。

执行步骤（批准后；观察计数接线可先行、非破坏性）：
1. 先给 legacy 读面/409 面加只读观察计数（审计事件或计数表），
   观察窗（建议 ≥ 一个完整使用周期）零调用 + residual legacy
   节 unmapped 归零（存量空间全部回填映射）。
2. 删 legacy 只读面与 409 面、store.py 写本体；spaces.db
   文件本体删除/归档（即本项破坏性部分）与备份名单同步。
3. legacy_space_map 保留（旧编号可查）或随⑥一并处置，写死。

备份/回滚：spaces.db + company_space.db 备份；回滚还原文件
+ 代码。删本体后旧版程序首次触达会重建空库并试图回填——
回滚必须带数据。
验收：观察窗零调用证据存档、unmapped=0、删面后空间面 E2E
与跨 Space 负测过、旧 legacy 空间经映射仍可达。
风险：长尾旧客户端/旧数据目录仍在读 legacy 面（无计数时
不可见——所以步骤 1 是硬前置）；未回填空间的 space_tasks
存量随本体删除丢失（unmapped_tasks 必须先归零或逐条迁台账）。

## 待批④ 草稿确认直建台账 + task_drafts 加 task_id 列

现状证据：
- 确认面 POST /v1/connections/gmail/drafts/{draft_id}/confirm
  （src/gateway/connections.py:195-218）：先 store.confirm，
  再 TeamStore.create_task 建小队任务（team_tasks.db），团队
  视图再同步台账；响应 task_id 是小队任务 id。
- task_drafts 表（src/integrations/task_drafts.py:23-34）无
  task_id 引用列，confirmed 草稿与台账任务无法对账
  （residual drafts 节 confirmed_unreconcilable 全量报警）。
- WhatsApp 草稿只有列表面、无确认面（12-24 盘点）。

执行步骤（批准后）：
1. task_drafts 加 task_id 列（schema 迁移，旧行 NULL）；
   确认改直建台账任务（统一创建入口、owner 服务端真值），
   回写 draft.task_id；响应 task_id 改台账 id（行为变更，
   客户端兼容期双写响应字段或版本说明）。
2. 存量 confirmed 草稿处置：能按标题/时间唯一匹配台账
   team 任务的回填 task_id，不能的逐条清单保留
   unreconcilable 登记，不猜匹配。
3. 观察期 residual drafts 节 confirmed_unreconcilable 只剩
   已登记存量；小队中转路径删除。

备份/回滚：task_drafts.db + team_tasks.db + 台账库备份；
加列可逆性：旧版程序忽略新列（SELECT 显式列名处复核），
回滚以还原备份为准。直建后新建任务不在 team_tasks.db——
回滚旧版会看不到这批任务，须数据一并回。
验收：确认→台账任务 E2E（归属/状态/旧编号）、重复确认
幂等（已处理草稿不重复建）、residual drafts 节新 confirmed
全部可对账、权限负测（非本人草稿 404）。
风险：确认与建任务非同一事务的现存窗口（confirm 成功、
create 失败 → 草稿已 confirmed 无任务）直建时须一并修
（先建后标或补偿）；响应 task_id 语义变更影响客户端跳转。

## 待批⑤ local_jobs 加 task_id 列（schema 迁移）

现状证据：见上「残留⑤复核」。要点：DDL 无 task_id 列
（local_scheduler.py:236-262）；补列机制现成
（_NEW_COLUMNS :292-304，旧库 ALTER 补列、失败 fail-closed
:570-595）；生产 payload 无 task_id/goal_id 写入方，
**只加列不接写入方 = 列永远 NULL、对账仍空转**。

执行步骤（批准后）：
1. DDL + _NEW_COLUMNS 加 `task_id TEXT`（可空、无默认伪造），
   索引 (task_id, status) 随新列索引段建（旧库补列后建，
   遵 _SCHEMA_NEW_INDEXES 既有纪律）。
2. enqueue 增加 task_id 参数（服务端调用方传、payload 自报
   不一致拒绝——与现有 space_id 校验同口径 :862-872），
   逐个有任务归属的入队点接线（routine 触发接 run 产生后
   回填或接 routine 对应台账行，口径写死；系统 job 保持 NULL
   并在报告中以 jobs_without_task_ref 区分）。
3. 存量行不回填猜测（payload 无引用可回填）；观察期
   residual queue 节 jobs_with_task_ref 覆盖率与终态/空间
   mismatch 归零后，本项才算收口。

备份/回滚：local_scheduler.db 整库备份；加列本身旧版程序
可读（显式列名查询），回滚以还原备份 + 代码为准；新写入的
task_id 被旧版忽略无害。
验收：旧库升级补列演练（临时真库：旧 schema 库首开补列、
索引建成、排程器可起）、enqueue task_id 校验负测、residual
queue 节 has_task_id_column=True 且新 job 引用可对账、
调度全量相关测试过。
风险：补列失败 fail-closed 会让排程器起不来（既有纪律，
须在临时库先演练目标机旧 schema 形态）；接线漏点导致覆盖率
假象（以 by_job_name × 引用覆盖逐类核，不看总数）；
routine 口径选错（routine_id 当 task_id 写）会制造全量
孤儿报警——步骤 2 口径写死并加守卫测试。

## 待批⑥ 第六期：旧文件本体清除 / 备份名单改认

现状证据：
- 前五期收口后各旧库/文件本体（spaces.db、team 淘汰库、
  space_records 任务记录、goals_json 旧字段等）仍在磁盘与
  备份名单中（如 account_backup.py:668 备份含
  jarvis_goals.json）；方案定版门：正式包构建 + Windows
  真机验收 + 备份恢复演练全过才删本体
  （TASK-UNIFY-PLAN 第六期）。

执行步骤（批准后，且前五期各自收口）：
1. 逐文件清单：本体路径、最后写入时间、residual 对应节
   证据、备份名单引用点、安装验收面引用点；无清单不删。
2. 备份名单改认台账库 + 保留文件，旧备份包恢复兼容演练
   （旧包 → 新版恢复 → 数据可查）过后才删本体。
3. 删本体（即本项破坏性部分）分批：先移入隔离目录观察
   一个周期，再真删；每批 residual 全节复跑。

备份/回滚：删前整目录快照（隔离目录即回滚源，观察期满
真删后回滚靠备份包）；备份恢复演练记录存档。
验收：正式包构建过、Windows 真机验收过、备份恢复演练过、
删后 residual 全节 consistent、安装/升级/卸载面无引用
残留（grep 名单归零或只剩兼容读）。
风险：漏改备份名单导致备份静默缺台账库（恢复才发现）；
旧备份包与新名单不兼容；真机未验先删本体不可逆——
三门缺一不执行。

---

## 建议批准顺序（C 片意见，供 Hughes 裁）

⑤（加列+接线，解锁队列对账证据）与③步骤 1（观察计数，
非破坏性可先行）最先；①④次之（行为面清晰、回滚整套）；
②随后（读者多、竞态面大）；⑥最后且三门齐备才动。
residual_report 定期接线（定时跑 + 报警落审计）建议不等
批准、单独派单先行——没有它，每项的观察窗证据都要靠人工跑。
