"""Shared bounded admission for background sync work from async faces.

Resident-pump pressure checks, bot-patrol verdict IPC/scans, knowledge
upload extraction/ingest and the MCP HTTP status probe ran their sync
work via bare ``asyncio.to_thread``.  Admission was unbounded: a hung
steward / sidecar / extractor / probe target queued every later call
inside the default executor (probe: 20 hung calls all admitted, 8
threads occupied, an unrelated ``asyncio.to_thread`` starved >0.5s),
and cancelling the awaiting caller only abandoned the await -- the
thread kept running, so repeated cancels/restarts accumulated
abandoned threads past any per-face semaphore.

One shared bounded pool for all four faces: full fails fast with
:class:`BackgroundBlockingBusy` before touching the work (each face
maps it to its own fail-closed/retryable semantics), and the slot is
released only when the worker thread truly ends, so timeout/cancel
cannot free it early or accumulate abandoned threads past the cap.
Context variables propagate exactly as ``asyncio.to_thread`` did.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import contextvars
import functools
import os
import threading
from collections.abc import Callable
from typing import Any

_LOCK = threading.Lock()
_INFLIGHT = 0
_POOL: concurrent.futures.ThreadPoolExecutor | None = None


class BackgroundBlockingBusy(RuntimeError):
    """Background blocking pool full; retryable, work not touched."""

    code = "background_blocking_busy"
    retryable = True


def _max_in_flight() -> int:
    raw = (os.environ.get("JARVIS_BACKGROUND_MAX_BLOCKING_IN_FLIGHT")
           or "").strip()
    try:
        value = int(raw) if raw else 8
    except ValueError:
        value = 8
    return max(1, min(64, value))


async def run_background_blocking(fn: Callable[..., Any], *args: Any,
                                  **kwargs: Any) -> Any:
    """Run sync ``fn`` on the shared bounded background pool.

    Raises :class:`BackgroundBlockingBusy` immediately when the pool
    is full; the function is not called in that case.
    """
    global _INFLIGHT, _POOL
    with _LOCK:
        if _max_in_flight() <= _INFLIGHT:
            raise BackgroundBlockingBusy(
                "background blocking pool full; retry later")
        if _POOL is None:
            _POOL = concurrent.futures.ThreadPoolExecutor(
                max_workers=64,
                thread_name_prefix="jarvis-background-blocking")
        _INFLIGHT += 1
        pool = _POOL

    def _release(_future: Any) -> None:
        global _INFLIGHT
        with _LOCK:
            _INFLIGHT = max(0, _INFLIGHT - 1)

    ctx = contextvars.copy_context()
    try:
        future = pool.submit(
            ctx.run, functools.partial(fn, *args, **kwargs))
    except BaseException:
        _release(None)
        raise
    future.add_done_callback(_release)
    return await asyncio.wrap_future(future)
