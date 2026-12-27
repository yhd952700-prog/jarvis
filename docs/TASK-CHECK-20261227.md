# TASK-CHECK 2026-12-27

范围：`src/gateway/tasks_api.py` 残留形状。台账核心/列表校验、
squad task、task_priority 已判定面未重做，探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/task_value.py`）

文本判定委托 `open_value.judged_text`、HTTP 状态/错误码委托
`registry_value`、principal 集合委托
`catalog_value.principals_or_empty`，不双权威。

1. 生命周期事件骑行：容器 task_id/status/title 以 repr（含
   secret）进事件。现 id/状态/标题/事件全判定，垃圾 id 不发。
2. goal 异常翻译崩/骑行：容器 status_code 崩 `int()`、99999
   照过、容器 code/detail 骑行。现只认真 int 100..599 与单
   token code，垃圾读中性 500，不回吐。
3. retry claim 结算崩：非 dict task 崩、容器 run/space/outcome/
   error 照送。现全判定，垃圾 run 不结算、不崩。
4. 可见 owner 扩宽/崩：裸串 subtree 逐字拆单字母（可见范围
   扩宽）、容器 principal unhashable 崩。现裸串一个 principal，
   垃圾不授权。
5. 404 回吐：容器 task_id 以 repr（含 secret）进 404 消息；
   台账垃圾行照当任务。现 id 判定后才查、消息只带判定 id，
   非 dict 行读不存在。
6. 请求字段无界：BatchTasks assignee_id/name、rollback
   migration_id、子任务 status 10 万字照收。现与同面字段同
   上限（128/256/64）。

验证：守卫先红 6 后绿 6（`tests/test_task_check_guards.py`，
`--noconftest` 高载标注，终态以 CI 为准）。

## 任务表六件破坏性改动：清单与证据状态（未执行）

Hughes 2026-12-27 已批准六件（「5批了」）。本线**不执行**：
执行前须逐件清单 + 观察证据 + 整库备份（0600、恢复演练）+
residual_report 执行前后 diff，失败不删源、不半删。证据包
唯一权威 `docs/TASK-UNIFY-DESTRUCTIVE-APPROVAL-PACK-20261225.md`
（基线 2745c883b，执行轮须按当时 integration 头复核 file:line
与存量计数，旧基线数字不直接当执行依据）：

1. 删 space_records 任务墙写路径 + 存量记录（待批①）
2. goals_json 降执行句柄 + 冲突规则反转（待批②）
3. 删 legacy 只读面 + spaces.db 本体 + store.py 写本体（待批③）
4. 草稿确认直建台账 + task_drafts 加 task_id 列（待批④）
5. local_jobs 加 task_id 列 schema 迁移（待批⑤；生产入队
   payload 无 task_id 写入方、residual_report 无生产调用方，
   观察证据缺定期执行者，执行轮先补接线或如实标注）
6. 旧文件本体清除 / 备份名单改认（待批⑥）

建议执行顺序以证据包「建议批准顺序」节为准，执行轮逐件
备份→观察→删本体分步，不六件一锅。存量坏行只清洗不回写
（删数据 Hughes 已批，仍走备份+清单）。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
生产存量库实盘计数。
