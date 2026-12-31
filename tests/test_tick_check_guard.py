"""tick-check: LocalScheduler._tick + checkpointer tick residual shapes."""
from __future__ import annotations

import asyncio

import pytest

from src.reliability.checkpointer import BackgroundVerifier, CheckpointStats
from src.tasks.local_scheduler import LocalScheduler

SECRET = "sk-tick-secret-123"


def _bare_scheduler():
    sch = object.__new__(LocalScheduler)
    sch._ticks = 0
    sch._active = set()
    sch._shedding = False
    sch._shed_deferred = 0
    sch._load_shed_fn = lambda: False
    sch._renew_host_lease_if_due = lambda: None
    sch.recover_expired_leases = lambda: None
    sch._count_due_non_critical = lambda: 0
    sch._claim_due = lambda slots, only_job_names=None: []
    sch._concurrency_cap = lambda: 2
    sch._executed = []

    async def execute(job):
        sch._executed.append(job)

    sch._execute = execute
    return sch


def test_local_tick_shed_flag_and_deferred_count_judged():
    sch = _bare_scheduler()
    sch._load_shed_fn = lambda: "false"
    claimed = []

    async def db(fn, *a, **k):
        if fn is sch._claim_due:
            claimed.append(k)
            return []
        if fn is sch._count_due_non_critical:
            return {"api_key": SECRET}
        return None

    sch._db_write = db
    asyncio.run(sch._tick())
    assert sch._shedding is False
    assert claimed and claimed[0].get("only_job_names") is None

    sch._load_shed_fn = lambda: True
    asyncio.run(sch._tick())  # container deferred count must not crash tick
    assert sch._shedding is True
    assert sch._shed_deferred == 0


def test_local_tick_garbage_claim_never_executes():
    for garbage in ("abc", {"id": 1}, 42, None):
        sch = _bare_scheduler()

        async def db(fn, *a, _g=garbage, **k):
            return _g if fn is sch._claim_due else None

        sch._db_write = db
        asyncio.run(sch._tick())
        assert sch._executed == []

    sch = _bare_scheduler()

    async def db(fn, *a, **k):
        if fn is sch._claim_due:
            return ["x", {"id": 7}, None, {"id": 8}]
        return None

    sch._db_write = db

    async def run():
        await sch._tick()
        await asyncio.sleep(0.05)

    asyncio.run(run())
    assert [j["id"] for j in sch._executed] == [7, 8]


def test_local_tick_tampered_counters_and_cap_do_not_crash():
    sch = _bare_scheduler()
    sch._ticks = {"api_key": SECRET}
    sch._shed_deferred = "x"
    sch._concurrency_cap = lambda: {"api_key": SECRET}

    async def db(fn, *a, **k):
        return [] if fn is sch._claim_due else None

    sch._db_write = db
    asyncio.run(sch._tick())
    assert isinstance(sch._ticks, int) and sch._ticks >= 1

    sch._active = "garbage"
    sch._concurrency_cap = lambda: 2
    asyncio.run(sch._tick())


def test_checkpointer_record_shapes_cleaned():
    s = CheckpointStats()
    s.record_tick({"api_key": SECRET, "checkpoint_count": 999,
                   "uncovered_events": 0})
    snap = s.snapshot()
    assert SECRET not in repr(snap)
    assert snap["last_coverage"].get("checkpoint_count") == 999

    s = CheckpointStats()
    s.record_incremental({
        "events_checked": 1, "segment_verified": False,
        "failures": {"api_key": SECRET},
        "new_checkpoint_id": {"x": SECRET}})
    snap = s.snapshot()
    assert SECRET not in repr(snap)
    assert snap["checkpoints_written"] == 0
    assert snap["segment_failures"] == 1

    s = CheckpointStats()
    s.record_rolling({"events_reverified": 1, "failures": "false"})
    assert s.snapshot()["segment_failures"] == 0
    s.record_rolling({"events_reverified": 1,
                      "failures": [{"api_key": SECRET}]})
    snap = s.snapshot()
    assert snap["segment_failures"] == 1
    assert SECRET not in repr(snap)


def test_checkpointer_record_error_never_raises_or_echoes():
    class EvilExc(Exception):
        def __str__(self):
            raise RuntimeError(SECRET)

    s = CheckpointStats()
    s.record_error(EvilExc())
    assert SECRET not in repr(s.snapshot())
    s.record_error(RuntimeError(SECRET * 100))
    err = s.snapshot()["last_error"] or ""
    assert SECRET not in err and len(err) <= 200


class _Store:
    def __init__(self, inc, rol, cov):
        self.inc, self.rol, self.cov = inc, rol, cov

    def verify_incremental(self, max_events=None):
        return self.inc

    def verify_rolling(self, budget_events=None, max_age_sec=None):
        return self.rol

    def verification_coverage(self):
        return self.cov


def _verifier(store):
    return BackgroundVerifier(lambda: store, rolling_every_n_ticks=1)


_OK_INC = {"segment_verified": True, "events_checked": 1}
_OK_COV = {"uncovered_events": 0, "invalid_checkpoint_count": 0,
           "rooted_at_genesis": True}


def test_checkpointer_tick_non_dict_results_single_status():
    v = _verifier(_Store(dict(_OK_INC), ["x"], dict(_OK_COV)))
    out = v.tick()
    snap = v.stats.snapshot()
    assert out["status"] == "failed"
    assert snap["ticks"] == 1
    assert snap["status_counts"] == {"failed": 1}

    v = _verifier(_Store(dict(_OK_INC), {"failures": []}, "garbage"))
    out = v.tick()
    snap = v.stats.snapshot()
    assert out["status"] == "degraded"
    assert snap["status_counts"] == {"degraded": 1}
    assert snap["tick_errors"] == 0


def test_checkpointer_tick_output_and_ctor_no_secret_echo():
    v = _verifier(_Store(
        dict(_OK_INC, api_key=SECRET),
        {"failures": [], "api_key": SECRET},
        dict(_OK_COV, api_key=SECRET)))
    out = v.tick()
    assert out["status"] == "ok"
    assert SECRET not in repr(out)
    assert SECRET not in repr(v.stats.snapshot())

    with pytest.raises(Exception) as ei:
        BackgroundVerifier(lambda: None,
                           segment_events={"api_key": SECRET})
    assert SECRET not in str(ei.value)
    with pytest.raises(Exception):
        BackgroundVerifier("not-callable")
