"""Markdown summary single exit, backed by markdown-it-py.

markdown-it-py (MIT, already declared) is the Markdown structure
authority (``src/common/markdown_structure.py`` /
``src/documents/markdown_job.py``); this module only exposes that
parse as a daily entry (wiring93): paste Markdown, learn its
title/section/subsection/list-item/table/code-block/link/image/
blockquote counts. Heading text, link targets, image paths, code
and body text never echo. Prose with no heading, list, table,
code block, link, image or blockquote, non-str/oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_markdown"]

MAX_CHARS = 1_000_000


def summarize_markdown(value: object) -> Optional[dict[str, Any]]:
    """Structure counts of pasted Markdown, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    from markdown_it import MarkdownIt

    try:
        tokens = MarkdownIt("commonmark").enable("table").parse(value)
    except Exception:
        return None
    title = section = subsection = 0
    list_items = tables = code_blocks = blockquotes = 0
    links = images = 0

    def walk(token_list: Any) -> None:
        nonlocal links, images
        for token in token_list:
            if token.type == "link_open":
                links += 1
            elif token.type == "image":
                images += 1
            if token.children:
                walk(token.children)

    for token in tokens:
        if token.type == "heading_open":
            if token.tag == "h1":
                title += 1
            elif token.tag == "h2":
                section += 1
            else:
                subsection += 1
        elif token.type == "list_item_open":
            list_items += 1
        elif token.type == "table_open":
            tables += 1
        elif token.type in ("fence", "code_block"):
            code_blocks += 1
        elif token.type == "blockquote_open":
            blockquotes += 1
        if token.children:
            walk(token.children)
    if not (title or section or subsection or list_items or tables
            or code_blocks or links or images or blockquotes):
        return None
    return {
        "title_count": title,
        "section_count": section,
        "subsection_count": subsection,
        "list_item_count": list_items,
        "table_count": tables,
        "code_block_count": code_blocks,
        "link_count": links,
        "image_count": images,
        "blockquote_count": blockquotes,
    }
