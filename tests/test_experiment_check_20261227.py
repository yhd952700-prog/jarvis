"""Experiment-check guard: evolution experiment shapes fail closed."""
import json
import math

import pytest

from src.ai.evolution import (
    EvolutionEngine, EvolutionExperiment, EvolutionRiskTier,
    ExperimentStatus, tier_for_category,
)


def test_propose_garbage_never_rides_or_fakes_baseline():
    eng = EvolutionEngine()
    for desc, base, change in [
            ({"token": "s"}, 0.5, "c"), ("d", float("-inf"), "c"),
            ("d", float("nan"), "c"), ("d", True, "c"),
            ("d", "0.5", "c"), ("d", 0.5, {"x": 1}), ("  ", 0.5, "c")]:
        with pytest.raises(ValueError):
            eng.propose(desc, base, change)
    with pytest.raises(ValueError):
        eng.propose("d", 0.5, "c", proposer={"token": "s"})
    assert eng.list_experiments() == []
    # Garbage category fails closed to HIGH, never crashes / low.
    assert tier_for_category({"x": 1}) is EvolutionRiskTier.HIGH
    exp_id = eng.propose("d", 0.5, "c", category={"x": 1})
    assert eng.get(exp_id).tier is EvolutionRiskTier.HIGH


def test_benchmark_and_monitor_garbage_never_fake_improvement():
    eng = EvolutionEngine()
    exp_id = eng.propose("d", 0.5, "c", category="preference")
    for bad in (float("inf"), float("nan"), True, "0.9", {"x": 1}, None):
        with pytest.raises(ValueError):
            eng.benchmark(exp_id, bad)
    exp = eng.get(exp_id)
    assert exp.status is ExperimentStatus.PROPOSED
    assert exp.observed_metric is None and not exp.is_improved()
    eng.benchmark(exp_id, 0.9)
    assert eng.approve(exp_id, "alice") is True
    assert eng.deploy(exp_id) is True
    for bad in (float("inf"), True, "1", {"x": 1}):
        with pytest.raises(ValueError):
            eng.monitor(exp_id, bad)


def test_approve_owner_and_approver_garbage_fail_closed():
    eng = EvolutionEngine()
    exp_id = eng.propose("d", 0.5, "c", category="core_code",
                         proposer="bot-a")
    eng.benchmark(exp_id, 0.9)
    assert eng.approve(exp_id, "alice", owner_approved="false") is False
    assert eng.approve(exp_id, {"x": 1}, owner_approved=True) is False
    assert eng.get(exp_id).approver is None
    assert eng.get(exp_id).owner_approved is False
    assert eng.approve(exp_id, "hughes", owner_approved=True) is True


def test_deploy_rehearsal_false_string_never_passes():
    eng = EvolutionEngine()
    exp_id = eng.propose("d", 0.5, "c", category="skill", proposer="bot-a")
    eng.benchmark(exp_id, 0.9)
    assert eng.approve(exp_id, "bot-b") is True
    eng.get(exp_id).rehearsal = {"passed": "false"}
    assert eng.deploy(exp_id) is False
    assert eng.list_experiments()[0]["rehearsed"] is False
    eng.get(exp_id).rehearsal = {"passed": True}
    assert eng.deploy(exp_id) is True


def test_stored_garbage_rows_judged_on_read(tmp_path):
    store = tmp_path / "evo.json"
    rows = [
        {"id": "exp-a", "description": {"token": "s"}, "status": "APPROVED",
         "baseline_metric": 0.5, "proposed_change": "c",
         "observed_metric": float("inf"), "approver": {"x": 1},
         "category": {"x": 1}, "owner_approved": "false",
         "rehearsal": "yes", "judgement": "improved",
         "history": "abc", "created_at": float("nan")},
        {"id": "exp-b", "description": "d", "status": "RUNNING",
         "baseline_metric": "nan", "proposed_change": "c",
         "observed_metric": 0.9, "history": []},
        "garbage-row",
    ]
    store.write_text(json.dumps(rows), encoding="utf-8")
    eng = EvolutionEngine(store_path=str(store))
    listed = eng.list_experiments()
    assert [r["id"] for r in listed] == ["exp-a"]  # bad baseline skipped
    row = listed[0]
    assert row["description"] == "" and row["approver"] is None
    assert row["tier"] == "high" and row["observed_metric"] is None
    assert row["owner_approved"] is False and row["rehearsed"] is False
    assert math.isfinite(row["created_at"])
    assert eng.get("exp-a").is_improved() is False
    assert eng.history("exp-a") == []
    assert eng.deploy("exp-a") is False


def test_direct_construction_and_lookup_garbage():
    exp = EvolutionExperiment(
        id="exp-x", description="d", status="RUNNING",
        baseline_metric=0.5, proposed_change="c", history="abc",
        category={"x": 1}, observed_metric=float("inf"),
        approver={"x": 1}, owner_approved="false",
        rehearsal={"passed": "false"}, judgement="improved")
    assert exp.status is ExperimentStatus.RUNNING
    assert exp.history == [] and exp.observed_metric is None
    assert exp.approver is None and exp.owner_approved is False
    assert exp.tier is EvolutionRiskTier.HIGH
    assert exp.is_improved() is False
    with pytest.raises(ValueError):
        EvolutionExperiment(id="x", description="d", status="banana",
                            baseline_metric=0.5, proposed_change="c")
    with pytest.raises(ValueError):
        EvolutionExperiment(id="x", description="d",
                            status=ExperimentStatus.RUNNING,
                            baseline_metric={"x": 1}, proposed_change="c")
    eng = EvolutionEngine()
    with pytest.raises(KeyError):
        eng.get(["x"])


def test_deploy_gate_garbage_never_rides():
    eng = EvolutionEngine(
        deploy_gate_creator=lambda exp: {"approval_id": {"token": "s"}})
    exp_id = eng.propose("d", 0.5, "c", category="core_code",
                         proposer="bot-a")
    eng.benchmark(exp_id, 0.9)
    assert eng.approve(exp_id, "hughes", owner_approved=True) is True
    eng.get(exp_id).rehearsal = {"passed": True}
    assert eng.deploy(exp_id) is False
    assert eng.get(exp_id).deploy_gate_approval_id is None
    with pytest.raises(ValueError) as exc:
        eng.apply_deploy_gate_decision(
            exp_id, decision={"token": "s"}, decided_by={"token": "s"})
    assert "token" not in str(exc.value)
