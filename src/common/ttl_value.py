"""TTL shape judgement sole authority (ttl-check 2026-12-27).

Probes before fix: prompt-cache garbage TTL (NaN/inf/negative/
bool/container) silently became ``expires_at=0`` = never expire,
numeric-string TTL crashed; performance disk/redis ``ttl=0``
became permanent while memory expired it, negative/huge TTL was
accepted and container TTL rode into the error repr; storage
in-memory ``get`` returned expired wrapper dicts; env TTL let
one-time proof tokens live ~forever and crashed recovery
handoff ``timedelta``; activation-code env ``inf`` crashed.

Shape only, delegated to duration_value (TS core): a usable TTL
is a finite duration within bounds (bool/container/NaN/inf are
never a TTL; numeric strings keep the duration setter contract).
Zero is a judged TTL; callers keep their documented meaning
(prompt-cache "no expiry" vs cache/storage immediate expiry).
Garbage never becomes permanent either way.
Env TTL clamps finite values into the caller's window and falls
back to the caller's default on garbage, so configuration can
neither mint permanent tokens nor crash expiry arithmetic.
"""
from __future__ import annotations

import os
import re
from datetime import timedelta
from typing import Any, Optional

from src.common.policy_value import has_surrogate as _has_surrogate
from .duration_value import (
    MAX_DURATION_SECONDS,
    bounded_duration,
    clamped_duration,
    judged_duration_default,
    judged_duration_window,
)

__all__ = ["approval_timeout_or_raise", "clamped_ttl",
           "dedupe_seen_at", "env_ttl_seconds",
           "judged_now_or_raise", "judged_ttl",
           "judged_ttl_timedelta", "ttl_or_default",
           "ttl_or_raise"]

# ttl-check-d: only canonical decimal text is a TTL spelling.
# Fullwidth/Arabic digits, underscores, signs, leading zeros and
# exponent spellings were second spellings float() silently
# accepted; exact types only, so subclass hooks never forge one.
_CANONICAL_TTL_TEXT = re.compile(r"^(0|[1-9]\d*)(\.\d+)?$")


def _ttl_shape_ok(value: Any) -> bool:
    """Exact type + canonical text only (ttl-check-d/e)."""
    if type(value) is str:
        return len(value) <= 32 and bool(
            _CANONICAL_TTL_TEXT.match(value))
    return type(value) in (int, float)


def _judged_window(low: Any, high: Any) -> tuple:
    # duration-check 2026-12-28: window/default judgement is
    # duration_value's sole authority; local copy deleted.
    # TTL floor stays 0 (a negative TTL window is garbage).
    return judged_duration_window(low, high, floor=0.0)


def _judged_default(default: Any, low: float, high: float) -> float:
    return judged_duration_default(default, low, high)


def judged_ttl(
    value: Any,
    *,
    allow_zero: bool = False,
    high: float = MAX_DURATION_SECONDS,
) -> Optional[float]:
    """Finite TTL seconds or None (garbage/negative/over-ceiling).

    Zero is judged (callers own its meaning); garbage is None.
    ``allow_zero`` is accepted for call-site readability.
    """
    if not _ttl_shape_ok(value):
        return None
    judged = bounded_duration(value, low=0.0, high=high)
    if judged is None:
        return None
    return 0.0 if judged == 0 else judged


def clamped_ttl(
    value: Any,
    *,
    default: float,
    low: float = 0.0,
    high: float = MAX_DURATION_SECONDS,
) -> float:
    """Finite TTL clamps into [low, high]; garbage reads default.

    ttl-check-e: TTL faces that went straight to duration_value
    (confirm/avatar/host/context/rate) accepted shadow-digit
    spellings and evil subclass hooks float() silently converts;
    the shape gate is the TTL authority's, clamp semantics stay
    duration's. Window/default judged like env_ttl_seconds.
    """
    judged_low, judged_high = _judged_window(low, high)
    judged_default = _judged_default(
        default, judged_low, judged_high)
    if not _ttl_shape_ok(value):
        return judged_default
    return clamped_duration(
        value, default=judged_default,
        low=judged_low, high=judged_high)


def ttl_or_default(
    value: Any,
    default: float,
    *,
    low: float = 0.0,
    high: float = MAX_DURATION_SECONDS,
) -> float:
    """Judged TTL inside [low, high], else the judged default.

    ttl-check-e: stored dedupe TTL shadow spellings shrank the
    anti-replay window via duration_or_default's float() probe.
    """
    judged_low, judged_high = _judged_window(low, high)
    judged_default = _judged_default(
        default, judged_low, judged_high)
    if not _ttl_shape_ok(value):
        return judged_default
    judged = bounded_duration(
        value, low=judged_low, high=judged_high)
    return judged_default if judged is None else (
        0.0 if judged == 0 else judged)


