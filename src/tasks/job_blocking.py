"""Shared bounded admission for sync job work from async handlers.

Scheduler handlers (tasks/intel/upgrade) ran their sync work via
bare ``asyncio.to_thread``.  Admission looked bounded by the
scheduler's ``max_concurrency``, but a handler timeout/cancel only
abandons the *await*: the worker thread keeps running, the job row
is failed/released, and the retry spawns another thread.  Probe:
20 timed-out handlers left 8 hung threads occupying the whole
default executor (the rest queued inside it) and an unrelated
``asyncio.to_thread`` starved >0.5s -- hung job work could wedge
every gateway face still using the default executor, and the same
job could double-run its side effects concurrently.

One shared bounded pool for all three faces (they contend for the
same CPU/disk): full fails fast with :class:`JobBlockingBusy`
before touching the work (the scheduler records the failure and
retries with backoff, so no job is lost), and the slot is released
only when the worker thread truly ends, so timeout/cancel cannot
free it early or accumulate abandoned threads past the cap.
Context variables (lease token, correlation) propagate exactly as
``asyncio.to_thread`` propagated them.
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


class JobBlockingBusy(RuntimeError):
    """Job blocking pool full; retryable, work was not touched."""

    code = "job_blocking_busy"
    retryable = True


def _max_in_flight() -> int:
    raw = (os.environ.get("JARVIS_JOB_MAX_BLOCKING_IN_FLIGHT")
           or "").strip()
    try:
        value = int(raw) if raw else 8
    except ValueError:
        value = 8
    return max(1, min(64, value))


async def run_job_blocking(fn: Callable[..., Any], *args: Any,
                           **kwargs: Any) -> Any:
    """Run sync ``fn`` on the shared bounded job pool.

    Raises :class:`JobBlockingBusy` immediately when the pool is
    full; the function is not called in that case.
    """
    global _INFLIGHT, _POOL
    with _LOCK:
        if _max_in_flight() <= _INFLIGHT:
            raise JobBlockingBusy(
                "job blocking pool full; retry later")
        if _POOL is None:
            _POOL = concurrent.futures.ThreadPoolExecutor(
                max_workers=64, thread_name_prefix="jarvis-job-blocking")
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
