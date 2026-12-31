"""晨间简报 + 例程模板库（大升级 U4：主动管家）。

此前的主动能力是散的：例程有「待办汇总/晚间小结/休息提醒」，提醒有
安静时段与一次投递，日历台账与待审批各在一处。本模块把它们收成
两件用户能直接用的东西：

1. **晨间简报** ``build_morning_briefing``：一份跨源汇总——昨日例程
   结果、今日例程、今日提醒、今日日程、待审批、3 小时内即将到期。
   每个数据源独立降级：读不到就在简报里如实写「暂时读不到」，绝不
   编造、绝不因为一处坏了整份不发。纯函数口径（stores/clock 可注入），
   假数据可完整演练。
2. **例程模板库** ``ROUTINE_TEMPLATES``：开箱模板（晨间简报/晚间
   小结/午饭提醒/熬夜提醒/每周开场），默认**不创建、不启用**；用户在
   聊天里一句话启用才落成真例程（enabled=1），停用即 enabled=0，
   与例程引擎既有语义完全一致，不另起一套定时系统。

简报时区沿用既有汇总口径 ``America/Tijuana``（与待办汇总一致）。

判定唯一权威：``sidecar/src/morning-briefing-judgement.ts``（双引擎
第一百五十九批 A 真移植，Python 判定已删；适配只送 typed facts，
owner/例程名/提醒标题/日程标题/审批标题/错误原文不进 IPC，核心
不可用 fail-closed 不编简报结论）。store 读取、时区换算与日期
解析、文本渲染、例程创建/更新落盘留 Python 数据面。
"""
from __future__ import annotations

import logging
from datetime import datetime, time, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional
from zoneinfo import ZoneInfo
from src.common.bool_value import parse_bool
from src.common.template_value import (
    template_flag, template_key_or_empty,
    template_owner_or_empty, template_routine_id_or_none)

logger = logging.getLogger("jarvis.tasks.briefing")

#: 简报例程动作（routines._execute 按此分发；字符串与模板共用一处定义）。
ACTION_MORNING_BRIEFING = "morning_briefing"

BRIEFING_TIMEZONE = "America/Tijuana"
_WEEKDAYS = "一二三四五六日"


def _judge(method, params):
    from src.dual_engine import morning_briefing_judgement as contract

    return contract.judge(method, params)


def _day_bounds(day, tz: ZoneInfo):
    start = datetime.combine(day, time.min, tzinfo=tz)
    return start, start + timedelta(days=1)


def _ranks(items):
    """Sort-key ranks for rendered item strings (stable, text local)."""
    order = sorted(range(len(items)), key=lambda i: (items[i], i))
    ranks = [0] * len(items)
    for rank, index in enumerate(order):
        ranks[index] = rank
    return ranks


