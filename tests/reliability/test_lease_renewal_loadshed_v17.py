"""Route I/J v17: host-lease renewal failure + load-shed degradation.

True-run against the real LocalScheduler (on-disk SQLite) and the real
gateway LoadShedder, probed 2026-12-31 before writing:

- renewal failure is fail-closed in every shape: token taken over by a
  successor, lease row deleted, no token held, and expiry inside the
  one-lease takeover window all raise SchedulerHostLeaseLost;
- a running scheduler whose lease is taken over stops claiming: run()
  raises, due jobs stay pending unexecuted (never double-run), and the
  successor host can then run them exactly once;
- load-shed degradation in the scheduler: while the shed signal is on,
  non-critical jobs are deferred (stay pending, shed_deferred counts,
  never dead-lettered) while critical reminder jobs still run; when
  the signal clears, deferred jobs resume and complete;
- gateway LoadShedder: sheddable paths shed with a reason under load,
  critical probe/approval paths never shed, and recovery hysteresis
  keeps shedding until signals fall below recover_factor, then
  auto-recovers without restart.
"""
from __future__ import annotations

import asyncio
import sqlite3
import time

import pytest

from src.gateway.load_shed import LoadShedder
from src.tasks.local_scheduler import (
    LocalScheduler,
    SchedulerHostLeaseLost,
)


def _scheduler(db, **kw):
    kw.setdefault("tick_seconds", 0.05)
    kw.setdefault("audit_sink", lambda *a: None)
    return LocalScheduler(str(db), **kw)


def _rows(db):
    conn = sqlite3.connect(str(db))
    try:
        return conn.execute(
            "SELECT job_name, status FROM local_jobs ORDER BY id"
        ).fetchall()
    finally:
        conn.close()


def _force_renew(sched):
    sched._host_lease_renewed_at = None
    sched._renew_host_lease_if_due()


def test_renewal_failure_shapes_all_fail_closed(tmp_path):
    # takeover: successor token in the row
    db = tmp_path / "takeover.db"
    s = _scheduler(db, host_lease_seconds=60)
    s._acquire_host_lease()
    conn = sqlite3.connect(str(db))
    conn.execute(
        "UPDATE local_scheduler_host_lease SET token='successor'")
    conn.commit()
    conn.close()
    with pytest.raises(SchedulerHostLeaseLost):
        _force_renew(s)

    # deleted row
    db = tmp_path / "deleted.db"
    s = _scheduler(db, host_lease_seconds=60)
    s._acquire_host_lease()
    conn = sqlite3.connect(str(db))
    conn.execute("DELETE FROM local_scheduler_host_lease")
    conn.commit()
    conn.close()
    with pytest.raises(SchedulerHostLeaseLost):
        _force_renew(s)

    # no token held at all
    s = _scheduler(tmp_path / "notoken.db", host_lease_seconds=60)
    with pytest.raises(SchedulerHostLeaseLost):
        s._renew_host_lease_if_due()

    # healthy renewal still works and extends expiry
    db = tmp_path / "healthy.db"
    s = _scheduler(db, host_lease_seconds=60)
    s._acquire_host_lease()
    before = s.host_lease_status()["expires_at"]
    time.sleep(0.02)
    _force_renew(s)
    assert s.host_lease_status()["held_by_self"] is True
    assert s.host_lease_status()["expires_at"] >= before


