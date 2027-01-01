"""I/J v53: shutdown cancel + same-process restart double-run.

v52 deferred the timeout fail-write, but shutdown cancel still
released the row to pending immediately while the sync worker
thread kept running (probe: restart claimed it, peak concurrency
2, side effects doubled).  Now the release is deferred to a
watcher until the thread truly ends, recovery (force included)
skips jobs with an in-flight thread in this process, and an
abandoned-attempt registry (job_id + lease token) lets a restart
after loop-close recover the row once the thread ends instead
of waiting out the lease -- a fresh attempt's new token never
matches, so a live lease is never stolen.  Pure-async handlers
(cancellation really stops them) still release immediately.
"""
import asyncio
import threading
import time

from src.tasks import job_blocking as jb
from src.tasks.local_scheduler import LocalScheduler


def _scheduler(tmp_path, name="sched.db"):
    return LocalScheduler(
        str(tmp_path / name), job_timeout_seconds=10,
        tick_seconds=0.05, max_concurrency=4,
        audit_sink=lambda *a, **k: None)


def _status(sched):
    row = sched._conn.execute(
        "SELECT status, attempts FROM local_jobs").fetchone()
    return row[0], row[1]


class _Work:
    def __init__(self, first_sleep):
        self.lock = threading.Lock()
        self.cur = self.peak = self.calls = 0
        self.first_sleep = first_sleep

    def run(self):
        with self.lock:
            self.cur += 1
            self.calls += 1
            self.peak = max(self.peak, self.cur)
            first = self.calls == 1
        if first:
            time.sleep(self.first_sleep)
        with self.lock:
            self.cur -= 1
        return "ok"


def test_shutdown_restart_never_runs_concurrently(tmp_path):
    work = _Work(first_sleep=2.6)

    async def main():
        sched = _scheduler(tmp_path)

        async def handler():
            return await jb.run_job_blocking(work.run)

        sched.register("slow", handler)
        await sched.enqueue_async(
            "slow", job_key="k1", max_attempts=3)
        task = asyncio.create_task(sched.run())
        while work.calls < 1:
            await asyncio.sleep(0.02)
        sched.stop()
        # Shutdown drain is bounded (2s) and returns while the
        # 2.6s worker thread is still running.
        await asyncio.wait_for(task, 10)
        assert work.cur == 1
        assert _status(sched)[0] == "running"
        # Same-process restart must not claim it concurrently.
        task = asyncio.create_task(sched.run())
        await asyncio.sleep(0.3)
        assert work.calls == 1
        end = time.monotonic() + 8
        while _status(sched)[0] != "completed":
            assert time.monotonic() < end, _status(sched)
            await asyncio.sleep(0.05)
        sched.stop()
        await asyncio.wait_for(task, 10)

    asyncio.run(main())
    assert work.calls == 2
    assert work.peak == 1
    assert jb._INFLIGHT_BY_JOB == {}
    assert jb._ABANDONED_ATTEMPTS == {}


def test_loop_close_restart_recovers_after_thread_ends(tmp_path):
    work = _Work(first_sleep=2.6)

    async def first():
        sched = _scheduler(tmp_path)

        async def handler():
            return await jb.run_job_blocking(work.run)

        sched.register("slow", handler, reentrant=True)
        await sched.enqueue_async(
            "slow", job_key="k2", max_attempts=3)
        task = asyncio.create_task(sched.run())
        while work.calls < 1:
            await asyncio.sleep(0.02)
        sched.stop()
        await asyncio.wait_for(task, 10)
        assert work.cur == 1  # thread outlives the loop

    asyncio.run(first())

    async def second():
        sched = _scheduler(tmp_path)

        async def handler():
            return await jb.run_job_blocking(work.run)

        sched.register("slow", handler, reentrant=True)
        task = asyncio.create_task(sched.run())
        await asyncio.sleep(0.3)
        # Force recovery at startup must not reclaim it while
        # the abandoned thread still runs.
        assert work.calls == 1
        end = time.monotonic() + 8
        while _status(sched)[0] != "completed":
            assert time.monotonic() < end, _status(sched)
            await asyncio.sleep(0.05)
        sched.stop()
        await asyncio.wait_for(task, 10)

    asyncio.run(second())
    assert work.calls == 2
    assert work.peak == 1
    assert jb._ABANDONED_ATTEMPTS == {}


def test_pure_async_shutdown_releases_immediately(tmp_path):
    state = {"calls": 0, "fast": False}

    async def main():
        sched = _scheduler(tmp_path)

        async def handler():
            state["calls"] += 1
            if not state["fast"]:
                await asyncio.sleep(5)
            return "ok"

        sched.register("nap", handler)
        await sched.enqueue_async(
            "nap", job_key="k3", max_attempts=3)
        task = asyncio.create_task(sched.run())
        while state["calls"] < 1:
            await asyncio.sleep(0.02)
        start = time.monotonic()
        sched.stop()
        await asyncio.wait_for(task, 10)
        # No abandoned thread: release is immediate, shutdown
        # does not wait out the drain bound.
        assert time.monotonic() - start < 1.5
        assert _status(sched)[0] == "pending"
        state["fast"] = True
        task = asyncio.create_task(sched.run())
        end = time.monotonic() + 8
        while _status(sched)[0] != "completed":
            assert time.monotonic() < end, _status(sched)
            await asyncio.sleep(0.05)
        sched.stop()
        await asyncio.wait_for(task, 10)

    asyncio.run(main())
    assert state["calls"] == 2


def test_abandoned_registry_token_matching():
    jb.mark_abandoned_attempt(7, "tok-a")
    try:
        assert jb.is_abandoned_attempt(7, "tok-a")
        assert not jb.is_abandoned_attempt(7, "tok-b")
        assert not jb.is_abandoned_attempt(8, "tok-a")
        assert jb.abandoned_job_ids() == [7]
        assert not jb.has_inflight_for_job(7)
    finally:
        jb.clear_abandoned_attempt(7, "tok-a")
    assert jb._ABANDONED_ATTEMPTS == {}
