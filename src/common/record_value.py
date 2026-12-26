"""Space record judgement (record check 2026-12-26).

Single authority for what may enter ``space_records`` (the
company-Space record wall: space_task / space_intro rows plus
gateway-written records) and how stored rows read back.

Before this, the store judged nothing: a kind carrying a
newline was interpolated into the space-audit action
(``record.<kind>``), forging audit lines; empty and
100k-char kinds, NUL and 500k-char payloads landed verbatim;
list/None fields crashed sqlite binding or the NOT NULL
constraint instead of refusing cleanly; ``records()`` read
unbounded and returned stored blob/garbage rows raw, so one
bad row crashed the gateway JSON face.

Write faces refuse (None): kind is one bounded token, payload
is bounded multiline text preserved verbatim (JSON task
payloads must not be stripped), ids are bounded single
tokens.  Read faces clean stored bad rows: non-string fields
read "", a non-finite/non-numeric ``created_at`` reads None;
rows are never promoted or rewritten.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Dict, Optional

RECORD_KIND_MAX_CHARS = 64
#: Gateway writes cap payload at 8000; internal task/intro
#: payloads may be larger.  This is only an anti-unbounded
#: store bound, same order as the chat content bound.
RECORD_PAYLOAD_MAX_CHARS = 100_000
RECORD_ID_MAX_CHARS = 128

_FORMAT_KEEP = frozenset("\u200c\u200d")


def _unsafe(char: str, *, body: bool) -> bool:
    code = ord(char)
    if 0xD800 <= code <= 0xDFFF:
        return True
    if body and char in "\n\t\r":
        return False
    category = unicodedata.category(char)
    if category == "Cc":
        return True
    return category == "Cf" and char not in _FORMAT_KEEP


def record_kind_or_none(value: Any) -> Optional[str]:
    """One bounded token kind (``space_task``), None invalid."""
    if not isinstance(value, str):
        return None
    kind = value.strip()
    if not kind or len(kind) > RECORD_KIND_MAX_CHARS:
        return None
    if any(char.isspace() or _unsafe(char, body=False) for char in kind):
        return None
    return kind


def record_payload_or_none(value: Any) -> Optional[str]:
    """Bounded multiline payload verbatim; None reads unset."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    if len(value) > RECORD_PAYLOAD_MAX_CHARS:
        return None
    if any(_unsafe(char, body=True) for char in value):
        return None
    return value


def record_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token id; ""/None reads unset, None invalid."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    ident = value.strip()
    if len(ident) > RECORD_ID_MAX_CHARS:
        return None
    if any(char.isspace() or _unsafe(char, body=False) for char in ident):
        return None
    return ident


def _clean_text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def record_row_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Stored record/audit row -> JSON-safe shape, never crash."""
    out = dict(row)
    for key, value in out.items():
        if key == "created_at":
            out[key] = (float(value) if isinstance(value, (int, float))
                        and not isinstance(value, bool)
                        and math.isfinite(value) else None)
        elif not isinstance(value, (str, int, float, bool)) \
                and value is not None:
            out[key] = _clean_text(value)
        elif isinstance(value, float) and not math.isfinite(value):
            out[key] = None
    return out
