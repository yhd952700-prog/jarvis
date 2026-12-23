"""关怀提醒薄切片（生活组 B34，140cov 裁定 D）。

Monica AGPL-3.0 只借关系模型设计、Home Assistant Apache-2.0
只作触发参考，均不嵌入。本地台账：生日/纪念日年度复现
（闰日非闰年落 2-28）、久未联系阈值、提醒限频（同人最小
间隔内不重复提醒）。只提醒 Hughes 本人，对外问候发送恒审批
门，本模块无发送路径，sent_externally 恒 False。
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import uuid4

from src.life._common import LifeError, _lock, load, parse_day, require_space, require_text, save

_NAME, _ENV = "life-care.json", "JARVIS_LIFE_CARE_STORE"


def add_person(*, space_id: str, name: str, relation: str = "",
               birthday: str = "", anniversary: str = "",
               last_contacted: str = "", stale_days: int = 90,
               min_interval_days: int = 14,
               path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    for field, value in (("生日", birthday), ("纪念日", anniversary),
                         ("上次联系", last_contacted)):
        if value:
            parse_day(value, field)
    if int(stale_days) < 1 or int(min_interval_days) < 0:
        raise LifeError("阈值/限频天数非法")
    row = {"id": uuid4().hex[:12], "space_id": space,
           "name": require_text(name, "姓名", 100),
           "relation": str(relation or "").strip()[:50],
           "birthday": birthday or "", "anniversary": anniversary or "",
           "last_contacted": last_contacted or "",
           "stale_days": int(stale_days),
           "min_interval_days": int(min_interval_days),
           "last_reminded": ""}
    with _lock:
        state = load(_NAME, _ENV, "people", path)
        state["people"].append(row)
        save(_NAME, _ENV, state, path)
    return dict(row)


def _annual_on(day_text: str, year: int) -> date:
    origin = parse_day(day_text)
    try:
        return date(year, origin.month, origin.day)
    except ValueError:  # 2-29 非闰年
        return date(year, 2, 28)


def due(*, space_id: str, today: str, lead_days: int = 7,
        path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    now = parse_day(today, "今天")
    rows = []
    for person in load(_NAME, _ENV, "people", path)["people"]:
        if person.get("space_id") != space:
            continue
        for kind in ("birthday", "anniversary"):
            if not person.get(kind):
                continue
            for year in (now.year, now.year + 1):
                when = _annual_on(person[kind], year)
                if 0 <= (when - now).days <= int(lead_days):
                    rows.append({"person_id": person["id"],
                                 "name": person["name"], "kind": kind,
                                 "date": when.isoformat(),
                                 "days_left": (when - now).days})
                    break
        if person.get("last_contacted"):
            idle = (now - parse_day(person["last_contacted"])).days
            reminded = person.get("last_reminded") or ""
            cooled = (not reminded or (now - parse_day(reminded)).days
                      >= person["min_interval_days"])
            if idle >= person["stale_days"] and cooled:
                rows.append({"person_id": person["id"],
                             "name": person["name"],
                             "kind": "stale_contact",
                             "date": now.isoformat(), "idle_days": idle})
    rows.sort(key=lambda r: (r["date"], r["name"]))
    return {"today": today, "due": rows, "sent_externally": False,
            "note": "只提醒本人；对外问候恒审批门，本模块不发送"}


def _update(space, person_id, field, today, path):
    parse_day(today, "今天")
    with _lock:
        state = load(_NAME, _ENV, "people", path)
        person = next((p for p in state["people"]
                       if p.get("id") == person_id
                       and p.get("space_id") == space), None)
        if person is None:
            raise LifeError("联系人不存在于本 Space")
        person[field] = today
        save(_NAME, _ENV, state, path)
    return dict(person)


def mark_reminded(*, space_id: str, person_id: str, today: str,
                  path: Optional[Path] = None) -> Dict[str, Any]:
    return _update(require_space(space_id), person_id,
                   "last_reminded", today, path)


def mark_contacted(*, space_id: str, person_id: str, today: str,
                   path: Optional[Path] = None) -> Dict[str, Any]:
    return _update(require_space(space_id), person_id,
                   "last_contacted", today, path)


def list_people(*, space_id: str,
                path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    rows = [dict(p) for p in load(_NAME, _ENV, "people", path)["people"]
            if p.get("space_id") == space]
    rows.sort(key=lambda p: p["name"])
    return {"people": rows, "count": len(rows), "sent_externally": False}
