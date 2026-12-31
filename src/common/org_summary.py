"""Org-mode summary single exit, backed by orgparse.

orgparse (BSD-2-Clause, locked 0.5.20260926) is the sole Org-mode
parsing authority (see ``src/documents/org_job.py``); this module
only exposes that parse as a daily entry (patrol-entry-wiring20):
paste .org content, learn its shape. Counts and presence flags
only -- headline text, tags, dates, link targets, code and body
text never echo. Non-str/empty/oversized/no-headline -> None
fail-closed. Missing library raises ImportError upstream (honest
503).
"""
from __future__ import annotations

import re
from typing import Any, Optional

__all__ = ["summarize_org"]

MAX_CHARS = 100_000
MAX_HEADLINES = 5_000

_LIST_RE = re.compile(r"^\s*(?:[-+]|\d+[.)])\s+\S")
_TABLE_RE = re.compile(r"^\s*\|.*\|\s*$")
_SRC_RE = re.compile(r"^\s*#\+BEGIN_SRC\b", re.IGNORECASE)
_LINK_RE = re.compile(r"\[\[[^\]]+\](?:\[[^\]]*\])?\]")


def summarize_org(value: object) -> Optional[dict[str, Any]]:
    """Count/presence summary of pasted Org text, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    import orgparse

    try:
        root = orgparse.loads(value)
        nodes = list(root[1:])
    except Exception:
        return None
    if not nodes or len(nodes) > MAX_HEADLINES:
        return None
    if not any((n.heading or "").strip() for n in nodes):
        return None
    lines = value.splitlines()
    tags: set[str] = set()
    for node in nodes:
        tags.update(str(t) for t in (node.tags or set()))
    return {
        "headline_count": len(nodes),
        "level1_count": sum(1 for n in nodes if n.level == 1),
        "level2_count": sum(1 for n in nodes if n.level == 2),
        "level3plus_count": sum(1 for n in nodes if n.level >= 3),
        "todo_count": sum(1 for n in nodes if n.todo == "TODO"),
        "done_count": sum(1 for n in nodes if n.todo == "DONE"),
        "scheduled_count": sum(
            1 for n in nodes if n.scheduled and n.scheduled.start),
        "deadline_count": sum(
            1 for n in nodes if n.deadline and n.deadline.start),
        "list_item_count": sum(
            1 for ln in lines if _LIST_RE.match(ln)),
        "table_row_count": sum(
            1 for ln in lines if _TABLE_RE.match(ln)),
        "src_block_count": sum(
            1 for ln in lines if _SRC_RE.match(ln)),
        "link_count": sum(len(_LINK_RE.findall(ln)) for ln in lines),
        "tag_count": len(tags),
        "has_title": any(
            ln.upper().startswith("#+TITLE:") for ln in lines),
        "has_author": any(
            ln.upper().startswith("#+AUTHOR:") for ln in lines),
    }
