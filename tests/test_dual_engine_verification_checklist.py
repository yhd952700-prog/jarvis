"""Dual-engine verification checklist core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.verification_checklist import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.verification_checklist as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _wire(monkeypatch, *, steps, approvals, events, chain=(True, 9),
          audit_total=5):
    from src.gateway import verification as ver

    class _Store:
        def list_steps(self, run_id):
            return steps

        def list_approvals(self, run_id=None, limit=300):
            return approvals

    monkeypatch.setattr(ver, "get_workflow_store", lambda: _Store())
    monkeypatch.setattr(ver, "_audit_events", lambda run_id: events)
    monkeypatch.setattr(ver, "_audit_count", lambda run_id: audit_total)
    import src.kernels.audit as audit_module

    monkeypatch.setattr(
        audit_module, "verify_audit_integrity", lambda: chain)
    return ver


def test_checklist_through_ts_core(ts_core, monkeypatch):
    events = [
        {"event_id": "e1", "timestamp": 10.0, "details": {"action": "run"}},
        {"event_id": "e2", "timestamp": 20.0, "principal_id": "root",
         "details": {"action": "verification.checklist.manual_check",
                     "item_id": "teach_record", "comment": "seen"}},
    ]
    ver = _wire(
        monkeypatch,
        steps=[{"node_id": "a", "status": "completed", "finished_at": 50.0}],
        approvals=[{"status": "approved", "decided_at": 70.0}],
        events=events,
    )
    items = ver.build_checklist(
        {"run_id": "r1", "status": "completed", "finished_at": 100.0})
    assert [i["status"] for i in items] == [
        "passed", "passed", "passed", "passed", "passed", "passed",
        "pending",
    ]
    assert items[5]["checked_by"] == "root"
    assert "人工确认" in items[5]["evidence"]
    assert items[6]["evidence"] is None


def test_failed_evidence_not_manual_overridden(ts_core, monkeypatch):
    events = [
        {"event_id": "e2", "timestamp": 20.0, "principal_id": "root",
         "details": {"action": "verification.checklist.manual_check",
                     "item_id": "run_completed"}},
    ]
    ver = _wire(monkeypatch, steps=[], approvals=[], events=events,
                chain=(False, 3))
    items = ver.build_checklist(
        {"run_id": "r1", "status": "failed", "finished_at": 100.0,
         "error": "boom"})
    assert items[0]["status"] == "failed"
    # only a manual-check event: no real audit trail, chain stays pending
    assert items[2]["status"] == "pending"
    assert items[3]["status"] == "pending"


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.verification_checklist as contract
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    ver = _wire(monkeypatch, steps=[], approvals=[], events=[])
    with pytest.raises(SidecarUnavailableError):
        ver.build_checklist({"run_id": "r1", "status": "completed"})
