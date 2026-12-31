"""Textile markup summary single exit, backed by textile.

textile 4.0.8 (BSD-3-Clause, already declared; see
``src/documents/textile_job.py``) is the sole Textile parsing
authority; this module only exposes that parse as a daily entry
(patrol-entry-wiring25): paste Textile, learn its heading/paragraph/
list/table/link/image counts. Only counts return -- heading, link,
image and body text never echo. No Textile block marker, non-str or
oversized -> None.
"""
from __future__ import annotations

from html.parser import HTMLParser
from typing import Any, Optional

__all__ = ["summarize_textile", "TextileCounter"]

MAX_CHARS = 1_000_000
_MARKERS = ("h1.", "h2.", "h3.", "h4.", "h5.", "h6.", "p.", "bq.", "bc.")


class TextileCounter(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[str] = []
        self.stack: list[str] = []
        self.para = self.footnote = self.header_rows = 0
        self._row_has_th = False

    def handle_starttag(self, tag, attrs):
        if type(tag) is not str:
            return
        self.tags.append(tag)
        if tag == "p" and "blockquote" not in self.stack:
            if dict(attrs).get("class") == "footnote":
                self.footnote += 1
            else:
                self.para += 1
        if tag == "tr":
            self._row_has_th = False
        if tag == "th":
            self._row_has_th = True
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if type(tag) is not str:
            return
        if tag == "tr" and self._row_has_th:
            self.header_rows += 1
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass


def summarize_textile(value: object) -> Optional[dict[str, Any]]:
    """Structure counts of pasted Textile markup, or None."""
    if type(value) is not str or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    if not any(line.startswith(_MARKERS) for line in value.splitlines()):
        return None
    import textile

    counter = TextileCounter()
    counter.feed(textile.textile(value))
    t = counter.tags
    return {
        "heading1_count": t.count("h1"),
        "heading2_count": t.count("h2"),
        "heading3plus_count": sum(t.count(f"h{i}") for i in range(3, 7)),
        "paragraph_count": counter.para,
        "blockquote_count": t.count("blockquote"),
        "code_block_count": t.count("pre"),
        "list_item_count": t.count("li"),
        "table_header_count": counter.header_rows,
        "link_count": t.count("a"),
        "image_count": t.count("img"),
        "footnote_count": counter.footnote,
    }
