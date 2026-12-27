"""dispatch-check guards: queue + paperclip dispatch shape sole authority."""
import math

import pytest

import src.gateway.a2a as a2a
from src.gateway.a2a import DispatchQueue
from src.integrations.paperclip.task_dispatch import (
    DispatchError, TaskDispatchStore)


@pytest.fixture(autouse=True)
def _state(monkeypatch):
    store = {"dispatch_overflow": []}
    monkeypatch.setattr(a2a, "load_state", lambda: store)
    monkeypatch.setattr(a2a, "save_state", lambda s: store.update(s))
    monkeypatch.setattr(a2a, "_governance_dispatch_blocked", lambda: False)
    return store


def test_queue_ctor_garbage_defaults_not_crash():
    q = DispatchQueue("x", float("nan"))
    assert q.max_concurrency == a2a.DISPATCH_MAX_CONCURRENCY
    assert q.max_queue == a2a.DISPATCH_MAX_QUEUE
    q2 = DispatchQueue(True, -5)
    assert q2.max_concurrency == a2a.DISPATCH_MAX_CONCURRENCY
    assert q2.max_queue == 0


def test_queue_submit_shape_and_duplicate():
    q = DispatchQueue()
    with pytest.raises(ValueError):
        q.submit("junk")
    r = q.submit({"id": ["x"], "token": "sek",
                  "created_at_epoch": float("nan"),
                  "nested": {"api_key": "k", "ok": 1}})
    assert isinstance(r["id"], str) and r["id"]
    item = q.start_next()
    assert item["id"] == r["id"]
    assert "token" not in item and "api_key" not in item["nested"]
    assert math.isfinite(item["_submitted_epoch"])
    q.finish(r["id"])
    a = q.submit({"id": "  dup  "})
    b = q.submit({"id": "dup"})
    assert a["id"] == b["id"] == "dup" and b.get("duplicate") is True
    assert q.status()["queued"] == 1
    assert q.start_by_id(["dup"]) is None
    assert q.start_by_id(" dup ")["id"] == "dup"
    assert q.finish(["dup"]) is None
    assert q.finish("dup")["id"] == "dup"


def test_queue_overflow_garbage_state(_state):
    _state["dispatch_overflow"] = "junk"
    q = DispatchQueue(1, 0)
    r = q.submit({"id": "ov", "secret": "s"})
    assert r["state"] == "overflow"
    assert _state["dispatch_overflow"][0]["id"] == "ov"
    assert "secret" not in _state["dispatch_overflow"][0]
    _state["dispatch_overflow"] = [{"id": ["bad"]}, "junk", {"id": "good"}]
    assert q.status()["overflow"] == 1
    q2 = DispatchQueue(1, 5)
    q2.submit({"id": "run"})
    assert q2.start_next()["id"] == "run"
    q2.finish("run")
    assert q2.status()["queued"] == 1
    assert q2.start_next()["id"] == "good"


def test_paperclip_shape(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_PAPERCLIP_DISPATCH_ENABLED", "1")
    s = TaskDispatchStore(str(tmp_path / "d.db"))
    with pytest.raises(DispatchError):
        s.request_wake(task_id=["x"])
    w = s.request_wake(task_id=" t ", now=float("nan"),
                       actor={"token": 1}, force_fresh="false")
    assert w["task_id"] == "t" and w["actor"] == ""
    assert math.isfinite(w["requested_at"])
    w2 = s.request_wake(task_id="t", now="banana", force_fresh="false")
    assert w2["coalesced"] is True  # "false" is not fresh
    c = s.claim_dispatch(task_id="t", approval_state=["approved"],
                         now=float("inf"))
    assert c["claimed"] is False and c["reason"] == "approval_pending"
    c2 = s.claim_dispatch(task_id="t", approval_state="approved",
                          now=float("inf"))
    assert c2["claimed"] is True
    assert math.isfinite(c2["claim"]["claimed_at"])
    with pytest.raises(DispatchError):
        s.settle(run_id=c2["claim"]["run_id"], outcome=["completed"])
    done = s.settle(run_id=c2["claim"]["run_id"], outcome="completed",
                    error={"token": 1}, now="banana")
    assert done["error"] is None and math.isfinite(done["settled_at"])
    assert s.watchdog_scan(now=float("nan"))["expired_count"] == 0
    assert s.status(task_id=["t"])["task_id"] == ""
