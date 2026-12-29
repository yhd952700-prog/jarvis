"""Sun/moon times single exit, backed by astral (Apache-2.0).

astral is the sole authority for sunrise/sunset/dawn/dusk/noon and
moon phase calculations; callers must not hand-roll solar maths.
Fail-closed: invalid coordinates/date/timezone return None, never
raise. Times are ISO strings in the requested timezone.
"""
from __future__ import annotations

import datetime

from astral import LocationInfo, moon
from astral.sun import sun

__all__ = ["moon_phase", "sun_times"]


def sun_times(
    latitude: float,
    longitude: float,
    date_iso: str,
    timezone: str,
) -> dict[str, str] | None:
    try:
        lat = float(latitude)
        lon = float(longitude)
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            return None
        day = datetime.date.fromisoformat(str(date_iso))
        loc = LocationInfo("", "", str(timezone), lat, lon)
        result = sun(loc.observer, date=day, tzinfo=loc.timezone)
    except Exception:
        return None
    # Normalise to one coherent solar day: astral anchors on the
    # given date, so a timezone far from the longitude can return
    # e.g. sunset earlier than sunrise on the same calendar date.
    ordered = [result[key] for key in ("dawn", "sunrise", "noon", "sunset", "dusk")]
    if ordered[0] > ordered[1]:
        ordered[0] -= datetime.timedelta(days=1)
    for i in range(1, len(ordered)):
        while ordered[i] < ordered[i - 1]:
            ordered[i] += datetime.timedelta(days=1)
    keys = ("dawn", "sunrise", "noon", "sunset", "dusk")
    return {key: value.isoformat() for key, value in zip(keys, ordered)}


def moon_phase(date_iso: str) -> float | None:
    try:
        day = datetime.date.fromisoformat(str(date_iso))
        return float(moon.phase(day))
    except Exception:
        return None
