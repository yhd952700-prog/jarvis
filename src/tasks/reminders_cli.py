"""提醒的命令行只读入口（``python -m src.reminders ...``）。

用户和排查的人不必打开界面、也不必先问贾维斯，就能看到提醒的真实状态：
``list`` / ``failures`` / ``history``。三条命令全部只读：不创建、不修改、
不取消提醒，也不写投递记录；需要改提醒仍然走对话。

数据库路径与运行时完全一致：提醒库走 ``reminders.default_reminders_db()``
（数据根 → 工作区根 → 旧位置，必要时先迁移），排程器库走
``local_scheduler.default_scheduler_db()``（由排程器进程定义，CLI 只跟随，
不另搬一份，避免两套并存），所以看到的就是排程器进程正在用的那份数据。
``--json`` 输出稳定结构，方便以后做界面或监控。
"""

from __future__ import annotations

import argparse
import json
import operator
import os
import sqlite3
import sys
from datetime import UTC, datetime
from typing import Any

from src.common.cli_value import argv_or_raise
from src.tasks.local_scheduler import LocalScheduler, default_scheduler_db
from src.tasks.reminder_time import WEEKDAY_NAMES, local_timezone
from src.tasks.reminders import (
    DIGEST_REMINDER_ID,
    REMINDER_DIGEST_JOB,
    REMINDER_FIRE_JOB,
    ReminderStore,
    default_reminders_db,
)

DEFAULT_LIST_LIMIT = 10000
DEFAULT_FAILURES_LIMIT = 50
DEFAULT_HISTORY_LIMIT = 20

# Dual-engine 154A: reminders CLI judgement sole
# authority is the TS core
# sidecar/src/reminders-cli-judgement.ts (IPC
# reminders.cli, global_legacy envelope); this
# module only extracts typed facts
# (equality/truthiness/lookup probe outcomes,
# sort-key ranks and numeric facts, int conversion
# outcomes, limit index probes) and refills
# reminder titles, user ids and error text
# locally -- original text never crosses IPC.
# Argparse registration/dispatch, SQLite store
# queries, local timezone formatting and text/JSON
# rendering stay Python data plane; core
# unavailable fails closed, no reminder verdict is
# fabricated.

_ERROR_TYPES = {
    "TypeError": TypeError,
    "ValueError": ValueError,
    "KeyError": KeyError,
    "AttributeError": AttributeError,
    "OverflowError": OverflowError,
    "ZeroDivisionError": ZeroDivisionError,
    "RecursionError": RecursionError,
    "RuntimeError": RuntimeError,
    "IndexError": IndexError,
    "LookupError": LookupError,
    "ArithmeticError": ArithmeticError,
}


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import reminders_cli as contract

    verdict = contract.judge(method, contract.GLOBAL_SPACE, params)
    error = verdict.get("error")
    if error:
        raise _ERROR_TYPES.get(error, ValueError)(
            f"reminders cli judgement: {error} in reminder data")
    return verdict


def _probe(fn: Any) -> tuple[Any, str | None]:
    """Run one typed-fact probe; capture outcome, never judge."""
    try:
        return fn(), None
    except Exception as exc:
        return None, type(exc).__name__


def _truthy(value: Any) -> tuple[bool, str | None]:
    result, error = _probe(lambda: bool(value))
    return bool(result), error


def _eq(value: Any, target: Any) -> tuple[bool, str | None]:
    result, error = _probe(lambda: bool(value == target))
    return bool(result), error


def _int_fact(fn: Any) -> dict[str, Any]:
    value, error = _probe(fn)
    if error:
        return {"value": None, "error": error}
    return {"value": str(value), "error": None}


def _amount_fact(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"kind": "bool", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"kind": "int", "value": str(value)}
    if isinstance(value, float):
        return {"kind": "float", "value": repr(value)}
    return {"kind": "bad", "value": ""}


