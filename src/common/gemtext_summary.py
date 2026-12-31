"""Gemtext summary single exit, backed by gemtext.

gemtext (MIT, locked 1.1.0) is the sole Gemtext parsing authority
(see ``src/documents/gemtext_job.py``); this module only exposes
that parse as a daily entry (patrol-entry-wiring22): paste .gmi
content, learn its shape. Counts only -- heading, link URL/label,
list, quote, preformatted and body text never echo.
Non-str/empty/oversized/no-heading-and-no-link -> None fail-closed.
Missing library raises ImportError upstream (honest 503).
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_gemtext"]

MAX_CHARS = 100_000


def summarize_gemtext(value: object) -> Optional[dict[str, Any]]:
    """Count summary of pasted Gemtext, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    from gemtext import (
        Gemtext,
        Heading,
        Link,
        ListItem,
        Paragraph,
        PreFormatted,
        Quote,
    )

    counts = {
        "heading1_count": 0,
        "heading2_count": 0,
        "heading3_count": 0,
        "link_count": 0,
        "list_count": 0,
        "quote_count": 0,
        "preformatted_count": 0,
        "text_count": 0,
    }
    try:
        # Spartan prompts off, same as gemtext_job sole authority.
        nodes = Gemtext(value, with_spartan_support=False).content
    except Exception:
        return None
    for node in nodes:
        if isinstance(node, Heading):
            if node.level in (1, 2, 3):
                counts[f"heading{node.level}_count"] += 1
        elif isinstance(node, Link):
            counts["link_count"] += 1
        elif isinstance(node, ListItem):
            counts["list_count"] += 1
        elif isinstance(node, Quote):
            counts["quote_count"] += 1
        elif isinstance(node, PreFormatted):
            counts["preformatted_count"] += 1
        elif isinstance(node, Paragraph) and str(node).strip():
            counts["text_count"] += 1
    if not (
        counts["heading1_count"]
        or counts["heading2_count"]
        or counts["heading3_count"]
        or counts["link_count"]
    ):
        return None
    return counts
