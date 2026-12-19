"""`jarvis-worker` 入口：`python -m src.workers.runner`。

LocalScheduler 备选宿主（B-09：taskiq 队列已删，无 broker 消费）：
启动即扫描执行 journal 半截执行（审计 + 日志，只读），随后与
scheduler 共用同一宿主实现跑本地排程器；抢不到宿主锁/租约忙即
让位等待停机，绝不双跑。supervisor 默认只拉 jarvis-scheduler
单实例，本入口供手动/备选部署。SIGTERM/SIGINT 优雅停机，退出码 0。
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from src.tasks.journal import get_execution_journal
from src.tasks.local_scheduler import local_scheduler_enabled
from src.workers._support import (
    audit, require_audit_env, run_local_scheduler_host)

logger = logging.getLogger("jarvis.worker")


def _startup_execution_scan() -> int:
    """Read-only journal scan at worker start (the "what did we crash on?" query).

    Besides the unfinished executions, it reports each one's latest durable
    checkpoint (watermark seq, completed count, verified or not) — read-only:
    a corrupt/missing checkpoint is reported, never repaired here; the
    execution engine rebuilds it from the journal replay on resume.
    """
    try:
        journal = get_execution_journal()
        scanned = journal.incomplete_executions()
        checkpoints = []
        for item in scanned:
            entry: dict = {"execution_id": item.execution_id}
            try:
                cp = journal.latest_checkpoint(item.execution_id)
                if cp is None:
                    entry["checkpoint"] = None
                else:
                    entry["checkpoint"] = cp.to_dict()
                    try:
                        journal.verify_checkpoint(item.execution_id, cp)
                        entry["verified"] = True
                    except Exception as exc:  # noqa: BLE001 - 只读上报，不阻断启动
                        entry["verified"] = False
                        entry["verify_error"] = str(exc)
            except Exception as exc:  # noqa: BLE001 - 只读上报，不阻断启动
                entry["checkpoint_error"] = str(exc)
            checkpoints.append(entry)
    except Exception as exc:
        logger.exception("startup execution scan failed")
        audit("worker.startup_scan", "failure", {"error": str(exc)})
        return -1
    audit(
        "worker.startup_scan",
        "success" if not scanned else "attention",
        {
            "count": len(scanned),
            "executions": [item.execution_id for item in scanned][:20],
            "checkpoints": checkpoints,
        },
    )
    if scanned:
        logger.warning(
            "startup scan found %d unfinished execution(s): %s",
            len(scanned),
            ", ".join(item.execution_id for item in scanned[:20]),
        )
    return len(scanned)


async def _run(*, with_local_scheduler: bool = True) -> int:
    require_audit_env()
    found = _startup_execution_scan()
    audit("worker.start", "started",
          {"unfinished_at_start": found,
           "local_scheduler": with_local_scheduler})
    rc = await run_local_scheduler_host(enabled=with_local_scheduler)
    audit("worker.stop", "failure" if rc else "success", {"rc": rc})
    return rc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jarvis-worker", description=__doc__)
    parser.add_argument(
        "--no-local-scheduler", action="store_true",
        help="do not start the in-process local scheduler (default: start it)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    with_local_scheduler = local_scheduler_enabled() and not args.no_local_scheduler
    return asyncio.run(_run(with_local_scheduler=with_local_scheduler))


if __name__ == "__main__":
    sys.exit(main())
