"""`jarvis-scheduler` 入口：`python -m src.workers.scheduler`。

LocalScheduler 唯一周期调度权威的单实例宿主（B-09：taskiq 已删，
无 legacy 投递开关）：系统周期作业（recovery_scan /
audit_reconciliation）与本地时间点作业（提醒/备份/心跳等）同进程
自续排，SQLite 状态 + 指数退避重试 + 死信。supervisor numprocs=1
是硬约束——同一队列只有一个运行者，宿主锁 + DB 租约防双跑。
`JARVIS_LOCAL_SCHEDULER=0` / `--no-local-scheduler` 关闭时本进程
只等待停机并明确告警系统作业无投递方，不静默空转。
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from src.common.worker_value import (
    clean_argv, clean_flag, clean_poll_interval, clean_rc)
from src.tasks.local_scheduler import local_scheduler_enabled
from src.workers._support import (
    audit, require_audit_env, run_local_scheduler_host)

logger = logging.getLogger("jarvis.worker")


async def _run(poll_interval: float, *, with_local_scheduler: bool = True) -> int:
    judged_poll = clean_poll_interval(poll_interval)
    if judged_poll is None:
        raise ValueError("invalid poll_interval")
    with_local_scheduler = clean_flag(with_local_scheduler)
    require_audit_env()
    audit("scheduler.start", "started",
          {"system_jobs_backend": "local",
           "local_scheduler": with_local_scheduler})
    rc = clean_rc(await run_local_scheduler_host(
        enabled=with_local_scheduler, poll_interval=judged_poll))
    audit("scheduler.stop", "failure" if rc else "success", {"rc": rc})
    return rc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jarvis-scheduler", description=__doc__)
    parser.add_argument(
        "--poll-interval", type=float, default=1.0,
        help="seconds between stop/crash checks (default: 1.0)")
    parser.add_argument(
        "--no-local-scheduler", action="store_true",
        help="do not start the in-process local scheduler (default: start it)")
    judged_argv = clean_argv(argv)
    if judged_argv is False:
        parser.error("argv must be a list of strings")
    args = parser.parse_args(judged_argv)
    if clean_poll_interval(args.poll_interval) is None:
        parser.error("--poll-interval must be a finite number > 0")
    logging.basicConfig(level=logging.INFO)
    with_local_scheduler = local_scheduler_enabled() and not args.no_local_scheduler
    return asyncio.run(_run(args.poll_interval,
                            with_local_scheduler=with_local_scheduler))


if __name__ == "__main__":
    sys.exit(main())
