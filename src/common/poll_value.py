"""Poll judgement (poll-check).

Residual polling surfaces took caller/stored values straight into
timers and reports: an adaptive-poll NaN delay read 0 (busy loop),
inf/huge delays never woke, a DPI poll_ms container/NaN crashed the
watcher, an RSS subscription stored ``enabled="false"`` still
polled, garbage ``now`` silently polled everything or nothing, and
poll report counts / finetune poll results rode containers and
secrets into the frontend and the job store. This module is the
single authority: delays and counts are true finite numbers within
bounds, flags are only true ``True``, and poll results are
whitelist-cleaned. Garbage reads the caller's safe default or a
neutral refusal, never a fabricated success.
"""
from __future__ import annotations

import time
from typing import Any, Iterable, Optional
from src.common.policy_value import finite_number_or_none as _finite_number_or_none
from src.common.policy_value import true_bool as _true_bool
poll_enabled = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)
_number = _finite_number_or_none  # sole authority: policy_value.finite_number_or_none (ci-other-cluster-a20)

__all__ = [
    "clean_poll_report", "clean_poll_result", "judged_poll_delay_ms",
    "judged_poll_ms", "poll_count", "poll_enabled", "poll_job_id",
    "poll_now_or_raise",
]

MAX_POLL_DELAY_MS = 3_600_000.0
DEFAULT_POLL_DELAY_MS = 30_000.0
MAX_POLL_COUNT = 1_000_000
_POLL_STATUSES = frozenset({
    "submitted", "running", "succeeded", "failed", "unknown",
    "cancelled", "canceled", "pending", "queued",
})




def judged_poll_delay_ms(value: Any) -> float:
    """Adaptive-poll delay: finite values clamp to [0, 1h] (upstream
    semantics), garbage reads the 30s idle default -- never 0, so a
    malformed delay cannot busy-loop the watchdog."""
    number = _number(value)
    if number is None:
        return DEFAULT_POLL_DELAY_MS
    return min(max(number, 0.0), MAX_POLL_DELAY_MS)


def judged_poll_ms(value: Any, default: int = 500, *,
                   low: int = 100, high: int = 60_000) -> int:
    """Fixed poll period ms: valid numbers clamp, garbage default."""
    from src.common.interval_value import interval_ms_or_default

    return interval_ms_or_default(value, default, low=low, high=high)


def poll_now_or_raise(value: Any) -> float:
    """Poll clock: None reads wall time; a supplied value must be a
    true finite non-negative epoch, else neutral ValueError (a NaN
    clock silently polls nothing, inf polls everything)."""
    if value is None:
        return time.time()
    number = _number(value)
    if number is None or number < 0:
        raise ValueError("poll clock must be a finite epoch")
    return number


def poll_count(value: Any) -> int:
    """Report count: true int only, bounded [0, cap]; garbage 0."""
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, 0, MAX_POLL_COUNT)




def clean_poll_report(out: Any, keys: Iterable[str]) -> Optional[dict]:
    """Whitelist-clean a poll sub-report's counts; a non-dict
    report reads None so the caller counts an error instead of
    fabricating zeros-as-success."""
    if type(out) is not dict:
        return None
    # Bounded scan (ci-check-cluster-a28): an unbounded/infinite
    # keys iterable hung, an evil __iter__ or unhashable key
    # crashed out of the garbage-None contract, and a bare
    # string cleaned per character. Scan at most 1000 exact
    # string keys; a bare string is one key.
    from itertools import islice

    if type(keys) is str:
        keys = [keys]
    try:
        return {key: poll_count(out.get(key))
                for key in islice(keys, 1000)
                if type(key) is str}
    except Exception:
        return None


def poll_job_id(value: Any) -> Optional[str]:
    """Poll job id: bounded label text, else None."""
    if type(value) is not str or not value or len(value) > 256:
        return None
    if value != value.strip() or any(
            ch.isspace() or ord(ch) < 32 for ch in value):
        return None
    return value


def clean_poll_result(result: Any, job_id: Any) -> Optional[dict]:
    """Whitelist-clean a finetune poll result; non-dict reads None.
    Unknown/garbage status reads ``unknown`` (never success), a
    garbage output model reads None, extra fields never ride."""
    if type(result) is not dict:
        return None
    status = result.get("status")
    if type(status) is not str or status not in _POLL_STATUSES:
        status = "unknown"
    model = result.get("output_model")
    if type(model) is not str or not model or len(model) > 256 \
            or any(ord(ch) < 32 for ch in model):
        model = None
    return {"job_id": poll_job_id(job_id), "status": status,
            "output_model": model}
