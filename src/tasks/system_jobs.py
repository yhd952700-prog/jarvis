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

时隙判定（naive/aware UTC 分支、recovery slot floor 除与 int 转换、
slot 起点乘积、job_key 前缀、audit 03:30 / redteam 04:10 UTC 次跑
与整点顺延、handler 自续排 next_slot / own-date max 派生）归 TS
唯一权威 ``sidecar/src/system-jobs-judgement.ts``（IPC
``system.jobs``，global_legacy 信封，172A），Python 旧判定已删。
本模块只做薄适配：按旧求值序提取 typed facts（探针异常有无、数值
事实、比较真值）送 TS 裁定，探针异常按 TS 选定的来源本地重抛；
datetime 探针、排程器、作业本体与审计留 Python 数据面。核心不可用
fail-closed 抛错，绝不本地编造 slot / 次跑时刻（宁可链停响亮报错，
不双 seed）。env 间隔解析留 Python。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from src.common.env_parse import env_failfast_int
from src.workers._support import PRINCIPAL as _PRINCIPAL  # - 旧名保留
from src.workers._support import audit as _audit
from src.dual_engine import system_jobs_judgement as _contract
from src.tasks.job_blocking import run_job_blocking
from src.tasks.journal import get_execution_journal
__all__ = ["_PRINCIPAL"]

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


def _jobs_judge(method, params):
    """One judgement call to the TS sole authority; fail closed."""
    return _contract.judge(method, params)


def _jobs_err(exc):
    return type(exc).__name__ if exc is not None else None


def _num_fact(value):
    """Exact int/bool/float numeric fact; None = probed path.

    Subclasses and other types keep their Python operator
    probes locally (data plane); the TS core selects the
    error source and int-conversion verdict for them.
    """
    if type(value) is bool or type(value) is int:
        return {"kind": "int", "value": str(int(value))}
    if type(value) is float:
        if value != value:
            return {"kind": "nan"}
        if value == float("inf"):
            return {"kind": "inf"}
        if value == float("-inf"):
            return {"kind": "neg_inf"}
        return {"kind": "float", "value": value}
    return None


def _fact_value(fact):
    if fact["kind"] == "int":
        return int(fact["value"])
    if fact["kind"] == "nan":
        return float("nan")
    if fact["kind"] == "inf":
        return float("inf")
    if fact["kind"] == "neg_inf":
        return float("-inf")
    return float(fact["value"])


def _raise_verdict_error(verdict):
    raise {
        "ValueError": ValueError,
        "OverflowError": OverflowError,
        "ZeroDivisionError": ZeroDivisionError,
    }[verdict["error_type"]](verdict["message"])


def recovery_interval_seconds() -> int:
    return env_failfast_int(
        "JARVIS_RECOVERY_SCAN_INTERVAL",
        DEFAULT_RECOVERY_INTERVAL_SECONDS,
        MIN_RECOVERY_INTERVAL_SECONDS,
        minimum_suffix="s, got {value}")


# ---------------------------------------------------------------- 作业本体
# correlation id 由调用方传（本地链用 uuid），审计事件名逐字稳定。


def _run_recovery_scan_sync(
    older_than_seconds: float = 0.0,
    journal_path: Optional[str] = None,
    task_id: Optional[str] = None,
) -> Dict[str, Any]:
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


