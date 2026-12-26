"""Chat message judgement (chat check 2026-12-26).

Single authority for what may enter conversation history.
History rows are fed back to the model as prior turns, so the
role judgement is a security boundary, not cosmetics: before
this, the internal store accepted any role verbatim -- an
imported or synced payload (gateway a2b import, sync
merge_append_only) could plant a ``system`` row that later
rode into the model context as a system instruction.  The
same faces accepted bool/negative turns, unbounded and
NUL-bearing content, arbitrary status strings, and str()-ified
shared-thread titles/participants/messages into reprs.

Write faces refuse (None): only ``user``/``assistant`` roles,
only known turn statuses, strict positive int turns, bounded
multiline content (newline/tab kept, other controls, lone
surrogates and bidi/format characters refused, reusing the
draft body judgement).  Read faces clean stored bad rows
without crashing and without promoting them: unknown roles
never feed the model, blob/garbage fields read empty/zero.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from .draft_value import draft_body_or_none, draft_label_or_none

CHAT_ROLES = frozenset({"user", "assistant"})
CHAT_STATUSES = frozenset(
    {"completed", "truncated", "interrupted", "error", "pending"})
#: Assistant replies may far exceed the 8000-char user gate;
#: this is only an anti-unbounded store bound.
CHAT_CONTENT_MAX_CHARS = 100_000
CHAT_TURN_MAX = 1_000_000_000
CHAT_PRINCIPAL_MAX_CHARS = 512


def chat_role_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    role = value.strip().lower()
    return role if role in CHAT_ROLES else None


def chat_status_or_none(value: Any) -> Optional[str]:
    """Known status; None/blank reads the completed default."""
    if value is None:
        return "completed"
    if not isinstance(value, str):
        return None
    status = value.strip().lower()
    if not status:
        return "completed"
    return status if status in CHAT_STATUSES else None


def chat_turn_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= CHAT_TURN_MAX else None


def chat_content_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    if len(value) > CHAT_CONTENT_MAX_CHARS:
        return None
    # Empty assistant partials are legitimate; draft body keeps
    # newline/tab and refuses controls/surrogates/format chars.
    # Judgement only -- stored text keeps its own spacing.
    if draft_body_or_none(value) is None:
        return None
    return value.replace("\r\n", "\n").replace("\r", "\n")


def chat_principal_or_none(value: Any) -> Optional[str]:
    label = draft_label_or_none(value)
    if not label or len(label) > CHAT_PRINCIPAL_MAX_CHARS:
        return None
    return label


def chat_label_or_none(value: Any, max_chars: int) -> Optional[str]:
    label = draft_label_or_none(value)
    if label is None or len(label) > max_chars:
        return None
    return label


# -- stored-row read cleaning (never crash, never promote) --

def stored_role(value: Any) -> str:
    """Export face: honest label, unknown reads as stored text."""
    return value if isinstance(value, str) else ""


def stored_content(value: Any) -> str:
    return value if isinstance(value, str) else ""


def stored_turn(value: Any) -> int:
    turn = chat_turn_or_none(value)
    return turn if turn is not None else 0


def stored_status(value: Any) -> str:
    status = chat_status_or_none(value)
    return status if status is not None else "completed"


def stored_epoch(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else 0.0


def chat_limit_or_none(value: Any) -> Optional[int]:
    """Strict non-negative limit; garbage/negative reads None.

    Callers treat None as "no rows" for an explicit limit --
    sqlite ``LIMIT -1`` silently meant "all rows" before.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if value >= 0 else None
