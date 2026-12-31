"""Plus Code (Open Location Code) encode/decode via Google's library.

Single exit point: converting WGS84 coordinates to a short Plus Code
and back delegates to ``openlocationcode`` 1.0.1, Google's reference
implementation (Apache License 2.0, licence header in the installed
module read; zero runtime dependencies), instead of hand-written
grid maths at call sites. Added 2026-12-30 patrol takeover94;
verified by real install/run (isolated target). ``zhdate`` and
``lunardate`` (lunar calendar) were rejected this batch: both
GPL-3.0, a restricted licence for this repo. Geodesic distance
stays with geographiclib (``geo_distance``) and UTM conversion with
``utm_convert``; this exit is Plus Codes only, no dual authority.

Fail-closed pitfalls measured upstream and blocked here: latitude
91 and longitude 181 are silently clipped/normalised instead of
rejected, NaN silently encodes as a pole code, and a malformed
code raises ValueError/AttributeError, so coordinates are range-
and finiteness-checked (bool rejected) and codes must be full
codes before delegating; garbage returns None, never a guess.
Short codes need a reference location to recover and are refused
here rather than decoded against a fabricated reference.
"""
from __future__ import annotations

import math
from typing import Optional, Tuple


def _coord(lat: object, lng: object) -> Optional[Tuple[float, float]]:
    if type(lat) is bool or type(lng) is bool:
        return None
    if not isinstance(lat, (int, float)):
        return None
    if not isinstance(lng, (int, float)):
        return None
    lat_f, lng_f = float(lat), float(lng)
    if not (math.isfinite(lat_f) and math.isfinite(lng_f)):
        return None
    if not -90.0 <= lat_f <= 90.0:
        return None
    if not -180.0 <= lng_f <= 180.0:
        return None
    return lat_f, lng_f


def encode_plus_code(lat: object, lng: object) -> Optional[str]:
    """(22.5431, 114.0577) -> '7PJPG3V5+63'. Garbage -> None."""
    coord = _coord(lat, lng)
    if coord is None:
        return None
    try:
        from openlocationcode import openlocationcode as olc

        code = olc.encode(coord[0], coord[1])
    except Exception:
        return None
    return code if isinstance(code, str) and code else None


def decode_plus_code(code: object) -> Optional[Tuple[float, float]]:
    """'8FW4V75V+8F6' -> (48.8582875, 2.293640625) centre.

    Short codes and garbage -> None.
    """
    if type(code) is not str or not code or len(code) > 20:
        return None
    try:
        from openlocationcode import openlocationcode as olc

        if not olc.isFull(code):
            return None
        area = olc.decode(code)
        lat = float(area.latitudeCenter)
        lng = float(area.longitudeCenter)
    except Exception:
        return None
    if _coord(lat, lng) is None:
        return None
    return lat, lng
