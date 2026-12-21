"""贾维斯任务包：LocalScheduler 单权威（B-09：taskiq 已删）。

周期调度与单机时间点执行 / 失败指数退避重试 / 死信统一由
`src/tasks/local_scheduler.py` 负责（SQLite 状态 + 审计事件）；
系统周期作业本体在 `src/tasks/system_jobs.py`。事件广播由
`src/kernels/event`（唯一 Event Bus）负责，不与调度队列互换。

入口：

* `src/workers/scheduler.py` —— LocalScheduler 单实例宿主。
* `src/workers/runner.py` —— 备选宿主 + 启动 journal 扫描。
"""

__all__ = []
