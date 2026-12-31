"""scheduler-check-b guards: residual scheduler shapes fail-closed."""
from __future__ import annotations

import threading
from types import SimpleNamespace

from src.gateway.warmup_schedule import (
    RequestActivity, run_steps_with_yield, wait_for_idle_window,
    wait_for_thread)
from src.tasks.local_scheduler import LocalScheduler


def _sched():
    return object.__new__(LocalScheduler)


_BASE = [1, "k", "job", '{"a": 1}', "pending",
         "2026-12-27T00:00:00+00:00", 0, 3, None, None,
         "2026-12-27T00:00:00+00:00", None, None, "job", 300, 0,
         None, "normal"]


def _row(**mut):
    row = list(_BASE)
    idx = {"id": 0, "job_key": 1, "job_name": 2, "payload": 3,
           "status": 4, "attempts": 6, "max_attempts": 7,
           "last_error": 8, "result": 9, "timeout": 14,
           "reentrant": 15, "space": 16}
    for key, value in mut.items():
        row[idx[key]] = value
    return tuple(row)


def test_job_row_bad_json_and_secret_do_not_poison_or_ride():
    s = _sched()
    job = s._job_from_row(_row(payload="{bad", result="{bad"),
                          now_epoch=1798370000.0)
    assert job["payload"] == {} and job["result"] is None
    job = s._job_from_row(
        _row(payload='{"api_key": "SECRET", "x": 1}',
             result='{"token": "SECRET", "y": 2}'),
        now_epoch=1798370000.0)
    assert "SECRET" not in repr(job)
    assert job["payload"] == {"x": 1}
    job = s._job_from_row(_row(payload="[1, 2]"),
                          now_epoch=1798370000.0)
    assert job["payload"] == {}


def test_job_row_garbage_fields_judged():
    s = _sched()
    job = s._job_from_row(
        _row(attempts="x", max_attempts=10 ** 30, timeout="inf",
             reentrant="false", job_name=b"\xff", status={"s": 1},
             space=b"sp", last_error={"secret": "E"}),
        now_epoch=1798370000.0)
    assert job["attempts"] == 0
    assert job["max_attempts"] <= 1_000_000
    assert job["timeout_seconds"] is None
    assert job["reentrant"] is False
    assert isinstance(job["job_name"], str)
    assert isinstance(job["status"], str)
    assert job["space_id"] is None
    assert "SECRET" not in repr(job).upper() or "E" not in repr(
        job["last_error"])
    assert s._job_from_row(_row(id="x"),
                           now_epoch=1798370000.0) is None
    assert s._job_from_row((1, 2), now_epoch=1798370000.0) is None


def test_list_limit_and_status_judged():
    # limit negative must not become sqlite LIMIT -1 (all rows);
    # garbage limit/status/space fail closed without crash.
    from src.common.scheduler_value import job_limit, job_status_or_none
    assert job_limit(-1) == 100
    assert job_limit("x") == 100
    assert job_limit(10 ** 9) == 500
    assert job_limit(10) == 10
    assert job_status_or_none({"s": 1}, ("pending",)) is None
    assert job_status_or_none("pending", ("pending",)) == "pending"
    assert job_status_or_none("nope", ("pending",)) is None


def test_gateway_scope_false_flags_do_not_bypass():
    from fastapi import HTTPException
    import pytest
    from src.gateway.ai_management import GoalViewer
    from src.gateway.scheduler_status import build_router

    class Fake:
        running = "false"
        db_path = {"secret": "DBSECRET"}
        def timing_status(self): return {"running": "false"}
        def registered_jobs(self): return ["a", {"secret": "J"}]
        def stats(self, space_id=None): return {"pending": "3"}
        def queue_status(self, space_id=None): return {"active": "x"}
        def dead_letter_count(self, space_id=None): return "7"
        def shed_status(self): return {"shedding": "false"}

    router = build_router()
    eps = {rt.path: rt.endpoint for rt in router.routes}
    req = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(
        local_scheduler_host=SimpleNamespace(scheduler=Fake()))))
    out = eps["/v1/scheduler/stats"](req, space_id=None, viewer=None)
    assert out["running"] is False
    assert "DBSECRET" not in repr(out) and "J" not in repr(
        out["registered_jobs"])
    member = GoalViewer(principal="alice", subtree=("alice",),
                        is_root="false", standalone="false")
    with pytest.raises(HTTPException) as exc:
        eps["/v1/scheduler/stats"](req, space_id=None, viewer=member)
    assert exc.value.status_code == 403
    with pytest.raises(HTTPException):
        eps["/v1/scheduler/stats"](req, space_id={"s": 1}, viewer=None)


def test_warmup_garbage_shapes_fail_closed():
    ev = threading.Event()
    run = lambda n, a: None  # noqa: E731
    assert run_steps_with_yield("ab", yield_seconds=0, stop_event=ev,
                                run_step=run) == 0
    assert run_steps_with_yield(None, yield_seconds=0, stop_event=ev,
                                run_step=run) == 0
    assert run_steps_with_yield(
        [("ok", lambda: None), "bad", ({"secret": 1}, lambda: None),
         ("x",), ("y", "not-callable")],
        yield_seconds=0, stop_event=ev, run_step=run) == 1
    assert run_steps_with_yield([("a", lambda: None)], yield_seconds=0,
                                stop_event=ev, run_step="nope") == 0
    assert run_steps_with_yield(
        [("a", lambda: None)], yield_seconds=0, stop_event=ev,
        run_step=run, before_step=lambda n: "false") == 0
    assert run_steps_with_yield([("a", lambda: None)], yield_seconds=0,
                                stop_event="x", run_step=run) == 0
    assert wait_for_thread("x", stop_event=ev,
                           timeout_seconds=0.01) is True
    assert wait_for_idle_window(
        "x", min_delay_seconds=0, quiet_seconds=0,
        max_defer_seconds=0, stop_event=ev) == "stopped"
    assert wait_for_idle_window(
        RequestActivity(), min_delay_seconds=0, quiet_seconds=0,
        max_defer_seconds=0, stop_event="x") == "stopped"
