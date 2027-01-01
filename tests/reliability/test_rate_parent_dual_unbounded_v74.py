"""I/J v74: rate_limiter / parent_watch / dual supervisor unbounded.

Probe-measured before the fix (20 callers each): rate-limiter
acquire admitted 20/20 waiters into the poll loop on an exhausted
bucket; watch_parent spawned 20 threads for the same pid;
dual supervisor start queued 20/20 behind a held lifecycle lock
with zero refusals.  Admission is now bounded on all three faces
(env caps, garbage falls back to the default), full fails fast
retryable, and a refused rate-limit acquire never runs the
decorated target unthrottled.
"""
import subprocess
import sys
import threading
import time

import pytest


def _wait(pred, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(0.01)
    return pred()


def _start_error(sup):
    try:
        sup.start()
    except Exception as exc:  # noqa: BLE001 - returned for assert
        return exc
    return None


def _sleeper():
    return subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def test_rate_waiter_cap_fails_fast_and_releases(monkeypatch):
    monkeypatch.setenv("JARVIS_RATE_LIMIT_MAX_WAITERS", "2")
    from src.resilience.rate_limiter import TokenBucketRateLimiter

    lim = TokenBucketRateLimiter(rate=0.01, burst_capacity=1,
                                 name="v74-cap")
    assert lim.try_acquire()
    results = []
    waiters = [threading.Thread(
        target=lambda: results.append(lim.acquire(timeout=0.6)),
        daemon=True) for _ in range(2)]
    for t in waiters:
        t.start()
    assert _wait(lambda: lim._waiters == 2)
    started = time.monotonic()
    assert lim.acquire(timeout=5) is False  # full: fast, no queueing
    assert time.monotonic() - started < 1.0
    for t in waiters:
        t.join(5)
    assert results == [False, False]
    assert _wait(lambda: lim._waiters == 0)
    assert lim.metrics.rejected_requests >= 3


def test_rate_decorator_refusal_never_runs_target(monkeypatch):
    monkeypatch.setenv("JARVIS_RATE_LIMIT_MAX_WAITERS", "garbage")
    from src.resilience.rate_limiter import (
        RateLimitExceededError,
        TokenBucketRateLimiter,
        rate_limited,
    )

    # Garbage cap falls back to the default, not to zero/unbounded.
    assert TokenBucketRateLimiter._max_waiters() == 64
    ran = []

    @rate_limited(rate=0.01, burst_capacity=1, name="v74-dec",
                  blocking=False)
    def target():
        ran.append(1)
        return "ok"

    assert target() == "ok"
    with pytest.raises(RateLimitExceededError):
        target()
    assert ran == [1]


def test_parent_watch_single_thread_callbacks_once():
    from src.common.parent_watch import watch_parent

    parent = _sleeper()
    fired = []
    try:
        first = watch_parent(None, parent_pid=parent.pid, interval=0.1,
                             on_exit=lambda: fired.append("a"))
        second = watch_parent(None, parent_pid=parent.pid, interval=0.1,
                              on_exit=lambda: fired.append("b"))
        assert first is not None
        assert second is first  # one thread per pid, not one per call
    finally:
        parent.kill()
        parent.wait(timeout=10)
    assert _wait(lambda: sorted(fired) == ["a", "b"])
    first.join(5)
    assert not first.is_alive()


def test_parent_watch_cap_and_garbage_fallback(monkeypatch):
    from src.common import parent_watch as pw

    monkeypatch.setenv("JARVIS_PARENT_WATCH_MAX", "1")
    parent_a, parent_b = _sleeper(), _sleeper()
    fired = threading.Event()
    try:
        assert pw.watch_parent(None, parent_pid=parent_a.pid,
                               interval=0.1, on_exit=fired.set)
        # Distinct pid over cap and duplicate over callback cap
        # both refuse honestly instead of spawning/queueing.
        assert pw.watch_parent(None, parent_pid=parent_b.pid,
                               interval=0.1) is None
        assert pw.watch_parent(None, parent_pid=parent_a.pid,
                               interval=0.1) is None
    finally:
        parent_a.kill()
        parent_a.wait(timeout=10)
    assert fired.wait(5)
    monkeypatch.setenv("JARVIS_PARENT_WATCH_MAX", "garbage")
    assert pw._max_watches() == 8
    try:
        assert _wait(lambda: pw.watch_parent(
            None, parent_pid=parent_b.pid, interval=0.1) is not None)
    finally:
        parent_b.kill()
        parent_b.wait(timeout=10)


def test_dual_lifecycle_queue_cap_fails_fast(monkeypatch):
    monkeypatch.setenv("JARVIS_DUAL_MAX_LIFECYCLE_WAITERS", "2")
    from src.dual_engine.protocol import ErrorCode, SidecarError
    from src.dual_engine.supervisor import SidecarConfig, SidecarSupervisor

    sup = SidecarSupervisor(SidecarConfig())
    sup._lifecycle_lock.acquire()
    cancels = [threading.Event(), threading.Event()]
    errors = []

    def starter(cancel):
        try:
            sup.start(cancel_event=cancel)
        except Exception as exc:  # noqa: BLE001 - recorded for assert
            errors.append(exc)

    queued = [threading.Thread(target=starter, args=(c,), daemon=True)
              for c in cancels]
    try:
        for t in queued:
            t.start()
        assert _wait(lambda: sup._lifecycle_waiters == 2)
        # Third caller from another thread (this thread holds the
        # lock, so its own start would re-enter, never queue).
        refused = []
        started = time.monotonic()
        third = threading.Thread(
            target=lambda: refused.append(_start_error(sup)),
            daemon=True)
        third.start()
        third.join(5)
        assert not third.is_alive()
        assert time.monotonic() - started < 1.0
        assert len(refused) == 1
        assert isinstance(refused[0], SidecarError)
        assert refused[0].code is ErrorCode.SIDECAR_UNAVAILABLE
        assert refused[0].retryable
        assert "wait queue full" in str(refused[0])
    finally:
        for c in cancels:
            c.set()
        sup._lifecycle_lock.release()
    for t in queued:
        t.join(5)
        assert not t.is_alive()
    assert _wait(lambda: sup._lifecycle_waiters == 0)


def test_dual_lifecycle_immediate_and_garbage_fallback(monkeypatch):
    monkeypatch.setenv("JARVIS_DUAL_MAX_LIFECYCLE_WAITERS", "garbage")
    from src.dual_engine.supervisor import SidecarConfig, SidecarSupervisor

    assert SidecarSupervisor._lifecycle_wait_limit() == 16
    sup = SidecarSupervisor(SidecarConfig())
    # Free lock: immediate acquire takes no waiter slot, and a
    # re-entrant acquire from the holder never queues either.
    sup._acquire_lifecycle_queued(
        None, latch_on_global_estop=False,
        stop_generation_at_entry=0, emergency_generation_at_entry=0)
    try:
        assert sup._lifecycle_waiters == 0
        sup._acquire_lifecycle_queued(
            None, latch_on_global_estop=False,
            stop_generation_at_entry=0, emergency_generation_at_entry=0)
        assert sup._lifecycle_waiters == 0
        sup._lifecycle_lock.release()
    finally:
        sup._lifecycle_lock.release()
