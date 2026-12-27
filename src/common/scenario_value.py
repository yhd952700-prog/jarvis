"""Scenario/twin shape judgement sole authority (scenario-check 20261226).

Causal-check already judged scenario_sim itself; this module judges
the surfaces around it: decision-twin adapter rows/verdicts and the
simulation gateway body shapes. Judgement of *whether* an entry may
be recorded stays with the TS decision-twin core; only shapes are
judged here. A stored ``"false"`` verdict never bool()-reads as ok,
non-string text never str()-ifies into repr, and stock garbage rows
never ride into gateway JSON.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

from .policy_value import strict_int

MAX_TWIN_ROWS = 1000
MAX_TWIN_TEXT = 500
MAX_TWIN_ID = 64
MAX_SPACE_ID = 128
MAX_TWIN_RAW_TEXT = 5000
MAX_TWIN_RAW_IDENTITY = 1024
MAX_TWIN_SCAN_ROWS = 10000


def _clean_controls(text: str) -> str:
    # Cc controls, bidi/format spoofing (Cf except ZWJ/ZWNJ),
    # line/paragraph separators never ride into stored text.
    return "".join(
        ch for ch in text
        if ch in "\n\t\u200c\u200d"
        or unicodedata.category(ch) not in ("Cc", "Cf", "Zl", "Zp"))


def twin_text_or_none(value: Any) -> Optional[str]:
    """Entry text: real string only, controls stripped, bounded."""
    if type(value) is not str or len(value) > MAX_TWIN_RAW_TEXT:
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    clean = _clean_controls(value).strip()
    if len(clean) > MAX_TWIN_TEXT:
        return None
    return clean


def _identity_or_none(value: Any, cap: int) -> Optional[str]:
    if type(value) is not str or len(value) > MAX_TWIN_RAW_IDENTITY:
        return None
    clean = value.strip()
    if not clean or len(clean) > cap or any(
            ch.isspace() or not ch.isprintable() for ch in clean):
        return None
    return clean


def twin_id_or_none(value: Any) -> Optional[str]:
    return _identity_or_none(value, MAX_TWIN_ID)


def space_id_or_none(value: Any) -> Optional[str]:
    """None/blank is unbound; garbage identity is None sentinel pair.

    Returns (ok, space): ok False means reject, never repr-ify.
    """
    if value is None:
        return True, None
    if type(value) is not str or len(value) > MAX_TWIN_RAW_IDENTITY:
        return False, None
    if not value.strip():
        return True, None
    clean = _identity_or_none(value, MAX_SPACE_ID)
    return (clean is not None), clean


def twin_row_or_none(row: Any, kinds: tuple) -> Optional[dict]:
    if type(row) is not dict or type(kinds) is not tuple:
        return None
    rid = twin_id_or_none(row.get("id"))
    kind = row.get("kind")
    if type(kind) is not str:
        return None
    text = twin_text_or_none(row.get("text"))
    if rid is None or kind not in kinds or not text:
        return None
    return {"id": rid, "kind": kind, "text": text}


def twin_rows_or_empty(value: Any, kinds: tuple) -> list:
    """Stock rows cleaned: bad rows skipped, dup ids first wins, capped."""
    if type(value) is not list:
        return []
    rows, seen = [], set()
    for raw in value[:MAX_TWIN_SCAN_ROWS]:
        row = twin_row_or_none(raw, kinds)
        if row is None or row["id"] in seen:
            continue
        seen.add(row["id"])
        rows.append(row)
        if len(rows) >= MAX_TWIN_ROWS:
            break
    return rows


def verdict_or_none(value: Any) -> Optional[dict]:
    return value if type(value) is dict else None


def count_or_none(value: Any, cap: int = MAX_TWIN_ROWS) -> Optional[int]:
    number = strict_int(value)
    if number is None or number < 0 or number > cap:
        return None
    return number


def kept_indices_or_none(value: Any, row_count: int) -> Optional[list]:
    if type(value) is not list or len(value) > MAX_TWIN_ROWS:
        return None
    indices = []
    for raw in value:
        idx = strict_int(raw)
        if idx is None or idx < 0 or idx >= row_count \
                or idx in indices:
            return None
        indices.append(idx)
    return indices
