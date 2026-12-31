"""Dual-engine probation gate core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.probation_gate import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture()
def probation(monkeypatch):
    from src.ai import probation as module

    client = _oneshot()
    monkeypatch.setattr(module, "_client", lambda: client)
    return module


class _Workflow:
    def __init__(self):
        self.submitted = []
        self.statuses = {}
        self._seq = 0

    def submit(self, subject, action, requester, risk_level):
        self._seq += 1
        approval_id = f"apr_{self._seq}"
        self.submitted.append((subject, action, requester, risk_level))
        self.statuses[approval_id] = "pending"
        return type("Req", (), {"id": approval_id})()

    def approve(self, approval_id, approver, reason):
        self.statuses[approval_id] = "approved"
        return object()

    def reject(self, approval_id, approver, reason):
        self.statuses[approval_id] = "rejected"
        return object()

    def status(self, approval_id):
        return self.statuses.get(approval_id)

    def rollback_decision(self, approval_id):
        self.statuses[approval_id] = "pending"


def test_probation_flow_via_ts_core(probation):
    record = probation.new_probation_record(origin="created", now=123.0)
    assert record["state"] == "probation"
    view = probation.probation_state({"probation": record})
    assert view["level"] == 0
    assert view["required_streak"] == probation.required_streak() == 5

    gate = probation.ProbationGate(workflow=_Workflow())
    # High-risk on probation: denied, nothing submitted.
    denied = gate.authorize(record, "bot-a", {"kind": "send", "summary": "hi"})
    assert denied["decision"] == "deny"
    assert gate.workflow.submitted == []
    # Normal action: needs approval; approving counts toward streak.
    for _ in range(5):
        verdict = gate.authorize(
            record, "bot-a", {"kind": "tool_call", "summary": "work"})
        assert verdict["decision"] == "needs_approval"
        decided = gate.decide(record, verdict["approval_id"], "owner", True)
        assert decided["ok"] is True
    assert record["state"] == "supervised"
    assert record["approved_streak"] == 0
    assert record["total_approved"] == 5
    # Supervised normal action runs; high-risk still reviewed.
    ran = gate.run_action(
        record, "bot-a", {"kind": "tool_call"}, lambda: "done")
    assert ran["executed"] is True and ran["result"] == "done"
    reviewed = gate.authorize(record, "bot-a", {"kind": "payment"})
    assert reviewed["decision"] == "needs_approval"
    rejected = gate.decide(record, reviewed["approval_id"], "owner", False)
    assert rejected["total_rejected"] == 1
    # Manual demotion resets the streak; unknown state keeps ValueError.
    record["approved_streak"] = 3
    demoted = gate.set_state(record, "probation", "owner")
    assert demoted["state"] == "probation"
    assert record["approved_streak"] == 0
    with pytest.raises(ValueError, match="未知试用期状态"):
        gate.set_state(record, "bogus", "owner")


def test_legacy_and_normalise_via_ts_core(probation):
    assert probation.legacy_probation_record()["state"] == "promoted"
    assert probation.normalise_probation(None)["origin"] == "legacy"
    assert probation.normalise_probation({"state": "bogus"})["state"] == "promoted"
    record = probation.normalise_probation({
        "state": "supervised", "origin": "", "approved_streak": "3",
        "pending": {"a": {"status": "pending"}}, "history": [{"event": "e"}],
        "created_at": 1.5, "updated_at": 2.5,
    })
    assert record["origin"] == "created"
    assert record["approved_streak"] == 3
    assert record["pending"] == {"a": {"status": "pending"}}
    assert record["created_at"] == 1.5
    with pytest.raises(ValueError, match="invalid literal for int"):
        probation.normalise_probation(
            {"state": "probation", "approved_streak": "x"})


def test_check_dispatch_via_ts_core(probation, monkeypatch):
    gate = probation.ProbationGate(workflow=_Workflow())
    monkeypatch.setattr(probation, "_default_gate", gate)
    record = probation.new_probation_record(now=1.0)
    blocked = probation.check_dispatch(record, "bot-a")
    assert blocked["allowed"] is False
    assert blocked["mutated"] is True
    approval_id = blocked["approval_id"]
    decided = gate.decide(record, approval_id, "owner", True)
    assert decided["ok"] is True
    allowed = probation.check_dispatch(record, "bot-a", approval_id=approval_id)
    assert allowed == {
        "allowed": True, "reason": "approved_dispatch", "mutated": True}
    again = probation.check_dispatch(record, "bot-a", approval_id=approval_id)
    assert again["allowed"] is False
    assert again["reason"] == "approval_not_valid"
    assert probation.check_dispatch(None, "bot-a")["allowed"] is True


def test_core_unavailable_fails_closed(monkeypatch):
    from src.ai import probation
    from src.dual_engine.computer import SidecarUnavailableError
    from src.dual_engine.probation_gate import ProbationGateClient

    def dead(_request):
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(
        probation, "_client", lambda: ProbationGateClient(dead))
    gate = probation.ProbationGate(workflow=_Workflow())
    record = {"state": "probation", "pending": {}, "history": []}
    with pytest.raises(SidecarUnavailableError):
        gate.authorize(record, "bot-a", {"kind": "tool_call"})
    assert gate.workflow.submitted == []
    with pytest.raises(SidecarUnavailableError):
        probation.new_probation_record()
    with pytest.raises(SidecarUnavailableError):
        probation.check_dispatch(record, "bot-a")
    with pytest.raises(SidecarUnavailableError):
        probation.probation_state({"probation": record})


def test_space_claim_mismatch_refused():
    from src.dual_engine.probation_gate import ProbationGateRefusalError

    client = _oneshot()
    with pytest.raises(ProbationGateRefusalError):
        client.call(
            "required_streak", "space-a", {"probation_space_id": "space-b"})
    assert client.call("required_streak", "space-a", {}) == {
        "required_streak": 5}
