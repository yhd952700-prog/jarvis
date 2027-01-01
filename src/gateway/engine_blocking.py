"""Shared bounded admission for sync engine calls from async faces.

Documents/media/OCR/multimodal endpoints ran sync CPU engines
(reportlab/openpyxl/pptx, zxing, pypdfium2, RapidOCR, perception)
via bare ``asyncio.to_thread``: admission was unbounded (probe:
20 concurrent OCR recognizes all admitted, queued in the default
executor pinning up to 20MB image each, zero refusals; a hung
engine queued every later request behind it forever, and the
four faces competed for the same default executor with no cap).

One shared bounded pool for all four faces (they contend for the
same CPU); full fails fast 503 retryable before touching the
engine, and the slot is released only when the worker thread
truly ends, so cancelling the awaiting request cannot free it
early or double-run past the cap.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import functools
import os
import threading

from fastapi import HTTPException

_ENGINE_BLOCKING_LOCK = threading.Lock()
_ENGINE_BLOCKING_INFLIGHT = 0
_ENGINE_BLOCKING_POOL: concurrent.futures.ThreadPoolExecutor | None = None


def _max_engine_blocking_in_flight() -> int:
    raw = (os.environ.get("JARVIS_ENGINE_MAX_BLOCKING_IN_FLIGHT")
           or "").strip()
    try:
        value = int(raw) if raw else 8
    except ValueError:
        value = 8
    return max(1, min(64, value))


async def run_engine_blocking(code: str, message: str, fn, *args):
    global _ENGINE_BLOCKING_INFLIGHT, _ENGINE_BLOCKING_POOL
    with _ENGINE_BLOCKING_LOCK:
        if _max_engine_blocking_in_flight() <= _ENGINE_BLOCKING_INFLIGHT:
            raise HTTPException(status_code=503, detail={
                "code": code, "retryable": True, "message": message})
        if _ENGINE_BLOCKING_POOL is None:
            _ENGINE_BLOCKING_POOL = \
                concurrent.futures.ThreadPoolExecutor(
                    max_workers=64,
                    thread_name_prefix="jarvis-engine-blocking")
        _ENGINE_BLOCKING_INFLIGHT += 1
        pool = _ENGINE_BLOCKING_POOL

    def _release(_future):
        global _ENGINE_BLOCKING_INFLIGHT
        with _ENGINE_BLOCKING_LOCK:
            _ENGINE_BLOCKING_INFLIGHT = max(
                0, _ENGINE_BLOCKING_INFLIGHT - 1)

    try:
        future = pool.submit(functools.partial(fn, *args))
    except BaseException:
        _release(None)
        raise
    future.add_done_callback(_release)
    return await asyncio.wrap_future(future)
