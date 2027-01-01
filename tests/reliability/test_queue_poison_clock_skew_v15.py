"""Route I/J v15: queue poison-message and clock-skew faults.

True-run against the real LocalScheduler queue (on-disk SQLite,
injectable ``now_fn`` clock), probed 2026-12-31:

- poison handler (always raises): retries exhaust to dead letter,
  healthy job behind it still completes (no head-of-line block),
  dead-letter hook fires exactly once with attempts == max;
- poison rows (corrupt payload JSON, unregistered handler name):
  dead-letter on first claim, tick loop survives, healthy completes;
- frozen clock: a failed job in retry_wait is NOT hot-looped --
  attempts stay put until the clock actually advances past backoff;
- clock jumps forward past run_at: future job runs exactly once;
- clock jumps backward: a live lease is not stolen by
  recover_expired_leases; once the clock is corrected past expiry
  the row is recovered;
- garbage clock (now_fn raises / out-of-range year): judged clock
  falls back to real UTC, enqueue + execute still work;
- producer clock skew (run_at stamped a day in the past): job is
  due immediately, not stuck.

Note (probe finding): advancing the fake clock in steps larger
than the host lease makes the incumbent fail-closed by design
(ci35 takeover window); tests therefore use a long host lease.
"""
from __future__ import annotations

import asyncio
import sqlite3
import time
from datetime import UTC, datetime, timedelta

from src.tasks.local_scheduler import LocalScheduler

T0 = datetime(2026, 12, 31, 12, 0, tzinfo=UTC)


def _scheduler(db, clock, **kw):
    kw.setdefault("tick_seconds", 0.05)
    kw.setdefault("lease_seconds", 3600)
    kw.setdefault("host_lease_seconds", 86400)
    kw.setdefault("audit_sink", lambda *a: None)
    return LocalScheduler(str(db), now_fn=lambda: clock[0], **kw)


def _rows(db):
    conn = sqlite3.connect(str(db))
    try:
        return conn.execute(
            "SELECT id, job_name, status, attempts, last_error"
            " FROM local_jobs ORDER BY id").fetchall()
    finally:
        conn.close()


async def _run_until(sched, predicate, *, timeout=20.0, step=None):
    task = asyncio.create_task(sched.run())
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            if step is not None:
                step()
            await asyncio.sleep(0.1)
        return predicate()
    finally:
        sched.stop()
        await asyncio.wait_for(task, 10)


def test_poison_exhausts_to_dead_letter_healthy_not_blocked(tmp_path):
    db = tmp_path / "q.db"
    clock = [T0]
    sched = _scheduler(db, clock)
    calls, hooks = [], []

    async def poison(payload=None, **kw):
        calls.append("poison")
        raise RuntimeError("boom-poison")

    async def healthy(payload=None, **kw):
        calls.append("healthy")
        return {"ok": True}

    sched.register("poison", poison, reentrant=True)
    sched.register("healthy", healthy, reentrant=True)
    sched.on_dead_letter(lambda info: hooks.append(info))
    sched.enqueue("poison", max_attempts=3, backoff_seconds=10,
                  backoff_multiplier=1.0, max_backoff_seconds=10)
    sched.enqueue("healthy")

    def advance():
        clock[0] += timedelta(seconds=30)

    done = asyncio.run(_run_until(
        sched,
        lambda: all(r[2] in ("completed", "dead") for r in _rows(db))
        and len(hooks) == 1,
        step=advance))
    assert done, _rows(db)
    rows = {r[1]: r for r in _rows(db)}
    assert rows["poison"][2] == "dead"
    assert rows["poison"][3] == 3
    assert "boom-poison" in rows["poison"][4]
    assert rows["healthy"][2] == "completed"
    assert calls.count("poison") == 3
    assert calls.count("healthy") == 1
    assert hooks[0]["job_name"] == "poison"
    assert hooks[0]["attempts"] == 3


def test_poison_rows_dead_letter_tick_survives(tmp_path):
    db = tmp_path / "q.db"
    clock = [T0]
    sched = _scheduler(db, clock)
    ran = []

    async def healthy(n=None, **kw):
        ran.append(n)
        return {"ok": True}

    sched.register("healthy", healthy, reentrant=True)
    sched.enqueue("healthy", payload={"n": 1})
    conn = sqlite3.connect(str(db))
    for key, name, payload in (
            ("corrupt-1", "healthy", "{not json"),
            ("ghost-1", "ghost-handler", "{}")):
        conn.execute(
            "INSERT INTO local_jobs (job_key, job_name, status, run_at,"
            " payload, attempts, max_attempts, created_at, updated_at)"
            " VALUES (?, ?, 'pending', ?, ?, 0, 2, ?, ?)",
            (key, name, T0.isoformat(), payload,
             T0.isoformat(), T0.isoformat()))
    conn.commit()
    conn.close()

    done = asyncio.run(_run_until(
        sched,
        lambda: all(r[2] in ("completed", "dead") for r in _rows(db))))
    assert done, _rows(db)
    statuses = sorted(r[2] for r in _rows(db))
    assert statuses == ["completed", "dead", "dead"]
    assert ran == [1]  # corrupt row never reached the handler


