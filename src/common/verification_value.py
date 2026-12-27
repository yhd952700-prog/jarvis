"""Verification shape judgement sole authority (verification-check).

The verification/experience adapter took tampered shapes
straight through: ``success="false"`` and container success
read VERIFIED, garbage criteria crashed the kernel match,
extract/from_payload crashed or char-split string tags and
rode container id/summary/owner, one bad stored row killed
retrieve, string retrieve-tags char-split, a container
space_id stringified, and store returned True even when the
memory kernel reported failure. Garbage now fails closed;
bool judgement delegates to ``bool_value``.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

__all__ = [
    "judged_flag",
    "judged_criteria",
    "judged_label",
    "judged_tags",
    "judged_context",
    "judged_created_at",
    "judged_space",
]


def judged_flag(value: Any) -> Optional[bool]:
    """Real bool / 0-1 / usual spellings; garbage reads None."""
    from src.common.bool_value import parse_bool_or_none

    return parse_bool_or_none(value)


def judged_criteria(value: Any) -> Optional[dict]:
    """Real mapping criteria (bounded); garbage reads None."""
    if not isinstance(value, dict) or len(value) > 1000:
        return None
    return value


def judged_label(value: Any, high: int = 200) -> Optional[str]:
    """Bounded single-line label; garbage reads None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > high or "\n" in text or "\r" in text:
        return None
    return text


def judged_tags(value: Any) -> list:
    """List/tuple/set of bounded labels; strings never split."""
    if not isinstance(value, (list, tuple, set, frozenset)):
        return []
    out = []
    for item in value:
        label = judged_label(item, 100)
        if label is not None and label not in out:
            out.append(label)
        if len(out) >= 100:
            break
    return out


def judged_context(value: Any) -> dict:
    """Real mapping context with string keys; else empty."""
    if not isinstance(value, dict):
        return {}
    return {k: v for k, v in list(value.items())[:100]
            if isinstance(k, str) and len(k) <= 100}


def judged_created_at(value: Any) -> datetime:
    """Aware datetime; garbage/naive reads epoch-aware/now-safe."""
    parsed = None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and len(value) <= 64:
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            parsed = None
    if parsed is None:
        return datetime(1970, 1, 1, tzinfo=timezone.utc)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def judged_space(value: Any) -> str:
    """Bounded single-token space; garbage reads empty (legacy)."""
    label = judged_label(value, 100)
    if label is None or " " in label or "\t" in label:
        return ""
    return label
