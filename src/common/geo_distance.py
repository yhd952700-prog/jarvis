"""Geodesic distance/bearing/destination single exit, backed
by GeographicLib.

GeographicLib (MIT, Charles Karney) is the sole authority for
WGS84 geodesic inverse/direct problems; callers must not
hand-roll haversine/spherical approximations or import
geographiclib elsewhere. Unit conversion stays with pint
(``src/common/unit_convert.py``) and sunrise/sunset with
astral (``src/common/sun_times.py``) -- different jobs, no
dual authority. Fail-closed: non-numeric/bool/non-finite
coordinates, latitude outside [-90, 90], longitude outside
[-180, 180], negative or absurd distance returns None, never
raises and never guesses. Bearing of a point to itself is
None (the library reports 180 there; that is not a real
bearing). Daily entry (workbench) is still owed -- this exit
alone is not a user-facing completion.
"""
from __future__ import annotations

import math

from geographiclib.geodesic import Geodesic

__all__ = [
    "destination_point",
    "geodesic_bearing_deg",
    "geodesic_distance_m",
]

_GEODESIC = Geodesic.WGS84
# Just over one full WGS84 circumference; beyond that a
# destination request is a caller bug, not a trip.
_MAX_DISTANCE_M = 40_100_000.0


def _coord(lat: object, lon: object) -> tuple[float, float] | None:
    if type(lat) not in (int, float) or type(lon) not in (int, float):
        return None
    lat_f, lon_f = float(lat), float(lon)
    if not (math.isfinite(lat_f) and math.isfinite(lon_f)):
        return None
    if not -90.0 <= lat_f <= 90.0 or not -180.0 <= lon_f <= 180.0:
        return None
    return lat_f, lon_f


def _inverse(
    lat1: object, lon1: object, lat2: object, lon2: object,
) -> dict | None:
    a = _coord(lat1, lon1)
    b = _coord(lat2, lon2)
    if a is None or b is None:
        return None
    try:
        return _GEODESIC.Inverse(a[0], a[1], b[0], b[1])
    except Exception:
        return None


def geodesic_distance_m(
    lat1: object, lon1: object, lat2: object, lon2: object,
) -> float | None:
    """WGS84 geodesic distance in metres, or None if invalid."""
    result = _inverse(lat1, lon1, lat2, lon2)
    if result is None:
        return None
    return float(result["s12"])


def geodesic_bearing_deg(
    lat1: object, lon1: object, lat2: object, lon2: object,
) -> float | None:
    """Initial bearing in degrees [0, 360), or None.

    None for invalid input and for a point to itself, where
    no bearing exists.
    """
    result = _inverse(lat1, lon1, lat2, lon2)
    if result is None or float(result["s12"]) == 0.0:
        return None
    return float(result["azi1"]) % 360.0


def destination_point(
    lat: object, lon: object,
    bearing_deg: object, distance_m: object,
) -> tuple[float, float] | None:
    """(lat, lon) reached from a point along a bearing, or None."""
    start = _coord(lat, lon)
    if start is None:
        return None
    if type(bearing_deg) not in (int, float) \
            or type(distance_m) not in (int, float):
        return None
    bearing_f, distance_f = float(bearing_deg), float(distance_m)
    if not (math.isfinite(bearing_f) and math.isfinite(distance_f)):
        return None
    if not 0.0 <= distance_f <= _MAX_DISTANCE_M:
        return None
    try:
        result = _GEODESIC.Direct(
            start[0], start[1], bearing_f % 360.0, distance_f,
        )
    except Exception:
        return None
    return float(result["lat2"]), float(result["lon2"])
