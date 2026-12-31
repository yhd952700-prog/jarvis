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

import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional, Tuple

from src.common.capability_value import finite_epoch_or_none, ttl_or_none
from src.common.policy_value import int_in_range_or_default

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
    if value is None or (type(value) is str and not value.strip()):
        return "permanent", None
    if type(value) is not str:
        return "invalid", None
    try:
        return "dated", date.fromisoformat(value.strip())
    except ValueError:
        return "invalid", None


def today_or_none(value: Any) -> Optional[date]:
    """A real date (datetime narrows to its date); garbage -> None.

    Exact types only (expiry-check-e): a date/datetime subclass
    hook must not forge the licence "today".
    """
    if type(value) is datetime:
        return value.date()
    return value if type(value) is date else None


def notice_days_or_default(value: Any, default: int = 30) -> int:
    """Expiry notice window days; garbage reads the default.

    Only a true int in [0, 3650] counts -- bool/float/string/NaN
    tampered rows must not crash the reader or widen the window.
    Exact int only; a garbage default reads 30, never rides out.
    """
    judged_default = default if type(default) is int \
        and 0 <= default <= 3650 else 30
    if type(value) is not int:
        return judged_default
    return value if 0 <= value <= 3650 else judged_default


def days_window_or_none(value: Any) -> Optional[int]:
    """Look-ahead window days in [0, 3650]; garbage -> None."""
    return int_in_range_or_default(value, 0, 3650, None)


def fresh_within(ready_at: Any, now: Any, ttl_seconds: float) -> bool:
    """True only for a judged past epoch inside the TTL window.

    Future timestamps are not fresh: a tampered ready_at years
    ahead would otherwise keep an approval alive indefinitely.
    """
    ready = epoch_or_none(ready_at)
    current = epoch_or_none(now)
    # The TTL itself is judged (expiry-check-e): an inf/garbage
    # window used to keep an ancient approval "fresh" forever.
    ttl = positive_ttl_or_none(ttl_seconds)
    if ready is None or current is None or ready <= 0 or ttl is None:
        return False
    return ready <= current and current - ready <= ttl


