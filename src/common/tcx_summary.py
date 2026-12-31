"""TCX summary single exit, backed by lxml via xml_parse.

lxml (BSD-3-Clause, already declared) is the sole XML parsing
authority (``src.common.xml_parse``, hardened: DOCTYPE/entity
rejected fail-closed; see ``src/documents/tcx_job.py``); this
module only exposes that parse as a daily entry (wiring88):
paste TCX, learn its activity/lap/trackpoint counts, heart-rate
and position presence, and whitelisted sport. Heart-rate values,
coordinates and timestamps never echo, so a pasted workout cannot
leak its route or body data back. No activities/trackpoints,
non-TCX root, non-str/oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.xml_parse import XmlParseError, parse_xml

__all__ = ["summarize_tcx"]

MAX_CHARS = 1_000_000
MAX_TRACKPOINTS = 1_000_000
SPORTS = {"Running", "Biking", "Swimming", "Walking", "Other"}


def _local(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def summarize_tcx(value: object) -> Optional[dict[str, Any]]:
    """Activity/lap/trackpoint counts of pasted TCX, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        root = parse_xml(value)
    except XmlParseError:
        return None
    if _local(root.tag) != "TrainingCenterDatabase":
        return None
    activities = laps = points = 0
    has_hr = has_pos = False
    sport = ""
    for el in root.iter():
        name = _local(el.tag)
        if name == "Activity":
            activities += 1
            if not sport:
                raw = el.get("Sport") or ""
                sport = raw if raw in SPORTS else "Other"
        elif name == "Lap":
            laps += 1
        elif name == "Trackpoint":
            points += 1
        elif name == "HeartRateBpm":
            has_hr = True
        elif name == "Position":
            has_pos = True
    if not activities or not points or points > MAX_TRACKPOINTS:
        return None
    return {
        "activity_count": activities,
        "lap_count": laps,
        "trackpoint_count": points,
        "has_heart_rate": has_hr,
        "has_position": has_pos,
        "sport": sport,
    }
