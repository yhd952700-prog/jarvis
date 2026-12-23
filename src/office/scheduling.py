"""排期冲突/空档判定（B01）。日历存储唯一权威仍是
src/calendar_ledger.CalendarStore，本模块只对调用方给的事件做
确定性判定：重叠、缓冲（借 Cal.com AGPL-3.0/ee 禁 与
Easy!Appointments GPL-3.0 的时区/冲突/缓冲设计，整包不嵌入）。
跨 Space 事件不可见：不参与判定、不泄漏标题。
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Iterable, List, Tuple

from . import OfficeError, require_space


def _field(event: Any, *names: str):
    for name in names:
        value = event.get(name) if isinstance(event, dict) else getattr(event, name, None)
        if value is not None:
            return value
    return None


def _aware(value: Any, field: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise OfficeError(f"{field} 必须是带时区的 datetime")
    return value


def _window(start: Any, end: Any) -> Tuple[datetime, datetime]:
    start, end = _aware(start, "start"), _aware(end, "end")
    if end <= start:
        raise OfficeError("end 必须晚于 start")
    return start, end


def _busy(events: Iterable[Any], space: str):
    for event in events or []:
        owner = _field(event, "space_id", "account_id")
        if str(owner or "") != space:
            continue  # 跨 Space 不可见
        start = _aware(_field(event, "start"), "event.start")
        raw_end = _field(event, "end")
        end = _aware(raw_end, "event.end") if raw_end is not None else start
        if end < start:
            raise OfficeError("事件 end 早于 start")
        yield event, start, end


def find_conflicts(events, start, end, *, space_id,
                   buffer_minutes: int = 0) -> List[dict]:
    """候选时段（加前后缓冲）与同 Space 事件的重叠清单。"""
    space = require_space(space_id)
    start, end = _window(start, end)
    if buffer_minutes < 0:
        raise OfficeError("buffer_minutes 不能为负")
    buf = timedelta(minutes=buffer_minutes)
    out = []
    for event, ev_start, ev_end in _busy(events, space):
        if ev_start < end + buf and start - buf < ev_end:
            out.append({"id": _field(event, "id"),
                        "title": _field(event, "title") or "",
                        "start": ev_start, "end": ev_end})
    return sorted(out, key=lambda c: c["start"])


def find_free_slots(events, window_start, window_end, *, space_id,
                    duration_minutes: int, buffer_minutes: int = 0,
                    step_minutes: int = 15, limit: int = 20):
    """窗口内按步长找无冲突时段（对外预约链接不在一期范围）。"""
    space = require_space(space_id)
    window_start, window_end = _window(window_start, window_end)
    if duration_minutes <= 0 or step_minutes <= 0 or limit <= 0:
        raise OfficeError("duration/step/limit 必须为正")
    events = list(events or [])
    duration = timedelta(minutes=duration_minutes)
    slots, cursor = [], window_start
    while cursor + duration <= window_end and len(slots) < limit:
        if not find_conflicts(events, cursor, cursor + duration,
                              space_id=space, buffer_minutes=buffer_minutes):
            slots.append((cursor, cursor + duration))
        cursor += timedelta(minutes=step_minutes)
    return slots
