"""Close judgement sole authority (close-check 2026-12-27).

Residual close surfaces took tampered shapes straight into
closing: ``_closed="false"`` read already-closed so HTTP/browser
handles never really closed, garbage connections/locks/pages/
provider lists crashed store/browser/failover/Jarvis close, and
close errors logged provider/exception reprs verbatim. Garbage
now fails closed: only a real True is closed, only a real close
callable is called, garbage lists close nothing extra, nothing
echoes. Flag judgement delegates to ``restart_value.judged_flag``;
close-callable judgement delegates to
``shutdown_value.close_callable_or_none``.
"""
from __future__ import annotations

import threading
from typing import Any, List

from .restart_value import judged_flag
from .shutdown_value import close_callable_or_none

__all__ = [
    "close_all_quietly",
    "close_quietly",
    "closed_flag",
    "items_list",
    "lock_or_new",
]


def closed_flag(value: Any) -> bool:
    """Only a real True is already closed; garbage is not."""
    return judged_flag(value)


def items_list(value: Any) -> List[Any]:
    """True list/tuple items only; text/containers never iterate."""
    if not isinstance(value, (list, tuple)):
        return []
    return list(value)[:4096]


def lock_or_new(value: Any):
    """Real lock/RLock only; garbage reads a fresh RLock."""
    if isinstance(value, type(threading.Lock())) or isinstance(
            value, type(threading.RLock())):
        return value
    return threading.RLock()


def close_quietly(obj: Any) -> bool:
    """Call a real close callable; True only when it ran clean."""
    close = close_callable_or_none(obj)
    if close is None:
        return False
    try:
        close()
    except Exception:  # noqa: BLE001 - close must not raise/echo
        return False
    return True


def close_all_quietly(items: Any) -> int:
    """Close each distinct real handle once; garbage skipped."""
    seen = set()
    closed = 0
    for item in items_list(items):
        if item is None or id(item) in seen:
            continue
        seen.add(id(item))
        if close_quietly(item):
            closed += 1
    return closed
