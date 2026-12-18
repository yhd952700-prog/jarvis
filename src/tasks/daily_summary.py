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

import asyncio
import json
import logging
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.common.engines import data_dir

logger = logging.getLogger("jarvis.tasks.daily_summary")

DAILY_SUMMARY_JOB = "jarvis.daily_summary.daily"
DAILY_SUMMARY_KEY_PREFIX = "jarvis.daily_summary.daily"
ARCHIVE_DIR_ENV = "JARVIS_DAILY_SUMMARY_DIR"
HOUR_ENV = "JARVIS_DAILY_SUMMARY_HOUR"
DEFAULT_HOUR = 21


def build_daily_summary(owner: str = "", *, day: Optional[str] = None,
                        usage_rows: Optional[List[Dict[str, Any]]] = None,
                        audit_events: Optional[List[Dict[str, Any]]] = None,
                        pending: Optional[Dict[str, List[Dict[str, Any]]]] = None,
                        blocked_events: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Build one day's summary payload + human text. All sources are
    injectable; defaults read the audit chain and usage ledger."""
    from src.ai import ops_console as ops

    target = day or datetime.now(timezone.utc).date().isoformat()
    rows = usage_rows if usage_rows is not None else ops._default_usage_rows()
    day_rows = [r for r in rows if ops._row_day(r) == target]
    tokens = sum(int(r.get("total_tokens") or (
        int(r.get("tokens_in") or 0) + int(r.get("tokens_out") or 0))) for r in day_rows)
    bots_worked = sorted({str(r.get("actor") or "") for r in day_rows if r.get("actor")})
    events = audit_events if audit_events is not None else ops._default_audit_events()
    done: List[str] = []
    blocked: List[str] = list((blocked_events or []))
    for event in events:
        ts = event.get("timestamp")
        try:
            event_day = datetime.fromtimestamp(float(ts), tz=timezone.utc).date().isoformat()
        except Exception:  # noqa: BLE001
            continue
        if event_day != target or event.get("event_type") == "state_change":
            continue
        label = str(event.get("event_type") or "")
        if str(event.get("outcome") or "") in ("deny", "denied", "blocked", "failure"):
            blocked.append(label)
        elif label and label not in done:
            done.append(label)
    pend = pending if pending is not None else ops._default_pending()
    pending_items = ops.inbox_view(pending=pend)["items"]
    payload: Dict[str, Any] = {
        "date": target,
        "worked_bots": bots_worked,
        "jobs_done": done,
        "outputs": len(day_rows),
        "tokens_used": tokens,
        "blocked_or_tripped": sorted(set(blocked)),
        "pending_approvals": pending_items,
        "pending_count": len(pending_items),
    }
    ops.assert_owner_clean(payload)
    # R1 G3: the owner-facing text is a human-language summary, never a
    # machine sentence with raw audit event codes. Payload fields keep
    # the raw codes for machines; only ``text`` is humanised.
    lines = [f"{target} 每日小结", ""]
    if done:
        lines.append("今天做了：" + "、".join(_human_event_names(done, limit=10)) + "。")
    else:
        lines.append("今天做了：今天没有记录到完成的工作。")
    lines.append(f"产出：{payload['outputs']} 件，来自 {len(bots_worked)} 个助手。")
    lines.append(f"用量：{tokens} 个令牌。")
    if blocked:
        lines.append(
            "被拦下或触发保护："
            + "、".join(_human_event_names(sorted(set(blocked)), limit=10))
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


#: 审计事件码 -> 人话（每日小结专用口径；未登记的码归「其他操作」，
#: 绝不把内部码原样写给机主看）。
EVENT_TYPE_LABELS = {
    "access_allowed": "放行访问",
    "access_check": "访问检查",
    "access_denied": "拒绝访问",
    "authority_confirm_disabled": "关闭权限确认",
    "authority_confirm_restored": "恢复权限确认",
    "authority_irreversible_allowed": "放行不可逆操作",
    "authority_mode_changed": "权限模式变更",
    "authority_protected_path_denied": "拦截受保护路径",
    "authority_protected_path_touched": "触碰受保护路径",
    "automation_action": "自动操作",
    "automation_observation": "自动观察",
    "conditional_access": "条件放行",
    "deferred_access": "延后放行",
    "goal_control": "目标管理",
    "host_command_executed": "执行主机命令",
    "human_sovereignty_override": "机主越级处置",
    "kernel_implementation": "内核实现变更",
    "kernel_status": "内核状态检查",
    "login_throttled": "登录限流",
    "permission_check": "权限核查",
    "phase_gate": "阶段门禁",
    "plugin_lifecycle": "插件启停",
    "policy_eval": "策略评估",
    "role_grant": "授予角色",
    "role_revoke": "收回角色",
    "state_change": "状态变更",
}


def _human_event_names(codes: List[str], *, limit: int = 10) -> List[str]:
    """Map audit event codes to human labels, deduped, order-stable."""
    names: List[str] = []
    for code in codes:
        name = EVENT_TYPE_LABELS.get(str(code), "其他操作")
        if name not in names:
            names.append(name)
        if len(names) >= limit:
            break
    return names


def default_archive_dir() -> Path:
    raw = (os.environ.get(ARCHIVE_DIR_ENV) or "").strip()
    if raw:
        return Path(raw).expanduser()
    return data_dir() / "daily_summaries"


class DailySummaryArchive:
    def __init__(self, root: Optional[Path] = None) -> None:
        self.root = Path(root) if root is not None else default_archive_dir()

    def save(self, date_str: str, text: str) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / f"{date_str}.md"
        path.write_text(text, encoding="utf-8")
        return path

    def load(self, date_str: str) -> Optional[str]:
        path = self.root / f"{date_str}.md"
        return path.read_text(encoding="utf-8") if path.exists() else None

    def list_dates(self) -> List[str]:
        if not self.root.exists():
            return []
        return sorted(p.stem for p in self.root.glob("*.md") if p.is_file())

    def record_run(self, record: Dict[str, Any]) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / "runs.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return path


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
    raw = (os.environ.get(HOUR_ENV) or "").strip()
    try:
        value = int(raw)
        return value if 0 <= value <= 23 else DEFAULT_HOUR
    except (TypeError, ValueError):
        return DEFAULT_HOUR


def next_daily_summary_run(now: Optional[datetime] = None) -> datetime:
    from src.tasks.reminder_time import local_timezone

    tz = local_timezone()
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    current = current.astimezone(tz)
    target = current.replace(hour=summary_hour(), minute=0, second=0, microsecond=0)
    if target <= current:
        target += timedelta(days=1)
    return target


def daily_summary_job_key(run_at: datetime) -> str:
    return f"{DAILY_SUMMARY_KEY_PREFIX}:{run_at.date().isoformat()}"


async def execute_daily_summary(scheduler: Any, **payload: Any) -> Dict[str, Any]:
    owner = str(payload.get("owner_account_id") or "")
    record = await asyncio.to_thread(run_daily_summary, owner)
    scheduler.audit_event(
        "local_scheduler.daily_summary",
        "success" if record.get("status") == "success" else "failure",
        {"date": record.get("date"), "scheduler_owner": scheduler.owner},
    )
    next_run_at = next_daily_summary_run(scheduler.now())
    # 自调度入队走工作线程（Wave 4 P1(a)），不用同步 enqueue 堵事件循环。
    await scheduler.enqueue_async(DAILY_SUMMARY_JOB, run_at=next_run_at,
                                  job_key=daily_summary_job_key(next_run_at),
                                  payload={"owner_account_id": owner})
    return {**record, "next_run_at": next_run_at.isoformat()}


def register_daily_summary_jobs(scheduler: Any) -> List[str]:
    async def handler(**payload: Any) -> Dict[str, Any]:
        return await execute_daily_summary(scheduler, **payload)

    scheduler.register(DAILY_SUMMARY_JOB, handler)
    return scheduler.registered_jobs()


def seed_daily_summary_jobs(scheduler: Any, *, now: Optional[datetime] = None) -> int:
    run_at = next_daily_summary_run(now or scheduler.now())
    return scheduler.enqueue(DAILY_SUMMARY_JOB, run_at=run_at,
                             job_key=daily_summary_job_key(run_at), payload={})


__all__ = [
    "DAILY_SUMMARY_JOB", "DailySummaryArchive", "build_daily_summary",
    "execute_daily_summary", "register_daily_summary_jobs",
    "run_daily_summary", "seed_daily_summary_jobs",
]
