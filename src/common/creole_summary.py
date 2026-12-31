"""WikiCreole markup summary single exit, backed by creoleparser.

creoleparser 0.7.5 (MIT, already declared; see
``src/documents/creole_job.py``) is the sole WikiCreole parsing
authority; this module only exposes that parse as a daily entry
(patrol-entry-wiring26): paste .creole, learn its heading/list/
table/bold/italic/link/image/nowiki/rule counts. Only counts
return -- heading, link, image, code and body text never echo.
No heading, non-str or oversized -> None.
"""
from __future__ import annotations

from html.parser import HTMLParser
from typing import Any, Optional

__all__ = ["summarize_creole"]

MAX_CHARS = 1_000_000


class _CreoleCounter(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[str] = []
        self.stack: list[str] = []
        self.bullet = self.numbered = 0

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "li":
            if "ol" in self.stack:
                self.numbered += 1
            elif "ul" in self.stack:
                self.bullet += 1
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass


def summarize_creole(value: object) -> Optional[dict[str, Any]]:
    """Structure counts of pasted WikiCreole markup, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    from creoleparser import text2html

    rendered = text2html(value)
    if isinstance(rendered, bytes):
        rendered = rendered.decode("utf-8", errors="replace")
    counter = _CreoleCounter()
    counter.feed(rendered)
    t = counter.tags
    h1 = t.count("h1")
    h2 = t.count("h2")
    h3plus = sum(t.count(f"h{i}") for i in range(3, 7))
    if not (h1 or h2 or h3plus):
        return None
    return {
        "heading1_count": h1,
        "heading2_count": h2,
        "heading3plus_count": h3plus,
        "bullet_count": counter.bullet,
        "numbered_count": counter.numbered,
        "table_row_count": t.count("tr"),
        "bold_count": t.count("strong"),
        "italic_count": t.count("em"),
        "link_count": t.count("a"),
        "image_count": t.count("img"),
        "nowiki_count": t.count("pre"),
        "rule_count": t.count("hr"),
    }
