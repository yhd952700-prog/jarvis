"""general-secretary entrypoint: brief.

Chain: given events/tasks/reminders for one day -> sorted agenda,
overlap conflicts, overdue tasks, today's top-3 focus
(fixture-driven, no calendar access).

Contract (same as the Windows skill runner): params arrive in the
``JARVIS_SKILL_PARAMS`` env var (JSON, written by the runner from
input.json); the result is a single JSON object on stdout.

Rules (defined by this skill; change only with a mainline ruling):
- Agenda is sorted by ``start`` (HH:MM string comparison), then
  ``end``, then title.
- Two events conflict iff the later one's ``start`` is strictly
  before the earlier one's ``end`` (back-to-back is not a conflict).
- A task is overdue iff ``due`` < ``date`` and ``status`` != "done".
- Focus is the top 3 unfinished tasks: overdue first, then due
  today, then due later; within a group by priority high > medium >
  low, then ``due``, then title.

Pure stdlib. No network, no file reads/writes, no calendar access.
This skill only computes from the data it is given; it never invents
events and never pretends to have read a live calendar.
"""

from __future__ import annotations

import json
import os
import re
import sys

SKILL = "general-secretary"
VERSION = "1.0.0"

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}

DATA_SOURCE = (
    "输入给定：本技能只根据传入的日程/任务/提醒计算，"
    "不联网、不读取日历、不编造日程。"
)


def _fail(message: str) -> int:
    print(json.dumps({"status": "failed", "error": message},
                     ensure_ascii=False))
    return 1


def _valid_time(value) -> bool:
    return isinstance(value, str) and _TIME_RE.match(value) is not None


def _valid_date(value) -> bool:
    return isinstance(value, str) and _DATE_RE.match(value) is not None


def _norm_events(raw):
    """Return (events, error). Events are sorted by start/end/title."""
    events = []
    for item in raw:
        if not isinstance(item, dict):
            return None, "events 须为对象列表。"
        title = str(item.get("title") or "").strip()
        start = item.get("start")
        end = item.get("end")
        attendees = item.get("attendees")
        if not title:
            return None, "日程缺少 title。"
        if not _valid_time(start) or not _valid_time(end):
            return None, f"日程 {title!r} 的 start/end 须为 HH:MM。"
        if end <= start:
            return None, f"日程 {title!r} 的 end 须晚于 start。"
        if attendees is None:
            attendees = []
        if not isinstance(attendees, list):
            return None, f"日程 {title!r} 的 attendees 须为列表。"
        events.append({
            "title": title,
            "start": start,
            "end": end,
            "attendees": [str(a) for a in attendees],
        })
    events.sort(key=lambda e: (e["start"], e["end"], e["title"]))
    return events, None


def _norm_tasks(raw):
    """Return (tasks, error)."""
    tasks = []
    for item in raw:
        if not isinstance(item, dict):
            return None, "tasks 须为对象列表。"
        title = str(item.get("title") or "").strip()
        due = item.get("due")
        if not title:
            return None, "任务缺少 title。"
        if not _valid_date(due):
            return None, f"任务 {title!r} 的 due 须为 YYYY-MM-DD。"
        priority = str(item.get("priority") or "medium").strip().lower()
        status = str(item.get("status") or "todo").strip().lower()
        tasks.append({
            "title": title,
            "priority": priority,
            "due": due,
            "status": status,
        })
    return tasks, None


def _norm_reminders(raw):
    """Return (reminders, error). Sorted by time (untimed last)."""
    reminders = []
    for item in raw:
        if not isinstance(item, dict):
            return None, "reminders 须为对象列表。"
        text = str(item.get("text") or "").strip()
        time = item.get("time")
        if not text:
            return None, "提醒缺少 text。"
        if time is not None and not _valid_time(time):
            return None, f"提醒 {text!r} 的 time 须为 HH:MM。"
        reminders.append({"text": text, "time": time})
    reminders.sort(key=lambda r: (r["time"] is None, r["time"] or "",
                                  r["text"]))
    return reminders, None


def _find_conflicts(events):
    conflicts = []
    for i in range(len(events)):
        for j in range(i + 1, len(events)):
            if events[j]["start"] < events[i]["end"]:
                conflicts.append({
                    "event_a": events[i]["title"],
                    "event_b": events[j]["title"],
                    "overlap_start": max(events[i]["start"],
                                         events[j]["start"]),
                    "overlap_end": min(events[i]["end"], events[j]["end"]),
                })
    return conflicts


def build_brief(date, events, tasks, reminders) -> dict:
    overdue = [
        t for t in tasks
        if t["due"] < date and t["status"] != "done"
    ]
    overdue.sort(key=lambda t: (t["due"],
                                _PRIORITY_RANK.get(t["priority"], 3),
                                t["title"]))

    def focus_key(task):
        if task["due"] < date:
            group = 0
        elif task["due"] == date:
            group = 1
        else:
            group = 2
        return (group, _PRIORITY_RANK.get(task["priority"], 3),
                task["due"], task["title"])

    focus = sorted(
        (t for t in tasks if t["status"] != "done"),
        key=focus_key,
    )[:3]
    return {
        "skill": SKILL,
        "version": VERSION,
        "date": date,
        "data_source": DATA_SOURCE,
        "agenda": events,
        "conflicts": _find_conflicts(events),
        "overdue": overdue,
        "focus": focus,
        "reminders": reminders,
        "summary": (
            f"{date}：日程 {len(events)} 场，冲突 {len(_find_conflicts(events))} 组，"
            f"任务 {len(tasks)} 项，逾期 {len(overdue)} 项，"
            f"今日焦点 {len(focus)} 项。"
        ),
    }


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        return _fail(f"参数不是合法 JSON：{exc}")
    if not isinstance(params, dict):
        return _fail("参数须为 JSON 对象。")
    date = params.get("date")
    if not _valid_date(date):
        return _fail("date 为空或不是 YYYY-MM-DD。")
    events_raw = params.get("events", [])
    tasks_raw = params.get("tasks", [])
    reminders_raw = params.get("reminders", [])
    if not isinstance(events_raw, list):
        return _fail("events 须为列表。")
    if not isinstance(tasks_raw, list):
        return _fail("tasks 须为列表。")
    if not isinstance(reminders_raw, list):
        return _fail("reminders 须为列表。")
    events, err = _norm_events(events_raw)
    if err:
        return _fail(err)
    tasks, err = _norm_tasks(tasks_raw)
    if err:
        return _fail(err)
    reminders, err = _norm_reminders(reminders_raw)
    if err:
        return _fail(err)
    result = build_brief(date, events, tasks, reminders)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
