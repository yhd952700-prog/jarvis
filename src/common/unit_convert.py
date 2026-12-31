"""Unit conversion single exit, backed by pint (BSD-3-Clause).

pint is the sole authority for physical-unit conversion (mass,
length, volume, temperature, ...); callers must not hand-roll
conversion factors. Fail-closed: bad value/unit or incompatible
dimensions return None, never raise.
"""
from __future__ import annotations

import math
from typing import Any

from pint import UnitRegistry
from pint.errors import PintError

__all__ = ["convert_unit", "parse_quantity"]

_UREG = UnitRegistry()


def convert_unit(value: Any, from_unit: str, to_unit: str) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value):
        return None
    if not isinstance(from_unit, str) or not from_unit.strip():
        return None
    if not isinstance(to_unit, str) or not to_unit.strip():
        return None
    try:
        return float(_UREG.Quantity(value, from_unit).to(to_unit).magnitude)
    except (PintError, TypeError, ValueError, AttributeError):
        return None


def parse_quantity(text: Any, to_unit: str) -> float | None:
    if not isinstance(text, str) or not text.strip():
        return None
    if not isinstance(to_unit, str) or not to_unit.strip():
        return None
    try:
        return float(_UREG.Quantity(text).to(to_unit).magnitude)
    except (PintError, TypeError, ValueError, AttributeError):
        return None
