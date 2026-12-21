"""B21/B22 patch-overlap convergence (2026-12-21 shard 1).

B21: ai gate approvals live in the single workflow_approvals ledger
(kind='ai_gate'); the legacy ai_gate_approvals table is migrated and
dropped, and the workflow engine refuses to decide gate rows directly
(probation counting must not be bypassed).
B22: PushHub is a facade over the kernel EventBus single transport;
it keeps no subscriber registry / snapshot store of its own.
"""
from __future__ import annotations

import sqlite3

import pytest

from src.ai.approval import ApprovalWorkflow
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import StoreError, WorkflowStore


class _AuditStub:
    def __init__(self):
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


def _tables(path):
    with sqlite3.connect(str(path)) as conn:
        return {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}


def test_b21_gate_approval_lands_in_workflow_ledger_only(tmp_path):
    path = tmp_path / "ledger.db"
    wf = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    req = wf.submit(subject="s", action="a", requester="bot-1",
                    risk_level="HIGH", space_id="sp-1")
    assert "ai_gate_approvals" not in _tables(path)
    row = WorkflowStore(str(path)).get_approval(req.id)
    assert row is not None
    assert row["kind"] == "ai_gate"
    assert row["title"] == "s"
    assert row["operation"] == "a"
    assert row["submitted_by"] == "bot-1"
    assert row["risk_level"] == "HIGH"
    assert row["space_id"] == "sp-1"
    assert row["status"] == "pending"
    # Restart recovery reads the same single ledger.
    wf2 = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    assert wf2.status(req.id) == "pending"
    assert wf2.pending()[0].risk_level == "HIGH"
    decided = wf2.approve(req.id, "hughes", reason="ok")
    assert decided is not None and decided.status.value == "approved"
    row = WorkflowStore(str(path)).get_approval(req.id)
    assert row["status"] == "approved"
    assert row["decided_by"] == "hughes"
    assert row["comment"] == "ok"


def test_b21_legacy_gate_table_migrated_and_dropped(tmp_path):
    path = tmp_path / "ledger.db"
    with sqlite3.connect(str(path)) as conn:
        conn.execute(
            "CREATE TABLE ai_gate_approvals ("
            " approval_id TEXT PRIMARY KEY, subject TEXT, action TEXT,"
            " requester TEXT, risk_level TEXT, status TEXT,"
            " created_at TEXT, decided_at TEXT, decided_by TEXT,"
            " reason TEXT, space_id TEXT)")
        conn.execute(
            "INSERT INTO ai_gate_approvals VALUES"
            " ('apr_legacy1','old subj','old act','bot-9','MEDIUM',"
            "  'pending','2026-12-01T00:00:00+00:00',NULL,NULL,NULL,'sp-9')")
        conn.commit()
    wf = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    assert wf.status("apr_legacy1") == "pending"
    req = wf.get_request("apr_legacy1")
    assert req.subject == "old subj" and req.space_id == "sp-9"
    assert "ai_gate_approvals" not in _tables(path)
    row = WorkflowStore(str(path)).get_approval("apr_legacy1")
    assert row["kind"] == "ai_gate" and row["risk_level"] == "MEDIUM"


def test_b21_engine_refuses_direct_gate_decision(tmp_path):
    path = tmp_path / "ledger.db"
    wf = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    req = wf.submit(subject="s", action="a", requester="bot-1")
    runtime = WorkflowRuntime(store=WorkflowStore(str(path)))
    with pytest.raises(StoreError) as exc:
        runtime.apply_approval_decision(
            req.id, decision="approved", decided_by="hughes")
    assert exc.value.status_code == 409
    # Still pending: probation counting was not bypassed.
    assert wf.status(req.id) == "pending"


def test_b22_push_hub_rides_kernel_event_bus():
    from src.gateway.a2a import PushHub
    from src.kernels.event import EventBus

    bus = EventBus()
    hub = PushHub(maxsize=3, bus=bus)
    q = hub.subscribe()
    hub.publish("overview.snapshot", {"count": 1},
                audience={"owner": "alice", "space_ids": [], "bot_id": ""})
    event = q.get_nowait()
    assert event["type"] == "overview.snapshot"
    assert event["data"] == {"count": 1}
    # The single transport recorded it; no second bus history exists.
    history = bus.get_event_history(limit=10)
    assert [e.type for e in history] == ["push.overview.snapshot"]
    assert history[0].metadata["push_type"] == "overview.snapshot"
    # Snapshot replay / polling come from the bus pinned slot.
    q2 = hub.subscribe()
    replay = q2.get_nowait()
    assert replay["type"] == "overview.snapshot"
    assert hub.last_events()["overview.snapshot"]["data"] == {"count": 1}
    # Unsubscribe really detaches from the bus.
    hub.unsubscribe(q)
    hub.publish("overview.updated", {"count": 2},
                audience={"owner": "alice", "space_ids": [], "bot_id": ""})
    assert q.empty()
    assert q2.get_nowait()["data"] == {"count": 2}


def test_b22_push_audience_filtering_preserved():
    from src.gateway.a2a import PushHub
    from src.kernels.event import EventBus

    class _Viewer:
        principal = "bob"
        is_root = False

    hub = PushHub(bus=EventBus())
    q = hub.subscribe(_Viewer())
    hub.publish("overview.snapshot", {"count": 1},
                audience={"owner": "alice", "space_ids": [], "bot_id": ""})
    assert q.empty()
    assert hub.last_events(_Viewer()) == {}
