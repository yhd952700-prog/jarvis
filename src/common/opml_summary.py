"""OPML subscription summary single exit, backed by lxml via xml_parse.

lxml (BSD-3-Clause, locked 6.1.3, already declared) is the sole XML
parsing authority (``src.common.xml_parse``, hardened: DOCTYPE/entity
rejected fail-closed; see ``src/documents/opml_job.py``); this module
only exposes that parse as a daily entry (patrol-entry-wiring24):
paste OPML, learn its outline/feed/folder counts. Only counts and
title presence return -- titles, feed names and URLs never echo, so a
pasted subscription list cannot leak what Hughes follows. No feed
outline, non-OPML root, non-str/oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.xml_parse import XmlParseError, parse_xml

__all__ = ["summarize_opml"]

MAX_CHARS = 1_000_000
MAX_OUTLINES = 100_000


def _local(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def summarize_opml(value: object) -> Optional[dict[str, Any]]:
    """Outline/feed/folder counts of pasted OPML, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        root = parse_xml(value)
    except XmlParseError:
        return None
    if _local(root.tag) != "opml":
        return None
    outlines = feeds = folders = 0
    has_title = False
    for el in root.iter():
        name = _local(el.tag)
        if name == "title" and (el.text or "").strip():
            has_title = True
        elif name == "outline":
            outlines += 1
            if (el.get("xmlUrl") or "").strip():
                feeds += 1
            elif len(el):
                folders += 1
    if not feeds or outlines > MAX_OUTLINES:
        return None
    return {
        "outline_count": outlines,
        "feed_count": feeds,
        "folder_count": folders,
        "has_title": has_title,
    }
