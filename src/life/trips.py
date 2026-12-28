"""旅行规划薄切片（生活组 B29，140cov 裁定 F）。

OpenTripPlanner LGPL-3.0 / Valhalla MIT / OSRM BSD-2 只作外部路线
引擎触发评估（地图瓦片与时刻数据许可另审），不嵌入、不建第二
地图系统。本切片只做本地行程台账：行程窗、条目（交通/住宿/
活动）、时间冲突与窗外条目检出、按币种费用汇总（不编造汇率）、
未订计数。订票订房涉及花费恒 Hughes 确认，本模块无预订路径，
booking_placed 恒 False，booked_ref 只登记人工已订凭证号。

判定唯一权威是 TS 核心
``sidecar/src/life-trips-judgement.ts``
（双引擎 265A 真移植，判定形态 Paperclip MIT
validators，IPC ``life.trips``）：create_trip 的
Space/日期窗/行程名/目的地截断门、add_item 的
币种先于 Space/条目类型集/时刻窗/费用门、
trip_summary 的天数/按币种汇总排序/窗外与冲突
选取/未订计数、list_trips 计数。此前 Python
判定已删，本模块只做分阶段探针适配保旧序短路，
typed facts 进 IPC（outcome 枚举、比较/真值
布尔、探针错误源、币种码点、序号），space/
title/destination/booked_ref 原文与异常原文不
进 IPC、本地回填，_common 探针执行、Decimal、
排序比较与 JSON 存储执行留 Python 数据面。
信封为调用方真 Space；无效 Space 主张走
global_legacy 信封由 TS 核心裁定旧错误。核心
不可用上抛 fail-closed，绝不本地编造判定。
生产调用方 gateway/life_api 行程端点。

怪癖保：add_item 币种门先于 Space 门；文本先
strip 再判空、超长静默截断不拒绝（行程名 200、
目的地/booked_ref 100）；日期文本先切十字符再
解析；同日窗与零长条目允许（仅严格早于拒绝）；
冲突须严格重叠（首尾相接不冲突）；费用按币种
分组不编造汇率；探针错误只在旧判定抛出处按
旧序抛。
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from uuid import uuid4

from src.life._common import LifeError, _lock, load, save

_NAME, _ENV = "life-trips.json", "JARVIS_LIFE_TRIPS_STORE"
KINDS = ("transport", "stay", "activity")


def _load(path):
    return load(_NAME, _ENV, "trips", path)


def _save(state, path):
    save(_NAME, _ENV, state, path)


def _judge(method: str, envelope: str, facts: dict,
           errors: dict) -> dict:
    from src.dual_engine.life_trips_judgement import judge

    verdict = judge(method, envelope, facts)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"life trips probe {source} failed "
            "without a captured error")
    return verdict


def _probe_gate(method: str, envelope: str, phase: str,
                facts: dict, errors: dict) -> dict:
    if errors:
        facts = {**facts, "outcome": "error",
                 "error_stage": next(iter(errors))}
    return _judge(method, envelope,
                  {"phase": phase, **facts}, errors)


def _space_gate(method: str, space_id: Any):
    """Probe the legacy require_space coercion in
    order; the TS core decides the refusal. An
    invalid claim travels under global_legacy."""
    from src.dual_engine.life_trips_judgement import GLOBAL_SPACE

    errors: dict = {}
    space: Any = ""
    empty = True
    try:
        space = str(space_id or "").strip()
        empty = not space
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    envelope = (str.__str__(space)
                if not empty and isinstance(space, str)
                else GLOBAL_SPACE)
    verdict = _probe_gate(method, envelope, "space",
                          {"empty": empty}, errors)
    if verdict.get("action") == "refuse_space":
        raise LifeError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _currency_gate(method: str, currency: Any) -> Any:
    """Probe the legacy currency coercion in order
    (truthiness, str, strip, upper, length, then
    isalpha only on the branch legacy reached);
    the TS core decides the refusal. Runs before
    the Space gate, under global_legacy."""
    from src.dual_engine.life_trips_judgement import GLOBAL_SPACE

    # Currency identity is the locale authority
    # (currency-check 2026-12-28): the local isalpha()
    # probe stored "ÄBC" as a currency and fullwidth
    # "ＵＳＤ" as a second USD bucket. Canonical code
    # or refusal facts; evil subclasses never run.
    from src.common.locale_value import currency_code_or_none

    errors: dict = {}
    code = currency_code_or_none(currency) or ""
    length_ok = len(code) == 3
    alpha = bool(code)
    verdict = _probe_gate(
        method, GLOBAL_SPACE, "currency",
        {"length_ok": bool(length_ok), "alpha": bool(alpha)},
        errors)
    if verdict.get("action") == "refuse_currency":
        raise LifeError(
            f"币种非法（须三字母代码）: {currency!r}")
    return code


def _day_gate(method: str, envelope: str, value: Any,
              field: str = "日期"):
    """Probe the legacy parse_day coercion in order
    (str, strip, ten-character slice, fromisoformat);
    the TS core decides the refusal."""
    errors: dict = {}
    parsed: Any = None
    outcome = "ok"
    try:
        parsed = date.fromisoformat(str(value).strip()[:10])
    except (ValueError, AttributeError):
        outcome = "invalid"
        try:
            errors["day_refusal"] = LifeError(
                f"{field} 非法（须 ISO 日期）: {value!r}")
        except BaseException as exc:  # noqa: BLE001
            errors["day_probe"] = exc
            outcome = "error"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["day_probe"] = exc
        outcome = "error"
    facts = {"outcome": outcome}
    if outcome == "error":
        facts["error_stage"] = "day_probe"
    verdict = _judge(method, envelope,
                     {"phase": "day", **facts}, errors)
    if verdict.get("action") == "refuse_parse":
        raise errors["day_refusal"]
    return parsed


def _dt_gate(method: str, envelope: str, value: Any,
             field: str = "时间"):
    """Probe the legacy parse_dt coercion in order;
    the TS core decides the refusal."""
    errors: dict = {}
    parsed: Any = None
    outcome = "ok"
    try:
        parsed = datetime.fromisoformat(str(value).strip())
    except (ValueError, AttributeError):
        outcome = "invalid"
        try:
            errors["dt_refusal"] = LifeError(
                f"{field} 非法（须 ISO 日期时间）: {value!r}")
        except BaseException as exc:  # noqa: BLE001
            errors["dt_probe"] = exc
            outcome = "error"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["dt_probe"] = exc
        outcome = "error"
    facts = {"outcome": outcome}
    if outcome == "error":
        facts["error_stage"] = "dt_probe"
    verdict = _judge(method, envelope,
                     {"phase": "dt", **facts}, errors)
    if verdict.get("action") == "refuse_parse":
        raise errors["dt_refusal"]
    return parsed


def _window_gate(method: str, envelope: str, later: Any,
                 earlier: Any, message: str) -> None:
    errors: dict = {}
    before = False
    try:
        before = bool(later < earlier)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["window_probe"] = exc
    verdict = _probe_gate(method, envelope, "window",
                          {"before": before}, errors)
    if verdict.get("action") == "refuse_window":
        raise LifeError(message)


def _text_gate(method: str, envelope: str, value: Any,
               label: str) -> Any:
    """Probe the legacy require_text coercion in
    order; the TS core owns the truncation limit
    and decides the empty refusal."""
    errors: dict = {}
    text: Any = ""
    empty = True
    try:
        text = str(value or "").strip()
        empty = not text
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["text_probe"] = exc
    verdict = _probe_gate(method, envelope, "text",
                          {"empty": empty}, errors)
    if verdict.get("action") == "refuse_text":
        raise LifeError(f"{label} 不能为空")
    return text[:verdict.get("limit")]


def _slice_gate(method: str, envelope: str,
                value: Any) -> Any:
    errors: dict = {}
    text: Any = ""
    try:
        text = str(value or "").strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["slice_probe"] = exc
    verdict = _probe_gate(method, envelope, "slice",
                          {}, errors)
    return text[:verdict.get("limit")]


def _kind_gate(method: str, envelope: str, kind: Any) -> None:
    errors: dict = {}
    member = False
    kind_is_str = isinstance(kind, str)
    if not kind_is_str:
        try:
            member = bool(kind in KINDS)
        except BaseException as exc:  # noqa: BLE001
            errors["kind_probe"] = exc
    verdict = _probe_gate(
        method, envelope, "kind",
        {"kind_is_str": kind_is_str,
         "kind": str.__str__(kind) if kind_is_str else None,
         "member": member}, errors)
    if verdict.get("action") == "refuse_kind":
        raise LifeError(
            f"条目类型非法: {kind}，支持 {KINDS}")


def _money_gate(method: str, envelope: str, value: Any,
                field: str) -> Any:
    """Probe the legacy money coercion in order
    (str, Decimal, negative, then zero only on the
    branch legacy reached); TS decides refusal."""
    errors: dict = {}
    amount: Any = None
    outcome = "ok"
    negative = False
    zero = False
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        outcome = "invalid"
        try:
            errors["money_refusal"] = LifeError(
                f"{field} 非法: {value!r}")
        except BaseException as exc:  # noqa: BLE001
            errors["money_probe"] = exc
            outcome = "error"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["money_probe"] = exc
        outcome = "error"
    if outcome == "ok" and (isinstance(value, bool)
                            or not amount.is_finite()
                            or abs(amount) > Decimal("1e15")):
        outcome = "invalid"
        errors["money_refusal"] = LifeError(
            f"{field} 非法: {value!r}")
    if outcome == "ok":
        try:
            negative = bool(amount < 0)
            if not negative:
                zero = bool(amount == 0)
        except BaseException as exc:  # noqa: BLE001
            errors["money_probe"] = exc
            outcome = "error"
    facts = {"outcome": outcome, "negative": negative,
             "zero": zero, "allow_zero": True}
    if outcome == "error":
        facts["error_stage"] = "money_probe"
    verdict = _judge(method, envelope,
                     {"phase": "money", **facts}, errors)
    if verdict.get("action") == "refuse_money":
        if outcome == "invalid":
            raise errors["money_refusal"]
        raise LifeError(f"{field} 须为正数: {value!r}")
    return amount


def _find_gate(method: str, envelope: str, state: Any,
               space: Any, trip_id: Any):
    """Probe the legacy _find scan in order (id
    equality, then Space equality only where the
    id matched); the TS core decides refusal."""
    errors: dict = {}
    found: Any = None
    try:
        for trip in state["trips"]:
            if trip.get("id") == trip_id and \
                    trip.get("space_id") == space:
                found = trip
                break
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["find_probe"] = exc
    verdict = _probe_gate(method, envelope, "find",
                          {"found": found is not None}, errors)
    if verdict.get("action") == "refuse_find":
        raise LifeError("行程不存在于本 Space")
    return found


def create_trip(*, space_id: str, title: str, start: str, end: str,
                destination: str = "",
                path: Path | None = None) -> dict[str, Any]:
    method = "create_trip"
    envelope, space = _space_gate(method, space_id)
    first = _day_gate(method, envelope, start, "出发日")
    last = _day_gate(method, envelope, end, "返程日")
    _window_gate(method, envelope, last, first,
                 "返程日早于出发日")
    trip_id = uuid4().hex[:12]
    clean_title = _text_gate(method, envelope, title, "行程名")
    clean_destination = _slice_gate(
        method, envelope, destination)
    trip = {"id": trip_id, "space_id": space,
            "title": clean_title,
            "destination": clean_destination,
            "start": first.isoformat(), "end": last.isoformat(),
            "items": []}
    with _lock:
        state = _load(path)
        state["trips"].append(trip)
        _save(state, path)
    return {k: v for k, v in trip.items() if k != "items"}


def add_item(*, space_id: str, trip_id: str, kind: str, title: str,
             start: str, end: str, cost: Any = "0", currency: str = "CNY",
             booked_ref: str = "",
             path: Path | None = None) -> dict[str, Any]:
    method = "add_item"
    code = _currency_gate(method, currency)
    envelope, space = _space_gate(method, space_id)
    _kind_gate(method, envelope, kind)
    begin = _dt_gate(method, envelope, start, "开始")
    finish = _dt_gate(method, envelope, end, "结束")
    _window_gate(method, envelope, finish, begin,
                 "条目结束早于开始")
    item_id = uuid4().hex[:12]
    clean_title = _text_gate(method, envelope, title, "条目名")
    begin_text = begin.isoformat()
    finish_text = finish.isoformat()
    cost_text = str(_money_gate(method, envelope, cost, "费用"))
    clean_booked = _slice_gate(method, envelope, booked_ref)
    item = {"id": item_id, "kind": kind,
            "title": clean_title,
            "start": begin_text, "end": finish_text,
            "cost": cost_text, "currency": code,
            "booked_ref": clean_booked}
    with _lock:
        state = _load(path)
        trip = _find_gate(method, envelope, state, space, trip_id)
        trip.setdefault("items", []).append(item)
        _save(state, path)
    return dict(item)


def trip_summary(*, space_id: str, trip_id: str,
                 path: Path | None = None) -> dict[str, Any]:
    method = "trip_summary"
    envelope, space = _space_gate(method, space_id)
    trip = _find_gate(method, envelope, _load(path), space, trip_id)
    first = _day_gate(method, envelope, trip["start"])
    last = _day_gate(method, envelope, trip["end"])
    errors: dict = {}
    items: list = []
    costs: dict[Any, Decimal] = {}
    outside_before: list = []
    outside_after: list = []
    begin_before_end: list = []
    start_before_finish: list = []
    currency_codepoints: list = []
    currency_order_fallback = None
    booked_truthy: list = []
    day_diff = 0
    try:
        items = sorted(trip.get("items", []),
                       key=lambda i: i["start"])
        from src.common.locale_value import (
            currency_code_or_none)

        for item in items:
            # Stored shadow spelling is the same currency;
            # junk stored code refuses, never a fake bucket.
            code = currency_code_or_none(item["currency"])
            if code is None:
                raise LifeError("存量币种非法（须三字母代码）")
            item["currency"] = code
            costs[code] = (
                costs.get(code, Decimal("0"))
                + Decimal(item["cost"]))
        for idx, item in enumerate(items):
            begin = _parse_dt_probe(item["start"])
            finish = _parse_dt_probe(item["end"])
            before = bool(begin.date() < first)
            after = False
            if not before:
                after = bool(finish.date() > last)
            outside_before.append(before)
            outside_after.append(after)
            row_a = [False] * len(items)
            row_b = [False] * len(items)
            for offset, other in enumerate(items[idx + 1:]):
                j = idx + 1 + offset
                hit = bool(begin < _parse_dt_probe(other["end"]))
                row_a[j] = hit
                if hit:
                    row_b[j] = bool(
                        _parse_dt_probe(other["start"]) < finish)
            begin_before_end.append(row_a)
            start_before_finish.append(row_b)
        keys = list(costs.keys())
        if all(isinstance(k, str) for k in keys):
            currency_codepoints = [
                [ord(ch) for ch in str.__str__(k)] for k in keys]
        else:
            ordered = sorted(costs.items())
            currency_order_fallback = [
                keys.index(k) for k, _v in ordered]
            currency_codepoints = [[] for _k in keys]
        booked_truthy = [bool(i["booked_ref"]) for i in items]
        day_diff = (last - first).days
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["summary_probe"] = exc
    facts = {"day_diff": day_diff,
             "outside_before": outside_before,
             "outside_after": outside_after,
             "conflict_begin_before_end": begin_before_end,
             "conflict_start_before_finish": start_before_finish,
             "booked_truthy": booked_truthy,
             "currency_codepoints": currency_codepoints}
    verdict = _probe_gate(method, envelope, "summary",
                          facts, errors)
    keys = list(costs.keys())
    order = currency_order_fallback
    if order is None:
        order = verdict.get("currency_order") or []
    return {"trip_id": trip["id"], "title": trip["title"],
            "destination": trip["destination"],
            "start": trip["start"], "end": trip["end"],
            "days": verdict.get("days"),
            "items": [dict(i) for i in items],
            "cost_by_currency": {
                keys[i]: str(costs[keys[i]]) for i in order},
            "unbooked": verdict.get("unbooked"),
            "conflicts": [
                [items[i]["id"], items[j]["id"]]
                for i, j in verdict.get("conflict_pairs") or []],
            "outside_window": [
                items[i]["id"]
                for i in verdict.get("outside_indices") or []],
            "booking_placed": verdict.get("booking_placed"),
            "note": "只规划不预订；订票订房花费恒 Hughes 确认"}


def _parse_dt_probe(value: Any):
    """Legacy parse_dt probe for stored items; the
    caller captures the error for the TS core to
    select, preserving legacy raise order."""
    try:
        return datetime.fromisoformat(str(value).strip())
    except (ValueError, AttributeError):
        raise LifeError(
            f"时间 非法（须 ISO 日期时间）: {value!r}") from None


def list_trips(*, space_id: str,
               path: Path | None = None) -> dict[str, Any]:
    method = "list_trips"
    envelope, space = _space_gate(method, space_id)
    errors: dict = {}
    rows: list = []
    try:
        rows = [{k: v for k, v in t.items() if k != "items"}
                | {"item_count": len(t.get("items", []))}
                for t in _load(path)["trips"]
                if t.get("space_id") == space]
        rows.sort(key=lambda t: t["start"])
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["list_probe"] = exc
    verdict = _probe_gate(method, envelope, "list",
                          {"row_count": len(rows)}, errors)
    return {"trips": rows, "count": verdict.get("count"),
            "booking_placed": verdict.get("booking_placed")}
