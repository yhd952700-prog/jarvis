"""schedule-check-d guard: gateway scheduler presentation,
external followup due, scheduler retry params fail-closed."""
from types import SimpleNamespace

import pytest


def _app(scheduler):
    host = SimpleNamespace(scheduler=scheduler)
    return SimpleNamespace(state=SimpleNamespace(
        local_scheduler_host=host))


def test_status_collect_scheduler_fake_alive_and_secret():
    from src.gateway.status import _collect_queue, _collect_scheduler

    class Sched:
        running = "false"

        def registered_jobs(self):
            return [{"api_key": "SECRET1"}, "job-a"] + ["x" * 5000] * 3

        def stats(self):
            return {"pending": "3", "api_key": "SECRET2",
                    "retry_wait": -5}

        def queue_status(self):
            return {"by_priority": {"api_key": "SECRET3"},
                    "active": "false", "max_queue": 10 ** 30,
                    "critical_reserve": True}

        def dead_letter_count(self):
            return "7"

    section = _collect_scheduler(_app(Sched()))
    assert section["running"] is False
    assert section["status"] != "alive"
    assert "SECRET" not in repr(section)
    queue = _collect_queue(section)
    assert "SECRET" not in repr(queue)
    assert queue["depth"] >= 0
    assert queue["active"] == 0
    assert queue["max_queue"] <= 10 ** 9


def test_status_collect_scheduler_exception_no_echo():
    from src.gateway.status import _collect_scheduler

    class Sched:
        running = True

        def registered_jobs(self):
            raise RuntimeError("SECRET4 boom")

    section = _collect_scheduler(_app(Sched()))
    assert "SECRET4" not in repr(section)


def test_health_scheduler_readiness_fake_flags():
    from src.gateway.health import _scheduler_readiness

    host = SimpleNamespace(
        running="false", start_error={"api_key": "SECRET5"},
        reason="x" * 5000)
    check, _ = _scheduler_readiness(host, None, True)
    assert check["running"] is False
    assert "SECRET5" not in repr(check)
    assert len(check.get("reason", "")) <= 500
    # wired garbage string must not fabricate state
    check2, _ = _scheduler_readiness(host, None, "false")
    assert check2 is None


def test_external_reschedule_garbage_due(tmp_path):
    from src.ai.external_requests import (
        ExternalRequestError, reschedule_followup)

    for bad in (True, "1893456000", 10 ** 30, float("inf")):
        with pytest.raises(ExternalRequestError, match="due_at"):
            reschedule_followup("r1", space_id="s1", due_at=bad,
                                path=tmp_path / "x.json")


def test_external_stock_bool_due_rejected(tmp_path):
    import json

    from src.ai.external_requests import ExternalRequestError, _load

    req = {k: None for k in (
        "id", "space_id", "status", "contact", "lines", "draft",
        "followup_due_at", "below_floor")}
    req.update(contact={}, lines=[], draft={},
               followup_due_at=True)
    path = tmp_path / "x.json"
    path.write_text(json.dumps(
        {"profiles": {}, "requests": [req]}), encoding="utf-8")
    with pytest.raises(ExternalRequestError):
        _load(path)


def test_retry_params_garbage_no_hang():
    from src.gateway.main import _start_scheduler_with_retry

    class Host:
        start_error = "handshake"
        handshake_exhausted = "false"

        def start(self, loop=None):
            return False

    host, outcome = _start_scheduler_with_retry(
        loop=None, stop_event=SimpleNamespace(is_set=lambda: False),
        retry_budget_s=float("inf"), retry_pause_s=-1,
        host_factory=Host, clock=lambda: 0.0,
        sleep=lambda s: (_ for _ in ()).throw(AssertionError(s)))
    assert outcome == "failed"
