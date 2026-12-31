# 两套任务合一方案（2026-12-23）

Hughes 2026-12-21 已批准原则：任务合一先行，DB 迁移随遗留清理后窗口。
本文件是方案定版：现状实盘、分期、每期门、删旧条件。执行按期派单，
不双写、不假删；破坏性数据迁移单独报 Hughes。

## 现状实盘（integration fc32644c8，2026-12-23 核）

唯一权威已定：src/gateway/task_ledger.py 的 TASK_LEDGER_AUTHORITY 登记
八账，task_ledger（jarvis_tasks.db）为唯一任务账，七态状态机，
工作台查询走 /v1/tasks。2026-12-21 合一第一步已合并（8f00f55a）：
空间墙、团队、例程三视图增改删同步台账，旧编号作 task_id 保留，
POST /v1/tasks 统一创建（owner 服务端真值、Space 成员门、伪造 Space 404），
E2E 3 项 + B-08 守卫 5 项过（tests/gateway/test_task_unify_20261221.py、
test_task_authority_b08.py）。

残留重叠（投影/执行域，非第二权威，但仍是多账）：
1. goals_json：goal 执行真源，sync_goal 投影进台账。执行态与任务态双存。
2. ai_team_store（jarvis_team.db）与 team_store（team_tasks.db）：两套团队
   任务存储并存，均同步台账 source=team。这是当前最实的两套任务重叠。
3. space_task_wall：company_space.db 任务墙记录 + 台账投影双存。
4. legacy_space_tasks：spaces.db 只读（409 拒写），存量未迁完。
5. task_drafts：外部渠道草稿，确认后转小队任务（任务前置，可保留为草稿域）。
6. task_queue：调度队列，非任务账，保留但须与台账状态对账。

## 合一目标

任务实体、状态、归属（Space/员工）、成果只在台账一份；
执行域（goal 运行、dispatcher、调度）只持有执行句柄与运行记录，
以 task_id 引用台账，不再自存任务实体副本；视图（空间墙、团队页）
只读台账或写台账，不落第二份任务记录。

## 分期与门

第一期（已完成 2026-12-21）：三视图同步台账 + 统一创建入口 + 隔离负测。
门已过：E2E 3 项、B-08 守卫 5 项。

第二期 团队双存储合一（ai_team_store 与 team_store 二选一）：
- 先盘点两库调用面与数据量，选留存者（调用面大、与 dispatcher 同域者留），
  另一套写面先停（只读），存量按旧编号迁入留存者并同步台账，逐行对账。
- 门：迁移对账零差（行数、状态分布、Space 归属）；团队派活/推进/成果
  E2E 全过；跨 Space 负测（非成员 404、不串 Space）；观察窗零调用后
  删被淘汰存储的写代码与表（删表属破坏性数据动作，执行前报 Hughes）。
- 回滚：迁移前整库备份 + 迁移脚本幂等可重跑；失败不删源。

第三期 空间墙去双存：
- 任务墙读写改走台账（kind=space_task 记录只作迁移源），墙视图按
  space_id 查台账；存量墙记录迁入台账（旧编号保留，已同步者去重）。
- 门：墙增改删与台账一致 E2E；存量对账零差；company_space.db 任务
  记录观察窗零写入后删写路径（记录本体保留至 DB 迁移窗口）。

第四期 goal 执行态收口：
- goal 运行记录只留执行句柄（run_id、进度、日志指针），任务状态以
  台账七态为准，sync_goal 由投影改状态回写（单向、幂等、冲突台账胜）。
- 门：goal 建/跑/完成/失败四态与台账一致；重启恢复后状态不回退；
  审批门负测不变（敏感动作仍先审批）。

第五期 legacy 只读清零 + 草稿/队列对账：
- legacy_space_tasks 存量迁入台账后删只读面（409 面与读面一起删，
  删前观察窗零调用 + Hughes 批准删数据面）。
- task_drafts 确认转任务改直建台账任务（不再经小队任务中转）；
  task_queue 每条调度记录带 task_id，终态与台账对账，孤儿记录报警不静默。

第六期 DB 迁移窗口（遗留清理后，单独报 Hughes）：
- 上述各库空表/旧文件本体清除、备份名单改认台账库、安装验收面同步。
- 门：正式包构建 + Windows 真机验收 + 备份恢复演练全过才删本体。

## 不变边界

- Space 隔离全程 fail-closed：非成员中性 404，跨 Space 不可见。
- 审批、预算、权限权威不随任务合一移动；对外发送/发布仍先审批。
- 旧编号永久可查（task_id 保留），不重编号。
- 每期独立派单、独立日志、CAS 合并；界面改动走单一负责人排队。
- 未过门的期不报完成；观察窗未归零不删旧。

## 剩余待 Hughes（batched，不阻塞第二期盘点）

