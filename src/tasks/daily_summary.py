"""S3-4 daily activity summary (human-language daily report).

Sources = audit chain + usage ledger only (spec section 8: no new
statistics system). The archive follows the morning-brief pattern:
``YYYY-MM-DD.md`` per day plus ``runs.jsonl`` under
``data/daily_summaries`` (override JARVIS_DAILY_SUMMARY_DIR).
Scheduled daily via LocalScheduler (register/seed below, wired in
local_handlers with failure isolation) and available on demand via
the ops-console gateway.
"""
from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.common.engines import data_dir
from src.common.env_parse import env_hour
from src.tasks.job_blocking import run_job_blocking
from src.tasks.reminder_time import daily_job_key, register_daily_job, seed_daily_job
from src.tasks.dated_archive import DatedArchive

logger = logging.getLogger("jarvis.tasks.daily_summary")

DAILY_SUMMARY_JOB = "jarvis.daily_summary.daily"
DAILY_SUMMARY_KEY_PREFIX = "jarvis.daily_summary.daily"
ARCHIVE_DIR_ENV = "JARVIS_DAILY_SUMMARY_DIR"
HOUR_ENV = "JARVIS_DAILY_SUMMARY_HOUR"
DEFAULT_HOUR = 21


# ---------------------------------------------------------------------------
# Daily summary judgement adapter (dual-engine fifty-seventh A): the
# one-day aggregation judgement lives ONLY in the TS core
# sidecar/src/daily-summary.ts; this module keeps the data sources,
# archive/scheduler, owner-text rendering and bot names as single
# truth and passes typed facts only (is-target-day booleans, numeric
# value facts, identity-encoded bot codes with sort ranks, system
# outcome/event-type strings) -- never a bot name, item id/title,
# audit principal or credential. Core unavailable fails closed
# (raises); no summary verdict is fabricated and no Python fallback
# judgement runs.
# ---------------------------------------------------------------------------

def _daily_summary_facts(ops: Any, target: str, rows: Any, events: Any,
                         blocked_events: Any) -> Any:
    """Shape conversion: rows/events -> typed facts, no judgement.

    Returns (params, bot_names); bot names identity-encode to
    first-appearance codes plus name sort rank, mirroring the ops
    token-report adapter. Non-string outcome/event-type send ""
    and a non-string blocked label sends its string form (typed
    surface registered in the TS core header).
    """
    bot_codes: Dict[str, int] = {}
    bot_names: List[str] = []
    row_facts = []
    for row in rows:
        actor = row.get("actor")
        name = str(actor) if actor else ""
        if name not in bot_codes:
            bot_codes[name] = len(bot_names)
            bot_names.append(name)
        row_facts.append({
            "is_target": ops._row_day(row) == target,
            "total": ops._overview_fact(row.get("total_tokens")),
            "tokens_in": ops._overview_fact(row.get("tokens_in")),
            "tokens_out": ops._overview_fact(row.get("tokens_out")),
            "actor_code": bot_codes[name],
            "actor_truthy": bool(actor),
        })
    bot_rank = {name: i for i, name in enumerate(sorted(bot_names))}
    for fact in row_facts:
        fact["actor_rank"] = bot_rank[bot_names[fact["actor_code"]]]
    event_facts = []
    for event in events:
        try:
            event_day = datetime.fromtimestamp(
                float(event.get("timestamp")), tz=timezone.utc
            ).date().isoformat()
            is_target = event_day == target
        except Exception:  # noqa: BLE001 - unparseable ts: not target day
            is_target = False
        outcome = event.get("outcome")
        event_type = event.get("event_type")
        event_facts.append({
            "is_target": is_target,
            "outcome": outcome if isinstance(outcome, str) else "",
            "event_type": event_type if isinstance(event_type, str) else "",
        })
    blocked_initial = [
        label if isinstance(label, str) else str(label)
        for label in list(blocked_events or [])
    ]
    params = {"rows": row_facts, "events": event_facts,
              "blocked_initial": blocked_initial}
    return params, bot_names


