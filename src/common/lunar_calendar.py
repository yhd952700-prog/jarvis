"""Chinese lunar calendar conversion via borax.

Single exit point: solar<->lunar conversion delegates to ``borax``
4.1.3 (MIT License, Copyright (c) 2015-2025 kinegratii, LICENSE
original read; zero runtime dependencies), instead of hand-written
lunar tables at call sites. Added 2026-12-30 patrol takeover96;
verified by real install/run (isolated target). This fills the gap
left in takeover94, where ``zhdate`` and ``lunardate`` were both
rejected GPL-3.0. Public holidays stay with ``holidays``
(``holiday_calendar``) and simplified/traditional conversion with
opencc (``chinese_script``); this exit is lunar dates only, no dual
authority.

Fail-closed pitfalls measured upstream and blocked here: out-of-range
solar dates raise a bespoke InvalidLunarDateError leaking internal
fields, ``cn_year``/``cn_month``/``cn_day`` are string properties not
methods, and a leap-month flag for a year without that leap month
raises instead of returning a marker, so inputs are type/range
checked (bool rejected) and every upstream exception returns None,
never a guessed date.
"""
from __future__ import annotations

from typing import Dict, Optional, Tuple


def _ints(*values: object) -> Optional[Tuple[int, ...]]:
    if any(type(v) is not int for v in values):
        return None
    return tuple(values)  # type: ignore[return-value]


def solar_to_lunar(year: object, month: object, day: object) -> Optional[Dict]:
    """(1996, 6, 11) -> lunar 1996-04-26 dict. Garbage -> None."""
    parts = _ints(year, month, day)
    if parts is None:
        return None
    y, m, d = parts
    if not (1900 <= y <= 2099 and 1 <= m <= 12 and 1 <= d <= 31):
        return None
    try:
        from borax.calendars.lunardate import LunarDate

        ld = LunarDate.from_solar_date(y, m, d)
        return {
            "year": int(ld.year),
            "month": int(ld.month),
            "day": int(ld.day),
            "leap": bool(ld.leap),
            "cn_year": str(ld.cn_year),
            "cn_month": str(ld.cn_month),
            "cn_day": str(ld.cn_day),
            "animal": str(ld.animal),
            "gz_year": str(ld.gz_year),
        }
    except Exception:
        return None


def lunar_to_solar(
    year: object, month: object, day: object, leap: bool = False
) -> Optional[Tuple[int, int, int]]:
    """Lunar (1996, 4, 26) -> solar (1996, 6, 11). Garbage -> None."""
    parts = _ints(year, month, day)
    if parts is None or type(leap) is not bool:
        return None
    y, m, d = parts
    if not (1900 <= y <= 2099 and 1 <= m <= 12 and 1 <= d <= 30):
        return None
    try:
        from borax.calendars.lunardate import LunarDate

        solar = LunarDate(y, m, d, 1 if leap else 0).to_solar_date()
        return int(solar.year), int(solar.month), int(solar.day)
    except Exception:
        return None