def test_frozen_clock_retry_wait_not_hot_looped(tmp_path):
    db = tmp_path / "q.db"
    clock = [T0]
    sched = _scheduler(db, clock)
    calls = []

    async def poison(payload=None, **kw):
        calls.append(1)
        raise RuntimeError("boom")

    sched.register("poison", poison, reentrant=True)
    sched.enqueue("poison", max_attempts=5, backoff_seconds=600,
                  backoff_multiplier=1.0, max_backoff_seconds=600)

    async def scenario():
        task = asyncio.create_task(sched.run())
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                rows = _rows(db)
                if rows and rows[0][2] == "retry_wait":
                    break
                await asyncio.sleep(0.1)
            assert _rows(db)[0][2] == "retry_wait"
            await asyncio.sleep(1.0)  # many ticks, clock frozen
            assert len(calls) == 1, calls  # no hot loop
            clock[0] += timedelta(seconds=601)
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and len(calls) < 2:
                await asyncio.sleep(0.1)
            assert len(calls) == 2  # retry fires once clock passes
        finally:
            sched.stop()
            await asyncio.wait_for(task, 10)

    asyncio.run(scenario())


def test_clock_jump_forward_runs_future_job_once(tmp_path):
    db = tmp_path / "q.db"
    clock = [T0]
    sched = _scheduler(db, clock)
    ran = []

    async def job(payload=None, **kw):
        ran.append(clock[0])

    sched.register("job", job, reentrant=True)
    sched.enqueue("job", run_at=T0 + timedelta(hours=1))

    async def scenario():
        task = asyncio.create_task(sched.run())
        try:
            await asyncio.sleep(0.8)
            assert ran == []  # not due before the jump
            clock[0] += timedelta(hours=2)  # NTP-style forward jump
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and not ran:
                await asyncio.sleep(0.1)
            assert len(ran) == 1
            await asyncio.sleep(0.5)
            assert len(ran) == 1  # exactly once, no replay storm
        finally:
            sched.stop()
            await asyncio.wait_for(task, 10)

    asyncio.run(scenario())


def test_clock_jump_backward_lease_not_stolen_then_recovered(tmp_path):
    db = tmp_path / "q.db"
    clock = [T0]
    sched = _scheduler(db, clock)

    async def job(payload=None, **kw):
        return None

    sched.register("job", job, reentrant=True)
    jid = sched.enqueue("job")
    conn = sqlite3.connect(str(db))
    conn.execute(
        "UPDATE local_jobs SET status='running', lease_expires_at=?,"
        " exec_started_at=?, reentrant=1 WHERE id=?",
        ((T0 + timedelta(seconds=60)).isoformat(), T0.isoformat(), jid))
    conn.commit()
    conn.close()

    clock[0] = T0 - timedelta(hours=1)  # clock jumps back
    assert sched.recover_expired_leases() == 0
    assert _rows(db)[0][2] == "running"  # live lease not stolen

    clock[0] = T0 + timedelta(hours=1)  # corrected past expiry
    assert sched.recover_expired_leases() == 1
    assert _rows(db)[0][2] in ("pending", "retry_wait")


def test_garbage_clock_falls_back_and_producer_skew_due(tmp_path):
    db = tmp_path / "q.db"

    def broken_clock():
        raise RuntimeError("clock source dead")

    sched = LocalScheduler(str(db), tick_seconds=0.05,
                           host_lease_seconds=86400,
                           audit_sink=lambda *a: None,
                           now_fn=broken_clock)
    ran = []

    async def job(n=None, **kw):
        ran.append(n)

    sched.register("job", job, reentrant=True)
    # producer stamped run_at a day in the past (skewed producer)
    sched.enqueue("job", run_at=datetime.now(UTC)
                  - timedelta(days=1), payload={"n": 7})
    done = asyncio.run(_run_until(
        sched, lambda: _rows(db) and _rows(db)[0][2] == "completed"))
    assert done, _rows(db)
    assert ran == [7]

    # out-of-range year also reads as real UTC, never crashes enqueue
    sched2 = LocalScheduler(
        str(tmp_path / "q2.db"), audit_sink=lambda *a: None,
        now_fn=lambda: datetime(1800, 1, 1, tzinfo=UTC))
    fallback = sched2.now()
    if fallback.tzinfo is None:
        fallback = fallback.replace(tzinfo=UTC)
    assert abs((fallback - datetime.now(UTC))
               .total_seconds()) < 60
