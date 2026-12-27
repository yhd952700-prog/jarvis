"""Cancel judgement sole authority (cancel-check 2026-12-27).

Residual cancel surfaces coerced caller/stored shapes with ``int()`` /
truthiness / bare iteration: ``cancel_job(True)`` and
``cancel_job(1.9)`` cancelled job 1, containers crashed checkpoints,
a bare-string id list signalled per character, the cancel-request
set grew unbounded, a tampered ``cancellable="false"`` read as
cancellable, and cancel-fn exception text (secrets included) rode
into results. Garbage now fails closed: it cancels nothing, reads
not-cancelled, and never echoes.
"""
from __future__ import annotations

import threading
from typing import Any, List, Optional

__all__ = [
    "MAX_CANCEL_REQUESTED",
    "cancel_error_text",
    "cancel_label_or_none",
    "cancel_prefix_or_none",
    "job_id_or_none",
    "job_ids",
    "op_ids",
    "stop_event_or_none",
]

MAX_CANCEL_REQUESTED = 10000
_MAX_ID = 2**63 - 1


def job_id_or_none(value: Any) -> Optional[int]:
    """True positive int job id only (bool/float/str/container: None)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= _MAX_ID else None


def job_ids(value: Any) -> List[int]:
    """Judged unique job ids from a list/tuple; anything else is empty
    (a bare string is one garbage value, never per-character ids)."""
    if not isinstance(value, (list, tuple)):
        return []
    out: List[int] = []
    seen = set()
    for item in value[:MAX_CANCEL_REQUESTED]:
        judged = job_id_or_none(item)
        if judged is not None and judged not in seen:
            seen.add(judged)
            out.append(judged)
    return out


def _label(value: Any, max_len: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    if not value or len(value) > max_len or value != value.strip():
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    return value


def cancel_prefix_or_none(value: Any) -> Optional[str]:
    """Job-key cancel prefix: bounded text, never blank/control."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > 512:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    return value


def cancel_label_or_none(value: Any) -> Optional[str]:
    """Bounded exact label (goal/reminder/user id, timestamp text)."""
    return _label(value, 256)


def stop_event_or_none(value: Any):
    """Only a real threading.Event may be set as a stop flag."""
    return value if isinstance(value, threading.Event) else None


def op_ids(value: Any) -> List[str]:
    """Judged unique op ids from a list/tuple; bare string is empty."""
    if not isinstance(value, (list, tuple)):
        return []
    out: List[str] = []
    seen = set()
    for item in value[:MAX_CANCEL_REQUESTED]:
        judged = _label(item, 256)
        if judged is not None and judged not in seen:
            seen.add(judged)
            out.append(judged)
    return out


def cancel_error_text(exc: BaseException) -> str:
    """Neutral cancel-failure text: type name only, never the message
    (cancel callbacks may embed tokens/paths in exception text)."""
    name = type(exc).__name__
    if not name.isidentifier() or len(name) > 64:
        name = "Error"
    return f"{name}: cancel failed"
