# 任务统一残留 A 片复核（2026-12-25）

基线 integration/jarvis-2.0=2745c883b；对照上轮残留合并点 57c18fcb9。
范围：①space_task_wall 双存/删空间台账孤儿 ②goals_json 双存冲突
goal 胜。六项破坏性未批，本片不执行删写路径、不反转冲突规则。

## 自 57c18fcb9 后有无变化（实测）

- `task_unify_residual.py`、`gateway/spaces.py`、`spaces/adapter.py`
  在 57c18fcb9..2745c883b 间零 diff：双存写路径与删空间行为未变。
- `task_ledger.py` 有变（派活/retry、审查闭环、outcome 统一、
  takeover 保留原 space_id 3f129927c、sync_goal space 保留）；
  残留报告此前不查 space_id/title/human_hold（墙面），这些变化
  在对账里不可见——本片补齐（见下）。
- `residual_report` 仍无生产调用方（全树 grep 只有定义与测试）：
  观察证据目前只能靠人工/脚本调用，删旧门尚无自动观察窗数据源。
  这是 ①② 两项共同的前置缺口，建议主线决定挂载点（诊断面/
  巡检脚本），本片不擅自新增生产调用面。

## ① space_task_wall 现状证据

- 写：adapter add/update/delete_task 先落
  `company_space.db:space_records(kind='space_task')` JSON，网关
  `_sync_wall_task_to_ledger` 再 `sync_view_task(source=space_wall)`
  投影台账；同步失败只记日志。读：墙读面读 space_records，
  `GET /v1/spaces/{id}` 全量幂等补同步（读触发写）。
- 删单条：delete_space_task 同步 `delete_view_task` 删台账行。
- 删空间两条路都不删台账行：`DELETE /v1/spaces/{id}`（adapter→
  store.delete_company 删 space_records/memberships 等）与
  `DELETE /v1/companies/{id}`（company_space_api→同一
  delete_company）。台账 space_wall 行成孤儿，仍可在任务中心
  见到已删空间的任务（space_id 指向墓碑）。本片报告新增孤儿
  分类：orphan_space_deleted（空间已删）/orphan_space_alive
  （空间在、墙条目没了=同步删除失败）/unknown（无
  company_spaces 表），处置时可分别处理。
- 冲突口径：墙胜。`sync_view_task` 无 human_hold 守卫、无
  source 冲突守卫（sync_team_execution 有 409 守卫，墙面没有）：
  人工接管（human_hold=1）过的墙任务，下次打开空间全量补同步
  会把状态/负责人覆回墙面值。是否改守卫属行为变更，待主线
  裁定，本片只登记证据并让报告按 manual_override 计数、不误报
  状态漂移（标题/Space 漂移仍报）。
  - 收口（2026-12-25 墙 sync human_hold 守卫片，主线派单裁定）：
    `sync_view_task` 对 source=space_wall 且 human_hold 的行，
    状态/负责人/owner/space/source/completed_at 以台账为准不
    覆回，标题/描述/产物仍同步；非 hold 与其他来源不变；
    hold 解除后下次墙 sync 恢复生效。墙记录本身仍可改，hold
    期间墙面与台账分歧由报告 manual_override 计数。守卫测试
    tests/gateway/test_wall_human_hold_20261225.py（先红后绿）。

## ② goals_json 现状证据

- `jarvis_goals.json` 存全实体（state/tasks/artifacts/owner/
  space），`sync_goal` 全量覆盖台账（goal 胜），例外仅：
  human_hold 且映射态非 running/completed/cancelled 时保留
  台账状态/负责人；无 priority 时保留台账 priority；space
  解析不到时保留既有归属（3f129927c 后）。
- sync_goal 以 entry.goal_id 落账、无 goal_id 直接跳过永不
  投影；旧报告按 JSON key 对账会误报/漏报，本片已改同口径并
  新增 bad_entries/entries_without_goal_id/id_mismatched/
  by_state/archived_entries/title_mismatched 观察计数。
- pending_assignment 仅由 state=created/unknown 映射；有
  负责人时 sync 升 pending。旧报告宽松口径（pending 与
  pending_assignment 都放行）会漏真漂移，本片改精确期望，
  负责人判定复用台账 `_resolve_task_assignee` 单一权威。

## 本片修的真缺陷（先红后绿，探针实锤）

residual_report 旧实现五处假绿/崩溃，均已修并有守卫测试
（tests/gateway/test_task_unify_residual_a_20261225.py，8 项）：

1. 墙 payload 非 dict JSON（list/str）→ AttributeError 崩整份报告。
2. 台账库缺失 + goals 空 → consistent=True（删旧门假绿，最重）。
3. goals 顶层非 dict / 非 dict 条目 → 静默丢弃、consistent 照绿。
4. 损坏库（file is not a database）→ DatabaseError 崩报告；
   现单节 unreadable+section_unreadable 报警，其余节照常。
5. 库路径含 ?/# → URI 未转义静默读错文件（ledger_tasks=0）；
   现 quote 转义。

另补盲区：墙重复 item_id 静默覆盖、payload/record/ledger 三处
space_id 漂移、标题漂移、bad payload 无报警条目、goal
human_hold 终态覆盖口径。原有两项残留测试仍全过。

## 破坏性项备证据（待 Hughes 批，未执行）

### ① 第三期删 space_records 任务墙写路径+存量
- 存量规模估算方法（目标机只读跑 residual_report 传真实路径）：
  wall_records/wall_items/by_status/spaces_with_wall_tasks 给
  墙存量规模与分布；ledger_items 对照投影数；missing/orphan
  三分类给未迁/孤儿规模；bad_payloads/duplicate 给坏数据规模。
  删写路径前门：观察窗内 wall_records 零增长（需先有自动
  调用方，见上缺口）+ missing=0。
- 影响面：spaces adapter 三写方法、gateway spaces 四路由、
  get_space 补同步、墙读面改查台账（space_id 过滤）、
  delete_space/delete_company 增删台账 space_wall 行（或保留
  墓碑任务的产品裁定）、legacy 回填任务的墙记录同路。
- 回滚：删写路径与删存量分两步；第一步只停写、记录本体
  保留，墙读面切台账后若异常，切回读 space_records 即可
  （存量未动）；存量记录清除放第六期 DB 窗口，清除前整库
  备份 company_space.db+jarvis_tasks.db，恢复=停服回拷两库。

### ② 第四期 goals_json 降执行句柄+冲突台账胜
- 存量规模估算方法：goals/by_state/archived_entries/
  entries_with_steps/entries_with_artifacts 给实体规模与
  步骤/产物依赖面；ledger_only_goal_source 给已归档/台账独有
  规模；bad/without_id/id_mismatched 须先清零再谈降级。
- 影响面：ai_management goal 读写与执行循环、resident_pump、
  bot_patrol、artifacts 索引灌入、account_backup/export 的
  goals 段、sync_goal 由投影改状态回写、重启恢复读源切换。
  步骤/产物若仍只存 goals_json，降句柄前须先迁 task_steps/
  artifacts 台账面并对账（entries_with_steps/artifacts 即
  迁移规模）。
- 回滚：降级前整文件备份 jarvis_goals.json+归档 JSONL+
  jarvis_tasks.db；冲突规则反转单独开关/单 commit，异常
  revert 该 commit 并回拷 goals 文件，台账投影可由 sync_goal
  幂等重建。

## 未验
- 正式 pytest harness（conftest 6675 行，高载 OOM 实测一次）：
  本片测试以直跑 test 函数方式 10/10 过（新 8+旧 2），CI 为准。
- 生产存量实盘（目标机真实库规模）、Windows 真机、全量回归。
