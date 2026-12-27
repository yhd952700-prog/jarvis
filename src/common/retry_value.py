"""Retry-shape judgement (retry-check 20261227,续批 b).

Task retry fields arrive from decomposer snapshots, pinned-spec rebuilds
and stock rows. Garbage used to ride through untouched: ``"false"`` /
containers / NaN stored as ``max_retries`` (the retry loop then compares
against them), ``int(spec or 3)`` crashed the whole rebuild on a
container, and ``10**9`` meant an effectively unbounded retry loop.
This module is the single authority: only a true int counts, clamped to
the same band the provider/adapter retry paths already use.

续批 c: retry-scope/pinned-snapshot id lists and orchestration
attempt rows. 续批 b residual surfaces: ``retryable`` flags read via ``bool()``
(``"false"`` meant retry forever), ops-lock retry-after ``int()``
crashing on garbage / negative / astronomical, tray retry delay
tampered straight into ``SetTimer``, document read attempts tampered
into ``range()``, chat retry-notice container repr riding into state
and logs, and login-throttle retry-after crashing on stock garbage
timestamps. All fail-closed and bounded here; the flag judgement
delegates to ``restart_value.judged_flag`` (only a real True).
"""
from __future__ import annotations

import math
import re

from .restart_value import judged_flag

__all__ = [
    "max_retries_or_default", "count_or_zero", "timeout_or_default",
    "retryable_flag", "retry_after_seconds_or_default",
    "delay_ms_or_default", "read_attempts_or_default",
    "notice_text_or_none", "judged_text_or_default",
    "error_code_or_default", "id_list_clean", "attempt_rows_clean",
]

MAX_RETRIES_CAP = 10
COUNT_CAP = 10000
TIMEOUT_CAP = 86400
RETRY_AFTER_CAP = 3600
READ_ATTEMPTS_CAP = 10
NOTICE_CAP = 512
_CODE_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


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


def retryable_flag(value) -> bool:
    """Only a real True is retryable; "false"/1/containers are not."""
    return judged_flag(value)


def retry_after_seconds_or_default(value, default: int = 60) -> int:
    """Retry-after seconds: finite true number clamped [1, 3600].

    Garbage (container/None/NaN/inf/str/bool) reads the judged default
    instead of crashing ``int()`` or advertising a negative wait.
    """
    fallback = _true_int(default)
    fallback = 60 if fallback is None else max(1, min(RETRY_AFTER_CAP, fallback))
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return fallback
    seconds = float(value)
    if not math.isfinite(seconds):
        return fallback
    return max(1, min(RETRY_AFTER_CAP, int(seconds)))


def delay_ms_or_default(value, default: int = 1000, cap: int = 30000) -> int:
    """Retry delay ms for timers: true int clamped [1, cap], else default."""
    cap_n = _true_int(cap)
    cap_n = 30000 if cap_n is None or cap_n < 1 else cap_n
    fallback = _true_int(default)
    fallback = 1000 if fallback is None else max(1, min(cap_n, fallback))
    n = _true_int(value)
    if n is None:
        return fallback
    return max(1, min(cap_n, n))


def read_attempts_or_default(value, default: int = 3) -> int:
    """Document read attempts: true int clamped [1, 10], else default.

    0/negative used to skip the read entirely and report a fake
    failure for a perfectly readable document.
    """
    fallback = _true_int(default)
    fallback = 3 if fallback is None else max(1, min(READ_ATTEMPTS_CAP, fallback))
    n = _true_int(value)
    if n is None:
        return fallback
    return max(1, min(READ_ATTEMPTS_CAP, n))


def notice_text_or_none(value, cap: int = NOTICE_CAP) -> str | None:
    """Retry-notice text: bounded true text, else None (no repr riding)."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    cap_n = _true_int(cap)
    cap_n = NOTICE_CAP if cap_n is None or cap_n < 1 else cap_n
    return text[:cap_n]


def judged_text_or_default(value, default: str, cap: int = NOTICE_CAP) -> str:
    """Bounded true text, else the default (container messages dropped)."""
    return notice_text_or_none(value, cap) or default


def error_code_or_default(value, default: str) -> str:
    """Machine error code token, else the default (no container riding)."""
    if isinstance(value, str) and _CODE_RE.match(value):
        return value
    return default


ID_CAP = 128
ATTEMPT_ROWS_CAP = 50


def id_list_clean(value) -> list:
    """Dependency/id list: bare string is ONE id, never its characters.

    Container/number/empty items are dropped (an unhashable container
    dependency used to crash the retry-scope walk); duplicates keep
    first occurrence; bounded length.
    """
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    out: list = []
    seen: set = set()
    for item in value:
        if not isinstance(item, str):
            continue
        text = item.strip()[:ID_CAP]
        if not text or text in seen:
            continue
        seen.add(text)
        out.append(text)
        if len(out) >= COUNT_CAP:
            break
    return out


def attempt_rows_clean(value) -> list:
    """Stock retry-attempt rows: only dict rows with judged text fields.

    Garbage metadata (bare string / dict / non-dict rows / container
    fields) used to crash substitute-retry on ``last.get`` / append
    and rode container repr into handover briefs. Bad rows are
    skipped, fields bounded true text or empty; never rewritten
    back to stock data by this judgement alone.
    """
    if not isinstance(value, list):
        return []
    out: list = []
    for row in value[-ATTEMPT_ROWS_CAP:]:
        if not isinstance(row, dict):
            continue
        out.append({
            "bot_id": notice_text_or_none(row.get("bot_id"), ID_CAP) or "",
            "bot_name": notice_text_or_none(row.get("bot_name"), ID_CAP) or "",
            "error": notice_text_or_none(row.get("error")) or "",
        })
    return out
