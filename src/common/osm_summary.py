"""OSM summary single exit, backed by lxml via xml_parse.

lxml (BSD-3-Clause, already declared) is the sole XML parsing
authority (``src.common.xml_parse``, hardened: DOCTYPE/entity
rejected fail-closed; see ``src/documents/osm_job.py``); this
module only exposes that parse as a daily entry (wiring89):
paste OSM, learn its node/way/relation/tag counts and bounds
presence. Coordinates, tag values, usernames and generator
strings never echo, so a pasted map extract cannot leak its
places or editors back. No nodes/ways/relations, non-OSM root,
non-str/oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.xml_parse import XmlParseError, parse_xml

__all__ = ["summarize_osm"]

MAX_CHARS = 1_000_000
MAX_ELEMENTS = 1_000_000


def _local(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def summarize_osm(value: object) -> Optional[dict[str, Any]]:
    """Node/way/relation/tag counts of pasted OSM, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        root = parse_xml(value)
    except XmlParseError:
        return None
    if _local(root.tag) != "osm":
        return None
    counts = {"node": 0, "way": 0, "relation": 0, "tag": 0}
    has_bounds = False
    for el in root.iter():
        name = _local(el.tag)
        if name in counts:
            counts[name] += 1
        elif name == "bounds":
            has_bounds = True
    total = counts["node"] + counts["way"] + counts["relation"]
    if not total or total > MAX_ELEMENTS:
        return None
    return {
        "node_count": counts["node"],
        "way_count": counts["way"],
        "relation_count": counts["relation"],
        "tag_count": counts["tag"],
        "has_bounds": has_bounds,
    }
