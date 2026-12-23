"""Shared guards for intel thin slices: Space isolation, fail-closed."""
from __future__ import annotations

import math
from typing import Any


class IntelError(ValueError):
    """Invalid input; callers must not fall back to a fabricated result."""


def require_space(space_id: Any) -> str:
    if not isinstance(space_id, str) or not space_id.strip():
        raise IntelError("space_id required")
    return space_id


def finite_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise IntelError(f"{name} must be a number")
    out = float(value)
    if not math.isfinite(out):
        raise IntelError(f"{name} must be finite")
    return out


def nonneg_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise IntelError(f"{name} must be a non-negative integer")
    return value


def same_space_items(space_id: str, items: Any, name: str) -> tuple[list[dict], int]:
    """Return (items belonging to space, dropped cross-space count).

    Items without a space_id are treated as caller-scoped to this Space;
    items explicitly tagged with another Space are dropped, never leaked.
    """
    if not isinstance(items, list):
        raise IntelError(f"{name} must be a list")
    kept: list[dict] = []
    dropped = 0
    for item in items:
        if not isinstance(item, dict):
            raise IntelError(f"{name} entries must be objects")
        tag = item.get("space_id")
        if tag is not None and tag != space_id:
            dropped += 1
            continue
        kept.append(item)
    return kept, dropped