def _key_fact(value: Any, error: str | None,
              ranks: dict[str, int]) -> dict[str, Any]:
    if error:
        return {"kind": "other", "rank": 0, "num": None, "error": error}
    if isinstance(value, str):
        return {"kind": "str", "rank": ranks[value], "num": None,
                "error": None}
    if isinstance(value, (bool, int, float)):
        return {"kind": "num", "rank": 0, "num": _amount_fact(value),
                "error": None}
    if value is None:
        return {"kind": "none", "rank": 0, "num": None, "error": None}
    return {"kind": "other", "rank": 0, "num": None, "error": None}


def _ranks(values: list[Any]) -> dict[str, int]:
    return {value: rank for rank, value in
            enumerate(sorted({v for v in values if isinstance(v, str)}))}


def _limit_fact(limit: Any) -> dict[str, Any]:
    value, error = _probe(lambda: operator.index(limit))
    return {"limit_index": None if error else str(value),
            "limit_error": error}


def _title_source(reminder_id: Any,
                  titles: dict[str, str]) -> tuple[str, str | None]:
    """Typed display-title fact; the title text stays local."""
    text, error = _probe(lambda: str(reminder_id))
    if error:
        return "missing", error
    eq, error = _eq(text, DIGEST_REMINDER_ID)
    if error:
        return "missing", error
    if eq:
        return "digest", None
    present, error = _probe(lambda: text in titles)
    if error:
        return "missing", error
    return ("title" if present else "missing"), None


def _display_title(source: str, reminder_id: Any,
                   titles: dict[str, str]) -> str:
    if source == "digest":
        return "错过提醒汇总"
    if source == "title":
        return titles[str(reminder_id)]
    return "（提醒记录已不存在）"


def _reminders_db(args: argparse.Namespace) -> str:
    """与提醒运行时同一个入口（含旧位置一次性迁移），不另拼路径。"""
    return getattr(args, "db", None) or default_reminders_db()


def _scheduler_db(args: argparse.Namespace) -> str:
    """排程器库落点由 ``local_scheduler`` 定义，CLI 只跟随同一函数。"""
    return getattr(args, "scheduler_db", None) or default_scheduler_db()


