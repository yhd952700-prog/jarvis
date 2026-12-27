"""Capacity judgement sole authority (capacity-check).

Working-memory capacity/decay/threshold were stored raw:
a container capacity (secret included) rode into tool
output, bool/str/negative/huge capacities were accepted.
Judged here only; refusals never echo the raw value.
"""
from __future__ import annotations

import math
from typing import Any

MAX_CAPACITY = 100_000


def capacity_or_none(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if not 1 <= value <= MAX_CAPACITY:
        return None
    return value


def decay_or_none(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value <= 0:
        return None
    return float(value)


def activation_or_none(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or not 0 <= value <= 1:
        return None
    return float(value)
