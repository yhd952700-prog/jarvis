"""旅行规划薄切片（生活组 B29，140cov 裁定 F）。

OpenTripPlanner LGPL-3.0 / Valhalla MIT / OSRM BSD-2 只作外部路线
引擎触发评估（地图瓦片与时刻数据许可另审），不嵌入、不建第二
地图系统。本切片只做本地行程台账：行程窗、条目（交通/住宿/
活动）、时间冲突与窗外条目检出、按币种费用汇总（不编造汇率）、
未订计数。订票订房涉及花费恒 Hughes 确认，本模块无预订路径，
booking_placed 恒 False，booked_ref 只登记人工已订凭证号。
"""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import uuid4

from src.life._common import (
    LifeError,
    _lock,
    load,
    money,
    parse_day,
    parse_dt,
    require_space,
    require_text,
    save,
)
from src.life._common import currency as _currency_code

_NAME, _ENV = "life-trips.json", "JARVIS_LIFE_TRIPS_STORE"
KINDS = ("transport", "stay", "activity")


def _load(path):
    return load(_NAME, _ENV, "trips", path)


def _save(state, path):
    save(_NAME, _ENV, state, path)


def create_trip(*, space_id: str, title: str, start: str, end: str,
                destination: str = "",
                path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    first, last = parse_day(start, "出发日"), parse_day(end, "返程日")
    if last < first:
        raise LifeError("返程日早于出发日")
    trip = {"id": uuid4().hex[:12], "space_id": space,
            "title": require_text(title, "行程名"),
            "destination": str(destination or "").strip()[:100],
            "start": first.isoformat(), "end": last.isoformat(),
            "items": []}
    with _lock:
        state = _load(path)
        state["trips"].append(trip)
        _save(state, path)
    return {k: v for k, v in trip.items() if k != "items"}


def _find(state, space, trip_id):
    for trip in state["trips"]:
        if trip.get("id") == trip_id and trip.get("space_id") == space:
            return trip
    raise LifeError("行程不存在于本 Space")


def add_item(*, space_id: str, trip_id: str, kind: str, title: str,
             start: str, end: str, cost: Any = "0", currency: str = "CNY",
             booked_ref: str = "",
             path: Optional[Path] = None) -> Dict[str, Any]:
    code = _currency_code(currency)
    space = require_space(space_id)
    if kind not in KINDS:
        raise LifeError(f"条目类型非法: {kind}，支持 {KINDS}")
    begin, finish = parse_dt(start, "开始"), parse_dt(end, "结束")
    if finish < begin:
        raise LifeError("条目结束早于开始")
    item = {"id": uuid4().hex[:12], "kind": kind,
            "title": require_text(title, "条目名"),
            "start": begin.isoformat(), "end": finish.isoformat(),
            "cost": str(money(cost, "费用")), "currency": code,
            "booked_ref": str(booked_ref or "").strip()[:100]}
    with _lock:
        state = _load(path)
        trip = _find(state, space, trip_id)
        trip.setdefault("items", []).append(item)
        _save(state, path)
    return dict(item)


def trip_summary(*, space_id: str, trip_id: str,
                 path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    trip = _find(_load(path), space, trip_id)
    first = parse_day(trip["start"])
    last = parse_day(trip["end"])
    items = sorted(trip.get("items", []), key=lambda i: i["start"])
    costs: Dict[str, Decimal] = {}
    for item in items:
        costs[item["currency"]] = (costs.get(item["currency"], Decimal("0"))
                                   + Decimal(item["cost"]))
    conflicts, outside = [], []
    for idx, item in enumerate(items):
        begin, finish = parse_dt(item["start"]), parse_dt(item["end"])
        if begin.date() < first or finish.date() > last:
            outside.append(item["id"])
        for other in items[idx + 1:]:
            if begin < parse_dt(other["end"]) and \
                    parse_dt(other["start"]) < finish:
                conflicts.append([item["id"], other["id"]])
    return {"trip_id": trip["id"], "title": trip["title"],
            "destination": trip["destination"],
            "start": trip["start"], "end": trip["end"],
            "days": (last - first).days + 1,
            "items": [dict(i) for i in items],
            "cost_by_currency": {k: str(v) for k, v in sorted(costs.items())},
            "unbooked": sum(1 for i in items if not i["booked_ref"]),
            "conflicts": conflicts, "outside_window": outside,
            "booking_placed": False,
            "note": "只规划不预订；订票订房花费恒 Hughes 确认"}


def list_trips(*, space_id: str,
               path: Optional[Path] = None) -> Dict[str, Any]:
    space = require_space(space_id)
    rows = [{k: v for k, v in t.items() if k != "items"}
            | {"item_count": len(t.get("items", []))}
            for t in _load(path)["trips"] if t.get("space_id") == space]
    rows.sort(key=lambda t: t["start"])
    return {"trips": rows, "count": len(rows), "booking_placed": False}
