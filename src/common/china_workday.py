"""China statutory workday/holiday via chinese-calendar.

Single exit point: whether a date is a China workday -- including
weekend days adjusted to workdays (调休) around statutory holidays --
delegates to ``chinese-calendar`` 1.12.1 (MIT License, Copyright (c)
2017 Lirian Su, LICENSE original read; zero runtime dependencies),
instead of hand-maintained 调休 tables at call sites. Added
2026-12-30 patrol takeover100; verified by real install/run
(isolated target). Public-holiday names per country stay with
``holidays`` (src/common/holiday_calendar.py), lunar conversion with
borax, simplified/traditional with opencc; this exit is China
workday/调休 only, no dual authority.

Fail-closed pitfalls measured upstream and blocked here: non-date
input and years outside the supported 2004-2027 table raise
NotImplementedError leaking internals, so inputs are type-checked
(bool is not a date) and every upstream exception returns None,
never a guess.
"""
from __future__ import annotations

import datetime
from typing import Optional


def _checked(value: object) -> Optional[datetime.date]:
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    if isinstance(value, str):
        try:
            return datetime.date.fromisoformat(value.strip())
        except ValueError:
            return None
    return None


def is_china_workday(value: object) -> Optional[bool]:
    """True/False for a supported date; garbage/out-of-range -> None."""
    day = _checked(value)
    if day is None:
        return None
    try:
        import chinese_calendar

        return bool(chinese_calendar.is_workday(day))
    except Exception:
        return None


def china_workday_detail(value: object) -> Optional[dict]:
    """Workday/holiday/in-lieu detail; garbage/out-of-range -> None."""
    day = _checked(value)
    if day is None:
        return None
    try:
        import chinese_calendar

        on_holiday, holiday_name = chinese_calendar.get_holiday_detail(day)
        return {
            "workday": bool(chinese_calendar.is_workday(day)),
            "holiday": bool(on_holiday),
            "holiday_name": holiday_name,
            "in_lieu": bool(chinese_calendar.is_in_lieu(day)),
        }
    except Exception:
        return None
