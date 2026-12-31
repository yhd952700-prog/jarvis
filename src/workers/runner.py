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

from src.common.worker_value import (
    MAX_SCAN_REPORT, clean_argv, clean_checkpoint, clean_flag,
    clean_found, clean_rc, clean_scan_ids, clean_verified, error_label)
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
        scanned = clean_scan_ids(journal.incomplete_executions())
        if scanned is None:
            raise TypeError("incomplete executions is not a row iterable")
        checkpoints = []
        for execution_id in scanned[:MAX_SCAN_REPORT]:
            entry: dict = {"execution_id": execution_id}
            try:
                cp = journal.latest_checkpoint(execution_id)
                if cp is None:
                    entry["checkpoint"] = None
                else:
                    rendered = clean_checkpoint(cp.to_dict())
                    if rendered is None:
                        raise TypeError("checkpoint is not a mapping")
                    entry["checkpoint"] = rendered
                    try:
                        verdict = journal.verify_checkpoint(execution_id, cp)
                        entry["verified"] = clean_verified(verdict, cp)
                        if not entry["verified"]:
                            entry["verify_error"] = "unverified"
                    except Exception as exc:  # noqa: BLE001 - 只读上报，不阻断启动
                        entry["verified"] = False
                        entry["verify_error"] = error_label(exc)
            except Exception as exc:  # noqa: BLE001 - 只读上报，不阻断启动
                entry["checkpoint_error"] = error_label(exc)
            checkpoints.append(entry)
    except Exception as exc:
        logger.error("startup execution scan failed: %s", error_label(exc))
        audit("worker.startup_scan", "failure", {"error": error_label(exc)})
        return -1
    audit(
        "worker.startup_scan",
        "success" if not scanned else "attention",
        {
            "count": len(scanned),
            "executions": scanned[:MAX_SCAN_REPORT],
            "checkpoints": checkpoints,
        },
    )
    if scanned:
        logger.warning(
            "startup scan found %d unfinished execution(s): %s",
            len(scanned),
            ", ".join(scanned[:MAX_SCAN_REPORT]),
        )
    return len(scanned)


async def _run(*, with_local_scheduler: bool = True) -> int:
    with_local_scheduler = clean_flag(with_local_scheduler)
    require_audit_env()
    found = clean_found(_startup_execution_scan())
    audit("worker.start", "started",
          {"unfinished_at_start": found,
           "local_scheduler": with_local_scheduler})
    rc = clean_rc(await run_local_scheduler_host(
        enabled=with_local_scheduler))
    audit("worker.stop", "failure" if rc else "success", {"rc": rc})
    return rc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jarvis-worker", description=__doc__)
    parser.add_argument(
        "--no-local-scheduler", action="store_true",
        help="do not start the in-process local scheduler (default: start it)")
    judged_argv = clean_argv(argv)
    if judged_argv is False:
        parser.error("argv must be a list of strings")
    args = parser.parse_args(judged_argv)
    logging.basicConfig(level=logging.INFO)
    with_local_scheduler = local_scheduler_enabled() and not args.no_local_scheduler
    return asyncio.run(_run(with_local_scheduler=with_local_scheduler))


if __name__ == "__main__":
    sys.exit(main())
