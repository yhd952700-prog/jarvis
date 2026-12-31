"""MediaWiki wikitext summary single exit, backed by mwparserfromhell.

mwparserfromhell (MIT, locked 0.7.3) is the sole MediaWiki parsing
authority (see ``src/documents/mediawiki_job.py``); this module only
exposes that parse as a daily entry (patrol-entry-wiring21): paste
.mediawiki content, learn its shape. Counts and presence flags only
-- heading, link, template, ref, category and body text never echo.
Non-str/empty/oversized/no-heading -> None fail-closed. Missing
library raises ImportError upstream (honest 503).
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_mediawiki"]

MAX_CHARS = 100_000
MAX_HEADINGS = 5_000


def summarize_mediawiki(value: object) -> Optional[dict[str, Any]]:
    """Count/presence summary of pasted wikitext, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    import mwparserfromhell

    try:
        wiki = mwparserfromhell.parse(value)
        headings = wiki.filter_headings()
    except Exception:
        return None
    if not headings or len(headings) > MAX_HEADINGS:
        return None
    tags = [str(t.tag) for t in wiki.filter_tags()]
    links = wiki.filter_wikilinks()

    def link_kind(prefixes: tuple[str, ...]) -> int:
        return sum(
            1 for link in links
            if str(link.title).strip().lower().startswith(prefixes))

    file_count = link_kind(("file:", "image:", "media:"))
    category_count = link_kind(("category:",))
    lines = value.splitlines()
    return {
        "heading1_count": sum(1 for h in headings if h.level == 1),
        "heading2_count": sum(1 for h in headings if h.level == 2),
        "heading3plus_count": sum(
            1 for h in headings if h.level >= 3),
        "bullet_count": sum(
            1 for ln in lines
            if ln.startswith("*") and ln.lstrip("*").strip()),
        "numbered_count": sum(
            1 for ln in lines
            if ln.startswith("#") and ln.lstrip("#").strip()),
        "table_count": sum(
            1 for ln in lines if ln.startswith("{|")),
        "bold_count": tags.count("b"),
        "italic_count": tags.count("i"),
        "link_count": len(links) - file_count - category_count,
        "file_count": file_count,
        "external_link_count": len(wiki.filter_external_links()),
        "template_count": len(wiki.filter_templates()),
        "ref_count": tags.count("ref"),
        "category_count": category_count,
        "rule_count": tags.count("hr"),
        "has_toc": "__TOC__" in value,
    }
