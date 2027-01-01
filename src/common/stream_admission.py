"""Shared bounded admission for long-lived SSE streams (I/J v47/v48).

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

v48 extends the same pool to the desktop screen streams (each pins
a frame generator for up to 600 frames, repeatedly contending the
bounded capture pool and pinning a full PNG per frame; probe: cap
2 still admitted 5 streams, zero leases) and the chat stream
(each pins a producer thread, a 64-frame queue, the session turn
lock and a live model generation; a disconnect abandons the
consumer while the producer thread runs on to close out, so
releasing the lease at disconnect would let abandoned producers
accumulate past the cap -- :class:`DeferredLeaseRelease` holds the
lease until the producer thread truly ends, while still releasing
immediately for a stream that never started).

One shared lease pool for all faces: full fails fast with
:class:`StreamAdmissionBusy` before subscribing / capturing /
calling the model (each face maps it to 503 retryable), and
:class:`ManagedStream` makes cleanup run on ``aclose()`` whether
or not the generator ever started, so an unstarted stream releases
its subscription and lease instead of leaking both.  Release is
idempotent: generator ``finally`` and ``aclose()`` may both fire.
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


class DeferredLeaseRelease:
    """Lease release deferred until a producer thread truly ends.

    Chat streams run generation on a producer thread that keeps
    closing out (session lock, accounting) after the consumer
    disconnects.  Releasing the admission lease at disconnect
    would free the slot while that thread is still pinned, letting
    abandoned producers accumulate past the cap; never releasing
    for a stream whose generator never started would leak the
    slot.  So: ``cleanup()`` (consumer gone / stream ended)
    releases immediately only when the worker never started or has
    already finished; otherwise ``worker_done()`` releases when the
    thread truly ends.  All transitions are lock-guarded and the
    lease releases exactly once.
    """

    def __init__(self, lease: StreamLease,
                 on_never_started: Callable[[], None] | None = None
                 ) -> None:
        self._lease = lease
        # Runs once when cleanup arrives and the worker never
        # started (e.g. fail a dedup claim whose generator finally
        # will never run, so a duplicate does not wait out the
        # full dedup deadline for a stream that never executed).
        self._on_never_started = on_never_started
        self._lock = threading.Lock()
        self._started = False
        self._worker_done = False
        self._cleanup_seen = False
        self._released = False

    def _maybe_release_locked(self) -> bool:
        if self._released or not self._cleanup_seen:
            return False
        if self._started and not self._worker_done:
            return False
        self._released = True
        return True

    def worker_started(self) -> None:
        with self._lock:
            self._started = True

    def worker_done(self) -> None:
        with self._lock:
            self._worker_done = True
            release = self._maybe_release_locked()
        if release:
            self._lease.release()

    def cleanup(self) -> None:
        never_started = None
        with self._lock:
            if not self._cleanup_seen and not self._started:
                never_started = self._on_never_started
            self._cleanup_seen = True
            release = self._maybe_release_locked()
        if never_started is not None:
            never_started()
        if release:
            self._lease.release()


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
