"""贾维斯任务包：LocalScheduler 单权威（taskiq 退役第一步，2026-12-17）。

周期调度与单机时间点执行 / 失败指数退避重试 / 死信统一由
`src/tasks/local_scheduler.py` 负责（SQLite 状态 + 审计事件）；
系统周期作业本体在 `src/tasks/system_jobs.py`。taskiq 代码保留作
`JARVIS_TASKIQ_LEGACY=1` 回退投递与存量行排空，第二步（浸泡后）删。
事件广播由 `src/kernels/event`（唯一 Event Bus） 负责，不与队列互换。

入口：

* `src/workers/runner.py` —— 消费 taskiq 队列的 worker（排空/回退）。
* `src/workers/scheduler.py` —— LocalScheduler 宿主 + legacy 投递。
"""

__all__ = []