def test_lease_takeover_stops_claiming_successor_runs_once(tmp_path):
    db = tmp_path / "run.db"
    ran = []

    async def handler(**kw):
        ran.append(1)
        return {"ok": True}

    async def scenario():
        sched = _scheduler(db, host_lease_seconds=0.9)
        sched.register("work.job", handler, reentrant=True)
        sched.enqueue("work.job", job_key="k1")
        task = asyncio.create_task(sched.run())
        # let it acquire + claim/finish or at least start, then take
        # over the lease row as a successor would after expiry
        await asyncio.sleep(0.3)
        conn = sqlite3.connect(str(db))
        conn.execute(
            "UPDATE local_scheduler_host_lease SET token='successor',"
            " owner='successor'")
        conn.commit()
        conn.close()
        sched.enqueue("work.job", job_key="k2")
        with pytest.raises(SchedulerHostLeaseLost):
            await asyncio.wait_for(task, timeout=10)
        return sched

    asyncio.run(scenario())
    rows = dict()
    for _name, status in _rows(db):
        rows.setdefault(status, 0)
        rows[status] += 1
    # k2 was never claimed by the deposed host: still pending
    assert rows.get("pending", 0) == 1

    # successor lease lapses; next host acquires and runs pending once
    conn = sqlite3.connect(str(db))
    conn.execute(
        "UPDATE local_scheduler_host_lease"
        " SET expires_at='2000-01-01T00:00:00'")
    conn.commit()
    conn.close()
    async def successor():
        sched = _scheduler(db, host_lease_seconds=60)
        sched.register("work.job", handler, reentrant=True)
        task = asyncio.create_task(sched.run())
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if all(st == "completed" for _, st in _rows(db)):
                break
            await asyncio.sleep(0.05)
        sched.stop()
        await asyncio.wait_for(task, timeout=10)

    asyncio.run(successor())
    assert all(st == "completed" for _, st in _rows(db))
    assert len(ran) == 2  # k1 once + k2 once, no double-run


def test_scheduler_loadshed_defers_noncritical_runs_critical(tmp_path):
    db = tmp_path / "shed.db"
    shedding = {"on": True}
    ran = []

    def make(name):
        async def handler(**kw):
            ran.append(name)
            return {"ok": True}
        return handler

    async def scenario():
        sched = _scheduler(
            db, host_lease_seconds=60,
            load_shed_fn=lambda: shedding["on"])
        sched.register("jarvis.reminder.fire", make("critical"),
                       reentrant=True)
        sched.register("routine.backup", make("routine"),
                       reentrant=True)
        sched.enqueue("jarvis.reminder.fire", job_key="c1")
        sched.enqueue("routine.backup", job_key="r1")
        task = asyncio.create_task(sched.run())
        await asyncio.sleep(0.8)
        # critical ran under shed; routine deferred, still pending
        assert ran == ["critical"]
        statuses = dict(_rows(db))
        assert statuses["jarvis.reminder.fire"] == "completed"
        assert statuses["routine.backup"] == "pending"
        assert sched.shed_status()["shed_deferred"] >= 1
        # signal clears: deferred job resumes without restart
        shedding["on"] = False
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if dict(_rows(db))["routine.backup"] == "completed":
                break
            await asyncio.sleep(0.05)
        sched.stop()
        await asyncio.wait_for(task, timeout=10)

    asyncio.run(scenario())
    assert ran == ["critical", "routine"]


def test_gateway_shedder_critical_never_shed_hysteresis():
    shedder = LoadShedder(
        max_in_flight=10, max_queue_depth=100,
        max_rss_bytes=10 ** 12,
        queue_depth_fn=lambda: 0, rss_fn=lambda: 0)
    shedder.set_in_flight(50)
    shed, reason = shedder.should_shed("/v1/chat/completions", "POST")
    assert shed is True
    assert reason == "in_flight"
    # critical paths never shed, even at 5x the cap
    assert shedder.should_shed("/v1/health")[0] is False
    assert shedder.should_shed("/v1/ready")[0] is False
    assert shedder.should_shed("/v1/approvals/abc", "POST")[0] is False
    # hysteresis: back at cap is not enough, must fall below 0.8x
    shedder.set_in_flight(9)
    assert shedder.should_shed("/v1/chat/completions", "POST")[0] is True
    shedder.set_in_flight(7)
    assert shedder.should_shed("/v1/chat/completions", "POST")[0] is False
    status = shedder.status()
    assert status["shedding"] is False
    assert status["shed_total"] >= 1


def test_shed_signal_failure_does_not_kill_scheduler(tmp_path):
    db = tmp_path / "signal.db"
    ran = []

    async def handler(**kw):
        ran.append(1)
        return {"ok": True}

    def broken_signal():
        raise RuntimeError("signal down")

    async def scenario():
        sched = _scheduler(db, host_lease_seconds=60,
                           load_shed_fn=broken_signal)
        sched.register("work.job", handler, reentrant=True)
        sched.enqueue("work.job", job_key="k1")
        task = asyncio.create_task(sched.run())
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if _rows(db) and _rows(db)[0][1] == "completed":
                break
            await asyncio.sleep(0.05)
        sched.stop()
        await asyncio.wait_for(task, timeout=10)

    asyncio.run(scenario())
    assert ran == [1]
