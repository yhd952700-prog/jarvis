"""Deadline judgement sole authority (deadline-check 2026-12-27).

Residual deadline surfaces took caller/stored values straight into
deadline arithmetic: workflow agent ``int(timeout_seconds)`` crashed
on NaN/inf and built an astronomical deadline from 1e308, gateway
``max(0.0, timeout)`` crashed on str/container and read inf as
wait-forever, RSS/IPC ``monotonic() + timeout`` likewise, and the
GDPR data-subject request crashed on container ``submitted_at``
while keeping container/``"false"``/inf ``deadline`` values that
never read overdue.  Shape only, delegated to timestamp_value /
clock_value: a usable wait is a true finite number in range,
anything else reads the caller's safe default; an epoch deadline
is a true finite positive epoch or None.
"""
from __future__ import annotations

import time
import unicodedata
from typing import Any, Callable, Optional

from .clock_value import monotonic_reading, wall_reading
from .timestamp_value import judged_epoch, judged_finite_number

__all__ = [
    "computed_deadline_or_none",
    "deadline_error_parts",
    "deadline_flag",
    "derived_epoch_deadline",
    "epoch_deadline_or_none",
    "epoch_us_or_none",
    "judged_deadline_method",
    "judged_deadline_params",
    "deadline_status_is_open",
    "judged_deadline_space",
    "monotonic_deadline",
    "upcoming_deadline_row",
    "wait_seconds_or_default",
    "wall_deadline",
]

#: No single deadline wait in Jarvis legitimately exceeds a day.
MAX_WAIT_SECONDS = 86400.0


def wait_seconds_or_default(
    value: Any,
    default: float,
    *,
    low: float = 0.0,
    high: float = MAX_WAIT_SECONDS,
) -> float:
    """Judged wait seconds in ``[low, high]``, else safe default."""
    judged_low = judged_finite_number(low)
    judged_high = judged_finite_number(high)
    # Bounds themselves are judged shapes: a negative bound minted
    # a past deadline, an over-day bound a wait-forever one
    # (deadline-check-d).  Garbage bounds read the safe window.
    low = 0.0 if judged_low is None else judged_low
    high = MAX_WAIT_SECONDS if judged_high is None else judged_high
    if low < 0 or high > MAX_WAIT_SECONDS or low > high:
        low, high = 0.0, MAX_WAIT_SECONDS
    number = judged_finite_number(value)
    if number is not None and low <= number <= high:
        return number
    fallback = judged_finite_number(default)
    if fallback is not None and low <= fallback <= high:
        return fallback
    return min(max(10.0, low), high)


def monotonic_deadline(
    value: Any,
    default: float,
    *,
    low: float = 0.0,
    high: float = MAX_WAIT_SECONDS,
    clock: Callable[[], float] = time.monotonic,
) -> float:
    """Bounded monotonic deadline; garbage wait/clock never hangs."""
    return monotonic_reading(clock) + wait_seconds_or_default(
        value, default, low=low, high=high)


def wall_deadline(
    value: Any,
    default: float,
    *,
    low: float = 0.0,
    high: float = MAX_WAIT_SECONDS,
    clock: Callable[[], float] = time.time,
) -> float:
    """Bounded wall-clock deadline; garbage wait/clock never hangs."""
    return wall_reading(clock) + wait_seconds_or_default(
        value, default, low=low, high=high)


def epoch_deadline_or_none(value: Any) -> Optional[float]:
    """True finite positive epoch deadline, else None (unset)."""
    return judged_epoch(value, minimum=0.0) if (
        judged_finite_number(value) or 0) > 0 else None


def derived_epoch_deadline(start: Any, window_seconds: Any) -> Optional[float]:
    """``start + window`` only when both are judged shapes."""
    epoch = epoch_deadline_or_none(start)
    window = judged_finite_number(window_seconds)
    # A century window is a never-overdue fabrication, not a
    # deadline (deadline-check-d); ten years already exceeds
    # every compliance window Jarvis derives.
    if epoch is None or window is None or window <= 0 \
            or window > 3660 * 86400:
        return None
    return judged_epoch(epoch + window, minimum=0.0)


# --- deadline-check-b: residual deadline verdict/contract shapes ---
# Envelope/method/params/error judgement delegates to failure_value
# (the contract-shape sole authority); no second copy here.

def judged_deadline_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_deadline_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_deadline_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def deadline_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import (
        failure_error_parts, failure_text_or_empty)
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        # Fallback is a judged shape too: container/shadow/
        # unbounded fallback rode verbatim (deadline-check-d).
        parts["message"] = failure_text_or_empty(fallback, 2000) \
            or "deadline refused"
    return parts


def deadline_flag(value: Any) -> bool:
    """Only a real True is true; "false"/1/containers never pass."""
    return value is True


def computed_deadline_or_none(value: Any) -> Optional[float]:
    """Computed breach deadline: true finite number only.

    The TS core encodes non-finite results as "nan"/"inf" strings;
    storing those would mint a deadline that never reads overdue
    (or never reads inside), so garbage/non-finite reads None and
    the caller fails closed instead of fabricating a deadline.
    Negative/astronomical finite values are the same fabrication
    (deadline-check-d): only a real positive epoch passes.
    """
    return epoch_deadline_or_none(value)


#: datetime-representable epoch microseconds (year 1 .. 9999).
_MIN_EPOCH_US = -62135596800000000
_MAX_EPOCH_US = 253402300799999999


def epoch_us_or_none(value: Any) -> Optional[int]:
    """True int epoch microseconds in datetime range, else None.

    Bool/string/float/container/tampered-astronomical verdict
    values read None; the caller fails closed, never int()-crashes
    or truncates a float into a fake deadline.
    """
    if type(value) is not int:
        return None
    return value if _MIN_EPOCH_US <= value <= _MAX_EPOCH_US else None


def deadline_status_is_open(value: Any) -> bool:
    """Open gap status, shadow spellings folded to one identity.

    ``" OPEN "``/fullwidth stored rows vanished from deadline
    rows and open-gap counts, so the deadline was simply missed
    (deadline-check-d).  Folding delegates to enum_value; only
    the canonical word passes, invisible-glyph spellings refuse.
    """
    from src.common.enum_value import canonical_enum_folded_or_none

    if type(value) is not str or len(value) > 128:
        return False
    folded = unicodedata.normalize("NFKC", value)
    return canonical_enum_folded_or_none(folded, ("open",)) == "open"


def upcoming_deadline_row(gap: Any) -> Optional[dict]:
    """Judged upcoming-deadline presentation row, else None.

    A tampered gap row (non-object, container description/severity,
    NaN/inf/astronomical target_date) never crashes the dashboard,
    rides repr to the frontend, or sorts as a fake deadline.
    """
    from src.common.failure_value import failure_text_or_empty

    # Stored fields only (vars): duck/tampered rows judge by their
    # field shapes, descriptor/property hooks never run.
    try:
        fields = vars(gap)
    except TypeError:
        return None
    if type(fields) is not dict or not deadline_status_is_open(
            fields.get("status")):
        return None
    target = epoch_deadline_or_none(fields.get("target_date"))
    gap_id = failure_text_or_empty(fields.get("gap_id"), 128)
    if target is None or not gap_id:
        return None
    return {
        "gap_id": gap_id,
        "description": failure_text_or_empty(
            fields.get("description"), 10000)[:50],
        "target_date": target,
        "severity": failure_text_or_empty(
            fields.get("severity"), 128),
    }
