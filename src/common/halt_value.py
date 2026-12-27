"""Halt judgement sole authority (halt-check 2026-12-27).

Residual shutdown surfaces took tampered/stored shapes straight
into halting: an export pool whose ``_shutdown="false"`` read as
already halted (never actually halted, yet refused work), garbage
workers/queue crashed its halt, a garbage ingest executor crashed
shutdown after state was cleared, a durable runner with negative
or garbage active count refused halt forever while a garbage dbos
handle crashed destroy, a garbage preview registry crashed stop
and garbage records were popped as if halted, and a garbage
tracing apps registry crashed shutdown. Garbage now fails
closed: it halts nothing extra, never proves halted, never echoes.
"""
from __future__ import annotations

import queue
import threading
from typing import Any, List, Optional

__all__ = [
    "active_count_or_none",
    "callable_attr_or_none",
    "halted_flag",
    "queue_or_none",
    "registry_dict_or_empty",
    "registry_items",
    "thread_rows",
]


def halted_flag(value: Any) -> bool:
    """Only true ``True`` reads as already halted."""
    return value is True


def thread_rows(value: Any) -> List[threading.Thread]:
    """True threads only from a set/list/tuple registry."""
    if not isinstance(value, (set, list, tuple)):
        return []
    return [item for item in value
            if isinstance(item, threading.Thread)][:1024]


def queue_or_none(value: Any) -> Optional[queue.Queue]:
    return value if isinstance(value, queue.Queue) else None


def callable_attr_or_none(obj: Any, name: str):
    """Bound callable attribute only; garbage handle reads None."""
    if obj is None or isinstance(obj, (dict, list, tuple, set, str,
                                       bytes, int, float, bool)):
        return None
    attr = getattr(obj, name, None)
    return attr if callable(attr) else None


def active_count_or_none(value: Any) -> Optional[int]:
    """True int active count clamped at 0; garbage reads None.

    None means unknown: the caller must refuse halt (fail-closed),
    never destroy under a possibly-active segment.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return max(0, min(value, 1_000_000))


def registry_dict_or_empty(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def registry_items(value: Any) -> list:
    """Items of a set/list/tuple/WeakSet registry; garbage empty."""
    if isinstance(value, (str, bytes, dict)) or value is None:
        return []
    try:
        items = list(value)
    except TypeError:
        return []
    return items[:4096]
