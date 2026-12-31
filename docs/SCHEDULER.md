# 调度器（真调度器，能力阶段）

> 宪章决定 ④ 第一项。唯一真相源：代码在 `src/tasks/local_scheduler.py`（引擎）、
> `src/tasks/local_handlers.py`（作业注册）、`src/tasks/routines.py`（例程触发）、
> `src/tasks/natural_schedule.py`（自然语言时间）、`plugins/cron/cron_plugin.py`
> （cron 插件，正典委托）。本文档只转述代码，不另造口径；冲突时以代码为准。

## 一句话

一个持久调度器：cron 解析 → 到时触发 → 执行例程/提醒任务 → 执行记录可查 →
失败重试/告警；执行窗口与手动/自动开关按 Grok routines 语义。

## 链路

```
例程（cron + 时区 + 窗口 + 手动/自动）
  → LocalScheduler 作业 jarvis.routine.fire（job_key = routine:<id>@<到点秒>，幂等）
  → 到点触发 → RoutineRunner._fire_one（窗口/手动/错过/全局暂停/治理）
  → run_once 执行动作 → routine_runs 运行记录
  → 推进 next_run_at → 续排下一次触发作业
```

提醒走同一引擎的不同作业（`jarvis.reminder.fire` / `jarvis.reminder.digest`），
心跳、备份、清理、邮件轮询、Bot 巡检等同样是 LocalScheduler 作业（见
`src/tasks/local_handlers.py`）。网关 60 秒轮询线程（`_routines_tick`）已删除，
不再有第二套触发路径；`RoutineRunner.run_due()` 保留，供测试与手工扫。

## cron 解析：只有一个正典

- 正典是 `src/tasks/routines.py::CronSchedule`（croniter 计下次到点，时区感知，
  DST fold 去重，标准日/周 OR 语义，`5/15` = 05/20/35/50）。
- `plugins/cron/cron_plugin.py` 只做插件形态的转述：`parse`/`next_run` 委托
  CronSchedule，不再手搓第二套解析（旧分钟步进实现的日/周 AND 语义与无时区
  问题已随委托消除）。插件 API（parse/validate/next_run/describe/generate/
  get_presets）不变。

## 自然语言时间

建例程时 `schedule_text` 优先于 `schedule`，确定性解析（不调模型），认不出
就 422，不猜。支持（`src/tasks/natural_schedule.py`）：

- 每分钟 / 每 N 分钟 / 每小时 / 每小时 X 分
- 每天 HH:MM、每天早上/上午/下午/晚上/中午 H 点（半）
- 每周 X HH:MM（X 可多值，如一三五）、工作日 HH:MM、周末 HH:MM
- 每月 X 号 HH:MM
- 英文同义：every day at 9am、every weekday at 8:30、every Monday at 9am、
  monthly on the 1st at 9am、every hour、every 15 minutes
- 已是 5 段 cron 的原样过（再由 CronSchedule 校验）

一次性的时间（明天/下周一）不在此列：cron 表重复，一次性的请用提醒。

## 执行窗口（Grok 语义）

- 字段 `window_start` / `window_end`（HH:MM，例程自身时区），默认 08:00–22:00
  （Grok 默认窗口）。
- 起止相同 = 全天；起始晚于结束 = 跨夜窗口（如 22:00–06:00）。
- 窗口约束的是**执行时刻**，不是到点时刻：晚触发刚好跨进窗口时应当跑
  （8 点简报到点 07:59、执行 08:00 即此例）；准时执行时两者相同。
- 执行时刻落在窗口外：记一条 skipped（“不在执行窗口内”），不执行、不补做，
  不打扰用户；下次到点再算。

## 手动/自动开关（Grok 语义）

- 字段 `auto_run`，默认 1（自动）。
- 自动：到点直接执行。
- 手动（`auto_run=0`）：到点不执行，记一条 `awaiting_approval` 运行记录，
  并往聊天里说一句“到点了，去例程页点「手动跑一次」批准执行”；用户在例程页
  点「手动跑一次」（`POST /v1/routines/{id}/run`）即批准执行。
