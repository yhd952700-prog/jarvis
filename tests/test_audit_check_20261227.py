"""audit-check 20261227 guard: reconciliation facts fail-closed."""
import math

import pytest

from src.workflow.audit_reconciliation import (
    _approval_fact, default_report_path, reconcile_approval_audit)


class _Audit:
    def query_events(self, **kw):
        return [{"event_id": "e1", "seq": {"secret": "x"},
                 "event_hash": ["h"], "timestamp": float("nan"),
                 "correlation_id": {"s": 1},
                 "details": {"action": "workflow.approval.decided",
                             "approval_id": "a1",
                             "decision": {"secret": "y"}}}]

    def verify_integrity(self):
        return True, 3

    def verification_coverage(self):
        raise RuntimeError("boom secret-token-123")


class _Workflow:
    def list_approvals(self, status=None, limit=500, offset=0):
        if status != "approved" or offset:
            return []
        return [{"approval_id": "a1", "run_id": {"secret": "r"},
                 "status": ["approved"], "decided_by": {"secret": "d"},
                 "decided_at": float("inf"), "kind": "card"}]


class _Client:
    def call(self, *a):
        self.payload = a[2]
        return {"totals": {"checked": 1}, "gaps": [],
                "counts": {"critical": 0, "warning": 0, "total": 0},
                "chain": {}}


def test_approval_and_event_facts_judged():
    fact = _approval_fact(_Audit(), _Workflow().list_approvals("approved")[0])
    assert fact["approval_id"] == "a1"
    assert fact["run_id"] is None
    assert fact["status"] is None
    assert fact["decided_by"] is None
    assert fact["decided_at"] is None
    ev = fact["events"]["decided"][0]
    assert ev["seq"] is None and ev["event_hash"] is None
    assert ev["timestamp"] is None and ev["correlation_id"] is None
    assert ev["decision"] is None
    assert "secret" not in repr(fact)


def test_valid_facts_preserved():
    class A(_Audit):
        def query_events(self, **kw):
            return [{"event_id": "e1", "seq": 7, "event_hash": "abc123",
                     "timestamp": 1700000000.0, "correlation_id": "a1",
                     "details": {"action": "workflow.approval.decided",
                                 "approval_id": "a1",
                                 "decision": "approved"}}]
    fact = _approval_fact(A(), {"approval_id": "a1", "run_id": "r1",
                                "status": "approved", "decided_by": "hughes",
                                "decided_at": 1700000000.0, "kind": "card"})
    assert fact["status"] == "approved" and fact["run_id"] == "r1"
    ev = fact["events"]["decided"][0]
    assert ev["seq"] == 7 and ev["decision"] == "approved"
    assert math.isfinite(ev["timestamp"])


def test_coverage_error_no_secret_ride():
    client = _Client()
    reconcile_approval_audit(_Workflow(), _Audit(), client=client)
    assert "secret-token-123" not in repr(client.payload)
    assert client.payload["chain_coverage"] == {"error": "RuntimeError"}


def test_garbage_verdict_rejected():
    class Bad(_Client):
        def call(self, *a):
            return {"totals": {"secret": "x"}, "gaps": "nope",
                    "counts": {"critical": "0"}, "chain": []}
    with pytest.raises(ValueError):
        reconcile_approval_audit(_Workflow(), _Audit(), client=Bad())


def test_default_report_path_garbage():
    for bad in ({"secret": "x"}, 123, "", "  ", "a\x00b"):
        with pytest.raises(ValueError):
            default_report_path(bad)
    assert default_report_path("/tmp/x").startswith("/tmp/x/")
