"""Capacity judgement sole authority (capacity-check).

Working-memory capacity/decay/threshold were stored raw:
a container capacity (secret included) rode into tool
output, bool/str/negative/huge capacities were accepted.
Judged here only; refusals never echo the raw value.
"""
from __future__ import annotations

from typing import Any
from src.common.policy_value import (
    finite_number_or_none as _finite_number_or_none,
    finite_positive_number_or_none,
)

MAX_CAPACITY = 100_000


def capacity_or_none(value: Any) -> int | None:
    if type(value) is not int:
        return None
    if not 1 <= value <= MAX_CAPACITY:
        return None
    return value


decay_or_none = finite_positive_number_or_none


def activation_or_none(value: Any) -> float | None:
    number = _finite_number_or_none(value)
    if number is None or not 0 <= number <= 1:
        return None
    return number