def _routine_facts(owner, today, yesterday, tz, store):
    """Typed facts + local rendering data for the routine section."""
    try:
        routines = store.list_routines(owners=[owner], limit=200)
    except Exception:  # noqa: BLE001 - 读不到如实说，不编
        return {"routines_error": True, "routines": []}, [], {}, {}
    y_start, y_end = _day_bounds(yesterday, tz)
    rows = []
    routine_objs = []
    failed_items = {}
    for index, routine in enumerate(routines):
        routine_objs.append(routine)
        row = {"index": index, "runs_error": False, "runs": []}
        try:
            runs = store.list_runs(str(routine.get("routine_id")), limit=20)
        except Exception:  # noqa: BLE001
            row["runs_error"] = True
            rows.append(row)
            continue
        for run_index, run in enumerate(runs):
            started = run.get("started_at")
            is_number = isinstance(started, (int, float))
            run_row = {
                "index": run_index,
                "started_is_number": is_number,
                "in_yesterday": False,
                "status_success": False,
                "status_failed": False,
                "name_source": 0,
                "reason_source": 0,
            }
            if is_number:
                moment = datetime.fromtimestamp(
                    float(started), tz=timezone.utc)
                run_row["in_yesterday"] = bool(
                    y_start <= moment.astimezone(tz) < y_end)
                if run_row["in_yesterday"]:
                    status = run.get("status")
                    if status == "success":
                        run_row["status_success"] = True
                    elif status == "failed":
                        run_row["status_failed"] = True
                        name = routine.get("name")
                        run_row["name_source"] = 0 if name else 1
                        error = run.get("error")
                        if error:
                            run_row["reason_source"] = 0
                            reason = error
                        else:
                            result_text = run.get("result_text")
                            run_row["reason_source"] = (
                                1 if result_text else 2)
                            reason = result_text or "失败"
                        failed_items[(index, run_index)] = (
                            f"{name or routine.get('routine_id')}"
                            f"（{reason}）")
            row["runs"].append(run_row)
        rows.append(row)
    # Due-today pass: second iteration over the same iterable,
    # exactly like the deleted Python judgement.
    t_start, t_end = _day_bounds(today, tz)
    due_items = {}
    due_candidates = []
    for index, routine in enumerate(routines):
        row = rows[index] if index < len(rows) else {"index": index}
        if index >= len(rows):
            rows.append(row)
            routine_objs.append(routine)
        enabled = parse_bool(routine.get("enabled"))
        nxt = routine.get("next_run_at") if enabled else None
        is_number = isinstance(nxt, (int, float))
        in_today = False
        if enabled and is_number:
            moment = datetime.fromtimestamp(
                float(nxt), tz=timezone.utc).astimezone(tz)
            in_today = bool(t_start <= moment < t_end)
            if enabled and in_today:
                due_items[index] = (
                    f"{moment.strftime('%H:%M')} "
                    f"{routine.get('name') or routine.get('routine_id')}")
                due_candidates.append(index)
        row.update({
            "enabled": enabled,
            "next_is_number": is_number,
            "in_today": in_today,
            "due_rank": 0,
        })
    ranks = _ranks([due_items[i] for i in due_candidates])
    for candidate, rank in zip(due_candidates, ranks, strict=True):
        rows[candidate]["due_rank"] = rank
    for row in rows:
        row.setdefault("enabled", False)
        row.setdefault("next_is_number", False)
        row.setdefault("in_today", False)
        row.setdefault("due_rank", 0)
        row.setdefault("runs_error", False)
        row.setdefault("runs", [])
    facts = {"routines_error": False, "routines": rows}
    return facts, routine_objs, failed_items, due_items


def _reminder_facts(owner, today, store):
    try:
        reminders = store.list(owner, status="active", limit=100)
    except Exception:  # noqa: BLE001
        return {"reminders_error": True, "reminders": []}, {}
    rows = []
    items = {}
    candidates = []
    for index, reminder in enumerate(reminders):
        title = str(reminder.get("title") or "提醒")
        kind = str(reminder.get("repeat_kind") or "once")
        hour, minute = reminder.get("hour"), reminder.get("minute")
        hour_is_int = isinstance(hour, int)
        minute_is_int = isinstance(minute, int)
        weekday = reminder.get("weekday")
        row = {
            "index": index,
            "kind_daily": kind == "daily",
            "kind_weekly": kind == "weekly",
            "hour_is_int": hour_is_int,
            "minute_is_int": minute_is_int,
            "weekday_is_int": isinstance(weekday, int),
            "weekday_value": int(weekday) if isinstance(weekday, int) else None,
            "run_parse_ok": False,
            "run_date_today": False,
            "rank": 0,
        }
        if (row["kind_daily"] or row["kind_weekly"]) \
                and hour_is_int and minute_is_int:
            items[index] = f"{hour:02d}:{minute:02d} {title}"
            candidates.append(index)
        else:
            run_at = str(reminder.get("run_at") or "")
            try:
                moment = datetime.fromisoformat(run_at)
            except ValueError:
                rows.append(row)
                continue
            row["run_parse_ok"] = True
            row["run_date_today"] = bool(moment.date() == today)
            if row["run_date_today"]:
                items[index] = f"{moment.strftime('%H:%M')} {title}"
                candidates.append(index)
        rows.append(row)
    ranks = _ranks([items[i] for i in candidates])
    for candidate, rank in zip(candidates, ranks, strict=True):
        rows[candidate]["rank"] = rank
    return {"reminders_error": False, "reminders": rows}, items


