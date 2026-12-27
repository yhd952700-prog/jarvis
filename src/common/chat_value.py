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

import json
import math
from typing import Any, Dict, List, Optional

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


# -- attachments (chat check 2026-12-27 residual b) --
# Canonical stored shape is the gateway-validated triple
# path/name/size (ChatAttachment + disk-measured backfill).
# Before this the store json-dumped whatever it was handed:
# a bare string split into characters, a dict stored its keys,
# secret-named extra keys rode verbatim into the DB and back
# out to the frontend, counts/sizes were unbounded, NaN wrote
# invalid JSON and a non-serializable value crashed the write.
CHAT_ATTACHMENTS_MAX = 10
CHAT_ATTACHMENT_PATH_MAX_CHARS = 1024
CHAT_ATTACHMENT_NAME_MAX_CHARS = 255
CHAT_ATTACHMENT_SIZE_MAX = 2 ** 63 - 1


def _judged_attachment(item: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(item, dict):
        return None
    path = chat_label_or_none(item.get("path"),
                              CHAT_ATTACHMENT_PATH_MAX_CHARS)
    if not path:
        return None
    judged: Dict[str, Any] = {"path": path}
    if item.get("name") is not None:
        name = chat_label_or_none(item.get("name"),
                                  CHAT_ATTACHMENT_NAME_MAX_CHARS)
        if not name:
            return None
        judged["name"] = name
    if item.get("size") is not None:
        size = item.get("size")
        if isinstance(size, bool) or not isinstance(size, int):
            return None
        if not 0 <= size <= CHAT_ATTACHMENT_SIZE_MAX:
            return None
        judged["size"] = size
    return judged


def chat_attachments_or_none(
        value: Any) -> Optional[List[Dict[str, Any]]]:
    """Write face: judged attachment list, None refuses.

    Extra keys (secret-named or otherwise) never survive --
    only path/name/size are stored.
    """
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        return None
    if len(value) > CHAT_ATTACHMENTS_MAX:
        return None
    judged: List[Dict[str, Any]] = []
    for item in value:
        clean = _judged_attachment(item)
        if clean is None:
            return None
        judged.append(clean)
    return judged


def stored_attachments(raw: Any) -> List[Dict[str, Any]]:
    """Read face: stored JSON cleaned, bad rows never crash/ride."""
    if not isinstance(raw, str) or not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return []
    if not isinstance(parsed, list):
        return []
    cleaned: List[Dict[str, Any]] = []
    for item in parsed[:CHAT_ATTACHMENTS_MAX]:
        clean = _judged_attachment(item)
        if clean is not None:
            cleaned.append(clean)
    return cleaned


def stored_label(value: Any, max_chars: int) -> str:
    label = chat_label_or_none(value, max_chars)
    return label if label else ""


def stored_flag(value: Any) -> bool:
    """Only true True / DB 1 reads set; "false" never does."""
    return value is True or (type(value) is int and value == 1)


def chat_snippet_width(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 60
    return max(0, min(value, 500))