- 第二期删被淘汰团队库表、第五期删 legacy 数据面、第六期删旧文件本体：
  均为破坏性数据动作，执行前逐项报批（方案已批，删数据单独批）。

## 残留盘点（2026-12-24，integration b120aafa0 实盘）

只读对账入口：`src/gateway/task_unify_residual.py::residual_report`
（五节 + alarms + structural_gaps；mode=ro，缺失不建库）。
1. 空间墙仍双存：写先落 company_space.db space_records(kind=space_task)
   JSON（spaces/adapter.py add/update/delete_task），网关再
   sync_view_task 同步台账 source=space_wall（失败只记日志）；
   墙读面仍读 space_records，GET 空间时全量幂等补同步。删空间不删
   台账 space_wall 行（孤儿来源，对账报警）。第三期未动。
2. goal 仍双存且冲突 goal 胜：jarvis_goals.json 存全实体（state/
   tasks/artifacts/owner/space），sync_goal 全量覆盖台账，仅
   human_hold 与无 priority 时台账保留。第四期「冲突台账胜」未动。
3. legacy：spaces.db 写面已无生产调用（adapter 恒只读、未回填
   409 legacy_space_read_only），首次触达自动 migrate_legacy_spaces
   回填权威 Space+legacy_space_map；但 src/spaces/store.py 写语句
   本体仍在，legacy 读面仍在，无调用观察计数。第五期删面未动。
4. 草稿确认仍经小队中转：POST /v1/connections/gmail/drafts/{id}/
   confirm -> TeamStore.create_task（team_tasks.db），再由团队视图
   同步台账；task_drafts 无 task_id 引用列，confirmed 无法对账；
   WhatsApp 草稿只有列表面、无确认面。第五期直建台账未动。
5. 队列：local_jobs 无 task_id 列（只有 space_id/priority，引用靠
   payload 的 task_id/goal_id/routine_id）；routine_runs 以 run_id
   作台账 task_id 同步（source=routine）但表内无 task_id 列；
   终态对账/孤儿报警此前不存在，现由 residual_report 覆盖
   （payload 引用孤儿、routine run 缺失/孤儿/状态不一致）。

待 Hughes 批（破坏性，未执行）：第三期删 space_records 任务墙写
路径与存量记录、第四期 goals_json 降执行句柄（数据面收缩）、
第五期删 legacy 只读面+spaces.db 本体与 store.py 写本体、草稿
确认改直建台账（行为变更+存量 confirmed 处置）、local_jobs 加
task_id 列（schema 迁移）、第六期旧文件本体清除。

## 残留 B 片复核（2026-12-25，integration 2745c883b 实盘）

3. legacy 新证据：/v1/spaces HTTP 观察计数此前已有（api_usage
   B-01 登记面），但分不清权威视图与 legacy 视图，不能作删
   只读面的零调用证据。现加专属计数：ConvergedSpaces 真正吐
   legacy 列表/详情、legacy id 别名解析、未回填写拒绝时经
   record_legacy_space_read 落 api_usage.db
   legacy_space_read_counts（四类、首末次、观察起点单列；
   只计数不改行为，observer 失败 fail-open 计 dropped；
   migrate_legacy_spaces 回填读不计——那是迁移不是用户读面）。
   snapshot 暴露 legacy_space_reads；residual_report 经
   observation_db 只读该证据，未给路径如实报无证据不伪造零。
   写面复核：生产调用方只有 gateway/spaces.py 经 adapter，
   SpaceStore 写方法仅测试直构使用；store.py 写本体仍在。
   删面门（待批）：观察窗内四类计数零 + residual unmapped 零
   + dropped 零 + Hughes 批。回滚：删面提交可整 revert；
   spaces.db 本体删除前整库备份（0600）+ legacy_space_map
   保留，恢复即还原文件并 revert 删面提交，权威数据不依赖
   legacy 库（回填已落 company_space.db）。
4. 草稿新证据与真缺陷（已修，非破坏性）：重复确认此前重复建
   小队任务（已 confirmed 再确认仍回 confirmed、调用方照建）；
   并发 confirm/dismiss 无 CAS；建任务失败卡死 confirmed 无
   任务不可重试；WhatsApp 草稿无确认面且可借 Gmail 面误确认。
   现：_transition 原子 CAS + _transitioned 只有赢家建任务，
   建失败 revert_confirm 回 draft，Gmail/WhatsApp 共用
   _confirm_draft（来源不符中性 404），补 WhatsApp
   confirm/dismiss 面。仍经小队中转、无 task_id 列不变。
   直建台账+加列门（待批）：task_drafts 加 task_id 列迁移
   （存量 confirmed 无引用如实保留 unreconcilable，不靠标题
   猜测回填）、确认改直建台账并同步团队视图语义、存量
   confirmed 处置方案、Hughes 批。回滚：加列为增量迁移
   （旧代码忽略新列），直建切换提交可 revert 回小队中转，
   已直建台账任务保留（旧编号可查不删）。