def _calendar_facts(owner, today, tz, store):
    try:
        start, end = _day_bounds(today, tz)
        events = store.list(start=start, end=end, account_ids=[owner])
    except Exception:  # noqa: BLE001
        return {"calendar_error": True, "calendar_count": 0}, []
    items = [
        f"{event.start.astimezone(tz).strftime('%H:%M')} {event.title}"
        for event in events
    ]
    return {"calendar_error": False, "calendar_count": len(items)}, items


def _default_approvals_counter(owner: str):
    """待审批计数：工作流存储里 owner 名下 pending 的审批（标题取前 3）。

    F1 对齐：与 ``GET /v1/approvals/summary`` 同一查询口径——
    ``list_approvals(status="pending", owners=[owner])``（此前误传
    store 不存在的 ``owner_account_id`` 参数，调用必抛错、简报里
    永远只能写「暂时读不到」，现按 summary 同口径修正）。
    """
    from src.workflow.store import get_workflow_store

    store = get_workflow_store()
    approvals = store.list_approvals(
        status="pending", owners=[owner], limit=50
    )
    titles = [str(item.get("title") or item.get("id") or "") for item in approvals[:3]]
    return len(approvals), titles


def build_morning_briefing(
    owner_account_id: str,
    *,
    now: Optional[datetime] = None,
    tz_name: str = BRIEFING_TIMEZONE,
    routine_store: Any = None,
    reminder_store: Any = None,
    calendar_store: Any = None,
    approvals_counter: Optional[Callable[[str], Any]] = None,
) -> str:
    """生成一份晨间简报（纯文本）。数据源全部可注入，缺省走真实存储。"""
    tz = ZoneInfo(tz_name)
    moment = (now or datetime.now(timezone.utc)).astimezone(tz)
    today = moment.date()
    yesterday = today - timedelta(days=1)
    owner = str(owner_account_id or "")

    if routine_store is None:
        from src.tasks.routines import get_routine_store

        routine_store = get_routine_store()
    if reminder_store is None:
        from src.tasks.reminders import ReminderStore

        reminder_store = ReminderStore()
    if calendar_store is None:
        from src.calendar_ledger.calendar_store import CalendarStore

        calendar_store = CalendarStore()
    if approvals_counter is None:
        approvals_counter = _default_approvals_counter

    routine_facts, _routines, failed_items, due_items = _routine_facts(
        owner, today, yesterday, tz, routine_store)
    reminder_facts, reminder_items = _reminder_facts(
        owner, today, reminder_store)
    calendar_facts, calendar_items = _calendar_facts(
        owner, today, tz, calendar_store)
    approvals_facts = {
        "approvals_error": False,
        "approvals_count_truthy": False,
        "approvals_titles_truthy": False,
        "approvals_titles_count": 0,
    }
    approvals_count_text = ""
    approvals_suffix = ""
    try:
        count, titles = approvals_counter(owner)
        approvals_facts["approvals_count_truthy"] = bool(count)
        if count:
            approvals_count_text = f"{count}"
            approvals_facts["approvals_titles_truthy"] = bool(titles)
            if titles:
                approvals_suffix = "：".join(["", *titles])
                approvals_facts["approvals_titles_count"] = (
                    approvals_suffix.count("："))
    except Exception:  # noqa: BLE001 - 审批读不到不写假数字
        approvals_facts["approvals_error"] = True

    verdict = _judge("briefing", {
        "weekday": today.weekday(),
        **routine_facts,
        **reminder_facts,
        **calendar_facts,
        **approvals_facts,
    })

    lines = [
        f"晨间简报 · {today.month}月{today.day}日 周{_WEEKDAYS[today.weekday()]}",
    ]
    sections: List[str] = []
    for section in verdict["section_order"]:
        if section == "routines":
            if verdict["routine_degraded"]:
                sections.append("例程：暂时读不到（例程库读取失败）。")
            else:
                if verdict["show_yesterday"]:
                    sections.append(
                        f"昨日例程：跑成 {verdict['ran_ok']} 个"
                        + (f"，没跑成 {verdict['failed_count']} 个。"
                           if verdict["failed_count"] else "。"))
                    for item in verdict["failed_selected"]:
                        sections.append(
                            "· 没跑成："
                            + failed_items[(item["routine"], item["run"])])
                if verdict["due"]:
                    sections.append(
                        "今日例程：" + "；".join(
                            due_items[index] for index in verdict["due"]))
        elif section == "reminders":
            if verdict["reminder_degraded"]:
                sections.append("提醒：暂时读不到（提醒库读取失败）。")
            elif verdict["reminder_selected"]:
                sections.append(
                    "今日提醒：" + "；".join(
                        reminder_items[index]
                        for index in verdict["reminder_selected"]))
        elif section == "calendar":
            if verdict["calendar_degraded"]:
                sections.append("日程：暂时读不到（日历台账读取失败）。")
            elif verdict["calendar_show"]:
                sections.append("今日日程：" + "；".join(calendar_items))
        elif section == "approvals":
            if verdict["approvals_degraded"]:
                sections.append("待审批：暂时读不到（审批库读取失败）。")
            elif verdict["approvals_show"]:
                suffix = approvals_suffix \
                    if verdict["approvals_suffix"] else ""
                sections.append(
                    f"待审批：{approvals_count_text} 件{suffix}")
    lines += sections
    if verdict["empty_day"]:
        lines.append("今天暂时没有安排：没有到点的例程、提醒和日程，也没有待审批。")
    lines.append("需要调整就直接跟我说。")
    return "\n".join(lines)


