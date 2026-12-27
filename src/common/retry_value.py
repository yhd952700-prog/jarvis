"""Retry-count judgement (retry-check 20261227).

Task retry fields arrive from decomposer snapshots, pinned-spec rebuilds
and stock rows. Garbage used to ride through untouched: ``"false"`` /
containers / NaN stored as ``max_retries`` (the retry loop then compares
against them), ``int(spec or 3)`` crashed the whole rebuild on a
container, and ``10**9`` meant an effectively unbounded retry loop.
This module is the single authority: only a true int counts, clamped to
the same band the provider/adapter retry paths already use.
"""
from __future__ import annotations

__all__ = ["max_retries_or_default", "count_or_zero", "timeout_or_default"]

MAX_RETRIES_CAP = 10
COUNT_CAP = 10000
TIMEOUT_CAP = 86400


def _true_int(value) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def max_retries_or_default(value, default: int = 3) -> int:
    """True int clamped to [0, 10]; garbage reads the default.

    Explicit 0 (no retry) is kept -- it is a real choice, not garbage.
    """
    n = _true_int(value)
    if n is None:
        return default
    return max(0, min(MAX_RETRIES_CAP, n))


def count_or_zero(value) -> int:
    """Attempt/retry counters: true int clamped to [0, 10000], else 0."""
    n = _true_int(value)
    if n is None or n < 0:
        return 0
    return min(COUNT_CAP, n)


def timeout_or_default(value, default: int = 300) -> int:
    """Per-task timeout seconds: true int clamped to [1, 86400]."""
    n = _true_int(value)
    if n is None:
        return default
    return max(1, min(TIMEOUT_CAP, n))
