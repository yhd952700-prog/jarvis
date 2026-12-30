"""RSS/Atom feed summary single exit (paste-in, never fetched).

Backed by feedparser (BSD-2-Clause, locked 6.0.14, declared
dependency already the RSS/Atom parsing authority in
src.ai.rss_monitor and src.documents.feeds_job) used directly
as a library -- no feed parser reimplemented here.
patrol-entry-wiring15 lands this exit plus the text-tools
``feed-parse`` entry so Hughes can paste a supplier/blog feed
XML and see its title and entries (real-backend cutover
still owed).  Only the pasted string is parsed; nothing is
fetched from the network, and entry summaries/bodies are
never returned, only title/link/published/id, each bounded.

Fail-closed: bounded text, at least one entry, bounded entry
count; garbage or an empty feed returns ``None`` instead of
a guessed summary.  Missing library raises ImportError
upstream (honest 503), never a hand-rolled fallback.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

_MAX_TEXT = 100000  # aligns text-tools request cap
_MAX_ENTRIES = 100
_MAX_FIELD = 500

__all__ = ["parse_feed"]


def _field(raw: object) -> str:
    if not isinstance(raw, str):
        return ""
    return raw.strip()[:_MAX_FIELD]


def parse_feed(text: object) -> Optional[Dict[str, Any]]:
    """Summarise a pasted RSS/Atom feed, or ``None`` if not one."""
    if not isinstance(text, str) or not 0 < len(text) <= _MAX_TEXT:
        return None

    import feedparser

    try:
        parsed = feedparser.parse(text)
    except Exception:  # noqa: BLE001 - upstream parse refusal
        return None
    entries = getattr(parsed, "entries", None) or []
    if not entries or len(entries) > _MAX_ENTRIES:
        return None
    items = []
    for entry in entries:
        items.append({
            "title": _field(getattr(entry, "title", "")),
            "link": _field(getattr(entry, "link", "")),
            "published": _field(
                getattr(entry, "published", "")
                or getattr(entry, "updated", "")),
            "id": _field(getattr(entry, "id", ""))})
    if not any(item["title"] or item["link"] for item in items):
        return None
    feed = getattr(parsed, "feed", None)
    return {
        "feed_title": _field(getattr(feed, "title", "")),
        "entries": len(items),
        "items": items}
