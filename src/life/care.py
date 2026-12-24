"""关怀提醒薄切片（生活组 B34，140cov 裁定 D）。

Monica AGPL-3.0 只借关系模型设计、Home Assistant Apache-2.0
只作触发参考，均不嵌入。本地台账：生日/纪念日年度复现
（闰日非闰年落 2-28）、久未联系阈值、提醒限频（同人最小
间隔内不重复提醒）。只提醒 Hughes 本人，对外问候发送恒审批
门，本模块无发送路径，sent_externally 恒 False。

判定唯一权威是 TS 核心
``sidecar/src/life-care-judgement.ts``
（双引擎 236A 真移植，判定形态 Paperclip MIT
validators，IPC ``life.care``）：space 门、
可选日期门、阈值/限频天数门、姓名/关系文本门与
截断上限、年度复现与 lead 窗、久未联系阈值与
提醒冷却、更新存在门、列表选取。此前 Python
判定已删，本模块只做分阶段探针适配保旧序短路：
space、可选日期（真值才探）、阈值、行构造
（add）；space、today、逐人 space/年度/lead/
久未/冷却、sort（due）；space、today、存在
（mark）；space、逐行选取、sort（list）。
typed facts 进 IPC（等值/真值/比较布尔、日期
分量、天数偏移、阈值整数），姓名/关系/日期
原文/space 与 person id 不进 IPC，值与错误
文案本地回填，JSON 存储执行留 Python 数据面。
信封为调用方真 Space；无效 Space 主张走
global_legacy 信封由 TS 核心裁定旧错误。核心
不可用上抛 fail-closed，绝不本地编造判定。
冷路径（gateway/life_api 关怀端点）。

怪癖保：可选日期真值才校验、行构造时再探真值；
int(stale_days) 先于 int(min_interval_days)
且前者已拒时后者不转换；年度复现先今年后明年、
lead 窗命中即停；int(lead_days) 只在年度日未
过去时转换；冷却先于久未阈值探针求值；文本
先 strip 再判空、超长静默截断；日期文本先切
十字符再解析。
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any
from uuid import uuid4

from src.life._common import LifeError, _lock, load, save

_NAME, _ENV = "life-care.json", "JARVIS_LIFE_CARE_STORE"


def _judge(envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.life_care_judgement import judge

    verdict = judge("life_care", envelope, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"life care probe {source} failed "
            "without a captured error")
    return verdict


def _space_gate(space_id: Any) -> tuple[str, Any]:
    """Probe the legacy require_space coercion in
    order; the TS core decides the refusal. An
    invalid claim travels under global_legacy."""
    from src.dual_engine.life_care_judgement import GLOBAL_SPACE

    errors: dict[str, BaseException] = {}
    space: Any = ""
    kind = "blank"
    try:
        space = str(space_id or "").strip()
        kind = "ok" if space else "blank"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    envelope = (str.__str__(space)
                if kind == "ok" and isinstance(space, str)
                else GLOBAL_SPACE)
    verdict = _judge(
        envelope,
        {"phase": "space", "space_kind": kind,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise LifeError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _day_gate(envelope: str, value: Any,
              field: str) -> date:
    """Probe the legacy parse_day coercion in order
    (str, strip, ten-character slice, ISO parse);
    only date components cross IPC and the TS core
    decides the refusal. A probe error the legacy
    parser caught refuses as an illegal date,
    anything else re-raises in the old position."""
    errors: dict[str, BaseException] = {}
    parsed: Any = None
    ok = False
    try:
        parsed = date.fromisoformat(str(value).strip()[:10])
        ok = True
    except BaseException as exc:  # noqa: BLE001 - TS selects
        if not isinstance(exc, (ValueError, AttributeError)):
            errors["day_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "day", "ok": ok,
         "year": parsed.year if ok else None,
         "month": parsed.month if ok else None,
         "day": parsed.day if ok else None,
         "error_source": "day_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_day":
        raise LifeError(f"{field} 非法（须 ISO 日期）: {value!r}")
    return date(verdict["year"], verdict["month"], verdict["day"])


def _present_gate(envelope: str, probe: Any) -> bool:
    """probe is (truthy, errors) already probed in
    the old position; the TS core decides presence."""
    truthy, errors = probe
    verdict = _judge(
        envelope,
        {"phase": "present", "truthy": truthy,
         "error_source": "present_probe" if errors else None},
        errors)
    return verdict.get("action") == "present"


def _truthy_probe(value: Any) -> tuple[bool, dict[str, BaseException]]:
    errors: dict[str, BaseException] = {}
    truthy = False
    try:
        truthy = bool(value)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["present_probe"] = exc
    return truthy, errors


def _pick_gate(envelope: str, value: Any) -> Any:
    """Legacy ``value or ""``: probe truthiness in
    the old position, TS decides keep vs blank."""
    errors: dict[str, BaseException] = {}
    truthy = False
    try:
        truthy = bool(value)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["pick_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "pick", "truthy": truthy,
         "error_source": "pick_probe" if errors else None},
        errors)
    return value if verdict.get("action") == "keep" else ""


def _text_gate(envelope: str, value: Any, field: str,
               label: str) -> Any:
    """Probe the legacy require_text / relation
    coercion in order (truthiness, str, strip,
    empty bool); the TS core owns the per-field
    truncation limit and the empty refusal."""
    errors: dict[str, BaseException] = {}
    text: Any = ""
    empty = True
    try:
        text = str(value or "").strip()
        empty = not text
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["text_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "text", "field": field, "empty": empty,
         "error_source": "text_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_text_empty":
        raise LifeError(f"{label} 不能为空")
    return text[:verdict.get("limit")]


def add_person(*, space_id: str, name: str, relation: str = "",
               birthday: str = "", anniversary: str = "",
               last_contacted: str = "", stale_days: int = 90,
               min_interval_days: int = 14,
               path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    for field, value in (("生日", birthday), ("纪念日", anniversary),
                         ("上次联系", last_contacted)):
        if _present_gate(envelope, _truthy_probe(value)):
            _day_gate(envelope, value, field)
    errors: dict[str, BaseException] = {}
    stale_lt_1 = False
    min_lt_0: bool | None = None
    try:
        stale_lt_1 = bool(int(stale_days) < 1)
        if not stale_lt_1:
            min_lt_0 = bool(int(min_interval_days) < 0)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["threshold_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "thresholds", "stale_lt_1": stale_lt_1,
         "min_lt_0": min_lt_0,
         "error_source": "threshold_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_thresholds":
        raise LifeError("阈值/限频天数非法")
    row = {"id": uuid4().hex[:12], "space_id": space,
           "name": _text_gate(envelope, name, "name", "姓名"),
           "relation": _text_gate(
               envelope, relation, "relation", "关系"),
           "birthday": _pick_gate(envelope, birthday),
           "anniversary": _pick_gate(envelope, anniversary),
           "last_contacted": _pick_gate(envelope, last_contacted),
           "stale_days": int(stale_days),
           "min_interval_days": int(min_interval_days),
           "last_reminded": ""}
    with _lock:
        state = load(_NAME, _ENV, "people", path)
        state["people"].append(row)
        save(_NAME, _ENV, state, path)
    return dict(row)


def _person_space_gate(envelope: str, person: Any,
                       space: Any) -> bool:
    errors: dict[str, BaseException] = {}
    unequal = True
    try:
        unequal = bool(person.get("space_id") != space)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["person_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "person_space", "unequal": unequal,
         "error_source": "person_probe" if errors else None},
        errors)
    return verdict.get("action") == "include"


def _delta(envelope: str, now: date, other: date) -> int:
    verdict = _judge(
        envelope,
        {"phase": "delta", "now_year": now.year,
         "now_month": now.month, "now_day": now.day,
         "other_year": other.year, "other_month": other.month,
         "other_day": other.day, "error_source": None},
        {})
    return int(verdict["days"])


def due(*, space_id: str, today: str, lead_days: int = 7,
        path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    now = _day_gate(envelope, today, "今天")
    rows = []
    for person in load(_NAME, _ENV, "people", path)["people"]:
        if not _person_space_gate(envelope, person, space):
            continue
        for kind in ("birthday", "anniversary"):
            errors: dict[str, BaseException] = {}
            raw: Any = None
            try:
                raw = person.get(kind)
            except BaseException as exc:  # noqa: BLE001
                errors["present_probe"] = exc
            truthy, probe_errors = (
                (False, errors) if errors else _truthy_probe(raw))
            if not _present_gate(envelope, (truthy, probe_errors)):
                continue
            for offset in (0, 1):
                origin = _day_gate(envelope, person[kind], "日期")
                verdict = _judge(
                    envelope,
                    {"phase": "annual",
                     "origin_month": origin.month,
                     "origin_day": origin.day,
                     "now_year": now.year, "now_month": now.month,
                     "now_day": now.day, "year_offset": offset,
                     "error_source": None},
                    {})
                if verdict.get("action") == "raise_year_range":
                    raise ValueError(
                        f"year {verdict.get('year')} is out of range")
                days_left = int(verdict["days_left"])
                lead_errors: dict[str, BaseException] = {}
                lead: str | None = None
                if days_left >= 0:
                    try:
                        lead = str(int.__int__(int(lead_days)))
                    except BaseException as exc:  # noqa: BLE001
                        lead_errors["lead_probe"] = exc
                lead_verdict = _judge(
                    envelope,
                    {"phase": "lead", "days_left": days_left,
                     "lead": lead,
                     "error_source": (
                         "lead_probe" if lead_errors else None)},
                    lead_errors)
                if lead_verdict.get("action") == "include":
                    rows.append({"person_id": person["id"],
                                 "name": person["name"], "kind": kind,
                                 "date": verdict["iso"],
                                 "days_left": days_left})
                    break
        errors = {}
        raw = None
        try:
            raw = person.get("last_contacted")
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["present_probe"] = exc
        truthy, probe_errors = (
            (False, errors) if errors else _truthy_probe(raw))
        if _present_gate(envelope, (truthy, probe_errors)):
            idle = _delta(
                envelope, now,
                _day_gate(envelope, person["last_contacted"], "日期"))
            reminded_raw = person.get("last_reminded")
            reminded = _pick_gate(envelope, reminded_raw)
            cooled_errors: dict[str, BaseException] = {}
            reminded_truthy = False
            delta_ge_min: bool | None = None
            try:
                reminded_truthy = bool(reminded)
                if reminded_truthy:
                    delta = _delta(
                        envelope, now,
                        _day_gate(envelope, reminded, "日期"))
                    delta_ge_min = bool(
                        delta >= person["min_interval_days"])
            except BaseException as exc:  # noqa: BLE001 - TS selects
                # LifeError from the day gate is the legacy
                # refusal itself, not a probe error to select.
                if isinstance(exc, LifeError):
                    raise
                cooled_errors["cooled_probe"] = exc
            cooled_verdict = _judge(
                envelope,
                {"phase": "cooled",
                 "reminded_truthy": reminded_truthy,
                 "delta_ge_min": delta_ge_min,
                 "error_source": (
                     "cooled_probe" if cooled_errors else None)},
                cooled_errors)
            stale_errors: dict[str, BaseException] = {}
            idle_ge_stale = False
            try:
                idle_ge_stale = bool(idle >= person["stale_days"])
            except BaseException as exc:  # noqa: BLE001 - TS selects
                stale_errors["stale_probe"] = exc
            stale_verdict = _judge(
                envelope,
                {"phase": "stale", "idle_ge_stale": idle_ge_stale,
                 "cooled": bool(cooled_verdict.get("cooled")),
                 "error_source": (
                     "stale_probe" if stale_errors else None)},
                stale_errors)
            if stale_verdict.get("action") == "include":
                rows.append({"person_id": person["id"],
                             "name": person["name"],
                             "kind": "stale_contact",
                             "date": now.isoformat(),
                             "idle_days": idle})
    _judge(envelope, {"phase": "sort_gate", "error_source": None}, {})
    rows.sort(key=lambda r: (r["date"], r["name"]))
    return {"today": today, "due": rows, "sent_externally": False,
            "note": "只提醒本人；对外问候恒审批门，本模块不发送"}


def _update(envelope: str, space: Any, person_id: str, field: str,
            today: str, path: Path | None) -> dict[str, Any]:
    _day_gate(envelope, today, "今天")
    with _lock:
        state = load(_NAME, _ENV, "people", path)
        people = state["people"]
        errors: dict[str, BaseException] = {}
        matches: list[bool] = []
        try:
            for person in people:
                matched = bool(
                    person.get("id") == person_id
                    and person.get("space_id") == space)
                matches.append(matched)
                if matched:
                    break
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["find_probe"] = exc
        verdict = _judge(
            envelope,
            {"phase": "find", "matches": matches,
             "error_source": "find_probe" if errors else None},
            errors)
        if verdict.get("action") == "refuse_missing":
            raise LifeError("联系人不存在于本 Space")
        person = people[int(verdict["index"])]
        person[field] = today
        save(_NAME, _ENV, state, path)
    return dict(person)


def mark_reminded(*, space_id: str, person_id: str, today: str,
                  path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    return _update(envelope, space, person_id,
                   "last_reminded", today, path)


def mark_contacted(*, space_id: str, person_id: str, today: str,
                   path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    return _update(envelope, space, person_id,
                   "last_contacted", today, path)


def list_people(*, space_id: str,
                path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    rows = []
    for person in load(_NAME, _ENV, "people", path)["people"]:
        if _person_space_gate(envelope, person, space):
            rows.append(dict(person))
    _judge(envelope, {"phase": "sort_gate", "error_source": None}, {})
    rows.sort(key=lambda p: p["name"])
    return {"people": rows, "count": len(rows),
            "sent_externally": False}
