"""I/J v44: avatar SSE + system-health bare to_thread bound.

Avatar stream parked one default-executor thread per stream in
``queue.get`` (probe: 40 waits starved unrelated to_thread >0.5s);
now a thread-free bounded deque woken via call_soon_threadsafe,
full drops the copy as before.  System-health offloop status used
bare ``asyncio.to_thread`` (probe: 20 concurrent polls all
admitted, 12 degraded on timeout while threads kept running);
now bounded pool JARVIS_HEALTH_MAX_BLOCKING_IN_FLIGHT default 4
[1,64], full degrades fast without touching fn, slot released
only when the worker thread truly ends.
"""
import asyncio
import queue
import threading
import time

import pytest

from src.api import avatar_state_api as av
from src.gateway import system_health as sh


def _drain_health():
    async def wait():
        for _ in range(200):
            if sh._HEALTH_BLOCKING_INFLIGHT == 0:
                return
            await asyncio.sleep(0.02)
        raise AssertionError("health pool did not drain")
    asyncio.run(wait())


def test_forty_avatar_streams_no_thread_starvation():
    async def main():
        queues = [av._AvatarStreamQueue(maxsize=100)
                  for _ in range(40)]
        before = threading.active_count()
        waits = [asyncio.create_task(q.get(2.0)) for q in queues]
        await asyncio.sleep(0.2)
        assert threading.active_count() <= before + 1
        t0 = time.monotonic()
        assert await asyncio.wait_for(
            asyncio.to_thread(lambda: 1), 0.5) == 1
        assert time.monotonic() - t0 < 0.5
        for q in queues:
            q.put_nowait({"type": "x"})
        got = await asyncio.gather(*waits)
        assert all(g == {"type": "x"} for g in got)
    asyncio.run(main())


def test_avatar_queue_bounded_drop_and_preloop_buffer():
    q = av._AvatarStreamQueue(maxsize=2)
    q.put_nowait({"n": 1})  # before any loop binds: buffered
    q.put_nowait({"n": 2})
    with pytest.raises(queue.Full):
        q.put_nowait({"n": 3})

    async def main():
        assert await q.get(1.0) == {"n": 1}
        # publisher on another thread wakes the consumer
        threading.Thread(
            target=lambda: q.put_nowait({"n": 4})).start()
        assert await q.get(1.0) == {"n": 2}
        assert await q.get(1.0) == {"n": 4}
        with pytest.raises(asyncio.TimeoutError):
            await q.get(0.05)
    asyncio.run(main())


def test_avatar_publish_visible_only_and_evil_listener():
    item = {"bot_id": "bot-1", "seq": 7}
    good = av._AvatarStreamQueue(maxsize=10)
    hidden = av._AvatarStreamQueue(maxsize=10)
    evil = object()
    with av._listeners_lock:
        av._listeners.add(good)
        av._listeners.add(hidden)
        av._listeners.add(evil)  # type: ignore[arg-type]
        av._listener_visible[id(good)] = {"bot-1"}
        av._listener_visible[id(hidden)] = {"other"}
    try:
        av._publish_avatar_change(item)
        av._publish_avatar_change({"bot_id": "bot-1"})  # no seq
        av._publish_avatar_change("garbage")  # type: ignore[arg-type]
    finally:
        with av._listeners_lock:
            av._listeners.discard(good)
            av._listeners.discard(hidden)
            av._listeners.discard(evil)  # type: ignore[arg-type]
            av._listener_visible.pop(id(good), None)
            av._listener_visible.pop(id(hidden), None)

    async def main():
        event = await good.get(1.0)
        assert event["type"] == "avatar.changed"
        assert event["employee"] == item
        with pytest.raises(asyncio.TimeoutError):
            await hidden.get(0.05)
    asyncio.run(main())


def test_health_twenty_concurrent_admit_cap_degrade_rest(monkeypatch):
    monkeypatch.setenv("JARVIS_HEALTH_MAX_BLOCKING_IN_FLIGHT", "4")
    release = threading.Event()
    calls = []

    def slow():
        calls.append(1)
        release.wait(5)
        return {"status": "ok"}

    async def main():
        tasks = [asyncio.create_task(
            sh._safe_status_offloop("x", slow)) for _ in range(20)]
        await asyncio.sleep(0.5)
        done = [t for t in tasks if t.done()]
        assert len(done) == 16  # refused fast, degraded
        assert all(t.result() == {"status": "degraded",
                                  "error": "HealthProbeBusy"}
                   for t in done)
        assert len(calls) == 4  # refused never touched fn
        release.set()
        outs = await asyncio.gather(*tasks)
        assert sum(1 for o in outs
                   if o == {"status": "ok"}) == 4
    asyncio.run(main())
    _drain_health()


def test_health_timeout_does_not_free_slot_early(monkeypatch):
    monkeypatch.setenv("JARVIS_HEALTH_MAX_BLOCKING_IN_FLIGHT", "1")
    release = threading.Event()
    started = threading.Event()
    calls = []

    def slow():
        calls.append(1)
        started.set()
        release.wait(5)
        return {"status": "ok"}

    async def main():
        first = asyncio.create_task(
            sh._safe_status_offloop("x", slow))
        await asyncio.to_thread(started.wait, 5)
        # 2s budget: first degrades, worker thread still running
        out = await first
        assert out["status"] == "degraded"
        assert out["error"] in ("TimeoutError", "CancelledError")
        out2 = await sh._safe_status_offloop("x", slow)
        assert out2 == {"status": "degraded",
                        "error": "HealthProbeBusy"}
        assert len(calls) == 1  # no double-run past the cap
        release.set()
    asyncio.run(main())
    _drain_health()


def test_health_env_clamp_and_error_mapping(monkeypatch):
    for raw, want in [("junk", 4), ("0", 1), ("9999", 64),
                      ("3", 3)]:
        monkeypatch.setenv(
            "JARVIS_HEALTH_MAX_BLOCKING_IN_FLIGHT", raw)
        assert sh._max_health_blocking_in_flight() == want
    monkeypatch.delenv("JARVIS_HEALTH_MAX_BLOCKING_IN_FLIGHT")
    assert sh._max_health_blocking_in_flight() == 4

    def boom():
        raise ValueError("nope")

    async def main():
        assert await sh._safe_status_offloop("x", boom) == {
            "status": "degraded", "error": "ValueError"}
        assert await sh._safe_status_offloop(
            "x", lambda: {"status": "ok"}) == {"status": "ok"}
        assert await sh._safe_status_offloop(
            "x", lambda: "junk") == {"status": "degraded"}
    asyncio.run(main())
    _drain_health()
