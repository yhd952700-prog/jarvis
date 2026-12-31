"""健康提醒薄切片（生活组 B32，140cov 裁定 D）。

MedTimer GPL-3.0 / Habitica GPL-3.0 只借用药/复诊提醒交互设计，
不嵌入。健康数据汇总唯一权威仍是 src/ai/health_summary；本
模块只存提醒计划（标签/时刻/星期）与本地确认记录，本地优先、
Bot 默认不可读（不提供 Bot 面，bot_readable 恒 False）、不做
诊断/用药建议（kind 白名单拒绝 diagnosis 等）、提醒呈现归
既有提醒权威，本模块不外发（sent_externally 恒 False）。

判定唯一权威是 TS 核心
``sidecar/src/life-health-remind-judgement.ts``
（双引擎 295A 真移植，判定形态 Paperclip MIT
validators，IPC ``health.remind``）：space 门、
kind 白名单、HH:MM 时刻形与去重排序、weekdays
去重排序与 0-6 门、label 非空与截断上限、日期
门与星期计算、due 选取（space/active/星期/
已 ack 过滤与时刻排序）、ack 存在门与去重、
list/delete 的 Space 选取与计数。此前 Python
判定已删，本模块只做分阶段探针适配保旧序：
space、kind、times、weekdays、label（add）；
space、day、逐行 space/active/星期/ack（due）；
space、day、time、存在、去重（ack）；space、
选取（list/delete）。typed facts 进 IPC（等值/
真值布尔、时刻形分量、weekday 十进制文本、
label 空/长、日期分量），space/label/id 与
day/time 原文不进 IPC，值与错误文案本地回填，
JSON 存储/锁/uuid 留 Python 数据面。信封为
调用方真 Space；无效 Space 主张走
global_legacy 信封由 TS 核心裁定旧错误。核心
不可用上抛 fail-closed，绝不本地编造判定。
冷路径（gateway/life_api 健康端点）。

收窄登记：gateway 有界 plain str/int 输入与
add_schedule/ack 写的完整 store 行。怪癖保：
kind 先于 times、times 先于 weekdays 转换、
weekdays 先于 label 门；weekdays 为假值即全
七天；重复 times/weekdays 折叠；due 按时刻
稳定排序；重复 ack 为 no-op 仍返回该行；
acked 匹配用原始 day 文本。
"""
from __future__ import annotations

import unicodedata
from datetime import date
from pathlib import Path
from typing import Any
from uuid import uuid4

from src.common.health_value import (
    judged_remind_verdict, remind_clean_row, remind_exact_text,
    remind_identity_or_none)
from src.life._common import LifeError, _lock, load, save

_NAME, _ENV = "life-health-remind.json", "JARVIS_LIFE_HEALTH_REMIND_STORE"
KINDS = ("medication", "checkup", "habit")


