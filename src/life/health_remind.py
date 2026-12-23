"""健康提醒薄切片（生活组 B32，140cov 裁定 D）。

MedTimer GPL-3.0 / Habitica GPL-3.0 只借用药/复诊提醒交互设计，
不嵌入。健康数据汇总唯一权威仍是 src/ai/health_summary；本
模块只存提醒计划（标签/时刻/星期）与本地确认记录，本地优先、
Bot 默认不可读（不提供 Bot 面，bot_readable 恒 False）、不做
诊断/用药建议（kind 白名单拒绝 diagnosis 等）、提醒呈现归
既有提醒权威，本模块不外发（sent_externally 恒 False）。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from src.life._common import LifeError, _lock, load, parse_day, require_space, require_text, save

_NAME, _ENV = "life-health-remind.json", "JARVIS_LIFE_HEALTH_REMIND_STORE"
KINDS = ("medication", "checkup", "habit")
_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _state(path):
    state = load(_NAME, _ENV, "schedules", path)
    state.setdefault("acks", [])
    return state


def add_schedule(*, space_id: str, label: str, kind: str,
                 times: List[str], weekdays: Optional[List[int]] = None,
                 path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    if kind not in KINDS:
        raise LifeError(f"提醒类型非法: {kind}，支持 {KINDS}（不做诊断）")
    if not times or any(not _TIME.match(str(t)) for t in times):
        raise LifeError("时刻须为 HH:MM 列表")
    days = sorted({int(d) for d in (weekdays or range(7))})
    if any(d < 0 or d > 6 for d in days):
        raise LifeError("weekdays 须 0-6（周一=0）")
    row = {"id": uuid4().hex[:12], "space_id": space,
           "label": require_text(label, "标签"), "kind": kind,
           "times": sorted({str(t) for t in times}), "weekdays": days,
           "active": True}
    with _lock:
        state = _state(path)
        state["schedules"].append(row)
        save(_NAME, _ENV, state, path)
    return dict(row)


def due_on(*, space_id: str, day: str,
           path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    date = parse_day(day)
    state = _state(path)
    acked = {(a["schedule_id"], a["time"]) for a in state["acks"]
             if a.get("space_id") == space and a.get("day") == day}
    due = []
    for row in state["schedules"]:
        if row.get("space_id") != space or not row.get("active"):
            continue
        if date.weekday() not in row["weekdays"]:
            continue
        for time in row["times"]:
            if (row["id"], time) not in acked:
                due.append({"schedule_id": row["id"], "label": row["label"],
                            "kind": row["kind"], "day": day, "time": time})
    due.sort(key=lambda d: d["time"])
    return {"day": day, "due": due, "bot_readable": False,
            "sent_externally": False,
            "note": "本地提醒计划，Bot 默认不可读，不诊断不外发"}


def ack(*, space_id: str, schedule_id: str, day: str, time: str,
        path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    parse_day(day)
    if not _TIME.match(str(time)):
        raise LifeError("时刻须 HH:MM")
    with _lock:
        state = _state(path)
        if not any(r.get("id") == schedule_id
                   and r.get("space_id") == space
                   for r in state["schedules"]):
            raise LifeError("提醒计划不存在于本 Space")
        row = {"space_id": space, "schedule_id": schedule_id,
               "day": day, "time": time}
        if row not in state["acks"]:
            state["acks"].append(row)
            save(_NAME, _ENV, state, path)
    return dict(row)


def delete_all(*, space_id: str, path: Optional[Path] = None) -> int:
    space = require_space(space_id)
    with _lock:
        state = _state(path)
        before = len(state["schedules"])
        state["schedules"] = [r for r in state["schedules"]
                              if r.get("space_id") != space]
        state["acks"] = [a for a in state["acks"]
                         if a.get("space_id") != space]
        save(_NAME, _ENV, state, path)
    return before - len(state["schedules"])


def list_schedules(*, space_id: str,
                   path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    rows = [dict(r) for r in _state(path)["schedules"]
            if r.get("space_id") == space]
    return {"schedules": rows, "count": len(rows),
            "bot_readable": False, "sent_externally": False}
