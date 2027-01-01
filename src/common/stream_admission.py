"""Shared bounded admission for long-lived SSE streams (I/J v47).

The event, signal and avatar SSE faces each subscribed to a bus /
engine / listener set per connection with no admission bound: every
open stream pins a subscription plus a bounded queue (1024 events /
100 avatar frames), and publish fan-out walks every subscriber, so
unbounded streams mean unbounded memory and publish cost.  Worse,
the subscription was taken before the response generator started
and only released in the generator's ``finally`` -- a client that
disconnects before the first frame leaves the generator unstarted,
its ``finally`` never runs, and the subscription leaks forever
(probe: 20 streams opened and closed unstarted, bus subscriptions
stayed 20).

One shared lease pool for all three faces: full fails fast with
:class:`StreamAdmissionBusy` before subscribing (each face maps it
to 503 retryable), and :class:`ManagedStream` makes cleanup run on
``aclose()`` whether or not the generator ever started, so an
unstarted stream releases its subscription and lease instead of
leaking both.  Release is idempotent: generator ``finally`` and
``aclose()`` may both fire.
"""

from __future__ import annotations

import os
import threading
from collections.abc import AsyncIterator, Callable
from typing import Any

_LOCK = threading.Lock()
_ACTIVE = 0


class StreamAdmissionBusy(RuntimeError):
    """SSE stream pool full; retryable, nothing subscribed."""

    code = "stream_busy"
    retryable = True


def _max_streams() -> int:
    raw = (os.environ.get("JARVIS_MAX_SSE_STREAMS") or "").strip()
    try:
        value = int(raw) if raw else 64
    except ValueError:
        value = 64
    return max(1, min(1024, value))


def active_streams() -> int:
    """Currently leased SSE streams (diagnostics/tests)."""
    with _LOCK:
        return _ACTIVE


class StreamLease:
    """One admitted stream slot; release exactly once, idempotent."""

    __slots__ = ("_released",)

    def __init__(self) -> None:
        self._released = False

    def release(self) -> None:
        global _ACTIVE
        with _LOCK:
            if self._released:
                return
            self._released = True
            _ACTIVE = max(0, _ACTIVE - 1)


def acquire_stream_lease() -> StreamLease:
    """Lease one stream slot or raise :class:`StreamAdmissionBusy`."""
    global _ACTIVE
    with _LOCK:
        if _max_streams() <= _ACTIVE:
            raise StreamAdmissionBusy(
                "SSE stream pool full; retry later")
        _ACTIVE += 1
    return StreamLease()


class ManagedStream:
    """Async-iterator wrapper whose cleanup runs even if the wrapped
    generator never started.

    ``cleanup`` must be idempotent (unsubscribe + lease release);
    it runs on ``aclose()`` and when iteration ends or fails, so a
    disconnect before the first frame cannot leak the subscription
    the way a bare generator ``finally`` did.
    """

    def __init__(self, gen: AsyncIterator[Any],
                 cleanup: Callable[[], None]) -> None:
        self._gen = gen
        self._cleanup = cleanup
        self._closed = False

    def __aiter__(self) -> ManagedStream:
        return self

    async def __anext__(self) -> Any:
        try:
            return await self._gen.__anext__()
        except BaseException:
            await self.aclose()
            raise

    async def aclose(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._cleanup()
        finally:
            aclose = getattr(self._gen, "aclose", None)
            if aclose is not None:
                await aclose()
