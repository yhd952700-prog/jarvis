"""Hijri <-> Gregorian date conversion single exit, backed by hijridate.

hijridate (MIT, Copyright (c) Mohammed Alshehri) is the sole
authority for Hijri (Umm al-Qura) / Gregorian conversion in Jarvis;
callers must not hand-roll the calendar table or import hijridate
elsewhere. Public holidays stay with holiday_calendar (holidays),
not duplicated here. Fail-closed: non-int/bool input, invalid
month/day, or dates outside the Umm al-Qura table range (Hijri
1343-1500, Gregorian 1924-08-01..2077-11-16) return None, never
raise. Results are range-checked too, so an out-of-table result is
refused instead of returning an extrapolated date.
"""
from __future__ import annotations

from hijridate import Gregorian, Hijri

__all__ = ["gregorian_to_hijri", "hijri_to_gregorian"]


def _ymd(year: object, month: object, day: object) -> tuple[int, int, int] | None:
    for value in (year, month, day):
        if isinstance(value, bool) or not isinstance(value, int):
            return None
    if not 1 <= month <= 12 or not 1 <= day <= 31:
        return None
    return year, month, day


def gregorian_to_hijri(
    year: int, month: int, day: int
) -> tuple[int, int, int] | None:
    parsed = _ymd(year, month, day)
    if parsed is None:
        return None
    try:
        out = Gregorian(*parsed).to_hijri()
    except Exception:
        return None
    result = (int(out.year), int(out.month), int(out.day))
    if not 1343 <= result[0] <= 1500:
        return None
    return result


def hijri_to_gregorian(
    year: int, month: int, day: int
) -> tuple[int, int, int] | None:
    parsed = _ymd(year, month, day)
    if parsed is None or not 1343 <= parsed[0] <= 1500:
        return None
    try:
        out = Hijri(*parsed).to_gregorian()
    except Exception:
        return None
    result = (int(out.year), int(out.month), int(out.day))
    if not (1924, 8, 1) <= result <= (2077, 11, 16):
        return None
    return result
