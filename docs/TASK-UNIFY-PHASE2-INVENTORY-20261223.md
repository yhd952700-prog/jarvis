# 任务合一第二期盘点：团队双存储（2026-12-23）

基线 integration 73cf64c18 实盘核。方案见 TASK-UNIFY-PLAN-20261223.md
第二期。本文件只盘点与定留存者，不停写、不迁移、不删表（删表执行前
报 Hughes）。

## 两套实盘

### A. ai_team_store — src/ai/team_store.py（jarvis_team.db，28,459B，28 def）
- 表：team_members(role 主键，5 固定角色 manager/researcher/analyst/
  reminder/coder，status/consecutive_failures/escalated)、
  team_tasks(task_id/role/agent_id/title/plan_id/status/step_index/
  step_total/result_text/artifacts_json/sources_json/error/tokens*/
  created/started/ended/correlation_id)、team_messages(队内消息)。
- 状态机：pending→running→done/failed/cancelled；
  awaiting_approval→running/rejected/cancelled；needs_model 终态。
- 语义：贾维斯队员派活执行域（审批挂起、进度步数、连续失败升级、
  成果/来源/令牌记账）。写面唯一执行体 team_service.py（51,664B，
  相对导入 get_team_store）；网关面 ai_management.py 3 处导入，
  路由 /team/members/tasks*（列/详情/取消/批准/拒绝/模型/成果下载 8 路）。
- 台账登记：role=execution，读 /v1/team/members/tasks。注意：任务实体
  同步台账的实际代码在 team_service 侧（source=team_service.dispatch/
  approve_task），非 store 本体。

### B. team_store — src/team/store.py（team_tasks.db，18,448B，22 def）
- 表：team_tasks(task_id/title/status/created_by/created/updated)、
  team_subtasks(kind/title/status/progress/detail/approval_id/run_id)、
  team_events、team_members(member_id/owner/kind/name/agent_id/model_id/
  active)。
- 子任务状态：queued→running→done / needs_decision /
  approved_waiting / failed。
- 语义：小队任务+子任务分解+事件+成员（owner/kind 身份域）。
- 调用面（src 内，明显大于 A）：gateway/team.py（成员/任务/事件/
  advance/market claim 全套路由，dispatcher advance_task 同文件）、
  gateway/a2b.py 3 处、connect_apps/connection_center/connections/
  meetings 各 1 处、workbench/identity_mapping+identity_startup
  （成员身份映射/回填 agent_id)、integrations/task_drafts（草稿确认
  转 TeamStore.create_task)、integrations/test_field（create_task/
  update_task_status)。
- 台账登记：role=execution，gateway/team.py _sync_team_task_to_ledger
  同步 source=team，读 /v1/team/tasks + /v1/tasks。

## 数据量
本机主仓 data/ 下无 jarvis_team.db / team_tasks.db 实盘文件（2026-12-23
查），存量行数无法在本机测——Hughes 机器/常驻实例数据为准，迁移脚本
须先在目标机出只读计数（两库各表行数、状态分布、Space/owner 归属）
再迁，不凭本机零数据报零差。

## 关键判定：两套不等价，不能硬并表
- A 独有：审批挂起态、步数进度、成果/来源/令牌、失败升级、队内消息、
  固定角色队员。B schema 无对应列，硬迁入 B 会丢执行语义。
- B 独有：子任务分解、事件流、owner/kind 成员与身份回填、market
  claim。A 无对应。
- 真重叠只有「任务实体 + 成员」两面，且成员模型不同（固定角色 vs
  owner/kind)。方案原文「二选一」须修正为：任务实体唯一权威已是台账
  （第一期已定），第二期目标是两执行域不再自存任务实体副本——
  执行句柄/运行记录以 task_id 引用台账。

## 留存者裁定（按方案判据：调用面大、与 dispatcher 同域者留）
- 团队任务面留存者：B team_store（src/team/store.py）。调用面大、
  dispatcher（gateway/team.py advance/market）同域、身份映射依赖其
  成员表。A 的任务写面为淘汰面。
- A 不整库淘汰：队员执行记录（审批/进度/成果/升级/消息）是执行域
  运行记录，迁入台账 task_runs/steps 或保留为执行记录表，须等价
  替代先行；固定角色队员与 B 成员表做映射（role→kind)，不双存。
- 执行顺序（下批派单）：① A 任务创建改直建台账任务（source=team，
  旧编号保留）+ 执行记录只留句柄；② /team/members/tasks* 读面改查
  台账+执行记录；③ A 存量按旧编号迁台账逐行对账（行数/状态分布/
  归属零差）；④ 观察窗 A 任务表零写入后停写；⑤ 删 A team_tasks 表
  报 Hughes 批准后执行。team_messages/team_members 去留随①映射定。
- 门不变：迁移对账零差、团队派活/推进/成果 E2E、跨 Space 负测
  （非成员 404、不串 Space)、观察窗归零才删、迁移前整库备份+
  脚本幂等、失败不删源。

## 未验（如实）
目标机存量行数、A 执行记录迁台账 runs/steps 的字段等价性、
Windows 真机。未停写、未迁移、未删任何表。
