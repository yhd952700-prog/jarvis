"""Fountain screenplay summary single exit, backed by fountain-parser.

fountain-parser (MIT, locked 0.1.1) is the sole Fountain parsing
authority (see ``src/documents/fountain_job.py``); this module only
exposes that parse as a daily entry (patrol-entry-wiring23): paste
.fountain content, learn its shape. Counts only -- title, author,
scene, character, dialogue, note and body text never echo.
Non-str/empty/oversized/no-scene-heading -> None fail-closed.
Missing library raises ImportError upstream (honest 503).
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_fountain"]

MAX_CHARS = 100_000

_KINDS = {
    "SceneHeading": "scene_count",
    "Character": "character_count",
    "Dialogue": "dialogue_count",
    "Parenthetical": "parenthetical_count",
    "Transition": "transition_count",
    "SectionHeading": "section_count",
    "Synopsis": "synopsis_count",
    "PageBreak": "page_break_count",
}


def summarize_fountain(value: object) -> Optional[dict[str, Any]]:
    """Count summary of pasted Fountain, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    from fountain_parser import parse

    counts = {key: 0 for key in _KINDS.values()}
    counts["note_count"] = 0
    counts["centered_count"] = 0
    try:
        screenplay = parse(value)
    except Exception:
        return None
    counts["titlepage_count"] = len(screenplay.title_page or {})
    for element in screenplay.elements:
        kind = type(element).__name__
        if kind in _KINDS:
            counts[_KINDS[kind]] += 1
        elif kind == "Action":
            if getattr(element, "is_centered", False):
                counts["centered_count"] += 1
            counts["note_count"] += element.text.count("[[")
    if not counts["scene_count"]:
        return None
    return counts