# ==================== 例程模板库 ====================

ROUTINE_TEMPLATES: List[Dict[str, Any]] = [
    {
        "id": "morning_briefing",
        "name": "晨间简报",
        "schedule": "0 8 * * *",
        "action_kind": ACTION_MORNING_BRIEFING,
        "action_text": "",
        "match_name": "",
        "description": "每天 08:00 把昨日结果、今日例程/提醒/日程、待审批汇总成一份简报发到聊天。",
    },
    {
        "id": "evening_digest",
        "name": "晚间小结",
        "schedule": "0 21 * * *",
        "action_kind": "evening_digest",
        "action_text": "",
        "match_name": "",
        "description": "每天 21:00 汇总今天办完的事与没办成的事，发到聊天。",
    },
    {
        "id": "lunch_rest",
        "name": "午饭提醒",
        "schedule": "0 12 * * *",
        "action_kind": "rest_reminder",
        "action_text": "",
        "match_name": "午饭提醒",
        "description": "每天 12:00 轻声提醒吃午饭、歇一会儿。",
    },
    {
        "id": "late_night_rest",
        "name": "熬夜提醒",
        "schedule": "0 23 * * *",
        "action_kind": "rest_reminder",
        "action_text": "",
        "match_name": "熬夜提醒",
        "description": "每天 23:00 提醒休息，没干完的事贾维斯记着、不会丢。",
    },
    {
        "id": "weekly_kickoff",
        "name": "每周开场",
        "schedule": "0 9 * * 1",
        "action_kind": "chat_message",
        "action_text": "新的一周开始了，跟我说「看看这周的安排」，我把本周例程、提醒和日程一次过给你。",
        "match_name": "每周开场",
        "description": "每周一 09:00 在聊天里提醒过一遍本周安排。",
    },
]

_TEMPLATE_BY_ID = {item["id"]: item for item in ROUTINE_TEMPLATES}


def _template_routine_facts(store: Any, owner: str, template: Dict[str, Any]):
    """Typed match facts + local routine objects for one template."""
    routines = store.list_routines(owners=[owner], limit=500)
    if not isinstance(routines, (list, tuple)):
        routines = []
    rows = []
    routine_objs = []
    for index, routine in enumerate(routines):
        # template-check-b: tampered rows never crash or match.
        routine_objs.append(routine if isinstance(routine, dict) else {})
        row = routine if isinstance(routine, dict) else {}
        action_eq = row.get("action_kind") == template["action_kind"]
        name_eq = False
        if action_eq and template.get("match_name"):
            name_eq = row.get("name") == template["match_name"]
        rows.append({
            "index": index,
            "action_eq": bool(action_eq),
            "name_eq": bool(name_eq),
        })
    return rows, routine_objs


