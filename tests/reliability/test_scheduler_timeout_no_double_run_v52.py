"""I/J v52: scheduler handler timeout must not double-run.

v45 bounded the blocking pool, but the scheduler still wrote
the timeout fail immediately: cancellation only abandons the
await while the sync worker thread keeps running, so the retry
spawned a second thread for the same job (probe: 3 attempts,
peak concurrency 3, side effects tripled, row dead while all
three threads were still running).  Now the attempt registers
its blocking futures under an attempt key; on timeout with a
thread still in flight the row stays running and a watcher
writes fail/retry only after the thread truly ends.  Pure
async handlers (cancellation really stops them) still fail
and retry immediately.
"""
import asyncio
import threading
import time

from src.tasks import job_blocking as jb
from src.tasks.local_scheduler import LocalScheduler


def _scheduler(tmp_path, timeout=0.2):
    return LocalScheduler(
        str(tmp_path / "sched.db"), job_timeout_seconds=timeout,
        tick_seconds=0.05, max_concurrency=4,
        audit_sink=lambda *a, **k: None)


def _status(sched):
    row = sched._conn.execute(
        "SELECT status, attempts FROM local_jobs").fetchone()
    return row[0], row[1]


async def _run_until(sched, want, deadline=8.0):
    task = asyncio.create_task(sched.run())
    try:
        end = time.monotonic() + deadline
        while time.monotonic() < end:
            if _status(sched)[0] == want:
                return
            await asyncio.sleep(0.05)
        raise AssertionError(f"status never became {want}: "
                             f"{_status(sched)}")
    finally:
        sched.stop()
        await asyncio.wait_for(task, 10)


def test_timeout_retry_never_runs_concurrently(tmp_path):
    lock = threading.Lock()
    state = {"cur": 0, "peak": 0, "calls": 0}

    def slow():
        with lock:
            state["cur"] += 1
            state["calls"] += 1
            state["peak"] = max(state["peak"], state["cur"])
        time.sleep(0.6)
        with lock:
            state["cur"] -= 1
        return "ok"

    async def main():
        sched = _scheduler(tmp_path)

        async def handler():
            return await jb.run_job_blocking(slow)

        sched.register("slow", handler)
        await sched.enqueue_async(
            "slow", job_key="k1", max_attempts=3,
            backoff_seconds=0.05, backoff_multiplier=1.0,
            max_backoff_seconds=0.05)
        await _run_until(sched, "dead")
        assert _status(sched) == ("dead", 3)

    asyncio.run(main())
    assert state["calls"] == 3
    assert state["peak"] == 1
    assert jb._INFLIGHT_BY_JOB == {}


def test_retry_after_thread_ends_can_succeed(tmp_path):
    lock = threading.Lock()
    state = {"cur": 0, "peak": 0, "calls": 0}

    def work():
        with lock:
            state["cur"] += 1
            state["calls"] += 1
            state["peak"] = max(state["peak"], state["cur"])
            first = state["calls"] == 1
        if first:
            time.sleep(0.6)
        with lock:
            state["cur"] -= 1
        return "ok"

    async def main():
        sched = _scheduler(tmp_path)

        async def handler():
            return await jb.run_job_blocking(work)

        sched.register("work", handler)
        await sched.enqueue_async(
            "work", job_key="k2", max_attempts=3,
            backoff_seconds=0.05, backoff_multiplier=1.0,
            max_backoff_seconds=0.05)
        await _run_until(sched, "completed")
        assert _status(sched)[1] == 2

    asyncio.run(main())
    assert state["calls"] == 2
    assert state["peak"] == 1


def test_pure_async_timeout_retries_immediately(tmp_path):
    calls = 0

    async def main():
        nonlocal calls
        sched = _scheduler(tmp_path)

        async def handler():
            nonlocal calls
            calls += 1
            await asyncio.sleep(5)

        sched.register("nap", handler)
        await sched.enqueue_async(
            "nap", job_key="k3", max_attempts=2,
            backoff_seconds=0.05, backoff_multiplier=1.0,
            max_backoff_seconds=0.05)
        start = time.monotonic()
        await _run_until(sched, "dead")
        # No abandoned thread: both attempts time out at 0.2s
        # instead of waiting out the 5s sleep.
        assert time.monotonic() - start < 2.0

    asyncio.run(main())
    assert calls == 2


def test_inflight_registry_tracks_attempt_key():
    async def main():
        token = jb.set_current_job_key("job-x:tok")
        try:
            task = asyncio.create_task(
                jb.run_job_blocking(time.sleep, 0.3))
            await asyncio.sleep(0.05)
            assert len(jb.inflight_futures_for("job-x:tok")) == 1
            assert jb.inflight_futures_for("other") == []
            await task
            assert jb.inflight_futures_for("job-x:tok") == []
        finally:
            jb.reset_current_job_key(token)

    asyncio.run(main())
    assert jb._INFLIGHT_BY_JOB == {}