- 与“停用”（`enabled=0`）不同：停用是到点连记录都不触发（只推进下次到点）；
  手动是到点记待审批、等人批。控制台上两者分开展示：已停用 / 自动 / 手动。

## 错过规则（旧口径不变）

`decide_missed_run`：只错过一次、且没超过 1.5 个周期，补做一次并注明“补做”；
过期或连续错过多次，记跳过、不补做。全局暂停期间到点的记跳过、不补跑。
开机错过例程汇总（R4 F-9061）在网关启动段发一次，去重落盘。

## 失败：两层口径，不要混淆

- **动作失败**（例程本身没跑成，如聊天发不出去、联网检索没开）：
  `run_once` 记 failed 运行 + 立即通知；连续 3 次失败自动暂停并通知。
  失败在**下一次到点**重试（例程是重复的，到点即重试）；触发作业本身
  正常完成，不进死信。
- **infra 失败**（触发作业本身抛错，如例程库读不到）：
  LocalScheduler 指数退避重试（默认 3 次，2s 起），耗尽进死信
  （`local_jobs` status=dead，`last_error`/`attempts`/`dead_lettered_at`
  保留，可 `list_dead_letters()` 查），并写审计事件 + 往聊天通知。
  默认不可重入：动作已开始后进程崩溃，恢复时直接进死信、不重发
  （同一副作用不执行两次；只有明确幂等的作业才标 `reentrant=True`）。

同一 (例程, 到点) 只触发一次：`claim_trigger_fire` 落盘认领；崩溃重试时
若下次到点还没推进，由本次补推进，不重跑动作。下次到点按
`max(执行时刻, 本次到点)` 算，防时钟偏差算回本次到点、续排撞键断链。

## 执行记录可查

- 例程运行记录：`GET /v1/routines/{id}`（runs）、`GET /v1/routines/{id}/runs`、
  `GET /v1/routines/summary`（24 小时内失败数）。
- 调度器作业：`GET /v1/scheduler/stats`、`GET /v1/scheduler/jobs?status=&limit=`、
  `GET /v1/scheduler/jobs/{id}`、`GET /v1/scheduler/dead-letters`。stats 含 `load_shed`（负载 shedding 延期累计与当前态）；jobs 的 `status` 过滤只认六态（pending/running/retry_wait/completed/dead/cancelled），未知状态 422 不静默空。
  本进程未托管排程器时如实 503（生产部署由独立 `jarvis-scheduler` 进程运行）。
- 就绪探针：`GET /v1/ready` 的 `routine_fires` 项读触发心跳（只做可见性，
  不阻断）；排程器本身的存活由 `scheduler` 检查项阻断级覆盖。

## 运维

- 触发作业播种：排程器启动时为每条启用的定时例程排下一次触发作业
  （幂等 job_key，重复播种返回已有作业）；建/改/开关例程时网关即时同步
  排队（无托管排程器时记 INFO，启动播种补排）。
- 删例程即取消其待触发作业；触发作业遇已删例程会断链，不再续排。
- 环境变量：`JARVIS_LOCAL_SCHEDULER`（总开关）、`JARVIS_GATEWAY_SCHEDULER`
  （网关内托管）、`JARVIS_LOCAL_SCHEDULER_CONCURRENCY` / `MAX_QUEUE` /
  `JOB_TIMEOUT`（见 `src/tasks/local_scheduler.py`）。

## 烟测

`tests/test_scheduler_smoke.py`：自然语言时间 15 例、cron 插件收敛、执行窗口
（白天/跨夜/全天/窗外跳过/执行时刻边界）、手动模式（待审批 + 手动跑一次批准）、
全链路（每分钟例程触发 → 执行 → 记录 → 自续排）、动作失败（下次到点重试）、
infra 失败（重试 → 死信）、调度器查询面（stats/jobs/dead-letters/503）。
