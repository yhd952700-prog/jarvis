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

import math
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
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    moment = float(value)
    if not math.isfinite(moment):
        return None
    if not MIN_EPOCH_SECONDS <= moment <= MAX_EPOCH_SECONDS:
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
    "cron_expr_or_none",
    "epoch_or_none",
    "flag_or_none",
    "timezone_name_or_none",
]
