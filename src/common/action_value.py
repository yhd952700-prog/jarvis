"""Action contract shape judgement sole authority (action-check 20261226).

Automation action contracts are the last shape gate before a real
mouse/keyboard action runs and before its result is recorded as
success.  Before this, a backend returning ``ok="false"`` was
bool()-read as a successful action (guard success recorded, audit
outcome "allow"), a garbage capability crashed ``describe()`` /
audit on ``.value``, a list action / NaN params repr-rode into the
confirmation fingerprint, params were a live alias mutable after
confirmation, and garbage observation rows crashed ``to_dict()`` /
``digest()``.  Write faces refuse (ValueError); read faces
(observation/window/element) clean garbage to empty/unknown and
never crash or invent facts.  Label/bool/int judgement delegates to
``catalog_value``/``policy_value``/``session_value``; session
identity and plan-entry judgement stay with ``session_value``.
"""
from __future__ import annotations

import copy
import math
from enum import Enum
from typing import Any, Dict, Optional, Tuple, Type, TypeVar

from .policy_value import strict_bool, strict_int, true_bool
from .session_value import session_label_or_none, session_params_or_none

MAX_ACTION = 128
MAX_REF = 512
MAX_TEXT = 2000
MAX_STEP = 10 ** 9
RESULT_STATUSES = ("executed", "rejected", "failed")

E = TypeVar("E", bound=Enum)


def action_label_or_none(value: Any, high: int = MAX_ACTION) -> Optional[str]:
    """Single-line bounded label or None; blank reads "" (unset).

    Same judgement as the session plan entry, so a directly
    constructed contract meets the identical shape gate.
    """
    return session_label_or_none(value, high)


def enum_member_or_none(value: Any, enum: Type[E]) -> Optional[E]:
    """Exact enum member or exact value string, else None.

    A garbage string never becomes a member by truthiness and a
    container never crashes a later ``.value`` read.
    """
    if isinstance(value, enum):
        return value
    if isinstance(value, str):
        for member in enum:
            if member.value == value:
                return member
    return None


def step_or_none(value: Any) -> Optional[int]:
    number = strict_int(value)
    if number is None or not 1 <= number <= MAX_STEP:
        return None
    return number


def params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Bounded JSON-native params, deep-copied.

    Delegates shape to ``session_params_or_none`` (list-of-pairs,
    non-string keys, NaN/inf and arbitrary objects refused); the
    copy breaks the live alias so params cannot change after the
    confirmation fingerprint was taken.
    """
    judged = session_params_or_none(value)
    if judged is None:
        return None
    try:
        return copy.deepcopy(judged)
    except Exception:
        return None


def detail_or_none(value: Any) -> Optional[Dict[str, Any]]:
    if value is None:
        return {}
    return params_or_none(value)


def strict_flag_or_none(value: Any) -> Optional[bool]:
    """Only true True/False judge; "false"/1/list are garbage."""
    return strict_bool(value, False) if isinstance(value, bool) else None


def flag_or_false(value: Any) -> bool:
    """Read surface: only the true boolean True is on."""
    return true_bool(value)


def status_or_none(value: Any) -> Optional[str]:
    if isinstance(value, str) and value in RESULT_STATUSES:
        return value
    return None


def text_or_none(value: Any, high: int = MAX_TEXT) -> Optional[str]:
    """Bounded text (newlines kept for previews/reasons) or None."""
    if not isinstance(value, str):
        return None
    if len(value) > high or "\x00" in value:
        return None
    return value


def optional_text_or_none(value: Any,
                          high: int = MAX_TEXT) -> Optional[str]:
    if value is None:
        return None
    return text_or_none(value, high)


def finite_time_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def clean_text(value: Any, high: int = MAX_TEXT) -> str:
    """Read surface text: containers/garbage read empty, never repr."""
    if not isinstance(value, str):
        return ""
    return value[:high].replace("\x00", "")


def clean_handle(value: Any) -> int:
    number = strict_int(value)
    return number if number is not None and number >= 0 else 0


def clean_optional_int(value: Any) -> Optional[int]:
    number = strict_int(value)
    return number if number is not None and number >= 0 else None


def clean_bounds(value: Any) -> Optional[Tuple[int, int, int, int]]:
    if not isinstance(value, (list, tuple)) or len(value) != 4:
        return None
    parts = [strict_int(item) for item in value]
    if any(part is None for part in parts):
        return None
    return tuple(parts)  # type: ignore[return-value]


def clean_count(value: Any, *, supported: bool) -> int:
    if not supported:
        return 0
    number = strict_int(value)
    return number if number is not None and number >= 0 else 0


def clean_summary(value: Any) -> Dict[str, Any]:
    judged = params_or_none(value) if isinstance(value, dict) else None
    return judged if judged is not None else {}
