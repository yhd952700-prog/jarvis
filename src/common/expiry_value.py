"""Expiry residual shape judgement (expiry-check 20261226).

Expiry *judgement* stays with ``src.common.expiry`` (TS core);
this module only judges shapes at residual boundaries the sweeps
did not reach -- license expiry dates, approval timestamps,
election/fence TTLs, toast clocks -- where garbage was coerced
into never-expire (falsy license expiry read permanent, inf
approval/election/fence expiry, NaN toast expiry in neither
bucket) or crashed the reader. Finite-number judgement delegates
to ``capability_value``; no second numeric authority.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional, Tuple

from src.common.capability_value import finite_epoch_or_none, ttl_or_none

#: Lease/TTL ceiling: a year is already malformed for a lease.
MAX_TTL_SECONDS = 365 * 86400.0
MAX_DURATION_MS = MAX_TTL_SECONDS * 1000.0


def finite_number_or_none(value: Any) -> Optional[float]:
    """Finite int/float only; bool/string/container/NaN/inf -> None."""
    return finite_epoch_or_none(value)


def positive_ttl_or_none(value: Any) -> Optional[float]:
    """Lease TTL seconds in (0, 1y]; garbage -> None (refuse)."""
    return ttl_or_none(value, MAX_TTL_SECONDS)


def positive_duration_ms_or_none(value: Any) -> Optional[float]:
    """Duration milliseconds in (0, 1y]; garbage -> None."""
    return ttl_or_none(value, MAX_DURATION_MS)


def epoch_or_none(value: Any) -> Optional[float]:
    """Stored epoch seconds; only a finite, renderable number counts.

    Bounded to the datetime-renderable range so a huge finite
    value cannot crash ``fromtimestamp`` rendering downstream.
    """
    number = finite_epoch_or_none(value)
    if number is None or not -62135596800.0 <= number <= 253402300799.0:
        return None
    return number


def license_expiry(value: Any) -> Tuple[str, Optional[date]]:
    """(kind, date): permanent only for None/empty, else a real date.

    Other falsy shapes (0/False/[]/{}) are malformed, never a
    permanent licence; non-string shapes never str()-coerce.
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        return "permanent", None
    if not isinstance(value, str):
        return "invalid", None
    try:
        return "dated", date.fromisoformat(value.strip())
    except ValueError:
        return "invalid", None


def today_or_none(value: Any) -> Optional[date]:
    """A real date (datetime narrows to its date); garbage -> None."""
    if isinstance(value, datetime):
        return value.date()
    return value if isinstance(value, date) else None


def notice_days_or_default(value: Any, default: int = 30) -> int:
    """Expiry notice window days; garbage reads the default.

    Only a true int in [0, 3650] counts -- bool/float/string/NaN
    tampered rows must not crash the reader or widen the window.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return value if 0 <= value <= 3650 else default


def days_window_or_none(value: Any) -> Optional[int]:
    """Look-ahead window days in [0, 3650]; garbage -> None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 3650 else None


def fresh_within(ready_at: Any, now: Any, ttl_seconds: float) -> bool:
    """True only for a judged past epoch inside the TTL window.

    Future timestamps are not fresh: a tampered ready_at years
    ahead would otherwise keep an approval alive indefinitely.
    """
    ready = epoch_or_none(ready_at)
    current = epoch_or_none(now)
    if ready is None or current is None or ready <= 0:
        return False
    return ready <= current and current - ready <= ttl_seconds
