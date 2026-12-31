"""AsciiDoc document summary single exit, backed by all2md.

all2md 1.21 (MIT, already declared; see
``src/documents/adoc_job.py``) is the sole AsciiDoc parsing
authority; this module only exposes that parse as a daily entry
(patrol-entry-wiring28): paste .adoc, learn its title/section/
subsection/list/table/code/link/image counts and toc presence.
Only counts return -- headings, link targets, image paths, code
and body text never echo. No title/section/attribute, non-str or
oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_adoc"]

MAX_CHARS = 1_000_000


def summarize_adoc(value: object) -> Optional[dict[str, Any]]:
    """Structure counts of pasted AsciiDoc, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    from all2md import to_ast

    try:
        document = to_ast(value.encode("utf-8"),
                          source_format="asciidoc")
    except Exception:
        return None
    counts = {"title": 0, "section": 0, "subsection": 0,
              "list_item": 0, "table": 0, "code_block": 0,
              "link": 0, "image": 0}
    kinds = {"ListItem": "list_item", "Table": "table",
             "CodeBlock": "code_block", "Link": "link",
             "Image": "image"}
    stack: list[Any] = [document]
    seen: set[int] = set()
    while stack:
        node = stack.pop()
        if id(node) in seen:
            continue
        seen.add(id(node))
        kind = type(node).__name__
        if kind == "Heading":
            level = getattr(node, "level", 0)
            if level == 1:
                counts["title"] += 1
            elif level == 2:
                counts["section"] += 1
            elif level == 3:
                counts["subsection"] += 1
        elif kind in kinds:
            counts[kinds[kind]] += 1
        if isinstance(node, (list, tuple)):
            stack.extend(node)
        elif hasattr(node, "__dict__"):
            stack.extend(
                item for key, item in vars(node).items()
                if key not in ("metadata", "source_location")
            )
    metadata = getattr(document, "metadata", {}) or {}
    attrs = {key for key in metadata
             if key not in ("confidence", "source_path")}
    if not (counts["title"] or counts["section"]
            or counts["subsection"] or attrs):
        return None
    return {
        "title_count": counts["title"],
        "section_count": counts["section"],
        "subsection_count": counts["subsection"],
        "list_item_count": counts["list_item"],
        "table_count": counts["table"],
        "code_block_count": counts["code_block"],
        "link_count": counts["link"],
        "image_count": counts["image"],
        "has_toc": "toc" in metadata,
    }
