"""UTM <-> WGS84 coordinate conversion single exit, backed by utm.

utm (MIT, Copyright (c) 2012-2017 Tobias Bieniek) is the sole
authority for UTM/WGS84 conversion in Jarvis; callers must not
hand-roll the projection or import utm elsewhere. WGS84 geodesic
distance/azimuth stays with geo_distance (geographiclib), not
duplicated here. Fail-closed: non-numeric/bool/NaN/inf input,
latitude outside -80..84, longitude outside -180..180, easting
outside 100000..999999, northing outside 0..<10000000, zone
outside 1..60, or a zone letter outside the UTM latitude bands
(C-X excluding I and O) return None, never raise. Results are
range-checked too, so an in-range-looking northing that projects
outside the UTM latitude band is refused instead of returning an
absurd latitude.
"""
from __future__ import annotations

import math

import utm

__all__ = ["latlon_to_utm", "utm_to_latlon"]

_ZONE_LETTERS = frozenset("CDEFGHJKLMNPQRSTUVWX")


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    return out if math.isfinite(out) else None


def latlon_to_utm(
    latitude: float, longitude: float
) -> tuple[float, float, int, str] | None:
    lat = _number(latitude)
    lon = _number(longitude)
    if lat is None or lon is None:
        return None
    if not -80.0 <= lat <= 84.0 or not -180.0 <= lon <= 180.0:
        return None
    try:
        easting, northing, zone, letter = utm.from_latlon(lat, lon)
    except Exception:
        return None
    return float(easting), float(northing), int(zone), str(letter)


def utm_to_latlon(
    easting: float, northing: float, zone_number: int, zone_letter: str
) -> tuple[float, float] | None:
    east = _number(easting)
    north = _number(northing)
    if east is None or north is None:
        return None
    if isinstance(zone_number, bool) or not isinstance(zone_number, int):
        return None
    if not 100000.0 <= east <= 999999.0:
        return None
    if not 0.0 <= north < 10000000.0:
        return None
    if not 1 <= zone_number <= 60:
        return None
    if not isinstance(zone_letter, str) or zone_letter not in _ZONE_LETTERS:
        return None
    try:
        lat, lon = utm.to_latlon(east, north, zone_number, zone_letter)
    except Exception:
        return None
    lat = _number(lat)
    lon = _number(lon)
    if lat is None or lon is None:
        return None
    if not -80.0 <= lat <= 84.0 or not -180.0 <= lon <= 180.0:
        return None
    return lat, lon