_NUMERIC_TEXT = re.compile(
    r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$")


def _number_or_none(value: Any) -> Optional[float]:
    """True number or decimal numeric text (existing wire contract).

    bool/container/NaN/inf/garbage text -> None. Numeric text is
    preserved where the upstream/session contract already sent
    it (desktop auto-login test pins ``"1700000000"``); it is
    still bounded by the caller's epoch/TTL judgement.
    """
    if type(value) is str:
        text = value.strip()
        if not _NUMERIC_TEXT.match(text):
            return None
        value = float(text)
    return finite_number_or_none(value)


def epoch_or_numeric_text_or_none(value: Any) -> Optional[float]:
    """Renderable epoch from a number or decimal numeric text."""
    return epoch_or_none(_number_or_none(value))


#: OAuth expires_in ceiling: ten years is already malformed
#: (mirrors model_hub oauth _expires_in_seconds judgement).
MAX_EXPIRES_IN_SECONDS = 10 * 365 * 86400.0


def expires_at_from_expires_in(value: Any, now: Any) -> Optional[float]:
    """Judged OAuth ``expires_in`` -> absolute expiry epoch or None.

    Only a finite number (or decimal numeric text, the
    existing upstream wire shape) in (0, 10y] counts --
    bool/garbage-string/
    container/NaN/inf/negative/huge upstream values used to mint
    ``Infinity``/eternal expiries in the vault, or (on float()
    failure) silently store no expiry at all, which the read face
    can treat as non-expiring. Garbage reads None; callers that
    saw an ``expires_in`` key must fail closed (see
    :func:`apply_expires_in`), never store it raw.
    """
    seconds = ttl_or_none(_number_or_none(value),
                          MAX_EXPIRES_IN_SECONDS)
    current = epoch_or_none(now)
    if seconds is None or current is None:
        return None
    return current + seconds


def apply_expires_in(token: dict, now: Any) -> None:
    """Stamp a judged ``expires_at`` onto an upstream token dict.

    Absent ``expires_in`` stays absent (non-expiring providers).
    Present-but-garbage fails closed: ``expires_at`` 0 (already
    expired, so the read face refreshes or invalidates) and the
    raw garbage ``expires_in`` is dropped so ``Infinity``/``NaN``
    never reaches vault JSON.
    """
    if token.get("expires_in") is None:
        return
    judged = expires_at_from_expires_in(token.get("expires_in"), now)
    if judged is None:
        token.pop("expires_in", None)
        token["expires_at"] = 0.0
    else:
        token["expires_at"] = judged


def remaining_seconds_or_none(
        expires_at: Any, now: Any) -> Optional[int]:
    """Seconds until a stored expiry, or None when unjudgeable.

    Garbage/string/bool/container/NaN/inf/huge stored rows used
    to crash the approvals list/summary (one bad row poisoned
    the table) or coerce into an effectively-eternal remaining
    count. None mirrors the approvals-center presentation;
    summary callers count a present-but-unjudgeable expiry as
    overdue, matching ``epoch_expired`` fail-closed semantics.
    """
    expires = epoch_or_none(expires_at)
    current = epoch_or_none(now)
    if expires is None or current is None:
        return None
    return max(0, int(expires - current))


#: Validity-window ceiling: ten years (mirrors the duration
#: authority ceiling); beyond it a window is malformed.
MAX_VALIDITY_SECONDS = 10 * 365 * 86400.0


def validity_timedelta_or_none(value: Any) -> Optional[timedelta]:
    """Judged validity window timedelta, or None for garbage.

    Only an exact ``timedelta`` within +/-10 years counts.
    Zero is judged (expires now -- the establish-trust face
    used to read it as permanent via a falsy check); bounded
    negative windows stay judged because stale-link tests pin
    that contract. Strings/containers/bool/huge timedeltas
    crashed ``utc_now() + valid_in`` or overflowed datetime.
    """
    if type(value) is not timedelta:
        return None
    seconds = value.total_seconds()
    if not -MAX_VALIDITY_SECONDS <= seconds <= MAX_VALIDITY_SECONDS:
        return None
    return value


def expiry_moment_or_none(value: Any) -> Optional[datetime]:
    """Stored expiry moment as naive UTC, or None for garbage.

    Only an exact ``datetime`` counts; tampered string/container/
    numeric ``expires_at``/``valid_until`` rows crashed the
    ``is_active``/``is_expired`` readers. Callers read None
    (with a present value) as expired/inactive, fail-closed.
    """
    if type(value) is not datetime:
        return None
    if value.tzinfo is not None:
        try:
            return value.astimezone(timezone.utc).replace(
                tzinfo=None)
        except Exception:  # broken tzinfo hooks too (a27)
            return None  # extreme stamp, UTC out of range (a26)
    return value


def expires_at_within_or_none(
        value: Any, now: Any, max_ahead_seconds: Any) -> Optional[float]:
    """Stored expiry epoch no further than ``max_ahead`` ahead.

    Numeric text keeps the existing wire contract (bounded);
    bool/container/NaN/inf/garbage and far-future epochs
    (``1e30``, ``"99999999999"``, +20y token rows) read None --
    a stored expiry beyond the caller's window is malformed,
    never a never-expiring token/approval. Past epochs stay
    judged so callers keep their expired semantics.
    """
    judged = epoch_or_numeric_text_or_none(value)
    current = epoch_or_none(now)
    ahead = finite_number_or_none(max_ahead_seconds)
    if judged is None or current is None or ahead is None or ahead <= 0:
        return None
    return judged if judged <= current + ahead else None


def iso_expiry_or_none(
        value: Any, max_ahead_seconds: Any, *,
        now: Optional[datetime] = None,
        require_tz: bool = True) -> Optional[datetime]:
    """Stored ISO expiry moment (aware UTC), or None for garbage.

    Expiry-check-e: create faces cap their TTL (invite 90d,
    activation 30d, temporary permission / host lease 10y), but
    the stored-row read faces accepted a year-2126 stamp as a
    live, effectively never-expiring grant, and an evil str
    subclass ``__str__``/``strip`` hook forged the stamp. Only
    an exact bounded str counts, parsing delegates to the
    ``iso_time`` authority, and a moment further than
    ``max_ahead_seconds`` ahead of ``now`` is malformed, never
    permanent. Past moments stay judged so callers keep their
    expired semantics; naive stamps read UTC only when the
    caller does not require a timezone.
    """
    if type(value) is not str or not value.strip() \
            or len(value) > 64:
        return None
    ahead = finite_number_or_none(max_ahead_seconds)
    if ahead is None or ahead <= 0:
        return None
    current = now if type(now) is datetime else datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    from src.common.iso_time import parse_iso_datetime
    try:
        parsed = parse_iso_datetime(value.strip())
    except (ValueError, TypeError, OverflowError):
        return None
    if type(parsed) is not datetime:
        return None
    if parsed.tzinfo is None:
        if require_tz is not False:
            return None
        parsed = parsed.replace(tzinfo=timezone.utc)
    try:
        parsed = parsed.astimezone(timezone.utc)
        current = current.astimezone(timezone.utc)
    except OverflowError:
        return None  # extreme stamp/clock, UTC out of range (a26)
    if (parsed - current).total_seconds() > ahead:
        return None
    return parsed
