"""I/J v46: resident_pump/bot_patrol/knowledge/mcp bare to_thread bound.

The four faces ran sync work (pressure check, patrol verdict IPC and
scans, knowledge extraction/ingest, MCP HTTP status probe) via bare
``asyncio.to_thread``: admission unbounded (probe: 20 hung calls all
admitted, unrelated ``asyncio.to_thread`` starved >0.5s), and cancel
only abandoned the await so threads accumulated past per-face
semaphores.  Now all 10 sites share ``run_background_blocking``
(JARVIS_BACKGROUND_MAX_BLOCKING_IN_FLIGHT default 8 clamped [1,64],
invalid falls back); full fails fast BackgroundBlockingBusy before
touching work, each face maps it fail-closed/retryable (pump strained,
knowledge 503 knowledge_busy, probe falls back to original-exception
classification, patrol per-bot error), slot released only when the
worker thread truly ends.  Patrol lock enter cancelled while waiting
releases on acquire instead of leaking the lock; lock exit never
fails fast.
"""
import asyncio
import contextvars
import pathlib
import threading
import time

import pytest

from src.common import background_blocking as bb

ROOT = pathlib.Path(__file__).resolve().parents[2]
MIGRATED = [
    "src/ai/resident_pump.py", "src/ai/bot_patrol.py",
    "src/api/routes/knowledge.py", "src/adapters/mcp/mcp_adapter.py",
]


def _drain():
    async def wait():
        for _ in range(250):
            if bb._INFLIGHT == 0:
                return
            await asyncio.sleep(0.02)
        raise AssertionError("background pool did not drain")
    asyncio.run(wait())


def test_hung_calls_cannot_accumulate(monkeypatch):
    monkeypatch.setenv("JARVIS_BACKGROUND_MAX_BLOCKING_IN_FLIGHT", "4")
    release = threading.Event()
    started = []

    def hung():
        started.append(1)
        release.wait(10)

    async def main():
        tasks = [asyncio.create_task(bb.run_background_blocking(hung))
                 for _ in range(4)]
        await asyncio.sleep(0.3)
        busy = 0
        for _ in range(16):
            try:
                await bb.run_background_blocking(hung)
            except bb.BackgroundBlockingBusy:
                busy += 1
        assert busy == 16
        assert len(started) == 4
        t0 = time.monotonic()
        assert await asyncio.wait_for(
            asyncio.to_thread(lambda: 1), 2) == 1
        assert time.monotonic() - t0 < 0.5
        release.set()
        await asyncio.gather(*tasks)

    asyncio.run(main())
    _drain()


def test_cancel_does_not_release_slot_or_double_run(monkeypatch):
    monkeypatch.setenv("JARVIS_BACKGROUND_MAX_BLOCKING_IN_FLIGHT", "1")
    release = threading.Event()
    calls = []

    def work():
        calls.append(1)
        release.wait(10)
        return "done"

    async def main():
        task = asyncio.create_task(bb.run_background_blocking(work))
        await asyncio.sleep(0.3)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        # Slot still held by the abandoned thread: no second run.
        with pytest.raises(bb.BackgroundBlockingBusy):
            await bb.run_background_blocking(work)
        assert calls == [1]
        release.set()
        for _ in range(100):
            if bb._INFLIGHT == 0:
                break
            await asyncio.sleep(0.02)
        assert await bb.run_background_blocking(lambda: "ok") == "ok"

    asyncio.run(main())
    _drain()


def test_env_clamp_and_invalid_fallback(monkeypatch):
    for raw, want in [("", 8), ("x", 8), ("0", 1), ("-3", 1),
                      ("999", 64), ("3", 3)]:
        monkeypatch.setenv(
            "JARVIS_BACKGROUND_MAX_BLOCKING_IN_FLIGHT", raw)
        assert bb._max_in_flight() == want


def test_contextvar_and_error_propagate():
    var = contextvars.ContextVar("v46", default="unset")
    var.set("bound")

    def boom():
        raise ValueError("original")

    async def main():
        assert await bb.run_background_blocking(var.get) == "bound"
        with pytest.raises(ValueError, match="original"):
            await bb.run_background_blocking(boom)

    asyncio.run(main())
    _drain()


def test_faces_migrated_and_busy_mapped():
    for rel in MIGRATED:
        text = (ROOT / rel).read_text()
        assert "asyncio.to_thread" not in text, rel
        assert "run_background_blocking" in text, rel
    pump = (ROOT / MIGRATED[0]).read_text()
    assert 'level = "strained"' in pump
    knowledge = (ROOT / MIGRATED[2]).read_text()
    assert knowledge.count('"knowledge_busy"') == 2
    assert "status_code=503" in knowledge
    mcp = (ROOT / MIGRATED[3]).read_text()
    assert "probe = None" in mcp
    patrol = (ROOT / MIGRATED[1]).read_text()
    assert "_abandoned" in patrol
    assert "Releasing must never fail fast" in patrol


def test_patrol_lock_cancelled_enter_releases(tmp_path):
    from src.ai.bot_patrol import _PatrolStateLock
    from src.common.atomic_write import exclusive_file_lock

    state = tmp_path / "patrol-state.json"

    async def main():
        with exclusive_file_lock(f"{state}.lock", timeout=5.0):
            lock = _PatrolStateLock(state)
            task = asyncio.create_task(lock.__aenter__())
            await asyncio.sleep(0.3)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        # Abandoned waiter acquires then must release immediately:
        # a fresh lock enters promptly instead of timing out.
        fresh = _PatrolStateLock(state)
        await asyncio.wait_for(fresh.__aenter__(), 5)
        await fresh.__aexit__(None, None, None)

    asyncio.run(main())
    _drain()
