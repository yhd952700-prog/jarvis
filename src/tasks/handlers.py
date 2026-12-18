"""worker 侧任务处理函数：审计先行、幂等兜底。

规则：

1. **不许绕过审计**。每个任务开始/结束/去重/失败都写 `AuditStore`
   （`src.kernels.audit.log_event`）。审计不可用时任务直接失败 —— 失败关闭
   优于「悄悄跑完不留痕」。
2. **不许重复副作用**。队列是「至少一次」语义（worker 崩溃后行会被重新投递），
   所以副作用任务必须用 `ExecutionJournal` 的幂等账本占坑。
3. 本模块只依赖 journal 与审计，不直接碰 gateway/knowledge/automation。

taskiq 退役第一步（2026-12-17）：recovery_scan / audit_reconciliation
本体已迁 ``src/tasks/system_jobs.py``（不依赖 taskiq Context），默认由
LocalScheduler 自续排；这里只保留同名薄封装供旧 taskiq 投递
（``JARVIS_TASKIQ_LEGACY=1``）与存量行排空时调用。worker_probe 仍是
taskiq 探针，第二步随 taskiq 代码一并删。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from taskiq import TaskiqDepends
from taskiq.context import Context

from src.kernels.audit import AuditEventType, AuditScope, log_event
from src.tasks.journal import get_task_journal
from src.tasks.system_jobs import run_audit_reconciliation, run_recovery_scan

_PRINCIPAL = "jarvis-worker"


def _audit(action: str, outcome: str, details: Dict[str, Any], correlation_id: Optional[str] = None) -> None:
    # 审计失败 = 任务失败，绝不吞异常。
    log_event(
        AuditEventType.STATE_CHANGE,
        _PRINCIPAL,
        AuditScope.L1,
        outcome,
        details={"action": action, **details},
        correlation_id=correlation_id,
    )


async def worker_probe(
    marker_path: Optional[str] = None,
    journal_path: Optional[str] = None,
    ctx: Context = TaskiqDepends(),
) -> Dict[str, Any]:
    """Health probe that also proves queue-redelivery dedupe.

    ``marker_path`` is appended once per *executed* delivery. If the same
    task id is delivered twice (reclaimed after a crash), the second delivery
    returns the remembered result without touching the marker again.
    """
    task_id = ctx.message.task_id
    task_name = ctx.message.task_name
    key = f"taskiq::{task_id}"
    journal = get_task_journal(journal_path)

    _audit("worker_probe.start", "started", {"task_id": task_id, "task_name": task_name}, task_id)

    if journal.idempotency_claimed(key):
        previous = journal.idempotent_result(key)
        _audit(
            "worker_probe.deduplicated",
            "success",
            {"task_id": task_id, "task_name": task_name, "previous": previous},
            task_id,
        )
        return {
            "executed": False,
            "deduplicated": True,
            "task_id": task_id,
            "previous": previous,
        }

    if not journal.claim_idempotency(
        key, execution_id=f"taskiq:{task_name}", task_name=task_name
    ):
        # 并发重复投递：另一个消费者已经占坑。
        previous = journal.idempotent_result(key)
        _audit(
            "worker_probe.deduplicated",
            "success",
            {"task_id": task_id, "task_name": task_name, "previous": previous},
            task_id,
        )
        return {
            "executed": False,
            "deduplicated": True,
            "task_id": task_id,
            "previous": previous,
        }

    try:
        if marker_path:
            with open(marker_path, "a", encoding="utf-8") as fh:
                fh.write(f"{task_id}\n")
    except Exception as exc:
        # 副作用没有发生，释放占坑让重试可以真正执行。
        journal.release_idempotency(key)
        _audit(
            "worker_probe.failed",
            "failure",
            {"task_id": task_id, "task_name": task_name, "error": str(exc)},
            task_id,
        )
        raise

    result: Dict[str, Any] = {
        "executed": True,
        "deduplicated": False,
        "task_id": task_id,
        "task_name": task_name,
        "marker_path": marker_path,
    }
    # 先落结果再审计：即使后面的审计写失败，重投递也会走 dedupe 分支，
    # 不会把副作用再执行一次。
    journal.remember_idempotent_result(key, **result)
    _audit("worker_probe.completed", "success", result, task_id)
    return result


async def recovery_scan(
    older_than_seconds: float = 0.0,
    journal_path: Optional[str] = None,
) -> Dict[str, Any]:
    """旧 taskiq 投递入口（legacy/排空）；本体见 system_jobs.run_recovery_scan。

    不再依赖 taskiq Context：correlation id 由本体生成 uuid，审计
    fail-closed 不变。
    """
    return await run_recovery_scan(
        older_than_seconds=older_than_seconds, journal_path=journal_path
    )


async def audit_reconciliation_nightly(
    report_path: Optional[str] = None,
    data_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """旧 taskiq 投递入口（legacy/排空）；本体见 system_jobs。

    不再依赖 taskiq Context；默认投递已迁 LocalScheduler 每日
    03:30 UTC 自续排（``jarvis.system.audit_reconciliation``）。
    """
    return await run_audit_reconciliation(
        report_path=report_path, data_dir=data_dir
    )
