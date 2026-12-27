"""Cron / routine timing shape judgement (cron-check 2026-12-26).

croniter remains the sole authority for cron expression validity,
matching and next-fire computation (see ``src/tasks/routines.py``).
This module only judges the *shape* around it, the surfaces that
previously had no judgement at all:

* expression length -- the gateway create model caps ``schedule``
  at 100 chars, but update/import/store paths accepted unbounded
  expressions (a 4000-char list expression was stored and re-parsed
  on every tick) and error messages echoed the whole field back;
* stored epoch moments -- ``next_run_at='garbage'`` crashed the
  whole ``run_due`` tick (one bad row starved every routine),
  ``inf`` never fired and never surfaced, garbage occurrence /
  ``after`` values crashed ``fire_scheduled_routine`` /
  ``next_routine_fire`` instead of failing closed;
* stored flags -- ``enabled='false'`` / ``auto_run='false'`` read
  back through ``bool()`` as True, so a stored "off" routine ran;
* timezone names -- unbounded, untrimmed, non-string values reached
  ``ZoneInfo`` and error text verbatim.

Canonical stored shape only (same口径 as ``tray_value``): flags are
real bools or int 0/1, epochs are finite int/float seconds in a
sane range, names are bounded single tokens. Anything else reads
as invalid/unknown -- never coerced, never truncated into validity.
"""
from __future__ import annotations

from typing import Any, Optional

#: Gateway create contract (RoutineCreateRequest.schedule).
MAX_CRON_EXPR_CHARS = 100
MAX_TIMEZONE_CHARS = 100
#: 1970-01-01 .. 2100-01-01 UTC. Leap-day routines reach ~4 years
#: out; anything beyond is malformed by construction, and
#: ``datetime.fromtimestamp`` on inf/huge values crashes the tick.
MIN_EPOCH_SECONDS = 0.0
MAX_EPOCH_SECONDS = 4102444800.0


def cron_expr_or_none(value: Any) -> Optional[str]:
    """Bounded cron expression text, or None.

    Shape only: 5-field/validity judgement stays with croniter in
    ``CronSchedule``. Whitespace is collapsed to the canonical
    single-space form that gets stored.
    """
    if not isinstance(value, str):
        return None
    expr = " ".join(value.split())
    if not expr or len(expr) > MAX_CRON_EXPR_CHARS:
        return None
    return expr


def epoch_or_none(value: Any) -> Optional[float]:
    """Stored epoch seconds, or None when missing/invalid.

    Bool is never a moment; numeric strings are not the canonical
    stored shape (REAL column) and read invalid, so a garbage row
    is skipped and surfaced instead of crashing or firing.
    """
    from .timestamp_value import judged_epoch

    moment = judged_epoch(
        value, minimum=MIN_EPOCH_SECONDS, maximum=MAX_EPOCH_SECONDS)
    if moment is None:
        return None
    return moment


def flag_or_none(value: Any) -> Optional[bool]:
    """Canonical stored flag: real bool or int 0/1, else None.

    ``"false"``/``2``/``1.0`` are not canonical; callers fail
    closed (enabled/auto_run read False) instead of ``bool()``
    turning a stored "off" into on.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    return None


def timezone_name_or_none(value: Any) -> Optional[str]:
    """Bounded IANA timezone name (trimmed), or None.

    Existence judgement stays with ``ZoneInfo`` in
    ``resolve_timezone``; this only bounds the shape so garbage
    never reaches it or error text verbatim.
    """
    if not isinstance(value, str):
        return None
    name = value.strip()
    if not name or len(name) > MAX_TIMEZONE_CHARS:
        return None
    if any(char.isspace() or ord(char) < 32 for char in name):
        return None
    return name


__all__ = [
    "MAX_CRON_EXPR_CHARS",
    "MAX_EPOCH_SECONDS",
    "MAX_TIMEZONE_CHARS",
    "MIN_EPOCH_SECONDS",
    "MAX_EPOCH_MS",
    "cron_error_parts",
    "cron_expr_or_none",
    "cron_verdict_text",
    "judged_cron_method",
    "judged_cron_params",
    "judged_cron_space",
    "judged_epoch_ms",
    "epoch_or_none",
    "flag_or_none",
    "timezone_name_or_none",
]


# --- cron-check-b 2026-12-27: dual-engine contract shapes ---
# Judged in this sole authority, delegating failure_value;
# no second copy. Garbage never rides IPC / errors / verdicts.

MAX_EPOCH_MS = int(MAX_EPOCH_SECONDS * 1000)


def judged_cron_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_cron_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_cron_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def cron_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "routines schedule core refused"
    return parts


def cron_verdict_text(verdict: Any, key: str) -> str:
    from src.common.failure_value import failure_verdict_text
    return failure_verdict_text(verdict, key)


def judged_epoch_ms(value: Any) -> Optional[int]:
    """Bounded epoch milliseconds: real int (or integral finite
    float) in 1970..2100; bool/str/container/inf read None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, float):
        if not value.is_integer():
            return None
        value = int(value)
    if not isinstance(value, int):
        return None
    return value if 0 <= value <= MAX_EPOCH_MS else None
