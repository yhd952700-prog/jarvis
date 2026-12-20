"""系统周期作业：recovery_scan + audit_reconciliation。

LocalScheduler 单权威唯一实现（B-09：taskiq 已删）：

* ``jarvis.system.recovery_scan`` —— 每 ``JARVIS_RECOVERY_SCAN_INTERVAL``
  秒（默认 300）扫描执行 journal。job_key 按时间 slot 派生
  （``jarvis.system.recovery_scan:<floor(epoch/interval)>``）：重启重复
  seed 同 slot 返回同一行，不产生第二条链；handler 先排下一 slot 再
  干活，失败重试时同 slot 入队被去重，不断链不双链。
* ``jarvis.system.audit_reconciliation`` —— 每日 **03:30 UTC**（沿用
  UTC 语义，不是 retention 的本地 03:30）。job_key 按
  目标日期派生；handler 先排下一天再干活。pending 行在停机期间错过
  03:30 时，重启后立即补跑一次。

两作业 ``space_id=NULL``（系统/全局），网关队列面对非 root 隐藏；
root cancel 掉 pending 链行 = 暂停该作业直至下次 seed（重启）。
失败语义由 LocalScheduler 给：指数退避重试（默认 3 次）→ 死信保留
last_error → 可 redrive。审计 fail-closed 不变：审计写失败 = 作业
失败进重试/死信，绝不「悄悄跑完不留痕」。

无投递开关：恒走 LocalScheduler 自续排（旧 JARVIS_TASKIQ_LEGACY
env 已删，设了也不改变行为）。
"""

from __future__ import annotations

import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from src.kernels.audit import AuditEventType, AuditScope, log_event
from src.tasks.journal import get_execution_journal

if TYPE_CHECKING:  # pragma: no cover - 类型标注专用，避免运行时耦合
    from src.tasks.local_scheduler import LocalScheduler

RECOVERY_SCAN_JOB = "jarvis.system.recovery_scan"
AUDIT_RECONCILIATION_JOB = "jarvis.system.audit_reconciliation"
REDTEAM_SELFCHECK_JOB = "jarvis.system.redteam_selfcheck"
RECOVERY_SCAN_KEY_PREFIX = RECOVERY_SCAN_JOB
AUDIT_RECONCILIATION_KEY_PREFIX = AUDIT_RECONCILIATION_JOB
REDTEAM_SELFCHECK_KEY_PREFIX = REDTEAM_SELFCHECK_JOB

DEFAULT_RECOVERY_INTERVAL_SECONDS = 300
MIN_RECOVERY_INTERVAL_SECONDS = 5

AUDIT_RECONCILIATION_HOUR_UTC = 3
AUDIT_RECONCILIATION_MINUTE_UTC = 30

REDTEAM_SELFCHECK_HOUR_UTC = 4
REDTEAM_SELFCHECK_MINUTE_UTC = 10

_PRINCIPAL = "jarvis-worker"


def recovery_interval_seconds() -> int:
    raw = os.environ.get("JARVIS_RECOVERY_SCAN_INTERVAL")
    if not raw:
        return DEFAULT_RECOVERY_INTERVAL_SECONDS
    try:
        interval = int(raw)
    except ValueError as exc:
        raise ValueError(
            f"JARVIS_RECOVERY_SCAN_INTERVAL must be an integer, got {raw!r}"
        ) from exc
    if interval < MIN_RECOVERY_INTERVAL_SECONDS:
        raise ValueError(
            f"JARVIS_RECOVERY_SCAN_INTERVAL must be >= "
            f"{MIN_RECOVERY_INTERVAL_SECONDS}s, got {interval}"
        )
    return interval


def _audit(action: str, outcome: str, details: Dict[str, Any],
           correlation_id: Optional[str] = None) -> None:
    # 审计失败 = 作业失败，绝不吞异常（fail-closed，与迁移前一致）。
    log_event(
        AuditEventType.STATE_CHANGE,
        _PRINCIPAL,
        AuditScope.L1,
        outcome,
        details={"action": action, **details},
        correlation_id=correlation_id,
    )


# ---------------------------------------------------------------- 作业本体
# correlation id 由调用方传（本地链用 uuid），审计事件名逐字稳定。


