"""Offline lat/lon -> IANA timezone single exit, backed by tzfpy.

tzfpy (MIT, ringsaturn) is the sole authority for coordinate-to-
timezone lookup in Jarvis -- travel, scheduling across places, and
stamping where a photo/event happened, fully offline with bundled
boundary data. Callers must not hand-roll timezone polygons or
import tzfpy elsewhere. Sun/moon stays astral, holidays stays
holidays, formatting stays Babel; this module only names the zone.

Fail-closed shell (probed 2026-12-30, tzfpy 2.2.0): get_tz takes
(longitude, latitude) in that order and returns "" outside land
boundaries instead of raising, so coordinates are range-checked
here first and an empty answer becomes None, never a guessed zone.
"""
from __future__ import annotations

import math
from typing import Optional

__all__ = ["timezone_at"]


def timezone_at(latitude: object, longitude: object) -> Optional[str]:
    """IANA timezone name at (latitude, longitude); None if unknown."""
    for value, limit in ((latitude, 90.0), (longitude, 180.0)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if not math.isfinite(value) or abs(value) > limit:
            return None
    try:
        from tzfpy import get_tz

        name = get_tz(float(longitude), float(latitude))
    except Exception:
        return None
    if not isinstance(name, str) or not name.strip():
        return None
    return name.strip()[:64]
