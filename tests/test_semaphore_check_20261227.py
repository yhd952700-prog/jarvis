"""Semaphore-check-b guard: residual counting shapes fail closed.

LocalScheduler caps, knowledge upload semaphore, dual-engine
call-slot ledger and DispatchQueue tampered caps must never
widen, hang, crash or fake-admit on garbage shapes.
"""
import asyncio
import math
import threading

import pytest


def _scheduler(tmp_path, **kw):
    from src.tasks.local_scheduler import LocalScheduler

    base = dict(job_timeout_seconds=300, lease_seconds=60,
                host_lease_seconds=60, tick_seconds=1)
    return LocalScheduler(str(tmp_path / "s.db"), **base, **kw)


def test_scheduler_cap_shapes_rejected(tmp_path):
    for kw in (
        {"max_concurrency": True}, {"max_concurrency": 1.5},
        {"max_concurrency": math.nan}, {"max_concurrency": math.inf},
        {"max_concurrency": 10 ** 9}, {"max_concurrency": "4"},
        {"max_concurrency": []}, {"max_concurrency": 0},
        {"max_queue": math.nan}, {"max_queue": True},
        {"max_queue": 10 ** 12}, {"max_queue": "x"},
        {"max_queue": 0},
    ):
        with pytest.raises(ValueError):
            _scheduler(tmp_path, **kw)
    ok = _scheduler(tmp_path, max_concurrency=4, max_queue=5000)
    assert ok.max_concurrency == 4 and ok.max_queue == 5000


def test_scheduler_env_caps_bounded(monkeypatch):
    from src.tasks.local_scheduler import (
        default_max_concurrency, default_max_queue)

    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_CONCURRENCY", "1000000000")
    with pytest.raises(ValueError):
        default_max_concurrency()
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_MAX_QUEUE", "1000000000000")
    with pytest.raises(ValueError):
        default_max_queue()
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_CONCURRENCY", "8")
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_MAX_QUEUE", "9000")
    assert default_max_concurrency() == 8
    assert default_max_queue() == 9000


def test_scheduler_tampered_caps_do_not_widen(tmp_path):
    sched = _scheduler(tmp_path, max_concurrency=2, max_queue=100)
    for bad in (math.nan, math.inf, "x", [], True, 10 ** 9, -5):
        sched.max_concurrency = bad
        sched.max_queue = bad
        assert sched._concurrency_cap() == 2
        assert sched._queue_cap() == 100
        assert sched.critical_reserve == 10
    sched.max_concurrency = 1
    sched.max_queue = 50
    assert sched._concurrency_cap() == 1
    assert sched._queue_cap() == 50


def test_upload_limiter_garbage_shapes():
    import src.api.routes.knowledge as knowledge

    async def run():
        orig = knowledge._UPLOAD_CONCURRENCY
        try:
            for bad in (0, -1, True, 10 ** 9, "2", math.nan, None, []):
                knowledge._UPLOAD_CONCURRENCY = bad
                knowledge._upload_limiters.clear()
                limiter = knowledge._upload_limiter()
                assert type(limiter) is asyncio.Semaphore
                assert limiter._value == 2
                assert not limiter.locked()
            knowledge._UPLOAD_CONCURRENCY = orig
            knowledge._upload_limiters.clear()
            loop = asyncio.get_running_loop()
            knowledge._upload_limiters[loop] = object()
            limiter = knowledge._upload_limiter()
            assert type(limiter) is asyncio.Semaphore
            assert limiter._value == 2
            async with limiter:
                assert limiter._value == 1
            limiter._value = 10 ** 9  # widened stock semaphore
            replaced = knowledge._upload_limiter()
            assert replaced._value == 2

            class Evil(asyncio.Semaphore):
                async def acquire(self):
                    return True

            knowledge._upload_limiters[loop] = Evil(0)
            limiter = knowledge._upload_limiter()
            assert type(limiter) is asyncio.Semaphore
            assert limiter._value == 2
        finally:
            knowledge._UPLOAD_CONCURRENCY = orig
            knowledge._upload_limiters.clear()

    asyncio.run(run())


def _supervisor(in_use, grants):
    from src.dual_engine.supervisor import SidecarSupervisor

    sup = object.__new__(SidecarSupervisor)
    sup._call_slot_cond = threading.Condition()
    sup._call_slots_in_use = in_use
    sup._call_slot_grants = grants
    return sup


def test_call_slot_ledger_garbage_fail_closed():
    # negative / garbage in_use must not over-admit past the cap
    sup = _supervisor(-100, set())
    assert sup._acquire_call_slot(object(), 0.01) is True
    assert sup._call_slots_in_use == 1
    for bad in ("x", math.nan, True, [], None):
        sup = _supervisor(bad, set())
        assert sup._acquire_call_slot(object(), 0.01) is True
        assert sup._call_slots_in_use == 1
    # grants are the ledger truth when they are a real set
    sup = _supervisor(0, {"a", "b"})
    assert sup._acquire_call_slot(object(), 0.01) is True
    assert sup._call_slots_in_use == 3
    # non-set grants / unhashable token: no crash, no fake grant
    sup = _supervisor(0, [])
    assert sup._acquire_call_slot(object(), 0.01) is True
    assert sup._call_slots_in_use == 1
    sup = _supervisor(0, set())
    assert sup._acquire_call_slot(["unhashable"], 0.01) is False
    assert sup._call_slots_in_use == 0
    # garbage timeout refuses promptly instead of hanging
    for bad_timeout in (math.nan, math.inf, "x", [], None, -1, True):
        sup = _supervisor(48, set())
        assert sup._acquire_call_slot(object(), bad_timeout) is False
    # release never crashes and never drives the count negative
    sup = _supervisor("x", {"t"})
    sup._release_call_slot("t")
    assert sup._call_slots_in_use == 0
    sup = _supervisor(0, {"t"})
    sup._release_call_slot("t")
    assert sup._call_slots_in_use == 0
    sup = _supervisor(1, [])
    sup._release_call_slot(["unhashable"])
    assert sup._call_slots_in_use == 1


def test_dispatch_tampered_caps_do_not_widen(monkeypatch):
    import src.gateway.a2a as a2a

    monkeypatch.setattr(a2a, "load_state", lambda: {})
    monkeypatch.setattr(a2a, "save_state", lambda state: None)
    for attr, bad in (
        ("max_concurrency", math.nan), ("max_concurrency", "x"),
        ("max_concurrency", 10 ** 9), ("max_concurrency", True),
        ("max_queue", math.nan), ("max_queue", "x"),
        ("max_queue", 10 ** 9),
    ):
        queue = a2a.DispatchQueue()
        setattr(queue, attr, bad)
        assert queue.submit({"id": "t1"})["state"] == "queued"
        assert queue.start_next() is not None
        status = queue.status()
        assert status["max_concurrency"] == a2a.DISPATCH_MAX_CONCURRENCY
        assert status["max_queue"] == a2a.DISPATCH_MAX_QUEUE
