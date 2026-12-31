"""Replay-check guards (2026-12-26): direct-constructed replay
rows never ride garbage/sensitive keys or crash to_dict, audit
replay limit/chain verdict judged, evolution replay container
approver never ok, ops task replay rows cleaned.
Registration: docs/REPLAY-CHECK-20261226.md"""
import math

from src.automation.replay import AuditReplay, ReplayStep, SessionReplay
from src.common.hash_chain import sha256_text


def test_step_direct_construct_judged():
    step = ReplayStep(
        step_no="x", action=["a"], target={"t": 1},
        target_ref_sha256="banana", expected_focus_sha256=123,
        action_fingerprint=None, reversibility="banana",
        params={"token": "sek", "ok": 1}, stages="intent",
        outcomes=[{"token": "sek"}], errors="err", result="banana",
        first_seen_at=float("nan"), last_seen_at="x")
    data = step.to_dict()
    assert data["step_no"] == 0 and data["action"] == ""
    assert data["target_ref_sha256"] is None
    assert data["reversibility"] is None
    assert data["params"] == {"ok": 1}
    assert data["stages"] == [] and data["outcomes"] == []
    assert data["errors"] == [] and data["result"] == "pending"
    assert data["first_seen_at"] == 0.0
    # mutated garbage cleaned on read too
    object.__setattr__(step, "params", {"approval_id": "a"})
    object.__setattr__(step, "stages", "result")
    assert step.to_dict()["params"] == {}
    assert step.to_dict()["stages"] == []


def test_session_direct_construct_judged():
    replay = SessionReplay(
        principal=["p"], session_id={"x": 1},
        session_sha256="banana", chain_verified="false",
        events=-5, truncated="false", steps="abc",
        warnings="warn", first_seen_at=float("inf"))
    data = replay.to_dict()
    assert data["principal"] == "" and data["session_id"] == ""
    assert data["session_sha256"] == sha256_text("")
    assert data["chain_verified"] is False
    assert data["events"] == 0 and data["truncated"] is False
    assert data["steps"] == [] and data["warnings"] == []
    assert data["first_seen_at"] is None
    assert data["state"]["steps"] == 0


class _Store:
    def verify_integrity(self):
        return ("false", "x")

    def query_events(self, **kwargs):
        assert kwargs["limit"] is None or isinstance(
            kwargs["limit"], int)
        return [{
            "timestamp": float("nan"), "outcome": ["allow"],
            "details": {
                "session": {"sha256": sha256_text("sess")},
                "step_no": 1, "stage": "result", "action": "click",
                "target": "btn",
                "params": {"token": "sek", "approval_id": "a1",
                           "nested": {"token": "x"}, "ok": 2}}}]

    def count_events(self, **kwargs):
        return "banana"


def test_audit_replay_limit_chain_params_judged():
    replay = AuditReplay(store=_Store()).rebuild(
        principal=["p"], session_id="sess", limit="banana")
    data = replay.to_dict()
    assert data["chain_verified"] is False
    assert "audit_hash_chain_verification_failed" in data["warnings"]
    assert data["steps"][0]["params"] == {
        "nested": {}, "ok": 2}
    assert math.isfinite(data["steps"][0]["first_seen_at"])


def test_evolution_replay_container_never_ok():
    from src.ai.evolution import (
        EvolutionEngine, EvolutionExperiment, ExperimentStatus)

    engine = EvolutionEngine()
    exp = EvolutionExperiment(
        id="e1", description="d",
        status=ExperimentStatus.APPROVED, baseline_metric=1,
        proposed_change="c", approver={"token": "sek"},
        history="garbage")
    engine._experiments["e1"] = exp
    result = engine.replay("e1")
    assert result["ok"] is False and result["events"] == 0

    rec = {"ts": 1, "event": "approved",
           "approver": {"token": "sek"}, "seq": 0, "prev_hash": ""}
    rec["hash"] = engine._chain_hash("", rec)
    exp.history = [rec]
    result = engine.replay("e1")
    assert result["ok"] is False
    assert result["state"]["approver"] is None

    exp.history = ["garbage"]
    result = engine.replay("e1")
    assert result["ok"] is False and result["events"] == 1


def test_ops_replay_task_rows_cleaned(monkeypatch):
    import src.dual_engine.ops_activity as oa
    from src.ai.ops_console import replay_task

    class Client:
        def call(self, op, space, payload):
            return {"steps": [{"step": 1, "index": 0},
                              {"step": "x", "index": 99},
                              "garbage"],
                    "count": "banana"}

    monkeypatch.setattr(oa, "default_client", lambda: Client())
    result = replay_task(
        ["task"],
        audit_events=[{
            "correlation_id": ["task"],
            "event_type": {"token": "sek"}, "outcome": ["allow"],
            "timestamp": {"x": 1},
            "principal_id": {"token": "p"}}])
    assert result["task_id"] == ""
    assert result["count"] == 1
    assert result["steps"] == [{
        "step": 1, "event_type": "", "outcome": "",
        "timestamp": 0.0, "principal": ""}]
    # bare-string events never split into rows / crash
    result = replay_task("t", audit_events="garbage")
    assert result["steps"] == [] and result["count"] == 0
