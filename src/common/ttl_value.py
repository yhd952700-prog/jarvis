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
from typing import Any, Optional

from .duration_value import (
    MAX_DURATION_SECONDS,
    bounded_duration,
    clamped_duration,
)

__all__ = ["env_ttl_seconds", "judged_ttl", "ttl_or_raise"]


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
