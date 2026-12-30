"""HTML to Markdown single exit, backed by markdownify.

markdownify (MIT, locked 1.2.4, formerly only a markitdown
transitive dependency with zero src import and no daily entry)
is the sole authority for pasted-HTML to Markdown conversion;
callers must not hand-roll HTML parsing or import markdownify
elsewhere. Document files stay MarkItDown
(src/common/markdown_convert, base64 doc-to-markdown entry) and
knowledge plain-text extraction stays src/common/html_text --
different jobs, no dual authority. patrol-entry-wiring12 lands
this exit plus the text-tools ``html-to-markdown`` entry
(real-backend cutover still owed).

Fail-closed: input must be bounded text carrying at least one
HTML tag and yielding non-empty Markdown; plain text, empty
or script-only input returns None, never raises. Missing
library raises ImportError upstream (honest 503), never a
hand-rolled fallback.
"""
from __future__ import annotations

import re
from typing import Optional

_MAX_HTML_LEN = 50000
_TAG_RE = re.compile(r"<[a-zA-Z][^>]*>")

__all__ = ["convert_html_to_markdown"]


def convert_html_to_markdown(text: object) -> Optional[str]:
    """Convert one pasted HTML fragment to Markdown, or None.

    Bounded tag-carrying text only; script/style content is
    dropped by the upstream converter and an empty result
    reads as None so callers fail closed with 400.
    """
    if not isinstance(text, str):
        return None
    stripped = text.strip()
    if not stripped or len(stripped) > _MAX_HTML_LEN:
        return None
    if not _TAG_RE.search(stripped):
        return None

    from markdownify import markdownify

    try:
        markdown = markdownify(stripped, heading_style="ATX")
    except Exception:  # noqa: BLE001 - upstream parse refusal
        return None
    if not isinstance(markdown, str) or not markdown.strip():
        return None
    return markdown.strip()
