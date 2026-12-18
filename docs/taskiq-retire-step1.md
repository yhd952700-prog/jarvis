# taskiq 退役第一步：系统周期作业迁 LocalScheduler（2026-12-17）

裁定依据：`REPORT-taskiq-eval-20261217` 选 B（收敛 LocalScheduler 单权威，
taskiq 分两步退役）。本步只切投递，不删 taskiq 代码/依赖；浸泡一版后
第二步删 broker/registry/sqlite_broker/probe、workers 的 taskiq 段、
supervisor `jarvis-worker` program 与 pyproject 依赖。

## 迁了什么

| 作业 | 旧（taskiq） | 新（LocalScheduler，默认） |
|---|---|---|
| `jarvis.system.recovery_scan` | interval label，`JARVIS_RECOVERY_SCAN_INTERVAL`（默认 300s） | slot 自续排：job_key `jarvis.system.recovery_scan:<floor(epoch/interval)>`，seed 立即跑当前 slot，handler 先排下一 slot 再干活 |
| `jarvis.system.audit_reconciliation` | cron `30 3 * * *`（UTC） | 每日 03:30 **UTC** 自续排，job_key 按目标日期派生，handler 先排下一天再干活 |

- 本体在 `src/tasks/system_jobs.py`，不依赖 taskiq `Context`
  （correlation id 用 uuid）；审计事件名与 fail-closed 不变
  （审计写失败 = 作业失败）。
- 两作业 `space_id=NULL`（系统/全局）：网关队列面对非 root 隐藏，
  root 可见可 cancel。注意：cancel 掉 pending 链行 = 暂停该作业
  直至下次 seed（进程重启时 seed 恢复）。
- 失败语义升级：指数退避重试（默认 3 次）→ 死信（保留 last_error）
  → 网关死信面可查、可 redrive。旧 taskiq 形态失败即 ack 删行。
- 行为变化一处（明示）：audit 的 pending 行在停机期间错过 03:30，
  重启后立即补跑一次；旧 cron 形态等次日。对夜对账是改进。
- 桌面/网关形态下两作业随网关托管的 LocalScheduler 运行（旧形态
  无进程拉起 taskiq scheduler/worker，两作业根本不跑——本步顺带
  修掉这条断链）。

## 投递开关（不双投）

- 默认（未设或 `JARVIS_TASKIQ_LEGACY=0`）：`src/workers/scheduler.py`
  不建 broker、不投 taskiq；LocalScheduler seed 并执行两条链。
- `JARVIS_TASKIQ_LEGACY=1`：恢复旧 taskiq 投递；本地链不 seed，
  已存在的本地链行只续排不执行（审计记 `skipped/taskiq_legacy`）。
  任一时刻只有一个投递方。切换开关须重启 scheduler 与
  LocalScheduler 宿主进程（网关 / jarvis-scheduler）才完全生效。

## 存量 `task_queue` 排空

切投递后不再产生新的 taskiq 行，但存量 pending/running 行还在
`tasks.db` 的 `task_queue` 表里。排空方式（不删表、不删文件）：

1. 保持 `jarvis-worker`（`src/workers/runner.py`）运行——它仍注册
   全部 taskiq 任务并消费队列，存量 recovery/audit 行会各执行
   一次后 ack 删除。两作业只读/写时间戳报告，与本地链首跑重叠
   一次无害（recovery 只读扫描；audit 报告按时间戳命名不覆盖）。
2. 确认排空：查 `task_queue` 中 `status IN ('pending','running')`
   计数为 0（或看 worker 日志无新消费）。若有 audit 行长期
   pending 且不想跑，记录条数后可人工清行——第一步不自动清。
3. 排空后 worker 进程在 supervisor 形态下暂时无事可做，但第一步
   不动 supervisor program 结构；第二步删代码时一并移除或改造。

## 回滚

1. 设 `JARVIS_TASKIQ_LEGACY=1`，重启 scheduler + worker +
   LocalScheduler 宿主。taskiq 投递即时恢复（代码/依赖未删）。
2. 本地链 pending 行可保留（legacy 下只续排不执行）或在网关队列
   面 cancel；无数据迁移、无格式变更，`tasks.db`/`tasks.journal`
   文件不动。
3. 拨回默认即恢复本地投递，链行若被 cancel 需重启宿主重新 seed。

## 验收口径

连续运行 24h+：recovery 扫描审计事件间隔 ≈ 配置值、audit 报告
每日 03:30 UTC 生成、死信面可查可 redrive、桌面（网关托管）
形态同样成立。未满 24h 浸泡前不进第二步删代码。