def list_template_states(store: Any, owner_account_id: str) -> List[Dict[str, Any]]:
    """每个模板当前状态：enabled / disabled / not_created（默认全是未创建）。"""
    owner = template_owner_or_empty(owner_account_id)
    templates_facts = []
    routines_by_template = []
    for template_index, template in enumerate(ROUTINE_TEMPLATES):
        rows, routine_objs = _template_routine_facts(store, owner, template)
        templates_facts.append({
            "template_index": template_index,
            "match_name_present": bool(template.get("match_name")),
            "routines": rows,
        })
        routines_by_template.append(routine_objs)
    matched_verdict = _judge("templates", {"templates": templates_facts})
    state_rows = []
    matched_routines = []
    for item in matched_verdict["states"]:
        template_index = item["template_index"]
        matched = item["matched"]
        routine = None
        enabled = False
        if isinstance(matched, int) and not isinstance(matched, bool) \
                and 0 <= matched < len(
                    routines_by_template[template_index]):
            routine = routines_by_template[template_index][matched]
            enabled = parse_bool(routine.get("enabled"))
        matched_routines.append(routine)
        state_rows.append({
            "template_index": template_index,
            "matched": matched,
            "enabled": enabled,
        })
    verdict = _judge("template_states", {"rows": state_rows})
    states: List[Dict[str, Any]] = []
    for item in verdict["states"]:
        template = ROUTINE_TEMPLATES[item["template_index"]]
        routine = matched_routines[item["template_index"]]
        states.append({
            "id": template["id"],
            "name": template["name"],
            "schedule": template["schedule"],
            "description": template["description"],
            "state": item["state"],
            "routine_id": template_routine_id_or_none(
                (routine or {}).get("routine_id")),
        })
    return states


def set_template_enabled(
    store: Any,
    owner_account_id: str,
    *,
    created_by: str,
    template_id: str,
    enabled: bool,
) -> Dict[str, Any]:
    """启用/停用一个模板。启用且不存在时按模板创建例程；只改 enabled 语义。"""
    key = template_key_or_empty(template_id)
    template_eq = [key == item["id"] for item in ROUTINE_TEMPLATES]
    owner = template_owner_or_empty(owner_account_id)
    template = _TEMPLATE_BY_ID.get(key)
    rows: List[Dict[str, Any]] = []
    routine_objs: List[Any] = []
    if template is not None:
        rows, routine_objs = _template_routine_facts(store, owner, template)
    verdict = _judge("template_set", {
        "template_eq": template_eq,
        "enabled_truthy": template_flag(enabled),
        "match_name_present": bool(
            template.get("match_name")) if template else False,
        "routines": rows,
    })
    if verdict["action"] == "unknown_template":
        raise ValueError("没有这个模板")
    if verdict["action"] == "not_created":
        return {"id": key, "state": verdict["state"]}
    routine = None
    matched = verdict.get("matched")
    if isinstance(matched, int) and not isinstance(matched, bool) \
            and 0 <= matched < len(routine_objs):
        routine = routine_objs[matched]
    if verdict["action"] == "create_then_update":
        routine = store.create_routine(
            name=template["match_name"] or template["name"],
            owner_account_id=owner,
            created_by=template_owner_or_empty(created_by) or owner,
            trigger_type="schedule",
            schedule=template["schedule"],
            timezone_name=BRIEFING_TIMEZONE,
            action_kind=template["action_kind"],
            action_text=template["action_text"],
            plan_title="",
            plan_goal="",
            plan_steps=[],
        )
    routine_id = template_routine_id_or_none(
        (routine or {}).get("routine_id"))
    if routine_id is None:
        raise ValueError("模板例程不可用")
    store.update_routine(
        routine_id, enabled=template_flag(verdict["update_enabled"]))
    return {
        "id": template["id"],
        "name": template["name"],
        "state": verdict["state"],
        "routine_id": routine_id,
    }
