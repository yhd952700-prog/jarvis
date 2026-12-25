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

from src.life._common import LifeError, _lock, load, save

_NAME, _ENV = "life-health-remind.json", "JARVIS_LIFE_HEALTH_REMIND_STORE"
KINDS = ("medication", "checkup", "habit")


def _judge(envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.life_health_remind_judgement import judge

    verdict = judge("health_remind", envelope, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"health remind probe {source} failed "
            "without a captured error")
    return verdict


def _space_gate(space_id: Any) -> tuple[str, str]:
    """Probe the legacy require_space coercion in
    order; the TS core decides the refusal. An
    invalid claim travels under global_legacy."""
    from src.dual_engine.life_health_remind_judgement import (
        GLOBAL_SPACE,
    )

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


def _day_gate(envelope: str, value: Any) -> int:
    """Probe the legacy parse_day coercion in order
    (str, strip, ten-character slice, ISO parse);
    only date components cross IPC, the TS core
    decides the refusal and computes the weekday
    (Monday=0)."""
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
        raise LifeError(f"日期 非法（须 ISO 日期）: {value!r}")
    return int(verdict["weekday"])


def _time_fact(text: str) -> dict[str, Any]:
    """Typed shape facts for one time text; the
    text itself never crosses IPC. Python ``\\d``
    is Unicode Nd, the legacy [01]/[0-5] classes
    are ASCII tens digits."""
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


def _state(path):
    state = load(_NAME, _ENV, "schedules", path)
    state.setdefault("acks", [])
    return state


def add_schedule(*, space_id: str, label: str, kind: str,
                 times: list[str], weekdays: list[int] | None = None,
                 path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    errors: dict[str, BaseException] = {}
    eq: list[bool] = []
    try:
        for known in KINDS:
            eq.append(bool(kind == known))
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["kind_probe"] = exc
        eq.extend([False] * (len(KINDS) - len(eq)))
    verdict = _judge(
        envelope,
        {"phase": "kind", "eq": eq,
         "error_source": "kind_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_kind":
        raise LifeError(
            f"提醒类型非法: {kind}，支持 {KINDS}（不做诊断）")
    errors = {}
    texts: list[str] = []
    present = False
    try:
        present = bool(times)
        if present:
            for item in times:
                texts.append(str(item))
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["times_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "times", "present": present,
         "items": [_time_fact(text) for text in texts],
         "error_source": "times_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_times":
        raise LifeError("时刻须为 HH:MM 列表")
    ordered_times = [texts[index] for index in verdict["order"]]
    errors = {}
    values: list[str] = []
    try:
        source = weekdays or range(7)
        for item in source:
            values.append(str(int(item)))
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["weekdays_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "weekdays", "values": values,
         "error_source": "weekdays_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_weekdays":
        raise LifeError("weekdays 须 0-6（周一=0）")
    days = verdict["days"]
    errors = {}
    text = ""
    try:
        text = str(label or "").strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["label_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "label", "empty": not text,
         "length": len(text),
         "error_source": "label_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_label":
        raise LifeError("标签 不能为空")
    row = {"id": uuid4().hex[:12], "space_id": space,
           "label": text[:int(verdict["keep"])], "kind": kind,
           "times": ordered_times, "weekdays": days,
           "active": True}
    with _lock:
        state = _state(path)
        state["schedules"].append(row)
        save(_NAME, _ENV, state, path)
    return dict(row)


def due_on(*, space_id: str, day: str,
           path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    weekday = _day_gate(envelope, day)
    state = _state(path)
    acked = {(a["schedule_id"], a["time"]) for a in state["acks"]
             if a.get("space_id") == space and a.get("day") == day}
    rows: list[dict[str, Any]] = []
    for row in state["schedules"]:
        space_eq = row.get("space_id") == space
        active = bool(row.get("active"))
        fact: dict[str, Any] = {
            "space_eq": space_eq, "active": active,
            "weekdays": [], "times": []}
        if space_eq and active:
            fact["weekdays"] = [int(d) for d in row["weekdays"]]
            fact["times"] = [
                {"hour": int(str(t)[0:2]),
                 "minute": int(str(t)[3:5]),
                 "acked": (row["id"], t) in acked}
                for t in row["times"]]
        rows.append(fact)
    verdict = _judge(
        envelope,
        {"phase": "due", "weekday": weekday, "rows": rows}, {})
    due = []
    for entry in verdict["due"]:
        row = state["schedules"][int(entry["row"])]
        due.append({"schedule_id": row["id"], "label": row["label"],
                    "kind": row["kind"], "day": day,
                    "time": row["times"][int(entry["time"])]})
    return {"day": day, "due": due, "bot_readable": False,
            "sent_externally": False,
            "note": "本地提醒计划，Bot 默认不可读，不诊断不外发"}


def ack(*, space_id: str, schedule_id: str, day: str, time: str,
        path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    _day_gate(envelope, day)
    errors: dict[str, BaseException] = {}
    text = ""
    try:
        text = str(time)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["time_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "time_one", "item": _time_fact(text),
         "error_source": "time_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_time":
        raise LifeError("时刻须 HH:MM")
    with _lock:
        state = _state(path)
        matches = [bool(r.get("id") == schedule_id
                        and r.get("space_id") == space)
                   for r in state["schedules"]]
        verdict = _judge(
            envelope, {"phase": "find", "matches": matches}, {})
        if verdict.get("action") == "refuse_missing":
            raise LifeError("提醒计划不存在于本 Space")
        row = {"space_id": space, "schedule_id": schedule_id,
               "day": day, "time": time}
        verdict = _judge(
            envelope,
            {"phase": "ack_dedupe",
             "exists": row in state["acks"]}, {})
        if verdict.get("action") == "append":
            state["acks"].append(row)
            save(_NAME, _ENV, state, path)
    return dict(row)


def delete_all(*, space_id: str, path: Path | None = None) -> int:
    envelope, space = _space_gate(space_id)
    with _lock:
        state = _state(path)
        verdict = _judge(
            envelope,
            {"phase": "delete",
             "schedules": [bool(r.get("space_id") == space)
                           for r in state["schedules"]],
             "acks": [bool(a.get("space_id") == space)
                      for a in state["acks"]]}, {})
        state["schedules"] = [state["schedules"][index]
                              for index in verdict["keep_schedules"]]
        state["acks"] = [state["acks"][index]
                         for index in verdict["keep_acks"]]
        save(_NAME, _ENV, state, path)
    return int(verdict["removed"])


def list_schedules(*, space_id: str,
                   path: Path | None = None) -> dict[str, Any]:
    envelope, space = _space_gate(space_id)
    schedules = _state(path)["schedules"]
    verdict = _judge(
        envelope,
        {"phase": "select",
         "matches": [bool(r.get("space_id") == space)
                     for r in schedules]}, {})
    rows = [dict(schedules[index]) for index in verdict["indices"]]
    return {"schedules": rows, "count": int(verdict["count"]),
            "bot_readable": False, "sent_externally": False}