def ttl_or_raise(
    value: Any,
    name: str = "ttl",
    *,
    allow_zero: bool = False,
    high: float = MAX_DURATION_SECONDS,
) -> float:
    """Judged TTL or ValueError; the garbage value never rides."""
    judged = judged_ttl(value, allow_zero=allow_zero, high=high)
    if judged is None:
        raise ValueError(f"{name} must be finite TTL seconds")
    return judged


def env_ttl_seconds(
    name: str,
    default: float,
    *,
    low: float = 0.0,
    high: float = MAX_DURATION_SECONDS,
    warn_logger=None,
) -> float:
    """Env TTL seconds: finite clamps into [low, high], else default.

    ttl-check-d: the window and default are judged too -- a
    garbage/inf/negative/huge default used to ride out as a
    permanent or crashing TTL, and shadow-digit env spellings
    were accepted. Garbage window reads the shipped bounds,
    garbage default reads ``low`` (shortest, fail closed), a
    finite default clamps into the window.
    """
    judged_low, judged_high = _judged_window(low, high)
    judged_default = _judged_default(
        default, judged_low, judged_high)
    if type(name) is not str or _has_surrogate(name):
        return judged_default
    raw = (os.environ.get(name) or "").strip()
    if raw.startswith("-") and _CANONICAL_TTL_TEXT.match(raw[1:]):
        # A finite negative TTL clamps to the floor (already
        # expired), never back to the default lifetime (ci39
        # recovery handoff: -60 resurrected a 600s plaintext).
        return judged_low
    if not raw or len(raw) > 32 \
            or not _CANONICAL_TTL_TEXT.match(raw):
        if raw and warn_logger is not None:
            # backend-five22: auth TTL garbage warned once via
            # warn_logger instead of silently reading default.
            try:
                warn_logger.warning(
                    "%s is not a number -- using %s",
                    name, judged_default)
            except Exception:
                pass
        return judged_default
    return clamped_duration(
        raw, default=judged_default, low=judged_low, high=judged_high)


def judged_ttl_timedelta(value: Any) -> Optional[timedelta]:
    """Judged TTL as timedelta: timedelta or numeric seconds.

    Zero is judged (expires now); negative/huge/garbage is None.
    Memory-kernel residual: numeric seconds crashed datetime+float,
    negative timedeltas were born expired, huge ones near-permanent,
    timedelta(0) silently read the tier default.
    """
    if type(value) is timedelta:
        value = value.total_seconds()
    elif isinstance(value, timedelta):
        return None  # subclass total_seconds hooks forge TTLs
    judged = judged_ttl(value)
    return None if judged is None else timedelta(seconds=judged)


def approval_timeout_or_raise(value: Any) -> Optional[float]:
    """Workflow approval timeout: None/0 = no expiry (documented
    caller meaning), else judged positive TTL seconds or raise.

    Garbage never crashes int() and huge values never mint a
    near-permanent approval; the garbage value never rides.
    """
    if value is None or type(value) in (int, float) and value == 0:
        return None
    judged = judged_ttl(value)
    if judged is None or judged <= 0:
        raise ValueError("timeout_seconds must be finite TTL seconds")
    return judged


def judged_now_or_raise(value: Any, name: str = "now") -> float:
    """Judged epoch ``now`` or ValueError; garbage never rides.

    Dedupe claim/commit clocks: NaN/inf/container ``now`` used to
    be stored as ``seen_at`` and block replay forever (or crash
    float()); a huge finite now minted the same eternal row.
    """
    from .expiry_value import epoch_or_none

    judged = epoch_or_none(value)
    if judged is None or judged <= 0:
        raise ValueError(f"{name} must be a finite epoch")
    return judged


def dedupe_seen_at(value: Any, now: float) -> float:
    """Stored dedupe ``seen_at`` bounded to ``now``.

    Corrupt (bool/string/container/NaN/inf) or future/huge rows
    keep the anti-replay block, but only for one TTL from ``now``:
    callers normalize the row to this value on prune/writeback,
    so a tampered row can neither pin forever nor crash sorting.
    A judged past epoch is returned unchanged.
    """
    from .expiry_value import epoch_or_none

    judged_now = epoch_or_none(now)
    if judged_now is None or judged_now <= 0:
        # No judged clock: never pin a tampered row, never crash
        # sorting; callers judge ``now`` (judged_now_or_raise).
        return 0.0
    judged = epoch_or_none(value)
    if judged is None or judged > judged_now:
        return float(judged_now)
    return 0.0 if judged == 0 else judged
