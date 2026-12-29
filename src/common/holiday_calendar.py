"""Public-holiday calendar via holidays (MIT).

Single exit point: whether a date is a public holiday in a country
(CN/HK/US/...), and the full year listing, delegate to the mature
``holidays`` library (MIT, Vacanza Team and contributors) instead of
hand-maintained holiday tables. Verified by real install/run
2026-12-29 (0.111, isolated venv: CN 2026-02-17 -> 春节,
HK 2026-01-01 -> 一月一日, US 2026-07-04 -> Independence Day).
Fail-closed: missing library, unknown country, or garbage input ->
None, never a fabricated holiday.
"""
from __future__ import annotations

import datetime
from typing import Optional


def _calendar(country: object, year: int):
    if not isinstance(country, str) or len(country.strip()) != 2:
        return None
    try:
        import holidays
    except Exception:
        return None
    try:
        return holidays.country_holidays(country.strip().upper(), years=year)
    except Exception:
        return None


def holiday_name(country: object, day: object) -> Optional[str]:
    """Return the holiday name for a date, or None if not a holiday
    or the input is garbage/unknown."""
    if isinstance(day, datetime.datetime):
        day = day.date()
    elif isinstance(day, str):
        try:
            day = datetime.date.fromisoformat(day.strip())
        except ValueError:
            return None
    if not isinstance(day, datetime.date):
        return None
    calendar = _calendar(country, day.year)
    if calendar is None:
        return None
    return calendar.get(day)


def holidays_in_year(country: object, year: object) -> Optional[list]:
    """Return sorted [(iso_date, name), ...] for a year, or None."""
    if isinstance(year, bool) or not isinstance(year, int):
        return None
    if year < 1900 or year > 2200:
        return None
    calendar = _calendar(country, year)
    if calendar is None:
        return None
    return sorted((day.isoformat(), name) for day, name in calendar.items())