async def run_recovery_scan(
    older_than_seconds: float = 0.0,
    journal_path: Optional[str] = None,
    task_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Scan the execution journal for crashed, unfinished executions."""
    task_id = task_id or uuid.uuid4().hex
    journal = get_execution_journal(journal_path)
    try:
        scanned = journal.incomplete_executions(
            older_than_seconds=older_than_seconds or None
        )
    except Exception as exc:
        _audit(
            "recovery_scan.failed",
            "failure",
            {"task_id": task_id, "error": str(exc)},
            task_id,
        )
        raise

    payload = {
        "task_id": task_id,
        "journal_path": journal.db_path,
        "count": len(scanned),
        "executions": [
            {
                "execution_id": item.execution_id,
                "started_at": item.started_at,
                "last_event_at": item.last_event_at,
                "last_event_type": item.last_event_type,
                "age_seconds": item.age_seconds,
                "in_flight_tasks": list(item.in_flight_tasks),
                "completed_tasks": list(item.completed_tasks),
                "failed_tasks": list(item.failed_tasks),
            }
            for item in scanned
        ],
    }
    _audit(
        "recovery_scan.completed",
        "success" if not scanned else "attention",
        {"task_id": task_id, "count": len(scanned)},
        task_id,
    )
    return payload


async def run_audit_reconciliation(
    report_path: Optional[str] = None,
    data_dir: Optional[str] = None,
    task_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Nightly reconciliation: approval decisions vs audit rows.

    Read-only over the workflow store + audit chain; REPORTS gaps, never
    writes audit rows (a missing decided event cannot be backfilled — the
    hash chain forbids it). Critical gaps do not raise: the report file +
    ERROR log is the signal. Infrastructure failure DOES raise — a nightly
    job that cannot see the data must fail loudly, not report "zero gaps"
    (LocalScheduler then retries and finally dead-letters it).
    """
    from src.workflow.audit_reconciliation import run_nightly

    task_id = task_id or uuid.uuid4().hex
    _audit(
        "audit_reconciliation.started",
        "started",
        {"task_id": task_id},
        task_id,
    )
    try:
        outcome = await asyncio.to_thread(
            run_nightly, report_path=report_path, data_dir=data_dir
        )
    except Exception as exc:
        _audit(
            "audit_reconciliation.failed",
            "failure",
            {"task_id": task_id, "error": str(exc)},
            task_id,
        )
        raise
    report = outcome["report"]
    counts = report["counts"]
    _audit(
        "audit_reconciliation.completed",
        "attention" if counts["critical"] else "success",
        {
            "task_id": task_id,
            "checked": report["totals"]["checked"],
            "gaps": counts["total"],
            "critical": counts["critical"],
            "warning": counts["warning"],
            "report_path": outcome["report_path"],
        },
        task_id,
    )
    return {
        "task_id": task_id,
        "report_path": outcome["report_path"],
        "counts": counts,
        "totals": report["totals"],
    }


# ------------------------------------------------------- LocalScheduler 链


def _as_utc(now: datetime) -> datetime:
    """naive 按 UTC 理解（排程器时钟就是 naive UTC），aware 转 UTC。"""
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


def recovery_slot(now: datetime, interval_seconds: int) -> int:
    """时间 slot 编号：floor(epoch / interval)，重启不产生新链。"""
    return int(_as_utc(now).timestamp() // interval_seconds)


def recovery_job_key(slot: int) -> str:
    return f"{RECOVERY_SCAN_KEY_PREFIX}:{slot}"


def recovery_slot_start(slot: int, interval_seconds: int) -> datetime:
    """slot 起点（aware UTC）；入队时排程器转 naive UTC 存库。"""
    return datetime.fromtimestamp(slot * interval_seconds, tz=timezone.utc)


def next_audit_reconciliation_run(now: Optional[datetime] = None) -> datetime:
    """下一个 03:30 **UTC**（aware）；恰在 03:30 时取次日。"""
    current = _as_utc(now) if now is not None else datetime.now(timezone.utc)
    target = current.replace(
        hour=AUDIT_RECONCILIATION_HOUR_UTC,
        minute=AUDIT_RECONCILIATION_MINUTE_UTC,
        second=0,
        microsecond=0,
    )
    if target <= current:
        target += timedelta(days=1)
    return target


def audit_reconciliation_job_key(run_at: datetime) -> str:
    """按目标日期（UTC）派生：seed 与自续排同 key，不会同一天跑两次。"""
    return f"{AUDIT_RECONCILIATION_KEY_PREFIX}:{_as_utc(run_at).date().isoformat()}"


def next_redteam_selfcheck_run(now: Optional[datetime] = None) -> datetime:
    """下一个 04:10 **UTC**（aware）；恰在 04:10 时取次日。"""
    current = _as_utc(now) if now is not None else datetime.now(timezone.utc)
    target = current.replace(
        hour=REDTEAM_SELFCHECK_HOUR_UTC,
        minute=REDTEAM_SELFCHECK_MINUTE_UTC,
        second=0,
        microsecond=0,
    )
    if target <= current:
        target += timedelta(days=1)
    return target


def redteam_selfcheck_job_key(run_at: datetime) -> str:
    return f"{REDTEAM_SELFCHECK_KEY_PREFIX}:{_as_utc(run_at).date().isoformat()}"


async def _enqueue_recovery_slot(
    scheduler: "LocalScheduler", slot: int, interval: int, run_at: datetime
) -> int:
    return await scheduler.enqueue_async(
        RECOVERY_SCAN_JOB,
        run_at=run_at,
        job_key=recovery_job_key(slot),
        payload={"interval_seconds": interval, "slot": slot},
        reentrant=True,
        space_id=None,
    )


async def recovery_scan_local(
    scheduler: "LocalScheduler",
    interval_seconds: Optional[float] = None,
    slot: Optional[int] = None,
    **_: Any,
) -> Dict[str, Any]:
    """跑一次恢复扫描；先排下一 slot 再干活（retention 先例）。

    失败时本行由排程器退避重试，下一 slot 已在队（重试时重复入队被
    job_key 去重），不断链。
    """
    interval = (
        recovery_interval_seconds()
        if interval_seconds is None
        else int(interval_seconds)
    )
    if interval < MIN_RECOVERY_INTERVAL_SECONDS:
        raise ValueError(
            f"interval_seconds must be >= {MIN_RECOVERY_INTERVAL_SECONDS}"
        )
    now = scheduler.now()
    # 下一 slot 按 max(当前 slot, 本行 slot)+1 派生：本行被提前执行
    # （时钟回拨/人工提前触发）时，只按 now 派生会与本行同 key 被去重，
    # 完成后零 pending、链静默死亡至重启 seed（soak 2026-12-17 实证）。
    next_slot = recovery_slot(now, interval) + 1
    if slot is not None:
        next_slot = max(next_slot, int(slot) + 1)
    next_run_at = recovery_slot_start(next_slot, interval)
    await _enqueue_recovery_slot(scheduler, next_slot, interval, next_run_at)
    result = await run_recovery_scan(older_than_seconds=0.0)
    return {**result, "next_run_at": next_run_at.isoformat()}


async def audit_reconciliation_local(
    scheduler: "LocalScheduler",
    target_date: Optional[str] = None,
    **_: Any,
) -> Dict[str, Any]:
    """跑一次夜对账；先排下一天 03:30 UTC 再干活，失败不断链。

    下一次按 max(下一个 03:30, 本行 target_date 次日 03:30) 派生：
    本行被提前执行（时钟回拨/人工提前触发/redrive 提前）时，只按
    now 派生会与本行同 job_key 被去重，完成后零 pending、链静默
    死亡至重启 seed（soak 2026-12-17 实证）。旧行 payload 无
    target_date 时退回 now 派生（原行为）。
    """
    next_run_at = next_audit_reconciliation_run(scheduler.now())
    if target_date:
        try:
            own = datetime.fromisoformat(str(target_date)).date()
        except ValueError:
            own = None
        if own is not None:
            own_next = datetime(
                own.year, own.month, own.day,
                AUDIT_RECONCILIATION_HOUR_UTC, AUDIT_RECONCILIATION_MINUTE_UTC,
                tzinfo=timezone.utc,
            ) + timedelta(days=1)
            next_run_at = max(next_run_at, own_next)
    await scheduler.enqueue_async(
        AUDIT_RECONCILIATION_JOB,
        run_at=next_run_at,
        job_key=audit_reconciliation_job_key(next_run_at),
        payload={"target_date": next_run_at.date().isoformat()},
        reentrant=True,
        space_id=None,
    )
    result = await run_audit_reconciliation()
    return {**result, "next_run_at": next_run_at.isoformat()}


async def redteam_selfcheck_local(
    scheduler: "LocalScheduler",
    target_date: Optional[str] = None,
    **_: Any,
) -> Dict[str, Any]:
    """跑一次自我红队安检；先排下一天 04:10 UTC 再干活，失败不断链。

    只进程内打自有权威（security.redteam_selfcheck），发现自动建
    修复任务进单一账本。安检自身 error 如实抛给排程器重试/死信，
    不冒充通过。
    """
    next_run_at = next_redteam_selfcheck_run(scheduler.now())
    if target_date:
        try:
            own = datetime.fromisoformat(str(target_date)).date()
        except ValueError:
            own = None
        if own is not None:
            own_next = datetime(
                own.year, own.month, own.day,
                REDTEAM_SELFCHECK_HOUR_UTC, REDTEAM_SELFCHECK_MINUTE_UTC,
                tzinfo=timezone.utc,
            ) + timedelta(days=1)
            next_run_at = max(next_run_at, own_next)
    await scheduler.enqueue_async(
        REDTEAM_SELFCHECK_JOB,
        run_at=next_run_at,
        job_key=redteam_selfcheck_job_key(next_run_at),
        payload={"target_date": next_run_at.date().isoformat()},
        reentrant=True,
        space_id=None,
    )
    from src.security.redteam_selfcheck import run_selfcheck

    result = await asyncio.to_thread(run_selfcheck)
    if result["state"] == "error":
        raise RuntimeError(f"redteam selfcheck error: {result['errors']}")
    return {**result, "next_run_at": next_run_at.isoformat()}


def register_system_jobs(scheduler: "LocalScheduler") -> List[str]:
    """注册系统作业（幂等）。作业只读/写报告文件，可重入。"""
    async def _recovery(interval_seconds: Optional[float] = None,
                        slot: Optional[int] = None, **payload: Any) -> Dict[str, Any]:
        return await recovery_scan_local(
            scheduler, interval_seconds=interval_seconds, slot=slot, **payload
        )

    async def _audit(target_date: Optional[str] = None,
                     **payload: Any) -> Dict[str, Any]:
        return await audit_reconciliation_local(
            scheduler, target_date=target_date, **payload
        )

    async def _redteam(target_date: Optional[str] = None,
                       **payload: Any) -> Dict[str, Any]:
        return await redteam_selfcheck_local(
            scheduler, target_date=target_date, **payload
        )

    # 同名作业默认串行（concurrency_key=job_name），不会自己跟自己重叠。
    scheduler.register(RECOVERY_SCAN_JOB, _recovery, reentrant=True)
    scheduler.register(AUDIT_RECONCILIATION_JOB, _audit, reentrant=True)
    scheduler.register(REDTEAM_SELFCHECK_JOB, _redteam, reentrant=True)
    return [RECOVERY_SCAN_JOB, AUDIT_RECONCILIATION_JOB,
            REDTEAM_SELFCHECK_JOB]


def seed_system_jobs(scheduler: "LocalScheduler") -> List[int]:
    """播种两条链（幂等）。

    recovery 首行排在当前 slot 立即执行（启动恢复扫描语义），同 slot 重复 seed 返回同一行；
    audit 排到下一个 03:30 UTC，job_key 按日期派生。
    """
    interval = recovery_interval_seconds()
    now = scheduler.now()
    slot = recovery_slot(now, interval)
    recovery_id = scheduler.enqueue(
        RECOVERY_SCAN_JOB,
        run_at=now,
        job_key=recovery_job_key(slot),
        payload={"interval_seconds": interval, "slot": slot},
        reentrant=True,
        space_id=None,
    )
    audit_run_at = next_audit_reconciliation_run(now)
    audit_id = scheduler.enqueue(
        AUDIT_RECONCILIATION_JOB,
        run_at=audit_run_at,
        job_key=audit_reconciliation_job_key(audit_run_at),
        payload={"target_date": audit_run_at.date().isoformat()},
        reentrant=True,
        space_id=None,
    )
    redteam_run_at = next_redteam_selfcheck_run(now)
    redteam_id = scheduler.enqueue(
        REDTEAM_SELFCHECK_JOB,
        run_at=redteam_run_at,
        job_key=redteam_selfcheck_job_key(redteam_run_at),
        payload={"target_date": redteam_run_at.date().isoformat()},
        reentrant=True,
        space_id=None,
    )
    return [recovery_id, audit_id, redteam_id]
