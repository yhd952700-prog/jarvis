"""排期冲突/空档判定（B01）。日历存储唯一权威仍是
src/calendar_ledger.CalendarStore，本模块只对调用方给的事件做
确定性判定：重叠、缓冲（借 Cal.com AGPL-3.0/ee 禁 与
Easy!Appointments GPL-3.0 的时区/冲突/缓冲设计，整包不嵌入）。
跨 Space 事件不可见：不参与判定、不泄漏标题。

判定唯一权威是 TS 核心
``sidecar/src/office-scheduling-judgement.ts``
（双引擎 212A 真移植，判定形态 Paperclip MIT
validators，IPC ``office.scheduling``）：Space
可见性、带时区门、窗口顺序、缓冲门、事件顺序、
缓冲后严格重叠、冲突按事件开始排序、空档正数门
与步进候选门。此前 Python 判定已删，本模块只做
分阶段探针适配保旧序短路：space 门、aware 门、
窗口比较、缓冲门、逐事件 owner/start/end/顺序/
重叠探针；空档正数门、事件物化、时长转换、逐
候选 slot 门 + 完整冲突遍。typed facts 进 IPC
（探针结果、精确 instant 微秒），事件 id/title、
owner 原文不进 IPC，错误文案本地回填。信封为
调用方真 Space；无效 Space 主张走 global_legacy
信封由 TS 核心裁定旧错误。核心不可用上抛
fail-closed，绝不本地编造判定。冷路径
（gateway/office_api 排期端点）。

怪癖保：跨 Space 事件在探 start/end 前跳过；
无 end 事件是 start 处零长 instant；缓冲后两边
严格重叠（贴边不冲突）；缓冲只在冲突遍真跑时
校验（窗口装不下时长时不校验缓冲）；时长四舍
五入成零 timedelta 时每个候选窗口非法；探针
错误只在旧判定抛出处按旧序抛。收窄登记：每个
datetime 的 utcoffset 由适配器逐比较阶段探一次
并化为精确 instant 微秒，utcoffset 在旧判定
多次比较间变化的 tzinfo（及重写字段访问/算术
的 datetime 子类）不复现；owner/space 身份为
精确存储字符串值。
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from . import OfficeError

_TYPE_ERROR = "can't compare offset-naive and offset-aware datetimes"
_EPOCH_ORDINAL = 719163  # date(1970, 1, 1).toordinal()


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.office_scheduling_judgement import judge

    verdict = judge(method, envelope, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"office scheduling probe {source} failed "
            "without a captured error")
    return verdict


def _space_gate(method: str, space_id: Any) -> tuple[str, str]:
    """Probe the legacy require_space coercion in
    order; the TS core decides the refusal. An
    invalid claim travels under global_legacy."""
    from src.dual_engine.office_scheduling_judgement import (
        GLOBAL_SPACE,
    )

    errors: dict[str, BaseException] = {}
    space = ""
    try:
        space = str(space_id or "").strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    kind = "ok" if space else "blank"
    envelope = str.__str__(space) if space else GLOBAL_SPACE
    verdict = _judge(
        method, envelope,
        {"phase": "space", "space_kind": kind,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise OfficeError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _aware_gate(method: str, envelope: str, value: Any,
                field: str) -> None:
    """Probe the legacy _aware shape; TS refuses."""
    errors: dict[str, BaseException] = {}
    if not isinstance(value, datetime):
        kind = "not_datetime"
    else:
        try:
            tzinfo = value.tzinfo
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["tzinfo_probe"] = exc
            kind = "aware"
        else:
            kind = "tz_none" if tzinfo is None else "aware"
    verdict = _judge(
        method, envelope,
        {"phase": "aware", "field": field, "kind": kind,
         "error_source": "tzinfo_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_aware":
        raise OfficeError(f"{field} 必须是带时区的 datetime")


def _instant_fact(value: datetime,
                  errors: dict[str, BaseException],
                  source: str) -> dict[str, Any] | None:
    """Exact instant microseconds as a typed fact:
    utcoffset probed once here (the data plane),
    awareness and order judged by the TS core."""
    try:
        offset = value.tzinfo.utcoffset(value)  # type: ignore[union-attr]
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors[source] = exc
        return None
    if offset is not None and not isinstance(offset, timedelta):
        errors[source] = TypeError(
            "tzinfo.utcoffset() must return None or timedelta, "
            f"not '{type(offset).__name__}'")
        return None
    if offset is not None and not (
            -timedelta(hours=24) < offset < timedelta(hours=24)):
        errors[source] = ValueError(
            "offset must be a timedelta strictly between "
            "-timedelta(hours=24) and timedelta(hours=24).")
        return None
    wall_us = (
        ((value.toordinal() - _EPOCH_ORDINAL) * 86400
         + value.hour * 3600 + value.minute * 60 + value.second)
        * 1_000_000 + value.microsecond)
    if offset is None:
        return {"aware": False, "us": str(wall_us)}
    offset_us = (
        (offset.days * 86400 + offset.seconds) * 1_000_000
        + offset.microseconds)
    return {"aware": True, "us": str(wall_us - offset_us)}


def _compare_phase(method: str, envelope: str, phase: str,
                   left_name: str, left: datetime,
                   right_name: str, right: datetime,
                   probe_right_first: bool = False,
                   ) -> dict[str, Any]:
    """Probe both instants in legacy comparison
    order (comparison-left first, stop at a
    captured error) and let the TS core judge the
    comparison. The window gate's legacy form is
    ``end <= start``, so it probes end first."""
    errors: dict[str, BaseException] = {}
    if left is right:
        # Legacy compares a datetime with itself
        # without probing utcoffset.
        verdict = _judge(
            method, envelope,
            {"phase": phase, left_name: None,
             right_name: None, "same_object": True,
             "error_source": None},
            errors)
        if verdict.get("action") == "type_error":
            raise TypeError(_TYPE_ERROR)
        return verdict
    if probe_right_first:
        right_fact = _instant_fact(right, errors, "right_probe")
        left_fact = None
        if right_fact is not None:
            left_fact = _instant_fact(left, errors, "left_probe")
    else:
        left_fact = _instant_fact(left, errors, "left_probe")
        right_fact = None
        if left_fact is not None:
            right_fact = _instant_fact(right, errors, "right_probe")
    verdict = _judge(
        method, envelope,
        {"phase": phase, left_name: left_fact,
         right_name: right_fact,
         "error_source": next(iter(errors), None)},
        errors)
    if verdict.get("action") == "type_error":
        raise TypeError(_TYPE_ERROR)
    return verdict


def _window(method: str, envelope: str, start: Any,
            end: Any) -> tuple[datetime, datetime]:
    _aware_gate(method, envelope, start, "start")
    _aware_gate(method, envelope, end, "end")
    verdict = _compare_phase(
        method, envelope, "window_compare",
        "start", start, "end", end, probe_right_first=True)
    if verdict.get("action") == "refuse_window":
        raise OfficeError("end 必须晚于 start")
    return start, end


def _field(event: Any, *names: str):
    for name in names:
        value = event.get(name) if isinstance(event, dict) \
            else getattr(event, name, None)
        if value is not None:
            return value
    return None


def _raise_phase(method: str, envelope: str,
                 errors: dict[str, BaseException]) -> None:
    _judge(method, envelope,
           {"phase": "raise",
            "error_source": next(iter(errors), None)},
           errors)


def find_conflicts(events, start, end, *, space_id,
                   buffer_minutes: int = 0) -> list[dict]:
    """候选时段（加前后缓冲）与同 Space 事件的重叠清单。"""
    method = "find_conflicts"
    from src.common.scheduler_value import (
        MAX_BUFFER_MINUTES, event_id_or_none, event_title_or_empty,
        events_or_none, minutes_or_none)

    judged_buffer = minutes_or_none(
        buffer_minutes, maximum=MAX_BUFFER_MINUTES, allow_zero=True)
    if judged_buffer is None:
        raise OfficeError("buffer_minutes 必须为有界非负分钟数")
    buffer_minutes = judged_buffer
    judged_events = events_or_none(events)
    if judged_events is None:
        raise OfficeError("events 必须是事件列表")
    events = judged_events
    envelope, space = _space_gate(method, space_id)
    start, end = _window(method, envelope, start, end)
    errors: dict[str, BaseException] = {}
    neg = None
    buf = None
    try:
        neg = bool(buffer_minutes < 0)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["buffer_probe"] = exc
    if not errors and not neg:
        try:
            buf = timedelta(minutes=buffer_minutes)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["buffer_probe"] = exc
    verdict = _judge(
        method, envelope,
        {"phase": "buffer_gate", "neg": neg,
         "error_source": next(iter(errors), None)},
        errors)
    if verdict.get("action") == "refuse_buffer":
        raise OfficeError("buffer_minutes 不能为负")
    errors = {}
    iterator = None
    try:
        iterator = iter(events or [])
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["events_probe"] = exc
    _judge(method, envelope,
           {"phase": "events_gate",
            "error_source": next(iter(errors), None)},
           errors)
    out: list[dict] = []
    start_values: list[datetime] = []
    while True:
        try:
            event = next(iterator)  # type: ignore[arg-type]
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - TS selects
            _raise_phase(method, envelope, {"next_probe": exc})
            raise AssertionError("unreachable") from exc
        errors = {}
        matches = None
        try:
            owner = _field(event, "space_id", "account_id")
            matches = not bool(str(owner or "") != space)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["owner_probe"] = exc
        verdict = _judge(
            method, envelope,
            {"phase": "owner_gate", "matches": matches,
             "error_source": next(iter(errors), None)},
            errors)
        if verdict.get("action") == "skip_event":
            continue  # 跨 Space 不可见
        try:
            ev_start = _field(event, "start")
        except BaseException as exc:  # noqa: BLE001 - TS selects
            _raise_phase(method, envelope, {"start_probe": exc})
            raise AssertionError("unreachable") from exc
        _aware_gate(method, envelope, ev_start, "event.start")
        try:
            raw_end = _field(event, "end")
        except BaseException as exc:  # noqa: BLE001 - TS selects
            _raise_phase(method, envelope, {"end_probe": exc})
            raise AssertionError("unreachable") from exc
        if raw_end is not None:
            _aware_gate(method, envelope, raw_end, "event.end")
            ev_end = raw_end
        else:
            ev_end = ev_start
        verdict = _compare_phase(
            method, envelope, "event_order",
            "end", ev_end, "start", ev_start)
        if verdict.get("action") == "refuse_event_order":
            raise OfficeError("事件 end 早于 start")
        errors = {}
        end_plus_buf = None
        try:
            end_plus_buf = end + buf  # type: ignore[operator]
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["buffer_add_probe"] = exc
        if errors:
            _raise_phase(method, envelope, errors)
        verdict = _compare_phase(
            method, envelope, "overlap_first",
            "ev_start", ev_start, "end_plus_buf", end_plus_buf)
        if verdict.get("action") == "no_conflict":
            continue
        errors = {}
        start_minus_buf = None
        try:
            start_minus_buf = start - buf  # type: ignore[operator]
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["buffer_sub_probe"] = exc
        if errors:
            _raise_phase(method, envelope, errors)
        verdict = _compare_phase(
            method, envelope, "overlap_second",
            "start_minus_buf", start_minus_buf,
            "ev_end", ev_end)
        if verdict.get("action") == "no_conflict":
            continue
        errors = {}
        event_id = None
        title = ""
        try:
            event_id = _field(event, "id")
            title = _field(event, "title") or ""
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["label_probe"] = exc
        if errors:
            _raise_phase(method, envelope, errors)
        out.append({"id": event_id_or_none(event_id),
                    "title": event_title_or_empty(title),
                    "start": ev_start, "end": ev_end})
        start_values.append(ev_start)
    starts: list[dict[str, Any]] = []
    if len(start_values) <= 1:
        # Legacy sorted() of zero/one conflict makes
        # no comparison and probes no utcoffset.
        starts = [{"aware": True, "us": "0"}] * len(start_values)
        start_values = []
    for value in start_values:
        fact_errors: dict[str, BaseException] = {}
        fact = _instant_fact(value, fact_errors, "sort_probe")
        if fact is None:
            _raise_phase(method, envelope, fact_errors)
        starts.append(fact)  # type: ignore[arg-type]
    verdict = _judge(
        method, envelope,
        {"phase": "sort_conflicts", "starts": starts,
         "error_source": None},
        {})
    if verdict.get("action") == "type_error":
        raise TypeError(_TYPE_ERROR)
    order = verdict.get("order") or []
    return [out[int(index)] for index in order]


def find_free_slots(events, window_start, window_end, *, space_id,
                    duration_minutes: int, buffer_minutes: int = 0,
                    step_minutes: int = 15, limit: int = 20):
    """窗口内按步长找无冲突时段（对外预约链接不在一期范围）。"""
    method = "find_free_slots"
    from src.common.scheduler_value import (
        MAX_BUFFER_MINUTES, MAX_DURATION_MINUTES, events_or_none,
        minutes_or_none, slot_limit_or_none)

    judged_duration = minutes_or_none(
        duration_minutes, maximum=MAX_DURATION_MINUTES,
        allow_zero=False)
    judged_step = minutes_or_none(
        step_minutes, maximum=MAX_DURATION_MINUTES, allow_zero=False)
    judged_buffer = minutes_or_none(
        buffer_minutes, maximum=MAX_BUFFER_MINUTES, allow_zero=True)
    if judged_duration is None or judged_step is None \
            or judged_buffer is None \
            or slot_limit_or_none(limit) is None:
        raise OfficeError("duration/step/limit 必须为正")
    duration_minutes = judged_duration
    step_minutes = judged_step
    buffer_minutes = judged_buffer
    judged_events = events_or_none(events)
    if judged_events is None:
        raise OfficeError("events 必须是事件列表")
    events = judged_events
    envelope, space = _space_gate(method, space_id)
    window_start, window_end = _window(
        method, envelope, window_start, window_end)
    errors: dict[str, BaseException] = {}
    facts: dict[str, Any] = {
        "duration_nonpos": None, "step_nonpos": None,
        "limit_nonpos": None}
    for key, value in (("duration_nonpos", duration_minutes),
                       ("step_nonpos", step_minutes),
                       ("limit_nonpos", limit)):
        try:
            facts[key] = bool(value <= 0)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["positive_probe"] = exc
            break
        if facts[key]:
            break
    verdict = _judge(
        method, envelope,
        {"phase": "positivity", **facts,
         "error_source": next(iter(errors), None)},
        errors)
    if verdict.get("action") == "refuse_positive":
        raise OfficeError("duration/step/limit 必须为正")
    errors = {}
    materialised = None
    try:
        materialised = list(events or [])
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["events_probe"] = exc
    _judge(method, envelope,
           {"phase": "events_gate",
            "error_source": next(iter(errors), None)},
           errors)
    errors = {}
    duration = None
    try:
        duration = timedelta(minutes=duration_minutes)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["duration_probe"] = exc
    _judge(method, envelope,
           {"phase": "events_gate",
            "error_source": next(iter(errors), None)},
           errors)
    slots: list[tuple[datetime, datetime]] = []
    cursor = window_start
    while True:
        errors = {}
        cursor_end = None
        try:
            cursor_end = cursor + duration  # type: ignore[operator]
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["cursor_probe"] = exc
        if errors:
            _raise_phase(method, envelope, errors)
        verdict = _compare_phase(
            method, envelope, "slot_gate_first",
            "cursor_end", cursor_end,
            "window_end", window_end)
        if verdict.get("action") == "stop":
            break
        errors = {}
        limit_ok = None
        try:
            limit_ok = bool(len(slots) < limit)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["limit_probe"] = exc
        verdict = _judge(
            method, envelope,
            {"phase": "slot_gate_second", "limit_ok": limit_ok,
             "error_source": next(iter(errors), None)},
            errors)
        if verdict.get("action") == "stop":
            break
        if not find_conflicts(
                materialised, cursor, cursor_end,
                space_id=space, buffer_minutes=buffer_minutes):
            slots.append((cursor, cursor_end))
        errors = {}
        try:
            cursor = cursor + timedelta(minutes=step_minutes)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["step_probe"] = exc
        _judge(method, envelope,
               {"phase": "events_gate",
                "error_source": next(iter(errors), None)},
               errors)
    return slots