def build_daily_summary(owner: str = "", *, day: Optional[str] = None,
                        usage_rows: Optional[List[Dict[str, Any]]] = None,
                        audit_events: Optional[List[Dict[str, Any]]] = None,
                        pending: Optional[Dict[str, List[Dict[str, Any]]]] = None,
                        blocked_events: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Build one day's summary payload + human text. All sources are
    injectable; defaults read the audit chain and usage ledger.

    Aggregation judgement is the TS daily-summary core's alone
    (see adapter note above); this function shapes typed facts,
    backfills bot names, reads pending through the ops inbox
    core, and renders the owner text from the verdict.
    """
    from src.ai import ops_console as ops
    from src.dual_engine.daily_summary import GLOBAL_SPACE, default_client

    target = day or datetime.now(timezone.utc).date().isoformat()
    rows = usage_rows if usage_rows is not None else ops._default_usage_rows()
    events = audit_events if audit_events is not None else ops._default_audit_events()
    params, bot_names = _daily_summary_facts(
        ops, target, rows, events, blocked_events)
    verdict = default_client().call("build", GLOBAL_SPACE, params)
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError}.get(error, ValueError)(
                   f"daily summary numeric conversion failed: {error}")
    bots_worked = [bot_names[code] for code in verdict["worked_bot_codes"]]
    done = list(verdict["jobs_done"])
    blocked = list(verdict["blocked_or_tripped"])
    tokens = ops._overview_int_from_decimal(str(verdict["tokens_used"]))
    pend = pending if pending is not None else ops._default_pending()
    pending_items = ops.inbox_view(pending=pend)["items"]
    payload: Dict[str, Any] = {
        "date": target,
        "worked_bots": bots_worked,
        "jobs_done": done,
        "outputs": verdict["outputs"],
        "tokens_used": tokens,
        "blocked_or_tripped": blocked,
        "pending_approvals": pending_items,
        "pending_count": len(pending_items),
    }
    ops.assert_owner_clean(payload)
    # R1 G3: the owner-facing text is a human-language summary, never a
    # machine sentence with raw audit event codes. Payload fields keep
    # the raw codes for machines; only ``text`` is humanised (human
    # name selection is the TS core's verdict).
    lines = [f"{target} 每日小结", ""]
    if done:
        lines.append("今天做了：" + "、".join(verdict["done_human"]) + "。")
    else:
        lines.append("今天做了：今天没有记录到完成的工作。")
    lines.append(f"产出：{payload['outputs']} 件，来自 {len(bots_worked)} 个助手。")
    lines.append(f"用量：{tokens} 个令牌。")
    if blocked:
        lines.append(
            "被拦下或触发保护："
            + "、".join(verdict["blocked_human"])
            + "。"
        )
    else:
        lines.append("被拦下或触发保护：今天没有被拦下的操作。")
    if pending_items:
        lines.append(f"等你处理：{len(pending_items)} 件。")
    else:
        lines.append("等你处理：没有等你处理的事。")
    payload["text"] = "\n".join(lines)
    return payload


def default_archive_dir() -> Path:
    raw = (os.environ.get(ARCHIVE_DIR_ENV) or "").strip()
    if raw:
        return Path(raw).expanduser()
    return data_dir() / "daily_summaries"


class DailySummaryArchive(DatedArchive):
    """日报按日存档 + 运行记录：``YYYY-MM-DD.md`` 与 ``runs.jsonl``。"""

    def __init__(self, root: Optional[Path] = None) -> None:
        super().__init__(root, default_archive_dir)


def run_daily_summary(owner: str = "", *, archive: Optional[DailySummaryArchive] = None,
                      notify: Optional[Callable[[str], bool]] = None,
                      **build_kwargs: Any) -> Dict[str, Any]:
    archive = archive or DailySummaryArchive()
    started = time.monotonic()
    record: Dict[str, Any] = {"status": "failed", "date": None, "delivered": False, "error": ""}
    try:
        payload = build_daily_summary(owner, **build_kwargs)
        path = archive.save(payload["date"], payload["text"])
        record.update({"status": "success", "date": payload["date"],
                       "archive_path": str(path), "summary": payload})
        if notify is not None:
            record["delivered"] = bool(notify(payload["text"]))
    except Exception as exc:  # noqa: BLE001 - failures are recorded, not silent
        record["error"] = f"{type(exc).__name__}: {exc}"
        logger.warning("daily summary run failed", exc_info=True)
    record["elapsed_ms"] = int((time.monotonic() - started) * 1000)
    try:
        archive.record_run({k: v for k, v in record.items() if k != "summary"})
    except Exception:  # noqa: BLE001
        logger.warning("daily summary run record failed", exc_info=True)
    return record


def summary_hour() -> int:
    return env_hour(HOUR_ENV, DEFAULT_HOUR)


def next_daily_summary_run(now: Optional[datetime] = None) -> datetime:
    from src.tasks.reminder_time import next_local_hour_run

    return next_local_hour_run(summary_hour(), now)


def daily_summary_job_key(run_at: datetime) -> str:
    return daily_job_key(DAILY_SUMMARY_KEY_PREFIX, run_at)


def _next_chain(now):
    """next_run + job_key 两次判定批处理（同步，run_job_blocking 用）。"""
    run_at = next_daily_summary_run(now)
    return run_at, daily_summary_job_key(run_at)


async def execute_daily_summary(scheduler: Any, **payload: Any) -> Dict[str, Any]:
    owner = str(payload.get("owner_account_id") or "")
    record = await run_job_blocking(run_daily_summary, owner)
    scheduler.audit_event(
        "local_scheduler.daily_summary",
        "success" if record.get("status") == "success" else "failure",
        {"date": record.get("date"), "scheduler_owner": scheduler.owner},
    )
    next_run_at, job_key = await run_job_blocking(
        _next_chain, scheduler.now())
    # 自调度入队走工作线程（Wave 4 P1(a)），不用同步 enqueue 堵事件循环。
    await scheduler.enqueue_async(DAILY_SUMMARY_JOB, run_at=next_run_at,
                                  job_key=job_key,
                                  payload={"owner_account_id": owner})
    return {**record, "next_run_at": next_run_at.isoformat()}


def register_daily_summary_jobs(scheduler: Any) -> List[str]:
    """注册每日作业处理器（唯一判定 register_daily_job，backend-five23）；
    只读+按日存档覆盖、聊天投递不可重复，故不标 reentrant。"""
    return register_daily_job(scheduler, DAILY_SUMMARY_JOB, execute_daily_summary)


def seed_daily_summary_jobs(
    scheduler: Any, *, now: Optional[datetime] = None
) -> int:
    """预约下一次每日作业（不是立刻跑）；同一天重复调用幂等。"""
    return seed_daily_job(
        scheduler, DAILY_SUMMARY_JOB, next_daily_summary_run,
        daily_summary_job_key, now)


__all__ = [
    "DAILY_SUMMARY_JOB", "DailySummaryArchive", "build_daily_summary",
    "execute_daily_summary", "register_daily_summary_jobs",
    "run_daily_summary", "seed_daily_summary_jobs",
]
