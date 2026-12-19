"""`jarvis-scheduler` 入口：`python -m src.workers.scheduler`。

taskiq 退役第一步（2026-12-17）：两个系统周期作业（recovery_scan /
audit_reconciliation）默认改由同进程的 LocalScheduler 自续排
（`src/tasks/system_jobs.py`），本进程**不再投递 taskiq**。只有
`JARVIS_TASKIQ_LEGACY=1` 才恢复旧投递（回退开关）：用 taskiq 自带的
`TaskiqScheduler` + `LabelScheduleSource` 按注册时 schedule label
投递，此时本地链不 seed、存量链行只续排不执行——任一时刻只有一个
投递方，不双投。存量 `task_queue` 行由 worker 继续消费排空
（`src/workers/runner.py` 不变），排空/回滚步骤见
`docs/taskiq-retire-step1.md`。taskiq 代码/依赖第二步（浸泡后）删。

legacy 投递的调度类型：`interval` 与 `cron` 都支持——cron 由
croniter（MIT）计算到点时刻（UTC）。`time` 一次性时间点调度仍不
支持，遇到照样明确报错，不静默跳过。

同一个进程里还跑**本地排程器**（`src/tasks/local_scheduler.py`，默认启用，可用
`JARVIS_LOCAL_SCHEDULER=0` / `--no-local-scheduler` 关闭）：它负责单机的时间点
执行、失败指数退避重试与死信。supervisor 里 worker 组是 `numprocs=2`，而本地
排程器假设**单进程独占同一个 SQLite 库**，所以只在单实例的 jarvis-scheduler
进程里启用。
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import sys
from datetime import datetime, timezone
from typing import Dict, Optional

from taskiq.schedule_sources import LabelScheduleSource
from taskiq.scheduler.scheduler import TaskiqScheduler

from src.tasks.broker import broker_mode, build_broker
from src.tasks.local_handlers import build_local_scheduler
from src.tasks.local_scheduler import LocalScheduler, local_scheduler_enabled
from src.tasks.registry import register_tasks
from src.tasks.system_jobs import taskiq_legacy_enabled
from src.workers._support import audit, install_stop_handlers, require_audit_env

logger = logging.getLogger("jarvis.worker")


def _cron_delay_seconds(
    expr: str,
    *,
    now: Optional[datetime] = None,
    offset_seconds: float = 0.0,
) -> float:
    """cron 表达式距下一次到点的秒数（UTC 计算，含 taskiq 的 cron_offset）。

    D-R4 接线点：抽成纯函数单测覆盖，tick 循环只管按它排期。
    表达式非法/无下一次到点时 croniter 自己抛错，调用方不要吞。
    """
    from croniter import croniter as _croniter

    base = now or datetime.now(timezone.utc)
    nxt = _croniter(expr, base).get_next(datetime)
    return max(0.0, (nxt - base).total_seconds() + offset_seconds)


async def _run(poll_interval: float, *, with_local_scheduler: bool = True) -> int:
    require_audit_env()
    # 投递开关：默认 LocalScheduler 单权威，不建 broker、不投 taskiq；
    # JARVIS_TASKIQ_LEGACY=1 才恢复旧投递（本地链同时停 seed/停执行）。
    legacy = taskiq_legacy_enabled()
    broker = None
    source = None
    scheduler = None
    schedules = []
    if legacy:
        broker = build_broker()
        register_tasks(broker)
        source = LabelScheduleSource(broker)
        scheduler = TaskiqScheduler(broker, [source])

        await scheduler.startup()
        await source.startup()
        schedules = await source.get_schedules()
        for task in schedules:
            if task.interval is None and not task.cron:
                await scheduler.shutdown()
                raise RuntimeError(
                    f"schedule {task.schedule_id} for {task.task_name} has neither "
                    "interval nor cron; one-shot time schedules are not supported"
                )

    local: Optional[LocalScheduler] = None
    local_task: Optional[asyncio.Task] = None
    scheduler_guard: Optional[object] = None
    if with_local_scheduler:
        # 与 worker/网关共用一把锁：任何部署形态下同一队列只有一个运行者，
        # 避免启动时互相回收租约造成重复通知。
        from src.tasks.scheduler_host import (
            claim_local_scheduler_owner, host_lease_busy_reason)

        scheduler_guard = claim_local_scheduler_owner()
        if scheduler_guard is not None:
            local = build_local_scheduler(
                audit_sink=lambda action, outcome, details: audit(action, outcome, details)
            )
            busy_reason = host_lease_busy_reason(local)
            if busy_reason:
                # B-10 DB 租约让位：另一宿主在跑同一库，本进程只做
                # 本职，不崩、不双跑（run() 抢租约仍 fail-closed 兜底）。
                logger.info("local scheduler yields: %s", busy_reason)
                local.close()
                local = None
                scheduler_guard.release()
                scheduler_guard = None
                with_local_scheduler = False
            else:
                local_task = asyncio.create_task(local.run())
        else:
            with_local_scheduler = False

    audit(
        "scheduler.start",
        "started",
        {
            "system_jobs_backend": "taskiq_legacy" if legacy else "local",
            "broker": broker_mode() if legacy else None,
            "schedules": [
                {
                    "task": t.task_name,
                    "interval": float(t.interval) if t.interval is not None else None,
                    "cron": t.cron,
                }
                for t in schedules
            ],
            "local_scheduler": with_local_scheduler,
            "local_scheduler_db": local.db_path if local else None,
        },
    )
    if not legacy and not with_local_scheduler:
        # 默认后端是 LocalScheduler 却把它关了：系统周期作业无投递方，
        # 必须喊出来，不能静默空转（要旧投递设 JARVIS_TASKIQ_LEGACY=1）。
        logger.warning(
            "system jobs have no delivery backend: local scheduler disabled "
            "and JARVIS_TASKIQ_LEGACY not set"
        )
    logger.info(
        "scheduler started with %d taskiq schedule(s) (backend=%s)",
        len(schedules),
        "taskiq_legacy" if legacy else "local",
    )

    loop = asyncio.get_running_loop()
    stop = install_stop_handlers(loop)
    next_run: Dict[str, float] = {}
    error: Optional[BaseException] = None
    try:
        while not stop.is_set():
            for task in (await source.get_schedules() if legacy else []):
                now = loop.time()
                due = next_run.get(task.schedule_id)
                if due is None:
                    # interval 任务首 tick 立即投递（启动恢复扫描，既有语义）；
                    # cron 任务按表达式排到下一次到点——重启不等于到点，
                    # 立即投递会让每次重启都多跑一次。
                    if task.interval is not None:
                        due = now
                    else:
                        offset = (
                            task.cron_offset.total_seconds() if task.cron_offset else 0.0
                        )
                        due = now + _cron_delay_seconds(task.cron, offset_seconds=offset)
                if now >= due:
                    try:
                        await scheduler.on_ready(source, task)
                    except Exception as exc:  # noqa: BLE001 - 不能因一次投递失败退出
                        logger.exception("failed to enqueue %s", task.task_name)
                        audit(
                            "scheduler.enqueue_failed",
                            "failure",
                            {"task": task.task_name, "error": str(exc)},
                            task.schedule_id,
                        )
                    if task.interval is not None:
                        next_run[task.schedule_id] = now + float(task.interval)
                    else:
                        offset = (
                            task.cron_offset.total_seconds() if task.cron_offset else 0.0
                        )
                        next_run[task.schedule_id] = now + _cron_delay_seconds(
                            task.cron, offset_seconds=offset
                        )
            if local_task is not None and local_task.done():
                exc = local_task.exception()
                if exc is not None:
                    raise exc
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=poll_interval)
    except BaseException as exc:  # noqa: BLE001
        error = exc
    finally:
        if local is not None:
            local.stop()
        if local_task is not None:
            try:
                await asyncio.gather(local_task, return_exceptions=True)
            except Exception:  # noqa: BLE001
                logger.exception("local scheduler shutdown failed")
        if local is not None:
            audit(
                "local_scheduler.stop",
                "attention" if (local.dead_letter_count() or error) else "success",
                {
                    "stats": local.stats(),
                    "dead_letters": local.dead_letter_count(),
                    "error": str(error) if error else None,
                },
            )
            local.close()
        if scheduler_guard is not None:
            try:
                scheduler_guard.release()
            except Exception:  # noqa: BLE001
                logger.exception("local scheduler lock release failed")
        if scheduler is not None:
            try:
                await scheduler.shutdown()
            except Exception:  # noqa: BLE001
                logger.exception("scheduler shutdown failed")

    audit(
        "scheduler.stop",
        "failure" if error else "success",
        {"error": str(error) if error else None},
    )
    if error is not None:
        logger.error("scheduler stopped with error: %s", error)
        return 1
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="jarvis-scheduler", description=__doc__)
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=1.0,
        help="seconds between schedule checks (default: 1.0)",
    )
    parser.add_argument(
        "--no-local-scheduler",
        action="store_true",
        help="do not start the in-process local scheduler (default: start it)",
    )
    args = parser.parse_args(argv)
    if args.poll_interval <= 0:
        parser.error("--poll-interval must be > 0")
    logging.basicConfig(level=logging.INFO)
    with_local_scheduler = local_scheduler_enabled() and not args.no_local_scheduler
    return asyncio.run(_run(args.poll_interval, with_local_scheduler=with_local_scheduler))


if __name__ == "__main__":
    sys.exit(main())
