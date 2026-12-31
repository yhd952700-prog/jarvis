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
import weakref
from typing import Any, List, Optional
from src.common.policy_value import mapping_or_empty
from src.common.policy_value import true_bool as _true_bool
halted_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

__all__ = [
    "active_count_or_none",
    "callable_attr_or_none",
    "halted_flag",
    "lock_or_new",
    "pending_count",
    "queue_or_new",
    "queue_or_none",
    "registry_dict_or_empty",
    "registry_items",
    "thread_rows",
]




def thread_rows(value: Any) -> List[threading.Thread]:
    """True threads only from a set/list/tuple registry."""
    if type(value) not in (set, list, tuple):
        return []
    return [item for item in value
            if isinstance(item, threading.Thread)][:1024]


def queue_or_none(value: Any) -> Optional[queue.Queue]:
    return value if isinstance(value, queue.Queue) else None


def callable_attr_or_none(obj: Any, name: str):
    """Bound callable attribute only; garbage handle reads None."""
    if obj is None or type(obj) in (dict, list, tuple, set, str, bytes, int, float, bool):
        return None
    attr = getattr(obj, name, None)
    return attr if callable(attr) else None


def active_count_or_none(value: Any) -> Optional[int]:
    """True int active count clamped at 0; garbage reads None.

    None means unknown: the caller must refuse halt (fail-closed),
    never destroy under a possibly-active segment.
    """
    if type(value) is not int:
        return None
    return max(0, min(value, 1_000_000))


registry_dict_or_empty = mapping_or_empty


def registry_items(value: Any) -> list:
    """Items of a set/list/tuple/WeakSet registry; garbage empty."""
    if type(value) not in (list, tuple, set, frozenset) \
            and type(value) is not weakref.WeakSet:
        return []
    try:
        items = list(value)
    except TypeError:
        return []
    return items[:4096]


def lock_or_new(value: Any):
    """A real threading lock, else a fresh one: a tampered lock
    must never crash acquire/submit/shutdown faces."""
    return value if isinstance(value, type(threading.Lock())) \
        else threading.Lock()


def queue_or_new(value: Any) -> "queue.Queue":
    """A real queue, else a fresh empty one (tampered queue
    tasks are garbage, never executed)."""
    return value if isinstance(value, queue.Queue) else queue.Queue()


def pending_count(value: Any) -> int:
    """Queued depth read face: garbage queue reads 0."""
    judged = queue_or_none(value)
    if judged is None:
        return 0
    try:
        return max(0, judged.qsize())
    except Exception:
        return 0