def _judge(envelope: str, phase: str, params: dict[str, Any],
           errors: dict[str, BaseException],
           staged: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.life_health_remind_judgement import judge

    verdict = judge("health_remind", envelope, params)
    judged = judged_remind_verdict(
        phase, verdict,
        {**staged, "error_sources": tuple(errors)})
    if judged is None:
        raise TypeError("health remind verdict rejected")
    if judged["action"] == "raise":
        raise errors[judged["source"]]
    return judged


def _space_gate(space_id: Any) -> tuple[str, str]:
    """Exact bounded space text only; containers/subclasses are a
    blank claim the TS core refuses (no repr into envelope)."""
    from src.dual_engine.life_health_remind_judgement import (
        GLOBAL_SPACE,
    )

    # Canonical identity only: fullwidth/human:/padded spellings
    # are the same Space, namespace/ADS/encoded/reserved refuse
    # (health-check-h second-Space shadow).
    space = remind_identity_or_none(space_id) or ""
    blank = not space
    if blank:
        raise LifeError(
            "必须带 space_id（Space 隔离，fail-closed）")
    envelope = space if not blank else GLOBAL_SPACE
    verdict = _judge(
        envelope, "space",
        {"phase": "space",
         "space_kind": "blank" if blank else "ok",
         "error_source": None}, {}, {"blank": blank})
    if verdict["action"] == "refuse_space":
        raise LifeError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _day_gate(envelope: str, value: Any) -> tuple[int, str]:
    text = remind_exact_text(value, 64)
    parsed: Any = None
    ok = False
    canonical = text.strip() if text is not None else ""
    # Exact canonical YYYY-MM-DD only: trailing garbage/basic
    # format were second day spellings ack/due never matched
    # (health-check-h).
    if len(canonical) == 10 and canonical[4] == "-" \
            and canonical[7] == "-" and canonical.isascii() \
            and canonical.replace("-", "").isdigit():
        try:
            parsed = date.fromisoformat(canonical)
            ok = parsed.isoformat() == canonical
        except ValueError:
            ok = False
    if not ok:
        raise LifeError("日期 非法（须 ISO 日期）")
    verdict = _judge(
        envelope, "day",
        {"phase": "day", "ok": ok,
         "year": parsed.year if ok else None,
         "month": parsed.month if ok else None,
         "day": parsed.day if ok else None,
         "error_source": None}, {},
        {"ok": ok, "weekday": parsed.weekday() if ok else None})
    if verdict["action"] == "refuse_day":
        raise LifeError("日期 非法（须 ISO 日期）")
    return verdict["weekday"], canonical


def _time_fact(text: str) -> dict[str, Any]:
    def _digit(ch: str) -> bool:
        return unicodedata.category(ch) == "Nd"

    mask = 0
    for bit, index in enumerate((0, 1, 3, 4)):
        if index < len(text) and _digit(text[index]):
            mask |= 1 << bit
    hour = (int(text[0:2])
            if len(text) >= 2 and mask & 0b0011 == 0b0011
            else None)
    minute = (int(text[3:5])
              if len(text) >= 5 and mask & 0b1100 == 0b1100
              else None)
    return {
        "len": len(text),
        "colon": len(text) > 2 and text[2] == ":",
        "mask": mask,
        "hour_tens_ascii": bool(text) and text[0] in "012",
        "minute_tens_ascii": len(text) > 3 and text[3] in "012345",
        "hour": hour,
        "minute": minute,
    }


def _time_valid(text: Any) -> bool:
    if remind_exact_text(text, 5) is None or not text.isascii():
        return False  # shadow digits are a second time spelling
    fact = _time_fact(text)
    return (fact["len"] == 5 and fact["colon"]
            and fact["mask"] == 15 and fact["hour_tens_ascii"]
            and fact["minute_tens_ascii"]
            and fact["hour"] is not None and fact["hour"] <= 23
            and fact["minute"] is not None
            and fact["minute"] <= 59)


def _state(path, write: bool = False):
    state = load(_NAME, _ENV, "schedules", path)
    state.setdefault("acks", [])
    for key in ("schedules", "acks"):
        if type(state.get(key)) is not list:
            if write:
                raise TypeError("health remind store rejected")
            state[key] = []
    return state


def _row_space_eq(row: Any, space: str) -> bool:
    return (type(row) is dict
            and remind_identity_or_none(row.get("space_id")) == space)


def add_schedule(*, space_id: str, label: str, kind: str,
                 times: list[str], weekdays: list[int] | None = None,
                 path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    kind_text = remind_exact_text(kind, 64)
    eq = [kind_text == known for known in KINDS]
    if not any(eq):
        raise LifeError(
            f"提醒类型非法，支持 {KINDS}（不做诊断）")
    verdict = _judge(
        envelope, "kind",
        {"phase": "kind", "eq": eq, "error_source": None},
        {}, {"eq": eq})
    if verdict["action"] == "refuse_kind":
        raise LifeError(
            f"提醒类型非法，支持 {KINDS}（不做诊断）")
    texts: list[str] = []
    present = type(times) in (list, tuple) and 0 < len(times) <= 64
    if present:
        for item in times:
            text = remind_exact_text(item, 5)
            texts.append(text if text is not None else "")
    valid = [_time_valid(text) for text in texts]
    if not present or not all(valid):
        raise LifeError("时刻须为 HH:MM 列表")
    verdict = _judge(
        envelope, "times",
        {"phase": "times", "present": present,
         "items": [_time_fact(text) for text in texts],
         "error_source": None}, {},
        {"present": present, "valid": valid, "texts": texts})
    if verdict["action"] == "refuse_times":
        raise LifeError("时刻须为 HH:MM 列表")
    ordered_times = [texts[index] for index in verdict["order"]]
    if weekdays is None or (
            type(weekdays) in (list, tuple) and not weekdays):
        values = list(range(7))
    elif type(weekdays) in (list, tuple) and len(weekdays) <= 64 \
            and all(type(d) is int for d in weekdays):
        values = list(weekdays)
    else:
        raise LifeError("weekdays 须 0-6（周一=0）")
    if any(not 0 <= d <= 6 for d in values):
        raise LifeError("weekdays 须 0-6（周一=0）")
    verdict = _judge(
        envelope, "weekdays",
        {"phase": "weekdays",
         "values": [str(d) for d in values],
         "error_source": None}, {}, {"values": values})
    if verdict["action"] == "refuse_weekdays":
        raise LifeError("weekdays 须 0-6（周一=0）")
    days = verdict["days"]
    label_text = remind_exact_text(label, 100000)
    text = label_text.strip() if label_text is not None else ""
    if not text:
        raise LifeError("标签 不能为空")
    verdict = _judge(
        envelope, "label",
        {"phase": "label", "empty": not text,
         "length": len(text), "error_source": None}, {},
        {"empty": not text, "length": len(text)})
    if verdict["action"] == "refuse_label":
        raise LifeError("标签 不能为空")
    row = {"id": uuid4().hex[:12], "space_id": space,
           "label": text[:verdict["keep"]], "kind": kind_text,
           "times": ordered_times, "weekdays": days,
           "active": True}
    with _lock:
        state = _state(path, write=True)
        state["schedules"].append(row)
        save(_NAME, _ENV, state, path)
    return dict(row)


def due_on(*, space_id: str, day: str,
           path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    weekday, day = _day_gate(envelope, day)
    state = _state(path)
    acked = set()
    for ack_row in state["acks"]:
        if type(ack_row) is not dict:
            continue
        if remind_identity_or_none(ack_row.get("space_id")) == space \
                and remind_exact_text(ack_row.get("day"), 64) == day:
            sid = remind_identity_or_none(
                ack_row.get("schedule_id"), 128)
            slot = remind_exact_text(ack_row.get("time"), 5)
            if sid is not None and slot is not None:
                acked.add((sid, slot))
    rows: list[dict[str, Any]] = []
    eligible: dict[tuple[int, int], tuple[int, int]] = {}
    clean_rows = []
    for index, row in enumerate(state["schedules"]):
        clean = remind_clean_row(row, KINDS)
        clean_rows.append(clean)
        space_eq = _row_space_eq(row, space)
        active = clean is not None and clean["active"]
        fact: dict[str, Any] = {
            "space_eq": space_eq, "active": active,
            "weekdays": [], "times": []}
        if space_eq and active and clean is not None:
            fact["weekdays"] = clean["weekdays"]
            for slot, slot_text in enumerate(clean["times"]):
                hour, minute = int(slot_text[:2]), int(slot_text[3:])
                is_acked = (clean["id"], slot_text) in acked
                fact["times"].append(
                    {"hour": hour, "minute": minute,
                     "acked": is_acked})
                if weekday in clean["weekdays"] and not is_acked:
                    eligible[(index, slot)] = (hour, minute)
        rows.append(fact)
    verdict = _judge(
        envelope, "due",
        {"phase": "due", "weekday": weekday, "rows": rows}, {},
        {"eligible": eligible})
    due = []
    for entry in verdict["due"]:
        clean = clean_rows[entry["row"]]
        due.append({"schedule_id": clean["id"],
                    "label": clean["label"], "kind": clean["kind"],
                    "day": day,
                    "time": clean["times"][entry["time"]]})
    return {"day": day, "due": due, "bot_readable": False,
            "sent_externally": False,
            "note": "本地提醒计划，Bot 默认不可读，不诊断不外发"}


def ack(*, space_id: str, schedule_id: str, day: str, time: str,
        path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    _weekday, day = _day_gate(envelope, day)
    time_text = remind_exact_text(time, 5)
    if not _time_valid(time_text):
        raise LifeError("时刻须 HH:MM")
    verdict = _judge(
        envelope, "time_one",
        {"phase": "time_one",
         "item": _time_fact(time_text or ""),
         "error_source": None}, {},
        {"valid": _time_valid(time_text)})
    if verdict["action"] == "refuse_time":
        raise LifeError("时刻须 HH:MM")
    sid = remind_identity_or_none(schedule_id, 128)
    day_text = day
    with _lock:
        state = _state(path, write=True)
        matches = [bool(sid is not None
                        and type(r) is dict
                        and remind_identity_or_none(
                            r.get("id"), 128) == sid
                        and _row_space_eq(r, space))
                   for r in state["schedules"]]
        verdict = _judge(
            envelope, "find",
            {"phase": "find", "matches": matches}, {},
            {"matches": matches})
        if verdict["action"] == "refuse_missing":
            raise LifeError("提醒计划不存在于本 Space")
        row = {"space_id": space, "schedule_id": sid,
               "day": day_text, "time": time_text}
        verdict = _judge(
            envelope, "ack_dedupe",
            {"phase": "ack_dedupe",
             "exists": row in state["acks"]}, {},
            {"exists": row in state["acks"]})
        if verdict["action"] == "append":
            state["acks"].append(row)
            save(_NAME, _ENV, state, path)
    return dict(row)


def delete_all(*, space_id: str, path: Path | None = None) -> int:
    envelope, space = _space_gate(space_id)
    with _lock:
        state = _state(path, write=True)
        schedules = [_row_space_eq(r, space)
                     for r in state["schedules"]]
        acks = [_row_space_eq(a, space) for a in state["acks"]]
        verdict = _judge(
            envelope, "delete",
            {"phase": "delete", "schedules": schedules,
             "acks": acks}, {},
            {"schedules": schedules, "acks": acks})
        state["schedules"] = [state["schedules"][index]
                              for index in verdict["keep_schedules"]]
        state["acks"] = [state["acks"][index]
                         for index in verdict["keep_acks"]]
        save(_NAME, _ENV, state, path)
    return verdict["removed"]


def list_schedules(*, space_id: str,
                   path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    schedules = _state(path)["schedules"]
    matches = [_row_space_eq(r, space) for r in schedules]
    verdict = _judge(
        envelope, "select",
        {"phase": "select", "matches": matches}, {},
        {"matches": matches})
    rows = [remind_clean_row(schedules[index], KINDS)
            for index in verdict["indices"]]
    return {"schedules": rows, "count": verdict["count"],
            "bot_readable": False, "sent_externally": False}