async def run_recovery_scan(
    older_than_seconds: float = 0.0,
    journal_path: Optional[str] = None,
    task_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Scan the execution journal for crashed, unfinished executions.

    journal 同步扫描 + 审计在工作线程跑（CA：async handler 内
    同步重活/判定不得占网关事件循环）；语义/异常不变。
    """
    return await run_job_blocking(
        _run_recovery_scan_sync,
        older_than_seconds=older_than_seconds,
        journal_path=journal_path,
        task_id=task_id,
    )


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
        outcome = await run_job_blocking(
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
    """naive 按 UTC 理解（排程器时钟就是 naive UTC），aware 转 UTC。

    分支判定在 TS 核心；tzinfo/replace/astimezone 探针留本地。
    """
    tzinfo_exc = None
    tzinfo_none = False
    try:
        tzinfo_none = now.tzinfo is None
    except BaseException as exc:  # probe outcome; TS selects
        tzinfo_exc = exc
    verdict = _jobs_judge("as_utc", {
        "tzinfo_error": _jobs_err(tzinfo_exc),
        "tzinfo_none": tzinfo_none,
    })
    if verdict["action"] == "raise":
        raise tzinfo_exc
    if verdict["action"] == "replace":
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


def recovery_slot(now: datetime, interval_seconds: int) -> int:
    """时间 slot 编号：floor(epoch / interval)，重启不产生新链。

    floor 除与 int 转换判定在 TS 核心（Python float floor
    语义）；timestamp 探针与异类操作数运算符探针留本地。
    """
    utc = _as_utc(now)
    ts_value = None
    ts_exc = None
    try:
        ts_value = utc.timestamp()
    except BaseException as exc:  # probe outcome; TS selects
        ts_exc = exc
    ts_fact = _num_fact(ts_value) if ts_exc is None else None
    interval_fact = _num_fact(interval_seconds)
    if ts_exc is not None or (ts_fact is not None
                              and interval_fact is not None):
        verdict = _jobs_judge("slot", {
            "timestamp_error": _jobs_err(ts_exc),
            "mode": "standard",
            "ts": ts_fact,
            "interval": interval_fact,
        })
        if verdict["action"] == "raise":
            raise ts_exc
        if verdict["action"] == "raise_error":
            _raise_verdict_error(verdict)
        return int(verdict["value"])
    # Non-standard operand: Python operator probes stay local,
    # TS selects the error source / int conversion verdict.
    result = None
    floordiv_exc = None
    try:
        result = ts_value // interval_seconds
    except BaseException as exc:  # probe outcome; TS selects
        floordiv_exc = exc
    result_fact = _num_fact(result) if floordiv_exc is None else None
    int_value = None
    int_exc = None
    if floordiv_exc is None and result_fact is None:
        try:
            int_value = str(int(result))
        except BaseException as exc:  # probe outcome; TS selects
            int_exc = exc
    verdict = _jobs_judge("slot", {
        "mode": "probed",
        "floordiv_error": _jobs_err(floordiv_exc),
        "result": result_fact,
        "int_error": _jobs_err(int_exc),
        "int_value": int_value,
    })
    if verdict["action"] == "raise":
        raise {"floordiv": floordiv_exc, "int": int_exc}[verdict["source"]]
    if verdict["action"] == "raise_error":
        _raise_verdict_error(verdict)
    return int(verdict["value"])


def recovery_job_key(slot: int) -> str:
    from src.common.scheduler_value import judged_slot

    judged = judged_slot(slot)
    if judged is None:
        raise ValueError("invalid recovery slot")
    verdict = _jobs_judge("job_key", {"kind": "recovery"})
    return f"{verdict['prefix']}:{judged}"


def recovery_slot_start(slot: int, interval_seconds: int) -> datetime:
    """slot 起点（aware UTC）；入队时排程器转 naive UTC 存库。

    乘积判定在 TS 核心；fromtimestamp 转换与异类操作数
    运算符探针留本地。
    """
    slot_fact = _num_fact(slot)
    interval_fact = _num_fact(interval_seconds)
    if slot_fact is not None and interval_fact is not None:
        verdict = _jobs_judge("slot_start", {
            "mode": "standard",
            "slot": slot_fact,
            "interval": interval_fact,
        })
        if verdict["action"] == "raise_error":
            _raise_verdict_error(verdict)
        return datetime.fromtimestamp(
            _fact_value(verdict["value"]), tz=timezone.utc)
    product = None
    mul_exc = None
    try:
        product = slot * interval_seconds
    except BaseException as exc:  # probe outcome; TS selects
        mul_exc = exc
    verdict = _jobs_judge("slot_start", {
        "mode": "probed",
        "mul_error": _jobs_err(mul_exc),
    })
    if verdict["action"] == "raise":
        raise mul_exc
    return datetime.fromtimestamp(product, tz=timezone.utc)


def _next_utc_run(hour: int, minute: int, now: Optional[datetime] = None) -> datetime:
    """下一个 HH:MM **UTC** 唯一判定（backend-five23）：审计对账
    03:30 与红队自检 04:10 此前逐字复制；恰在整点取次日。

    判定在 TS 核心（172A）；replace/比较/+1 天探针留本地。
    """
    plan = _jobs_judge("next_run_plan", {"now_present": now is not None})
    current = (_as_utc(now) if plan["source"] == "given"
               else datetime.now(timezone.utc))
    target = None
    replace_exc = None
    try:
        target = current.replace(
            hour=hour, minute=minute, second=0, microsecond=0)
    except BaseException as exc:  # probe outcome; TS selects
        replace_exc = exc
    target_le = False
    cmp_exc = None
    if replace_exc is None:
        try:
            target_le = bool(target <= current)
        except BaseException as exc:  # probe outcome; TS selects
            cmp_exc = exc
    verdict = _jobs_judge("next_run", {
        "replace_error": _jobs_err(replace_exc),
        "cmp_error": _jobs_err(cmp_exc),
        "target_le_current": target_le,
    })
    if verdict["action"] == "raise":
        raise {"replace": replace_exc, "cmp": cmp_exc}[verdict["source"]]
    if verdict["action"] == "add_day":
        return target + timedelta(days=1)
    return target


def next_audit_reconciliation_run(now: Optional[datetime] = None) -> datetime:
    """下一个 03:30 **UTC**（aware）；恰在 03:30 时取次日。"""
    plan = _jobs_judge("daily_plan", {"kind": "audit"})
    return _next_utc_run(plan["hour"], plan["minute"], now)


def audit_reconciliation_job_key(run_at: datetime) -> str:
    """按目标日期（UTC）派生：seed 与自续排同 key，不会同一天跑两次。"""
    if type(run_at) is not datetime:
        raise ValueError("invalid run_at")
    utc = _as_utc(run_at)
    verdict = _jobs_judge("job_key", {"kind": "audit"})
    return f"{verdict['prefix']}:{utc.date().isoformat()}"


def next_redteam_selfcheck_run(now: Optional[datetime] = None) -> datetime:
    """下一个 04:10 **UTC**（aware）；恰在 04:10 时取次日。"""
    plan = _jobs_judge("daily_plan", {"kind": "redteam"})
    return _next_utc_run(plan["hour"], plan["minute"], now)


def redteam_selfcheck_job_key(run_at: datetime) -> str:
    if type(run_at) is not datetime:
        raise ValueError("invalid run_at")
    utc = _as_utc(run_at)
    verdict = _jobs_judge("job_key", {"kind": "redteam"})
    return f"{verdict['prefix']}:{utc.date().isoformat()}"


def _derive_next_slot(now, interval, slot) -> int:
    """自续排下一 slot 派生判定在 TS 核心：max(当前 slot, 本行
    slot)+1，本行被提前执行（时钟回拨/人工提前触发）时只按
    now 派生会与本行同 key 被去重、链静默死亡（soak
    2026-12-17 实证）。int(slot) 探针留本地。"""
    base_slot = recovery_slot(now, interval)
    from src.common.scheduler_value import judged_slot

    # Tampered stored slot reads absent (chain derives from
    # now) instead of crashing the self-renewing chain.
    judged_own = judged_slot(slot)
    own_slot = str(judged_own) if judged_own is not None else None
    int_exc = None
    slot = judged_own
    verdict = _jobs_judge("next_slot", {
        "base_slot": str(base_slot),
        "slot_present": slot is not None,
        "int_error": _jobs_err(int_exc),
        "own_slot": own_slot,
    })
    if verdict["action"] == "raise":
        raise int_exc
    return int(verdict["value"])


def _derive_next_daily(kind, now, target_date):
    """每日自续排次跑派生判定在 TS 核心：max(下一个 HH:MM,
    本行 target_date 次日 HH:MM)，提前执行时只按 now 派生会
    与本行同 job_key 被去重、链静默死亡（soak 2026-12-17
    实证）；target_date 不可解析（ValueError）退回 now 派生。
    解析/字段/构造/比较探针留本地。"""
    plan = _jobs_judge("daily_plan", {"kind": kind})
    base = _next_utc_run(plan["hour"], plan["minute"], now)
    from src.common.scheduler_value import judged_target_date

    # Tampered stored target_date reads absent (now-derivation)
    # instead of container repr / secret riding the chain.
    text = judged_target_date(target_date)
    bool_exc = None
    target_truthy = text is not None
    str_exc = None
    parse_exc = None
    parsed = None
    if bool_exc is None and target_truthy and str_exc is None:
        try:
            parsed = datetime.fromisoformat(text)
        except BaseException as exc:  # probe outcome; TS selects
            parse_exc = exc
    date_exc = None
    own = None
    if parse_exc is None and parsed is not None:
        try:
            own = parsed.date()
        except BaseException as exc:  # probe outcome; TS selects
            date_exc = exc
    fields_exc = None
    fields = None
    if own is not None and date_exc is None:
        try:
            fields = (own.year, own.month, own.day)
        except BaseException as exc:  # probe outcome; TS selects
            fields_exc = exc
    own_next = None
    own_next_exc = None
    if fields is not None and fields_exc is None:
        try:
            own_next = datetime(
                fields[0], fields[1], fields[2],
                plan["hour"], plan["minute"],
                tzinfo=timezone.utc,
            ) + timedelta(days=1)
        except BaseException as exc:  # probe outcome; TS selects
            own_next_exc = exc
    cmp_exc = None
    own_next_gt = False
    if own_next is not None and own_next_exc is None:
        try:
            own_next_gt = bool(own_next > base)
        except BaseException as exc:  # probe outcome; TS selects
            cmp_exc = exc
    verdict = _jobs_judge("daily_next", {
        "bool_error": _jobs_err(bool_exc),
        "target_truthy": target_truthy,
        "str_error": _jobs_err(str_exc),
        "parse_error": _jobs_err(parse_exc),
        "date_error": _jobs_err(date_exc),
        "fields_error": _jobs_err(fields_exc),
        "own_next_error": _jobs_err(own_next_exc),
        "cmp_error": _jobs_err(cmp_exc),
        "own_next_gt_base": own_next_gt,
    })
    if verdict["action"] == "raise":
        raise {
            "bool": bool_exc,
            "str": str_exc,
            "parse": parse_exc,
            "date": date_exc,
            "fields": fields_exc,
            "own_next": own_next_exc,
            "cmp": cmp_exc,
        }[verdict["source"]]
    if verdict["action"] == "return_own":
        return own_next
    return base


def _recovery_chain(now, interval, slot):
    """next_slot + 起点两次判定批处理（同步，run_job_blocking 用）。"""
    next_slot = _derive_next_slot(now, interval, slot)
    return next_slot, recovery_slot_start(next_slot, interval)


def _daily_chain(kind, now, target_date, job_key_fn):
    """每日 next_run + job_key 两次判定批处理（同步，run_job_blocking 用）。"""
    run_at = _derive_next_daily(kind, now, target_date)
    return run_at, job_key_fn(run_at)


async def _enqueue_recovery_slot(
    scheduler: "LocalScheduler", slot: int, interval: int, run_at: datetime
) -> int:
    job_key = await run_job_blocking(recovery_job_key, slot)
    return await scheduler.enqueue_async(
        RECOVERY_SCAN_JOB,
        run_at=run_at,
        job_key=job_key,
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
    from src.common.scheduler_value import judged_interval_seconds

    interval = (
        recovery_interval_seconds()
        if interval_seconds is None
        else judged_interval_seconds(
            interval_seconds,
            minimum=MIN_RECOVERY_INTERVAL_SECONDS)
    )
    if interval is None:
        raise ValueError(
            f"interval_seconds must be >= {MIN_RECOVERY_INTERVAL_SECONDS}"
        )
    next_slot, next_run_at = await run_job_blocking(
        _recovery_chain, scheduler.now(), interval, slot)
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
    next_run_at, job_key = await run_job_blocking(
        _daily_chain, "audit", scheduler.now(), target_date,
        audit_reconciliation_job_key)
    await scheduler.enqueue_async(
        AUDIT_RECONCILIATION_JOB,
        run_at=next_run_at,
        job_key=job_key,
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
    next_run_at, job_key = await run_job_blocking(
        _daily_chain, "redteam", scheduler.now(), target_date,
        redteam_selfcheck_job_key)
    await scheduler.enqueue_async(
        REDTEAM_SELFCHECK_JOB,
        run_at=next_run_at,
        job_key=job_key,
        payload={"target_date": next_run_at.date().isoformat()},
        reentrant=True,
        space_id=None,
    )
    from src.security.redteam_selfcheck import run_selfcheck

    result = await run_job_blocking(run_selfcheck)
    if result["state"] == "error":
        raise RuntimeError(f"redteam selfcheck error: {result['errors']}")
    return {**result, "next_run_at": next_run_at.isoformat()}


def register_system_jobs(scheduler: "LocalScheduler") -> List[str]:
    """注册系统作业（幂等）。作业只读/写报告文件，可重入。"""
    from src.common.scheduler_value import callable_attr_or_none

    if callable_attr_or_none(scheduler, "register") is None:
        raise ValueError("invalid scheduler")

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
    from src.common.scheduler_value import callable_attr_or_none

    if callable_attr_or_none(scheduler, "now") is None or \
            callable_attr_or_none(scheduler, "enqueue") is None:
        raise ValueError("invalid scheduler")
    interval = recovery_interval_seconds()
    now = scheduler.now()
    if type(now) is not datetime:
        raise ValueError("invalid scheduler clock")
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
