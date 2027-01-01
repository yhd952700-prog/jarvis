"""I/J v43: channels/events/main bare to_thread bound.

Channels webhook sync chain (verify/normalize/deliver/network
reply) ran via bare asyncio.to_thread: admission unbounded,
hung sender queued later webhooks forever.  Events SSE parked
one default-executor thread per stream in q.get (probe: 40
stream waits exhausted the executor, unrelated to_thread
starved >0.5s).  Main shutdown join queued on same pool.
Channels now share _run_channel_blocking bounded pool
JARVIS_CHANNEL_MAX_BLOCKING_IN_FLIGHT default 8 [1,64], full
503 retryable channel_busy before verify/deliver, slot released
only when worker truly ends.  Events use thread-free
asyncio.Queue + call_soon_threadsafe, same 1024 bound,
ephemeral-drop / durable-overflow semantics.  Main polls.
"""
import asyncio
import pathlib
import threading
import time
import types

import pytest
from fastapi import HTTPException

from src.gateway import channels as ch
from src.gateway import events as ev


def _drain():
    async def wait():
        for _ in range(200):
            if ch._CHANNEL_BLOCKING_INFLIGHT == 0:
                return
            await asyncio.sleep(0.02)
        raise AssertionError("channel pool did not drain")
    asyncio.run(wait())


def test_twenty_concurrent_deliver_admit_cap_refuse_rest(monkeypatch):
    monkeypatch.setenv("JARVIS_CHANNEL_MAX_BLOCKING_IN_FLIGHT", "8")
    release = threading.Event()
    calls = []

    def slow_deliver(update):
        calls.append(1)
        release.wait(5)
        return {"ok": True}

    async def main():
        tasks = [asyncio.create_task(
            ch._run_channel_blocking(slow_deliver, {}))
            for _ in range(20)]
        await asyncio.sleep(0.5)
        refused = [t for t in tasks if t.done()]
        assert len(refused) == 12
        for t in refused:
            with pytest.raises(HTTPException) as ei:
                t.result()
            assert ei.value.status_code == 503
            assert ei.value.detail["code"] == "channel_busy"
            assert ei.value.detail["retryable"] is True
        assert len(calls) == 8  # refused never touched deliver
        release.set()
        assert await asyncio.gather(*tasks, return_exceptions=True)
    asyncio.run(main())
    _drain()


def test_cancel_does_not_free_slot_early(monkeypatch):
    monkeypatch.setenv("JARVIS_CHANNEL_MAX_BLOCKING_IN_FLIGHT", "1")
    release = threading.Event()
    started = threading.Event()

    def slow(update):
        started.set()
        release.wait(5)
        return {"ok": True}

    async def main():
        first = asyncio.create_task(ch._run_channel_blocking(slow, {}))
        await asyncio.to_thread(started.wait, 5)
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        # worker still running: slot held, next refused fast
        with pytest.raises(HTTPException) as ei:
            await ch._run_channel_blocking(slow, {})
        assert ei.value.detail["code"] == "channel_busy"
        release.set()
    asyncio.run(main())
    _drain()


def test_env_clamp_and_invalid_fallback(monkeypatch):
    for raw, want in [("junk", 8), ("0", 1), ("9999", 64), ("3", 3)]:
        monkeypatch.setenv("JARVIS_CHANNEL_MAX_BLOCKING_IN_FLIGHT", raw)
        assert ch._max_channel_blocking_in_flight() == want
    monkeypatch.delenv("JARVIS_CHANNEL_MAX_BLOCKING_IN_FLIGHT")
    assert ch._max_channel_blocking_in_flight() == 8


def _event(etype="task.done", seq=1):
    return types.SimpleNamespace(type=etype, seq=seq)


def test_forty_streams_no_thread_starvation():
    async def main():
        queues = []
        for _ in range(40):
            q, overflow, push = ev._make_stream_queue(
                lambda e: True, ephemeral_drop=True)
            queues.append((q, overflow, push))
        before = threading.active_count()
        waits = [asyncio.create_task(ev._next_stream_event(q, 1.0))
                 for q, _, _ in queues]
        await asyncio.sleep(0.2)
        assert threading.active_count() <= before + 1
        t0 = time.monotonic()
        # unrelated default-executor work runs immediately now
        assert await asyncio.wait_for(
            asyncio.to_thread(lambda: "deliver"), 0.5) == "deliver"
        assert time.monotonic() - t0 < 0.5
        for _, _, push in queues:
            push(_event())
        got = await asyncio.gather(*waits)
        assert all(g is not None and g.type == "task.done" for g in got)
        # heartbeat timeout -> None (ping), no thread parked
        assert await ev._next_stream_event(queues[0][0], 0.05) is None
    asyncio.run(main())


def test_stream_overflow_ephemeral_drop_durable_disconnect():
    async def main():
        q, overflow, push = ev._make_stream_queue(
            lambda e: True, ephemeral_drop=True)
        for i in range(1024):
            push(_event(seq=i))
        await asyncio.sleep(0.1)
        assert q.qsize() == 1024
        push(_event("task.delta"))  # ephemeral: dropped, no overflow
        await asyncio.sleep(0.05)
        assert overflow["hit"] is False
        push(_event("task.done"))  # durable: overflow -> disconnect
        await asyncio.sleep(0.05)
        assert overflow["hit"] is True
        # invisible events never enqueue; cross-thread push works
        q2, overflow2, push2 = ev._make_stream_queue(
            lambda e: e.type == "task.done", ephemeral_drop=False)
        t = threading.Thread(target=lambda: (
            push2(_event("secret.x")), push2(_event("task.done"))))
        t.start()
        t.join()
        got = await ev._next_stream_event(q2, 1.0)
        assert got.type == "task.done"
        assert overflow2["hit"] is False
    asyncio.run(main())


def test_no_bare_to_thread_left_in_three_faces():
    root = pathlib.Path(__file__).resolve().parents[2]
    for rel in ("src/gateway/channels.py", "src/gateway/events.py",
                "src/gateway/main.py"):
        src = (root / rel).read_text()
        assert "await asyncio.to_thread" not in src, rel
    channels = (root / "src/gateway/channels.py").read_text()
    assert channels.count("await _run_channel_blocking(") == 3
    events = (root / "src/gateway/events.py").read_text()
    assert events.count("_make_stream_queue(") == 3  # def + 2 faces
    assert "call_soon_threadsafe" in events
    main = (root / "src/gateway/main.py").read_text()
    # anyio warmup is the one deliberate one-off left (warms pool)
    assert main.count("anyio.to_thread.run_sync") == 1
