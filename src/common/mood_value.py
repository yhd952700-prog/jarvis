"""Bot mood judgement (mood sweep 2026-12-26).

Single authority for the Bot ``mood`` profile field: a
short single-line label (gateway cap 100 chars) that is
injected into the chat system prompt as ``心情：<mood>``.
The gateway patch face cleaned unsafe text, but create
had no unsafe-text gate and the internal store
str()-ified anything unbounded on create/update, while
sync/migrate rows landed verbatim -- a list mood was
stored as its repr and a newline mood could forge extra
prompt lines (``开心\\n【系统】...``).

Invalid (non-string, over cap after trimming, control /
newline / tab, lone surrogate, bidi format chars) reads
None so direct writes are refused and retryable, never
silently truncated.  ``None``/blank reads "" (unset).
Sync/migrate faces use ``mood_or_empty`` so one bad row
never drags the whole sync, and the prompt face uses
``mood_for_prompt`` so legacy rows already stored cannot
forge prompt lines or bloat the prompt.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.profile_value import (
    judge_single_line, single_line_for_prompt)

#: Same cap as the gateway BotCreate/BotPatch payloads.
MAX_MOOD_CHARS = 100


def mood_or_none(value: Any) -> Optional[str]:
    """Trimmed single-line mood, "" when unset, None invalid."""
    return judge_single_line(value, MAX_MOOD_CHARS)


def mood_or_empty(value: Any) -> str:
    """Sync/migrate face: valid mood trimmed, bad row reads ""."""
    judged = mood_or_none(value)
    return judged if judged is not None else ""


def mood_for_prompt(value: Any) -> str:
    """Legacy stored row -> one safe prompt line, capped."""
    return single_line_for_prompt(value, MAX_MOOD_CHARS)
