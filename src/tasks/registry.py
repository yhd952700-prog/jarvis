"""把 worker 任务注册到任意 taskiq broker（runner / scheduler / 测试共用）。

之所以不是模块级 `@broker.task` 装饰器：任务需要能注册到**不同实例**上
（测试用 `InMemoryBroker`，生产用 `SqliteTaskBroker`）。taskiq 的任务对象
绑定 broker，所以注册函数按 broker 实例构造。

taskiq 退役第一步（2026-12-17）：两个系统周期作业默认改由
LocalScheduler 投递（``src/tasks/system_jobs.py``），这里的 schedule
label 只在 ``JARVIS_TASKIQ_LEGACY=1`` 时被 scheduler 投递；注册本身
保留，worker 才能消费存量行排空、legacy 回退才能即时恢复。第二步
（浸泡后）删本模块与 taskiq 依赖。
"""

from __future__ import annotations

from typing import Dict, Optional

from taskiq.abc.broker import AsyncBroker
from taskiq.decor import AsyncTaskiqDecoratedTask

from src.tasks import handlers
from src.tasks.system_jobs import (  # noqa: F401  (re-export 兼容旧导入)
    DEFAULT_RECOVERY_INTERVAL_SECONDS,
    MIN_RECOVERY_INTERVAL_SECONDS,
    recovery_interval_seconds,
)

PROBE_TASK = "jarvis.system.worker_probe"
RECOVERY_SCAN_TASK = "jarvis.system.recovery_scan"
# Nightly approval/audit reconciliation (Phase 1 item 2 / #27-3): 03:30 daily.
AUDIT_RECONCILIATION_TASK = "jarvis.system.audit_reconciliation"
AUDIT_RECONCILIATION_CRON = "30 3 * * *"


def registered_tasks(broker: AsyncBroker) -> Dict[str, AsyncTaskiqDecoratedTask]:
    return {
        name: task
        for name, task in broker.get_all_tasks().items()
        if task.broker is broker
    }


def register_tasks(
    broker: AsyncBroker, recovery_interval: Optional[int] = None
) -> Dict[str, AsyncTaskiqDecoratedTask]:
    """Register the worker's tasks on ``broker`` (idempotent per broker)."""
    existing = registered_tasks(broker)
    if (
        PROBE_TASK in existing
        and RECOVERY_SCAN_TASK in existing
        and AUDIT_RECONCILIATION_TASK in existing
    ):
        return existing

    tasks: Dict[str, AsyncTaskiqDecoratedTask] = dict(existing)

    if AUDIT_RECONCILIATION_TASK not in tasks:
        # schedule label 仅 legacy 模式（JARVIS_TASKIQ_LEGACY=1）由
        # src/workers/scheduler.py 投递；默认 LocalScheduler 每日
        # 03:30 UTC 自续排。cron 由 scheduler.py 解析（D-R4 接线）。
        tasks[AUDIT_RECONCILIATION_TASK] = broker.task(
            task_name=AUDIT_RECONCILIATION_TASK,
            schedule=[{"cron": AUDIT_RECONCILIATION_CRON}],
        )(handlers.audit_reconciliation_nightly)

    if PROBE_TASK not in tasks:
        tasks[PROBE_TASK] = broker.task(task_name=PROBE_TASK)(handlers.worker_probe)

    if RECOVERY_SCAN_TASK not in tasks:
        interval = recovery_interval_seconds() if recovery_interval is None else recovery_interval
        if interval < MIN_RECOVERY_INTERVAL_SECONDS:
            raise ValueError(
                f"recovery scan interval must be >= {MIN_RECOVERY_INTERVAL_SECONDS}s"
            )
        # schedule label 仅 legacy 模式（JARVIS_TASKIQ_LEGACY=1）由
        # src/workers/scheduler.py 投递；默认 LocalScheduler slot 自续排。
        tasks[RECOVERY_SCAN_TASK] = broker.task(
            task_name=RECOVERY_SCAN_TASK,
            schedule=[
                {
                    "interval": interval,
                    "kwargs": {"older_than_seconds": 0.0},
                }
            ],
        )(handlers.recovery_scan)

    return tasks
