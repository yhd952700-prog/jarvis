"""Purge shape authority (purge-check 20261226).

Deletion parameters and stored timestamps are judged here before any
purge runs: garbage never widens deletion, never crashes with a raw
TypeError, and unparseable stored rows are kept (evidence), never
age-purged by lexicographic accident.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from src.common.policy_value import finite_number_or_none

__all__ = [
    "judged_max_rows", "judged_now", "backfill_purge_rows",
    "judged_retention_number",
]


def judged_max_rows(value: Any) -> Optional[int]:
    """Cap: None (no cap) or a real int >= 0; garbage raises.

    ``max_rows=0`` is the documented delete-all-terminal cap; a
    negative cap previously clamped to 0 and silently deleted fresh
    terminal rows past retention, so negatives raise instead.
    """
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise ValueError("max_rows must be a non-negative integer or None")
    return value


def judged_now(value: Any, default: str) -> Tuple[str, datetime]:
    """Purge clock: judged ISO text + aware datetime; garbage raises.

    Naive stamps read as UTC (existing stored format); a garbage
    clock must never delete anything, so it raises before any row
    is touched instead of crashing mid-purge.
    """
    if value is None:
        value = default
    if not isinstance(value, str) or not value.strip():
        raise ValueError("now must be an ISO timestamp")
    text = value.strip()
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        raise ValueError("now must be an ISO timestamp") from None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return text, moment


def judged_retention_number(value: Any, default: float) -> float:
    """Audit-record number: real finite >= 0 else the default."""
    number = finite_number_or_none(value)
    if number is not None and number >= 0:
        return number
    fallback = finite_number_or_none(default)
    if fallback is not None and fallback >= 0:
        return fallback
    return 0.0


def backfill_purge_rows(value: Any) -> List[Dict[str, str]]:
    """Cleaned backfill-purge audit rows: dict rows, text name/reason.

    Bare strings are not row lists (never char-split), container
    name/reason never ride into the audit detail as reprs.
    """
    if type(value) not in (list, tuple):
        return []
    rows: List[Dict[str, str]] = []
    for row in value[:10000]:
        if type(row) is not dict:
            continue
        name = row.get("name")
        reason = row.get("reason")
        rows.append({
            "name": name.strip()[:255] if type(name) is str else "",
            "reason": reason.strip()[:64] if type(reason) is str else "",
        })
    return rows
