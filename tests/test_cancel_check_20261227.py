"""Cancel-check guards (2026-12-27): garbage cancel shapes fail closed."""
from __future__ import annotations

import threading

import pytest

from src.ai.agent_runtime import AgentRuntime
from src.ai.governance_control import GovernanceControl
from src.tasks.local_scheduler import LocalScheduler
from src.tasks.reminders import ReminderStore


@pytest.fixture()
def sched(tmp_path):
    s = LocalScheduler(str(tmp_path / "s.db"), audit_sink=lambda *a: None)
    yield s
    s.close()


def _job(sched, key="k1"):
    async def handler():
        return "ok"

    sched.register("job", handler, reentrant=True)
    return sched.enqueue("job", job_key=key)


def test_cancel_job_garbage_never_cancels_real_job(sched):
    jid = _job(sched)
    for bad in (True, 1.9, "1", [jid], {"x": 1}, None, float("nan"), 0, -1):
        assert sched.cancel_job(bad) is None
    assert sched.get_job(jid)["status"] == "pending"
    assert sched.cancel_job(jid)["status"] == "cancelled"


def test_cancel_prefix_garbage_rejected(sched):
    jid = _job(sched, "rem:2")
    for bad in (["rem:"], 123, b"rem:", "   ", "", None, "x" * 9999):
        with pytest.raises(ValueError):
            sched.cancel_jobs_by_prefix(bad)
    assert sched.get_job(jid)["status"] == "pending"
    assert sched.cancel_jobs_by_prefix("rem:") == 1


def test_signal_and_checkpoint_garbage(sched):
    jid = _job(sched)
    assert sched._signal_cancel("12") == 0
    assert sched._signal_cancel(None) == 0
    assert sched._signal_cancel([jid, "x", True, 1.9, None]) == 0
    assert sched.is_cancel_requested(jid) is True
    for bad in ([jid], "x", True, 1.9, None):
        # None means "current job" (none here); garbage reads False.
        assert sched.is_cancel_requested(bad) is False
    sched._signal_cancel(list(range(1, 30001)))
    assert len(sched._cancel_requested) <= 10000


def test_request_stop_garbage():
    runtime = AgentRuntime.__new__(AgentRuntime)
    event = threading.Event()
    runtime._stop_events = {"g1": event, "bad": "not-event", 1: threading.Event()}
    for bad in (["g1"], {"x": 1}, "bad", True, 1, None, ""):
        assert runtime.request_stop(bad) is False
    assert event.is_set() is False
    assert runtime.request_stop("g1") is True
    assert event.is_set() is True


def test_reminder_store_cancel_garbage(tmp_path):
    store = ReminderStore(str(tmp_path / "r.db"))
    for args in (
        (["x"], "u", "2026-01-01"),
        ("r1", ["u"], "2026-01-01"),
        ("r1", "u", ["t"]),
        ("r1", "u", None),
        ("", "u", "2026-01-01"),
    ):
        assert store.cancel(*args) is False


def test_governance_cancel_confirmation_garbage(tmp_path):
    gov = GovernanceControl(tmp_path / "s.json", audit_fn=lambda *a, **k: None)

    def boom():
        raise RuntimeError("secret-token-abc123 in cancel")

    oid = gov.register_inflight(
        "op1", surface="x", cancellable=True, cancel_fn=boom)
    (result,) = gov._request_cancels([oid], actor="a")
    assert result["confirmed_stopped"] is False
    assert "secret-token" not in result["error"]
    gov._inflight["op2"] = {
        "surface": {"secret": 1}, "cancellable": "false",
        "cancel_fn": lambda: True, "state": "running",
    }
    (result,) = gov._request_cancels(["op2"], actor="a")
    assert result["cancellable"] is False
    assert result["confirmed_stopped"] is False
    assert result["surface"] == ""
    assert "op2" in gov._inflight
    assert gov._request_cancels("op1", actor="a") == []
    assert gov._request_cancels(None, actor="a") == []
    assert gov._request_cancels([["op1"]], actor="a") == []
