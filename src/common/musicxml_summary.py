"""MusicXML summary single exit, backed by lxml via xml_parse.

lxml (BSD-3-Clause, already declared) is the sole XML parsing
authority (``src.common.xml_parse``, hardened: DOCTYPE/entity
rejected fail-closed; see ``src/documents/musicxml_job.py``); this
module only exposes that parse as a daily entry (wiring90):
paste MusicXML, learn its part/measure/note counts and lyric/rest
presence. Work titles, part names, lyrics and pitches never echo,
so a pasted score cannot leak its contents back. No parts, non-
MusicXML root, non-str/oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.xml_parse import XmlParseError, parse_xml

__all__ = ["summarize_musicxml"]

MAX_CHARS = 1_000_000
MAX_ELEMENTS = 1_000_000


def _local(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def summarize_musicxml(value: object) -> Optional[dict[str, Any]]:
    """Part/measure/note counts of pasted MusicXML, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        root = parse_xml(value)
    except XmlParseError:
        return None
    if _local(root.tag) not in ("score-partwise", "score-timewise"):
        return None
    counts = {"part": 0, "measure": 0, "note": 0}
    has_lyrics = False
    has_rest = False
    for el in root.iter():
        name = _local(el.tag)
        if name in counts:
            counts[name] += 1
        elif name == "lyric":
            has_lyrics = True
        elif name == "rest":
            has_rest = True
    if not counts["part"] or counts["note"] > MAX_ELEMENTS:
        return None
    return {
        "part_count": counts["part"],
        "measure_count": counts["measure"],
        "note_count": counts["note"],
        "has_lyrics": has_lyrics,
        "has_rest": has_rest,
    }