def _local(
    value: Any, tz, *, with_weekday: bool = False
) -> str | None:
    """把库里存的 naive UTC ISO 转成本地可读时间。"""
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return str(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    local = parsed.astimezone(tz)
    text = local.strftime("%Y-%m-%d %H:%M")
    if with_weekday:
        text += f"（周{WEEKDAY_NAMES[local.weekday()]}）"
    return text


def _collect_reminders(
    store: ReminderStore, users: list[str]
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for user_id in users:
        records.extend(store.list(user_id, limit=DEFAULT_LIST_LIMIT))
    return records


def _reminder_items(
    store: ReminderStore, users: list[str], tz
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    summary = store.delivery_status_counts()
    records = _collect_reminders(store, users)
    created_keys = []
    id_keys = []
    for record in records:
        created_keys.append(
            _probe(lambda r=record: r.get("created_at") or ""))
        id_keys.append(_probe(lambda r=record: r.get("id") or ""))
    created_ranks = _ranks([v for v, _ in created_keys])
    id_ranks = _ranks([v for v, _ in id_keys])
    facts = []
    for index, record in enumerate(records):
        counts, counts_error = _probe(
            lambda r=record: summary.get(str(r["id"]), {}))
        if counts_error:
            counts = {}
        status = record.get("status")
        cancelled, cancelled_error = _eq(status, "cancelled")
        completed, completed_error = _eq(status, "completed")
        active, active_error = _eq(status, "active")
        missed_value, missed_get_error = _probe(
            lambda c=counts: c.get("missed"))
        delivered_value, delivered_get_error = _probe(
            lambda c=counts: c.get("delivered"))
        missed_truthy, missed_truthy_error = _truthy(missed_value)
        delivered_truthy, delivered_truthy_error = _truthy(delivered_value)
        repeat_kind = record.get("repeat_kind")
        daily, daily_error = _eq(repeat_kind, "daily")
        weekly, weekly_error = _eq(repeat_kind, "weekly")

        def _field_error(r=record):
            for field in ("id", "user_id", "title", "status"):
                r[field]
            r.get("repeat_kind")
            r.get("run_at")
            r.get("last_fired_at")
            r.get("last_error")

        _, field_error = _probe(_field_error)
        facts.append({
            "created": _key_fact(*created_keys[index], created_ranks),
            "idkey": _key_fact(*id_keys[index], id_ranks),
            "counts_error": counts_error,
            "status_cancelled": cancelled,
            "status_cancelled_error": cancelled_error,
            "status_completed": completed,
            "status_completed_error": completed_error,
            "status_active": active,
            "status_active_error": active_error,
            "missed_truthy": missed_truthy,
            "missed_truthy_error": missed_get_error or missed_truthy_error,
            "delivered_truthy": delivered_truthy,
            "delivered_truthy_error":
                delivered_get_error or delivered_truthy_error,
            "missed_int": _int_fact(
                lambda c=counts: int(c.get("missed", 0))),
            "delivered_int": _int_fact(
                lambda c=counts: int(c.get("delivered", 0))),
            "repeat_daily": daily,
            "repeat_daily_error": daily_error,
            "repeat_weekly": weekly,
            "repeat_weekly_error": weekly_error,
            "hour_int": _int_fact(lambda r=record: int(r["hour"])),
            "minute_int": _int_fact(lambda r=record: int(r["minute"])),
            "weekday_int": _int_fact(lambda r=record: int(r["weekday"])),
            "field_error": field_error,
        })
    verdict = _judge("list", {"items": facts})
    items = []
    for position, index in enumerate(verdict["indices"]):
        record = records[index]
        active = verdict["actives"][position]
        items.append(
            {
                "id": record["id"],
                "user_id": record["user_id"],
                "title": record["title"],
                "status": record["status"],
                "status_label": verdict["status_labels"][position],
                "repeat": record.get("repeat_kind"),
                "repeat_label": verdict["repeat_labels"][position],
                "next_run_at": record.get("run_at") if active else None,
                "next_run_at_local": (
                    _local(record.get("run_at"), tz, with_weekday=True)
                    if active
                    else None
                ),
                "last_fired_at": record.get("last_fired_at"),
                "last_fired_at_local": _local(record.get("last_fired_at"), tz),
                "missed_count": int(verdict["missed_counts"][position]),
                "delivered_count": int(verdict["delivered_counts"][position]),
                "last_error": record.get("last_error"),
            }
        )
    return items, verdict["counts"]


def _title_map(
    store: ReminderStore | None, users: list[str]
) -> dict[str, str]:
    if store is None:
        return {}
    titles: dict[str, str] = {}
    for user_id in users:
        for record in store.list(user_id, limit=DEFAULT_LIST_LIMIT):
            titles[str(record["id"])] = str(record["title"])
    return titles


def _failed_delivery_items(
    store: ReminderStore | None,
    users: list[str],
    titles: dict[str, str],
    tz,
    limit: int,
) -> list[dict[str, Any]]:
    if store is None:
        return []
    rows: list[dict[str, Any]] = []
    for user_id in users:
        rows.extend(store.list_deliveries(user_id, status="failed", limit=limit))
        # unknown：进程死在投递中途，无法确认是否响过。按"最多一次"不再重响，
        # 用户必须能在这里看到（否则就是静默漏响）。
        rows.extend(store.list_deliveries(user_id, status="unknown", limit=limit))
    facts = []
    for row in rows:
        source, title_error = _title_source(row.get("reminder_id"), titles)
        unknown, unknown_error = _eq(row.get("status"), "unknown")
        facts.append({
            "id_int": _int_fact(lambda r=row: int(r["id"])),
            "title_source": source,
            "title_error": title_error,
            "status_unknown": unknown,
            "status_unknown_error": unknown_error,
        })
    verdict = _judge("failures", {"rows": facts, **_limit_fact(limit)})
    return [
        {
            "delivery_id": rows[i]["id"],
            "reminder_id": rows[i]["reminder_id"],
            "user_id": rows[i]["user_id"],
            "title": _display_title(
                verdict["title_sources"][position],
                rows[i]["reminder_id"], titles),
            "occurrence": rows[i]["occurrence"],
            "fired_at": rows[i]["created_at"],
            "fired_at_local": _local(rows[i]["created_at"], tz),
            "status": rows[i].get("status"),
            "status_label": verdict["status_labels"][position],
            "reason": rows[i].get("error") or "",
            "channels": rows[i].get("channels") or [],
        }
        for position, i in enumerate(verdict["indices"])
    ]


def _dead_letter_items(
    scheduler_db: str, user_id: str | None, tz, limit: int
) -> list[dict[str, Any]]:
    if not os.path.exists(scheduler_db):
        return []
    scheduler = LocalScheduler(
        scheduler_db, audit_sink=lambda action, outcome, details: None
    )
    try:
        jobs = scheduler.list_dead_letters(limit=max(limit, 100))
    finally:
        scheduler.close()
    prepared = []
    for job in jobs:
        payload = job.get("payload") or {}
        prepared.append((job, payload))
    dead_keys = [
        _probe(lambda j=job: j.get("dead_lettered_at") or "")
        for job, _ in prepared
    ]
    dead_ranks = _ranks([v for v, _ in dead_keys])
    facts = []
    for index, (job, payload) in enumerate(prepared):
        job_name = job.get("job_name")
        fire, fire_error = _eq(job_name, REMINDER_FIRE_JOB)
        digest, digest_error = _eq(job_name, REMINDER_DIGEST_JOB)
        keep_job = bool(fire or digest)
        keep_error = fire_error or (None if fire else digest_error)
        user_truthy, user_truthy_error = _truthy(user_id)
        if user_truthy:
            user_ok, user_error = _probe(
                lambda p=payload: bool(p.get("user_id") == user_id))
            user_ok = bool(user_ok)
        else:
            user_ok, user_error = True, user_truthy_error
        title_value, title_get_error = _probe(lambda p=payload: p.get("title"))
        title_truthy, title_truthy_error = _truthy(title_value)
        _, title_str_error = _probe(
            lambda v=title_value: str(v or "错过提醒汇总"))
        _, reminder_str_error = _probe(
            lambda p=payload: str(p.get("reminder_id") or ""))
        facts.append({
            "keep_job": keep_job,
            "keep_job_error": keep_error,
            "user_ok": user_ok,
            "user_error": user_error,
            "title_source": "payload" if title_truthy else "digest_default",
            "title_error": (
                title_get_error or title_truthy_error
                or title_str_error or reminder_str_error),
            "dead_key": _key_fact(*dead_keys[index], dead_ranks),
        })
    verdict = _judge("dead", {"jobs": facts, **_limit_fact(limit)})
    items = []
    for position, i in enumerate(verdict["indices"]):
        job, payload = prepared[i]
        reminder_id = str(payload.get("reminder_id") or "")
        source = verdict["title_sources"][position]
        items.append(
            {
                "job_id": job.get("id"),
                "job_name": job.get("job_name"),
                "user_id": payload.get("user_id"),
                "reminder_id": reminder_id,
                "title": (
                    str(payload.get("title"))
                    if source == "payload" else "错过提醒汇总"),
                "attempts": job.get("attempts"),
                "max_attempts": job.get("max_attempts"),
                "reason": job.get("last_error") or "",
                "dead_lettered_at": job.get("dead_lettered_at"),
                "dead_lettered_at_local": _local(job.get("dead_lettered_at"), tz),
            }
        )
    return items


def _history_items(
    store: ReminderStore | None,
    users: list[str],
    titles: dict[str, str],
    tz,
    limit: int,
) -> list[dict[str, Any]]:
    if store is None:
        return []
    rows: list[dict[str, Any]] = []
    for user_id in users:
        rows.extend(store.list_history(user_id, limit=limit))
    facts = []
    for row in rows:
        source, title_error = _title_source(row.get("reminder_id"), titles)
        status_value, status_access_error = _probe(lambda r=row: r["status"])
        missed, missed_eq_error = _eq(status_value, "missed")
        missed_error = status_access_error or missed_eq_error
        ack_status = row.get("ack_status")
        _, ack_hash_error = _probe(lambda a=ack_status: hash(a))
        done, done_eq_error = _eq(ack_status, "done")
        done_error = ack_hash_error or done_eq_error
        snoozed, snoozed_error = _eq(ack_status, "snoozed")
        facts.append({
            "id_int": _int_fact(lambda r=row: int(r["id"])),
            "title_source": source,
            "title_error": title_error,
            "status_missed": missed,
            "status_missed_error": missed_error,
            "ack_done": bool(done),
            "ack_done_error": done_error,
            "ack_snoozed": bool(snoozed),
            "ack_snoozed_error": snoozed_error,
        })
    verdict = _judge("history", {"rows": facts, **_limit_fact(limit)})
    items = []
    for position, i in enumerate(verdict["indices"]):
        row = rows[i]
        items.append(
            {
                "delivery_id": row["id"],
                "reminder_id": row["reminder_id"],
                "user_id": row["user_id"],
                "title": _display_title(
                    verdict["title_sources"][position],
                    row["reminder_id"], titles),
                "status": row["status"],
                "status_label": verdict["status_labels"][position],
                "occurrence": row["occurrence"],
                "occurrence_local": _local(row["occurrence"], tz),
                "fired_at": row["created_at"],
                "fired_at_local": _local(row["created_at"], tz),
                "lateness_seconds": row.get("lateness_seconds"),
                "ack_status": row.get("ack_status"),
                "ack_label": verdict["ack_labels"][position],
                "acked_at": row.get("acked_at"),
                "acked_at_local": _local(row.get("acked_at"), tz),
            }
        )
    return items


def _print_list(items: list[dict[str, Any]], counts: dict[str, int]) -> None:
    print(
        f"提醒共 {counts['total']} 条：正常 {counts['normal']} / "
        f"已错过 {counts['missed']} / 已完成 {counts['completed']} / "
        f"已取消 {counts['cancelled']}"
    )
    if not items:
        print("还没有提醒记录。")
        return
    for item in items:
        next_text = item["next_run_at_local"] or "—"
        extra = ""
        if item["missed_count"]:
            extra = f"（错过 {item['missed_count']} 次）"
        print(
            f"[{item['status_label']}] {next_text}  {item['repeat_label']}  "
            f"{item['title']}{extra}  id={item['id']}"
        )
        if item["last_error"]:
            print(f"    最近错误：{item['last_error']}")


def _print_failures(
    failed: list[dict[str, Any]], dead: list[dict[str, Any]]
) -> None:
    if not failed and not dead:
        print("没有失败的投递或死信，提醒都正常。")
        return
    print(f"失败/不明投递 {len(failed)} 条，死信 {len(dead)} 个。")
    for item in failed:
        label = item.get("status_label") or "投递失败"
        print(
            f"[{label}] {item['fired_at_local'] or item['fired_at']}  "
            f"{item['title']}  原因：{item['reason']}"
        )
    for item in dead:
        print(
            f"[死信] {item['dead_lettered_at_local'] or item['dead_lettered_at']}  "
            f"{item['title']}  重试 {item['attempts']}/{item['max_attempts']} 后放弃  "
            f"原因：{item['reason']}"
        )


def _print_history(items: list[dict[str, Any]], limit: int) -> None:
    if not items:
        print("还没有触发记录。")
        return
    print(f"最近 {len(items)} 条触发记录（最多 {limit} 条）：")
    for item in items:
        missed = "（已错过）" if item["status"] == "missed" else ""
        print(
            f"[{item['ack_label']}] {item['fired_at_local'] or item['fired_at']}  "
            f"{item['title']}{missed}"
        )


def _build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    # SUPPRESS 让写在子命令前后的选项都不会被默认值覆盖。
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="输出 JSON（便于界面/监控）")
    common.add_argument("--user", default=argparse.SUPPRESS,
                        help="只看某个用户；默认全部")
    common.add_argument("--db", default=argparse.SUPPRESS,
                        help="提醒数据库路径（默认与运行时一致）")
    common.add_argument("--scheduler-db", dest="scheduler_db",
                        default=argparse.SUPPRESS,
                        help="排程器数据库路径（读死信用）")

    parser = argparse.ArgumentParser(
        prog="python -m src.reminders",
        description="只读查看提醒状态；修改提醒仍走对话。",
        parents=[common],
    )
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser(
        "list", parents=[common], help="列出全部提醒（内容/下次触发/重复规则/状态）"
    )
    list_parser.set_defaults(command="list")

    fail_parser = sub.add_parser(
        "failures", parents=[common], help="只列失败的投递与死信（含原因与时间）"
    )
    fail_parser.add_argument("--limit", type=_positive_int,
                             default=DEFAULT_FAILURES_LIMIT,
                             help=f"最多显示多少条（默认 {DEFAULT_FAILURES_LIMIT}）")
    fail_parser.set_defaults(command="failures")

    history_parser = sub.add_parser(
        "history", parents=[common], help="最近触发的提醒与处理结果"
    )
    history_parser.add_argument("--limit", type=_positive_int,
                                default=DEFAULT_HISTORY_LIMIT,
                                help=f"最多显示多少条（默认 {DEFAULT_HISTORY_LIMIT}）")
    history_parser.set_defaults(command="history")

    return parser


def _positive_int(raw: str) -> int:
    from src.dual_engine import reminders_cli as contract

    verdict = contract.judge(
        "limit", contract.GLOBAL_SPACE,
        {"value": _int_fact(lambda: int(raw))})
    error = verdict.get("error")
    if error == "limit_not_positive":
        raise argparse.ArgumentTypeError("--limit 必须 >= 1")
    if error:
        raise argparse.ArgumentTypeError(
            f"需要整数，收到 {raw!r}") from _ERROR_TYPES.get(
                error, ValueError)(error)
    return int(verdict["value"])


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv_or_raise(argv))
    json_output = bool(getattr(args, "json", False))
    try:
        return _dispatch(args, json_output)
    except (sqlite3.DatabaseError, OSError, ValueError) as exc:
        print(
            f"读取提醒数据失败：{type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return 2


def _dispatch(args: argparse.Namespace, json_output: bool) -> int:
    db_path = _reminders_db(args)
    scheduler_db = _scheduler_db(args)
    tz = local_timezone()
    user = getattr(args, "user", None)

    store: ReminderStore | None = None
    if os.path.exists(db_path):
        store = ReminderStore(db_path)
    try:
        if store is not None:
            users = [user] if user else store.distinct_users()
        else:
            users = [user] if user else []

        if args.command == "list":
            if store:
                items, counts = _reminder_items(store, users, tz)
            else:
                items, counts = [], {
                    "total": 0, "normal": 0, "missed": 0,
                    "completed": 0, "cancelled": 0}
            if json_output:
                print(json.dumps(
                    {
                        "command": "list",
                        "db": db_path,
                        "count": len(items),
                        "counts": counts,
                        "reminders": items,
                    },
                    ensure_ascii=False,
                    indent=2,
                ))
            else:
                if store is None:
                    print(f"还没有提醒数据（数据库不存在）：{db_path}")
                else:
                    _print_list(items, counts)
            return 0

        titles = _title_map(store, users)
        limit = int(getattr(args, "limit", 0) or 0)

        if args.command == "failures":
            failed = _failed_delivery_items(store, users, titles, tz, limit)
            dead = _dead_letter_items(scheduler_db, user, tz, limit)
            if json_output:
                print(json.dumps(
                    {
                        "command": "failures",
                        "db": db_path,
                        "scheduler_db": scheduler_db,
                        "count": len(failed) + len(dead),
                        "failed_deliveries": failed,
                        "dead_letter_jobs": dead,
                    },
                    ensure_ascii=False,
                    indent=2,
                ))
            else:
                _print_failures(failed, dead)
            return 0

        # history
        items = _history_items(store, users, titles, tz, limit)
        if json_output:
            print(json.dumps(
                {
                    "command": "history",
                    "db": db_path,
                    "count": len(items),
                    "limit": limit,
                    "records": items,
                },
                ensure_ascii=False,
                indent=2,
            ))
        else:
            _print_history(items, limit)
        return 0
    finally:
        if store is not None:
            store.close()


if __name__ == "__main__":
    raise SystemExit(main())
