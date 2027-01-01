"""Route I/J v16: queue backpressure and duplicate-delivery faults.

True-run against the real LocalScheduler queue (on-disk SQLite),
probed 2026-12-31 before writing:

- concurrent producer flood vs max_queue: exactly max_queue
  admitted, the rest raise QueueFull, no overshoot and no raw
  sqlite lock errors leak to producers; admitted jobs each run
  exactly once when drained;
- full queue: normal priority rejected, critical admitted only
  into the reserve, then critical rejected too; a duplicate
  enqueue of an already-active job_key still returns the existing
  id while full (idempotency precedes admission);
- duplicate-delivery storm: 30 threads enqueue the same job_key,
  one id, one row, handler side effect happens exactly once;
  duplicate while running returns same id without a second run;
  after completion the same key may be enqueued again as a new
  job (dedup window is the active lifetime, stated explicitly);
- concurrency backpressure: max_concurrency=2 with 6 slow jobs
  peaks at exactly 2 in flight, all complete;
- drain recovery: after a full queue drains, admission reopens;
  a completed job is never redelivered by a fresh scheduler
  instance on the same DB (restart), while a pending one is.
"""
from __future__ import annotations

import asyncio
import sqlite3
import threading
import time

import pytest

from src.tasks.local_scheduler import LocalScheduler, QueueFull


def _scheduler(db, **kw):
    kw.setdefault("tick_seconds", 0.05)
    kw.setdefault("host_lease_seconds", 86400)
    kw.setdefault("audit_sink", lambda *a: None)
    return LocalScheduler(str(db), **kw)


def _rows(db):
    conn = sqlite3.connect(str(db))
    try:
        return conn.execute(
            "SELECT id, job_key, status FROM local_jobs"
            " ORDER BY id").fetchall()
    finally:
        conn.close()


async def _drain(sched, predicate, *, timeout=25.0):
    task = asyncio.create_task(sched.run())
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            await asyncio.sleep(0.1)
        return predicate()
    finally:
        sched.stop()
        await asyncio.wait_for(task, 10)


def test_producer_flood_exact_admission_no_overshoot(tmp_path):
    db = tmp_path / "q.db"
    sched = _scheduler(db, max_queue=10)
    ran = []

    async def job(n=None, **kw):
        ran.append(n)
        return {"ok": True}

    sched.register("job", job, reentrant=True)
    outcomes = []

    def produce(i):
        try:
            sched.enqueue("job", job_key=f"k{i}",
                          payload={"n": i},
                          concurrency_key=f"ck{i}")
            outcomes.append("ok")
        except QueueFull:
            outcomes.append("full")
        except Exception as exc:  # lock errors must not leak
            outcomes.append(f"err:{type(exc).__name__}")

    threads = [threading.Thread(target=produce, args=(i,))
               for i in range(40)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert outcomes.count("ok") == 10, outcomes
    assert outcomes.count("full") == 30, outcomes
    assert len(_rows(db)) == 10

    done = asyncio.run(_drain(
        sched,
        lambda: all(r[2] == "completed" for r in _rows(db))))
    assert done, _rows(db)
    assert len(ran) == 10
    assert len(set(ran)) == 10  # each admitted job exactly once


def test_full_queue_critical_reserve_and_dup_still_idempotent(
        tmp_path):
    db = tmp_path / "q.db"
    sched = _scheduler(db, max_queue=10)

    async def job(payload=None, **kw):
        return {"ok": True}

    sched.register("job", job, reentrant=True)
    first = sched.enqueue("job", job_key="first")
    for i in range(9):
        sched.enqueue("job", job_key=f"fill{i}")
    with pytest.raises(QueueFull):
        sched.enqueue("job", job_key="normal-overflow")
    # duplicate of an active key: idempotent return, not QueueFull
    assert sched.enqueue("job", job_key="first") == first
    # critical may use the reserve (max(1, ceil(10/10)) == 1)
    assert sched.critical_reserve == 1
    sched.enqueue("job", job_key="crit1", priority="critical")
    with pytest.raises(QueueFull):
        sched.enqueue("job", job_key="crit2", priority="critical")
    assert len(_rows(db)) == 11


def test_duplicate_storm_one_row_one_side_effect(tmp_path):
    db = tmp_path / "q.db"
    sched = _scheduler(db)
    effects = []

    async def job(payload=None, **kw):
        effects.append(1)
        await asyncio.sleep(0.4)
        return {"ok": True}

    sched.register("job", job, reentrant=True)
    ids = []

    def dup():
        ids.append(sched.enqueue("job", job_key="same"))

    threads = [threading.Thread(target=dup) for _ in range(30)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(set(ids)) == 1, ids
    assert len(_rows(db)) == 1

    async def scenario():
        task = asyncio.create_task(sched.run())
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and not effects:
                await asyncio.sleep(0.05)
            assert effects == [1]  # running now
            # duplicate delivery while running: same id, no rerun
            assert sched.enqueue("job", job_key="same") == ids[0]
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                if _rows(db)[0][2] == "completed":
                    break
                await asyncio.sleep(0.05)
            assert _rows(db)[0][2] == "completed"
            await asyncio.sleep(0.5)
            assert effects == [1]  # exactly one side effect
        finally:
            sched.stop()
            await asyncio.wait_for(task, 10)

    asyncio.run(scenario())
    # dedup window ends at completion: same key is a new job
    new_id = sched.enqueue("job", job_key="same")
    assert new_id != ids[0]
    assert len(_rows(db)) == 2


def test_concurrency_cap_is_real_backpressure(tmp_path):
    db = tmp_path / "q.db"
    sched = _scheduler(db, max_concurrency=2)
    current = [0]
    peak = [0]
    done = []

    async def slow(n=None, **kw):
        current[0] += 1
        peak[0] = max(peak[0], current[0])
        await asyncio.sleep(0.3)
        current[0] -= 1
        done.append(n)

    sched.register("slow", slow, reentrant=True)
    for i in range(6):
        sched.enqueue("slow", payload={"n": i},
                      concurrency_key=f"ck{i}")
    ok = asyncio.run(_drain(sched, lambda: len(done) == 6))
    assert ok, done
    assert peak[0] == 2, peak  # capped, but actually parallel
    assert sorted(done) == list(range(6))


def test_drain_reopens_admission_and_restart_no_redelivery(
        tmp_path):
    db = tmp_path / "q.db"
    sched = _scheduler(db, max_queue=3)
    ran = []

    async def job(n=None, **kw):
        ran.append(n)
        return {"ok": True}

    sched.register("job", job, reentrant=True)
    for i in range(3):
        sched.enqueue("job", job_key=f"d{i}", payload={"n": i},
                      concurrency_key=f"ck{i}")
    with pytest.raises(QueueFull):
        sched.enqueue("job", job_key="overflow")
    ok = asyncio.run(_drain(
        sched,
        lambda: all(r[2] == "completed" for r in _rows(db))))
    assert ok, _rows(db)
    assert sorted(ran) == [0, 1, 2]
    # admission reopens after drain
    sched.enqueue("job", job_key="after-drain", payload={"n": 9},
                  concurrency_key="ck9")

    # restart: fresh instance, completed rows never redelivered,
    # the pending after-drain job is delivered exactly once
    sched2 = _scheduler(db, max_queue=3)
    sched2.register("job", job, reentrant=True)
    ok = asyncio.run(_drain(
        sched2,
        lambda: all(r[2] == "completed" for r in _rows(db))))
    assert ok, _rows(db)
    assert sorted(ran) == [0, 1, 2, 9], ran
