"""GPX summary single exit, backed by lxml via xml_parse.

lxml (BSD-3-Clause, already declared) is the sole XML parsing
authority (``src.common.xml_parse``, hardened: DOCTYPE/entity
rejected fail-closed; see ``src/documents/gpx_job.py``); this
module only exposes that parse as a daily entry (wiring86):
paste GPX, learn its point/track counts. Only counts and
elevation presence return -- names, coordinates and timestamps
never echo, so a pasted track cannot leak its route back.
No points, non-GPX root, non-str/oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.xml_parse import XmlParseError, parse_xml

__all__ = ["summarize_gpx"]

MAX_CHARS = 1_000_000
MAX_POINTS = 100_000


def _local(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def summarize_gpx(value: object) -> Optional[dict[str, Any]]:
    """Point/track counts of pasted GPX, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        root = parse_xml(value)
    except XmlParseError:
        return None
    if _local(root.tag) != "gpx":
        return None
    counts = {"wpt": 0, "trk": 0, "trkpt": 0, "rte": 0, "rtept": 0}
    has_elevation = False
    for el in root.iter():
        name = _local(el.tag)
        if name in counts:
            counts[name] += 1
        elif name == "ele" and (el.text or "").strip():
            has_elevation = True
    points = counts["wpt"] + counts["trkpt"] + counts["rtept"]
    if not points or points > MAX_POINTS:
        return None
    return {
        "waypoint_count": counts["wpt"],
        "track_count": counts["trk"],
        "trackpoint_count": counts["trkpt"],
        "route_count": counts["rte"],
        "routepoint_count": counts["rtept"],
        "has_elevation": has_elevation,
    }
