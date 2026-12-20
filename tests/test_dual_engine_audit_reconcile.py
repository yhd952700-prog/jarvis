"""Dual-engine audit reconcile core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.audit_reconcile import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


class _Wf:
    def __init__(self, rows):
        self.rows = rows

    def list_approvals(self, status=None, limit=100, offset=0):
        rows = [r for r in self.rows if r["status"] == status]
        return rows[offset:offset + limit]


class _Audit:
    def __init__(self, events):
        self.events = events

    def query_events(self, correlation_id=None, limit=500):
        return [e for e in self.events
                if e.get("correlation_id") == correlation_id][:limit]

    def verify_integrity(self):
        return True, 3

    def verification_coverage(self):
        return {"tail_seq": 3, "covered_through": 3,
                "uncovered_events": 0, "coverage_ratio": 1.0,
                "checkpoint_count": 1}


def _row(**over):
    base = {"approval_id": "ap-1", "run_id": "run-1",
            "status": "approved", "decided_by": "owner",
            "decided_at": 123.5, "kind": "workflow", "space_id": "space-a"}
    base.update(over)
    return base


def _event(action, decision=None):
    return {"event_id": f"ev-{action}", "seq": 1, "event_hash": "h",
            "timestamp": 124, "correlation_id": "run-1",
            "details": {"action": action, "approval_id": "ap-1",
                        "decision": decision}}


def test_reconcile_via_ts_core():
    from src.workflow.audit_reconciliation import reconcile_approval_audit

    client = _oneshot()
    clean = reconcile_approval_audit(
        _Wf([_row()]),
        _Audit([_event("workflow.approval.decided", "approved"),
                _event("workflow.approval.requested")]),
        client=client)
    assert clean["counts"] == {"total": 0, "critical": 0, "warning": 0}
    assert clean["totals"]["checked"] == 1

    missing = reconcile_approval_audit(
        _Wf([_row()]), _Audit([]), client=client)
    kinds = [gap["kind"] for gap in missing["gaps"]]
    assert kinds == ["missing_decided_event", "missing_requested_event"]
    assert missing["counts"]["critical"] == 1


def test_cross_space_claim_refused():
    from src.dual_engine.audit_reconcile import AuditReconcileRefusalError

    client = _oneshot()
    with pytest.raises(AuditReconcileRefusalError) as caught:
        client.call(
            "reconcile", "global_legacy",
            {"approvals": {"decided": [], "pending": [], "expired": []},
             "chain_verify": {"verified": True, "events": 0},
             "chain_coverage": {"uncovered_events": 0,
                                "checkpoint_count": 0},
             "approval_space_id": "space-b"})
    assert caught.value.reason == "space_mismatch"


def test_core_unavailable_fails_closed_no_fabricated_report():
    from src.dual_engine.audit_reconcile import AuditReconcileClient
    from src.dual_engine.computer import SidecarUnavailableError
    from src.workflow.audit_reconciliation import reconcile_approval_audit

    def dead(request):
        raise SidecarUnavailableError("sidecar down")

    with pytest.raises(SidecarUnavailableError):
        reconcile_approval_audit(
            _Wf([_row()]), _Audit([]), client=AuditReconcileClient(dead))


def test_python_judgement_deleted():
    text = (ROOT / "src/workflow/audit_reconciliation.py").read_text(
        encoding="utf-8")
    for gone in ("def _gap(", "def _event_ref(", "duplicate_decided_events",
                 "chain_coverage_gap", "orphan_decided_event"):
        # Gap kinds may be named in the module docstring contract list;
        # the classification code itself must be gone.
        body = text.split('"""', 2)[-1]
        assert gone not in body, gone
    assert "audit-reconcile.ts" in text
