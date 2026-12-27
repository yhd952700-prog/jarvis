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
from datetime import timedelta
from typing import Any, Optional

from .duration_value import (
    MAX_DURATION_SECONDS,
    bounded_duration,
    clamped_duration,
)

__all__ = ["approval_timeout_or_raise", "dedupe_seen_at",
           "env_ttl_seconds", "judged_now_or_raise", "judged_ttl",
           "judged_ttl_timedelta", "ttl_or_raise"]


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
    return bounded_duration(value, low=0.0, high=high)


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
) -> float:
    """Env TTL seconds: finite clamps into [low, high], else default."""
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return float(default)
    return clamped_duration(raw, default=float(default), low=low, high=high)


def judged_ttl_timedelta(value: Any) -> Optional[timedelta]:
    """Judged TTL as timedelta: timedelta or numeric seconds.

    Zero is judged (expires now); negative/huge/garbage is None.
    Memory-kernel residual: numeric seconds crashed datetime+float,
    negative timedeltas were born expired, huge ones near-permanent,
    timedelta(0) silently read the tier default.
    """
    if isinstance(value, timedelta):
        value = value.total_seconds()
    judged = judged_ttl(value)
    return None if judged is None else timedelta(seconds=judged)


def approval_timeout_or_raise(value: Any) -> Optional[float]:
    """Workflow approval timeout: None/0 = no expiry (documented
    caller meaning), else judged positive TTL seconds or raise.

    Garbage never crashes int() and huge values never mint a
    near-permanent approval; the garbage value never rides.
    """
    if value is None or value == 0 and not isinstance(value, bool) \
            and isinstance(value, (int, float)):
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

    judged = epoch_or_none(value)
    if judged is None or judged > now:
        return float(now)
    return judged
