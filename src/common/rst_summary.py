"""reStructuredText summary single exit, backed by docutils.

docutils (public domain / BSD-0-Clause, already declared) is the
RST parsing authority (``src/documents/rst_job.py``); this module
only exposes that parse as a daily entry (wiring92): paste RST,
learn its title/section/subsection/directive/list-item/table/
code-block/link/image counts and toc presence. Heading text,
link targets, image paths, directive arguments and body text
never echo. File insertion and raw directives stay disabled, so
pasted text cannot read local files. Prose with no title,
section or directive, non-str/oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_rst"]

MAX_CHARS = 1_000_000


def summarize_rst(value: object) -> Optional[dict[str, Any]]:
    """Structure counts of pasted reStructuredText, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    from docutils import nodes
    from docutils.core import publish_doctree

    try:
        tree = publish_doctree(
            value,
            settings_overrides={
                "report_level": 5,
                "halt_level": 5,
                "file_insertion_enabled": False,
                "raw_enabled": False,
            },
        )
    except Exception:
        return None
    title = 1 if tree.get("title") else 0
    section = subsection = 0

    def walk_sections(node: Any, depth: int) -> None:
        nonlocal section, subsection
        for child in node.children:
            if isinstance(child, nodes.section):
                if depth == 0:
                    section += 1
                else:
                    subsection += 1
                walk_sections(child, depth + 1)
            elif hasattr(child, "children"):
                walk_sections(child, depth)

    walk_sections(tree, 0)
    section += len(list(tree.findall(nodes.subtitle)))
    topics = list(tree.findall(nodes.topic))
    images = [
        n for n in tree.findall(nodes.image)
        if not isinstance(n.parent, nodes.figure)
    ]
    figures = list(tree.findall(nodes.figure))
    code_blocks = [
        n for n in tree.findall(nodes.literal_block)
        if "code" in n.get("classes", [])
    ]
    admonitions = list(tree.findall(nodes.admonition))
    directives = (len(topics) + len(images) + len(figures)
                  + len(code_blocks) + len(admonitions))
    if not (title or section or subsection or directives):
        return None
    toc_ids = {id(n) for t in topics for n in t.findall()}

    def outside_toc(node_list: Any) -> int:
        return sum(1 for n in node_list if id(n) not in toc_ids)

    has_toc = any("contents" in t.get("classes", []) for t in topics) or any(
        "toctree" in n.astext()
        for n in tree.findall(nodes.system_message)
    )
    return {
        "title_count": title,
        "section_count": section,
        "subsection_count": subsection,
        "directive_count": directives,
        "list_item_count": outside_toc(tree.findall(nodes.list_item)),
        "table_count": len(list(tree.findall(nodes.table))),
        "code_block_count": len(code_blocks),
        "link_count": outside_toc(
            n for n in tree.findall(nodes.reference) if n.get("refuri")),
        "image_count": len(images) + len(figures),
        "has_toc": has_toc,
    }
