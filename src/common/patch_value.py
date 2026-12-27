"""Patch shape judgement sole authority (patch-check 20261226).

The patcher is what a human reviews before self-modification lands,
so its shapes must never lie: before this, a newline-only or CRLF
change and an empty-file creation produced an EMPTY diff (the
reviewer saw no change), garbage edit lists/caps crashed instead of
refusing, ``render`` container fields repr-rode or crashed,
``apply_edits`` accepted duplicate paths and half-applied a batch
before hitting an illegal edit, and ``read_text`` on a FIFO hung
forever.  Write faces refuse with InvalidEdit at the call site;
this module only judges shapes, delegating to selfmod_value /
capability_value.
"""
from __future__ import annotations

from typing import Any, List, Optional

from .capability_value import single_line_or_none, text_or_none
from .ledger_value import MAX_SELFMOD_EDITS
from .selfmod_value import bounded_positive_int, command_tokens_or_none, edit_shape_ok

MAX_PATCH_BYTES = 64 * 1024 * 1024


def judged_edits(value: Any) -> Optional[List[Any]]:
    """Edit list only: list/tuple, bounded, each path/content shaped."""
    if not isinstance(value, (list, tuple)) or len(value) > MAX_SELFMOD_EDITS:
        return None
    rows = list(value)
    for edit in rows:
        if not edit_shape_ok(getattr(edit, "path", None),
                             getattr(edit, "content", None)):
            return None
    return rows


def judged_cap(value: Any) -> Optional[int]:
    """Byte cap: real int in bounds; bool/str/float never coerce."""
    return bounded_positive_int(value, MAX_PATCH_BYTES)


def judged_label(value: Any, fallback: str) -> str:
    return single_line_or_none(value) or fallback


def judged_diff_text(value: Any) -> str:
    text = text_or_none(value, MAX_PATCH_BYTES)
    return text if text else "（无差异）"


def judged_command(value: Any) -> str:
    tokens = command_tokens_or_none(value)
    return " ".join(tokens) if tokens else "未配置"
