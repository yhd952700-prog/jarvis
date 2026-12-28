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

from .policy_value import strict_bool, true_bool
from .redaction import redact_text
from .session_value import session_label_or_none, session_params_or_none

MAX_ACTION = 128
MAX_REF = 512
MAX_TEXT = 2000
MAX_STEP = 10 ** 9
MAX_TIME = 4102444800.0  # 2100-01-01; beyond is garbage, not never-expire
MAX_HANDLE = 2 ** 63 - 1
MAX_PID = 2 ** 31 - 1
MAX_COUNT = 10 ** 6
MAX_BOUND = 10 ** 6
MAX_ROWS = 512
RESULT_STATUSES = ("executed", "rejected", "failed")

E = TypeVar("E", bound=Enum)


def _exact_int(value: Any) -> Optional[int]:
    # Evil int subclasses carry __eq__/__hash__ hooks; only the
    # exact int type judges (bool is not int here either).
    return value if type(value) is int else None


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
    if type(value) is enum:
        return value
    if type(value) is str:
        for member in enum:
            if member.value == value:
                return member
    return None


def step_or_none(value: Any) -> Optional[int]:
    number = _exact_int(value)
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
    return strict_bool(value, False) if type(value) is bool else None


def flag_or_false(value: Any) -> bool:
    """Read surface: only the true boolean True is on."""
    return true_bool(value)


def status_or_none(value: Any) -> Optional[str]:
    if type(value) is str and value in RESULT_STATUSES:
        return value
    return None


def text_or_none(value: Any, high: int = MAX_TEXT) -> Optional[str]:
    """Bounded text (newlines kept for previews/reasons) or None."""
    if type(value) is not str:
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
    if type(value) not in (int, float):
        return None
    number = float(value)
    if not math.isfinite(number) or not -MAX_TIME <= number <= MAX_TIME:
        return None
    return number


def clean_text(value: Any, high: int = MAX_TEXT) -> str:
    """Read surface text: containers/garbage read empty, never repr."""
    if type(value) is not str:
        return ""
    return value[:high].replace("\x00", "")


def clean_handle(value: Any) -> int:
    number = _exact_int(value)
    return number if number is not None and 0 <= number <= MAX_HANDLE else 0


def clean_optional_int(value: Any) -> Optional[int]:
    number = _exact_int(value)
    return number if number is not None and 0 <= number <= MAX_PID else None


def clean_bounds(value: Any) -> Optional[Tuple[int, int, int, int]]:
    if type(value) not in (list, tuple) or len(value) != 4:
        return None
    parts = [_exact_int(item) for item in value]
    if any(part is None or not -MAX_BOUND <= part <= MAX_BOUND
           for part in parts):
        return None
    return tuple(parts)  # type: ignore[return-value]


def clean_count(value: Any, *, supported: bool) -> int:
    if not supported:
        return 0
    number = _exact_int(value)
    return number if number is not None and 0 <= number <= MAX_COUNT else 0


def clean_summary(value: Any) -> Dict[str, Any]:
    judged = params_or_none(value) if type(value) is dict else None
    return judged if judged is not None else {}


def error_reason(value: Any) -> str:
    """Machine reason label or neutral fallback; never a repr/hook."""
    label = action_label_or_none(value, MAX_ACTION)
    return label if label else "automation_error"


def error_text(value: Any, fallback: str) -> str:
    """Bounded exact text, secret-redacted, else the fallback."""
    text = text_or_none(value)
    return redact_text(text) if text else fallback
