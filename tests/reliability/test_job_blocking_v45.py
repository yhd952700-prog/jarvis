"""I/J v45: tasks/intel/upgrade bare to_thread admission bound.

Scheduler handlers ran sync work via bare ``asyncio.to_thread``.
Admission looked bounded by scheduler ``max_concurrency``, but a
handler timeout/cancel only abandons the await -- the thread keeps
running, the job is failed/released, and the retry spawns another
thread (probe: 20 timed-out handlers occupied the whole default
executor, unrelated ``asyncio.to_thread`` starved >0.5s, same job
could double-run side effects).  Now all 49 handler sites across
tasks/intel/upgrade share ``run_job_blocking``
(JARVIS_JOB_MAX_BLOCKING_IN_FLIGHT default 8 clamped [1,64],
invalid falls back); full fails fast JobBlockingBusy before
touching the work (scheduler retries with backoff), slot released
only when the worker thread truly ends.  Scheduler-core DB writes
(enqueue/heartbeat/_db_write) stay on the default executor: tick
is serial (max_instances=1), executes are capped, and writes are
shield-tracked and drained on shutdown.
"""
import asyncio
import contextvars
import pathlib
import threading
import time

import pytest

from src.tasks import job_blocking as jb

ROOT = pathlib.Path(__file__).resolve().parents[2]
MIGRATED = [
    "src/tasks/local_handlers.py", "src/tasks/system_jobs.py",
    "src/tasks/morning_brief.py", "src/tasks/daily_summary.py",
    "src/tasks/cost_anomaly_job.py", "src/tasks/content_patrol.py",
    "src/intel/scheduling.py", "src/upgrade/update_check.py",
]


def _drain():
    async def wait():
        for _ in range(250):
            if jb._INFLIGHT == 0:
                return
            await asyncio.sleep(0.02)
        raise AssertionError("job pool did not drain")
    asyncio.run(wait())


def test_timed_out_handlers_cannot_accumulate(monkeypatch):
    monkeypatch.setenv("JARVIS_JOB_MAX_BLOCKING_IN_FLIGHT", "4")
    release = threading.Event()
    started = []

    def hung():
        started.append(1)
        release.wait(10)

    async def main():
        busy = 0
        for _ in range(20):
            try:
                await asyncio.wait_for(
                    jb.run_job_blocking(hung), timeout=0.05)
            except TimeoutError:
                pass
            except jb.JobBlockingBusy:
                busy += 1
        await asyncio.sleep(0.2)
        assert len(started) == 4
        assert busy == 16
        # unrelated default-executor work is not starved
        t0 = time.monotonic()
        assert await asyncio.wait_for(
            asyncio.to_thread(lambda: 1), 0.5) == 1
        assert time.monotonic() - t0 < 0.5
        release.set()
    asyncio.run(main())
    _drain()


def test_cancel_does_not_release_or_double_run(monkeypatch):
    monkeypatch.setenv("JARVIS_JOB_MAX_BLOCKING_IN_FLIGHT", "1")
    release = threading.Event()
    started = threading.Event()
    calls = []

    def work():
        calls.append(1)
        started.set()
        release.wait(10)
        return "done"

    async def main():
        task = asyncio.create_task(jb.run_job_blocking(work))
        assert await asyncio.to_thread(started.wait, 5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        # slot still held by the truly-running thread
        with pytest.raises(jb.JobBlockingBusy):
            await jb.run_job_blocking(work)
        assert len(calls) == 1
        release.set()
    asyncio.run(main())
    _drain()
    assert asyncio.run(jb.run_job_blocking(lambda: "ok")) == "ok"
    _drain()


def test_context_and_kwargs_propagate():
    var = contextvars.ContextVar("v45_probe", default="unset")
    var.set("lease-token")

    def work(a, *, b):
        return var.get(), a, b, threading.current_thread().name

    got = asyncio.run(jb.run_job_blocking(work, 1, b=2))
    assert got[:3] == ("lease-token", 1, 2)
    assert got[3].startswith("jarvis-job-blocking")
    _drain()


def test_error_mapping_unchanged_and_busy_attrs(monkeypatch):
    def boom():
        raise ValueError("original failure")

    with pytest.raises(ValueError, match="original failure"):
        asyncio.run(jb.run_job_blocking(boom))
    _drain()
    assert jb.JobBlockingBusy.code == "job_blocking_busy"
    assert jb.JobBlockingBusy.retryable is True
    assert issubclass(jb.JobBlockingBusy, RuntimeError)


def test_env_clamp_and_invalid_fallback(monkeypatch):
    monkeypatch.setenv("JARVIS_JOB_MAX_BLOCKING_IN_FLIGHT", "0")
    assert jb._max_in_flight() == 1
    monkeypatch.setenv("JARVIS_JOB_MAX_BLOCKING_IN_FLIGHT", "9999")
    assert jb._max_in_flight() == 64
    monkeypatch.setenv("JARVIS_JOB_MAX_BLOCKING_IN_FLIGHT", "garbage")
    assert jb._max_in_flight() == 8
    monkeypatch.delenv("JARVIS_JOB_MAX_BLOCKING_IN_FLIGHT")
    assert jb._max_in_flight() == 8


def test_no_bare_to_thread_left_in_three_faces():
    for rel in MIGRATED:
        src = (ROOT / rel).read_text()
        assert "await asyncio.to_thread" not in src, rel
        assert "run_job_blocking" in src, rel
    # scheduler core retained deliberately (see module docstring)
    core = (ROOT / "src/tasks/local_scheduler.py").read_text()
    # 2 code sites (enqueue_async/heartbeat_async) + 1 docstring mention
    assert core.count("await asyncio.to_thread(") == 3
