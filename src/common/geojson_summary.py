"""GeoJSON summary single exit, backed by geojson.

geojson (BSD-3-Clause, locked 3.3.0) is the sole GeoJSON parsing
authority (see ``src/documents/geojson_job.py``); this module only
exposes that parse as a daily entry (patrol-entry-wiring18): paste
GeoJSON, learn its shape. Counts and geometry types only --
coordinates and property values never echo, so a pasted map cannot
leak locations or attributes back. Non-str/empty/oversized/invalid/
zero-feature -> None fail-closed. Missing library raises
ImportError upstream (honest 503).
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_geojson"]

MAX_CHARS = 100_000
MAX_FEATURES = 5000
_TYPE_FIELD = {
    "Point": "point_count",
    "LineString": "line_string_count",
    "Polygon": "polygon_count",
    "MultiPoint": "multi_point_count",
    "MultiLineString": "multi_line_string_count",
    "MultiPolygon": "multi_polygon_count",
    "GeometryCollection": "geometry_collection_count",
}


def _positions(coords: object) -> Optional[int]:
    """Count [number, number, ...] positions, or None if malformed."""
    if not isinstance(coords, list) or not coords:
        return None
    if all(isinstance(c, (int, float)) and not isinstance(c, bool)
           for c in coords):
        return 1 if len(coords) >= 2 else None
    total = 0
    for part in coords:
        count = _positions(part)
        if count is None:
            return None
        total += count
    return total


def _geometry(geom: object, result: dict[str, Any]) -> bool:
    """Fold one geometry into counts; False when malformed."""
    if geom is None:
        result["null_geometry_count"] += 1
        return True
    if not isinstance(geom, dict):
        return False
    field = _TYPE_FIELD.get(geom.get("type"))
    if field is None:
        return False
    result[field] += 1
    if geom["type"] == "GeometryCollection":
        parts = geom.get("geometries")
        if not isinstance(parts, list) or not parts:
            return False
        return all(_geometry(part, result) for part in parts)
    count = _positions(geom.get("coordinates"))
    if count is None:
        return False
    result["position_count"] += count
    return True


def summarize_geojson(value: object) -> Optional[dict[str, Any]]:
    """Feature/geometry counts of pasted GeoJSON, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    import geojson

    try:
        obj = geojson.loads(value)
    except Exception:
        return None
    if not isinstance(obj, dict):
        return None
    result: dict[str, Any] = {
        "type": obj.get("type"),
        "feature_count": 0,
        "point_count": 0,
        "line_string_count": 0,
        "polygon_count": 0,
        "multi_point_count": 0,
        "multi_line_string_count": 0,
        "multi_polygon_count": 0,
        "geometry_collection_count": 0,
        "null_geometry_count": 0,
        "property_key_count": 0,
        "position_count": 0,
    }
    kind = obj.get("type")
    if kind == "FeatureCollection":
        features = obj.get("features")
        if (not isinstance(features, list) or not features
                or len(features) > MAX_FEATURES):
            return None
        keys: set[str] = set()
        for feature in features:
            if (not isinstance(feature, dict)
                    or feature.get("type") != "Feature"):
                return None
            if not _geometry(feature.get("geometry"), result):
                return None
            props = feature.get("properties")
            if props is not None:
                if not isinstance(props, dict):
                    return None
                keys.update(str(k) for k in props)
        result["feature_count"] = len(features)
        result["property_key_count"] = len(keys)
        return result
    if kind == "Feature":
        if not _geometry(obj.get("geometry"), result):
            return None
        props = obj.get("properties")
        if props is not None and not isinstance(props, dict):
            return None
        result["feature_count"] = 1
        result["property_key_count"] = len(props or {})
        return result
    if kind in _TYPE_FIELD:
        return result if _geometry(obj, result) else None
    return None
