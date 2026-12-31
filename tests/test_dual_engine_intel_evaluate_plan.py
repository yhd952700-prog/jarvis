"""Intel evaluate-plan judgement sole authority is the TS
core (dual269 A): src/intelligence/evaluate_plan.py judges
through sidecar/src/intel-evaluate-plan-judgement.ts via
the resident test transport injected in conftest; only
typed facts cross IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.intel_evaluate_plan_judgement as contract
from src.intelligence import evaluate_plan
from src.intelligence._common import IntelError


def test_eval_verdict_deterministic_beats_judge():
    fail = evaluate_plan.eval_verdict(
        "s1",
        deterministic_checks=[{"name": "tests", "passed": False},
                              {"name": "lint", "passed": True},
                              {"name": "x", "passed": True,
                               "space_id": "other"}],
        judge_score=0.99)
    assert fail["verdict"] == "fail"
    assert fail["failed_checks"] == ["tests"]
    assert fail["judge_score"] == 0.99
    assert fail["judge_is_signal_only"] is True
    assert fail["dropped_cross_space"] == 1
    none = evaluate_plan.eval_verdict(
        "s1", deterministic_checks=[], judge_score=0.99)
    assert none["verdict"] == \
        "insufficient_no_deterministic_checks"
    ok = evaluate_plan.eval_verdict(
        "s1", deterministic_checks=[{"name": "tests",
                                     "passed": True}])
    assert ok["verdict"] == "pass"
    assert ok["judge_score"] is None


def test_plan_validate_cycle_sensitive_caps():
    ok = evaluate_plan.plan_validate("s1", steps=[
        {"id": "b", "deps": ["a"]},
        {"id": "a", "deps": [], "resources": {"cpu": 2}},
        {"id": "send-it", "deps": ["b"], "kind": "send",
         "approval_required": True},
    ], resource_caps={"cpu": 5})
    assert ok["valid"] is True
    assert ok["topological_order"] == ["a", "b", "send-it"]
    assert ok["resource_usage"] == {"cpu": 2.0}
    assert ok["executed"] is False
    bad = evaluate_plan.plan_validate("s1", steps=[
        {"id": "a", "deps": ["b"], "kind": "payment",
         "resources": {"cpu": 9}},
        {"id": "b", "deps": ["a", "ghost"]},
    ], resource_caps={"cpu": 5})
    assert bad["valid"] is False
    assert bad["problems"] == [
        "sensitive_step_without_approval:a",
        "unknown_dependency:b->ghost",
        "resource_over_cap:cpu",
        "dependency_cycle",
    ]
    assert bad["topological_order"] == []


def test_clarification_and_conflict_scan():
    assert evaluate_plan.clarification_policy(
        "s1", missing_params=["date"], risk="high",
        reversible=True)["action"] == \
        "ask_with_options_and_recommendation"
    assert evaluate_plan.clarification_policy(
        "s1", missing_params=["format"], risk="low",
        reversible=True)["action"] == \
        "proceed_with_stated_assumption"
    assert evaluate_plan.clarification_policy(
        "s1", missing_params=[], risk="low",
        reversible=False)["action"] == "proceed"
    assert evaluate_plan.clarification_policy(
        "s1", missing_params=[], risk="low",
        reversible=False, ambiguity=True)["action"] == \
        "ask_with_options_and_recommendation"
    out = evaluate_plan.conflict_scan("s1", records=[
        {"key": "b", "value": 1, "source": "old",
         "updated_at": "2026-01-01"},
        {"key": "a", "value": "x", "source": "s1"},
        {"key": "b", "value": 2, "source": "new",
         "updated_at": "2026-02-01"},
        {"key": "b", "value": 2, "source": "other-space",
         "space_id": "other"},
    ])
    assert [c["key"] for c in out["conflicts"]] == ["b"]
    assert out["conflicts"][0]["suggested_newest_source"] == "new"
    assert out["conflicts"][0]["auto_resolved"] is False
    assert out["dropped_cross_space"] == 1


def test_gates_refuse_in_old_order():
    with pytest.raises(IntelError, match="space_id"):
        evaluate_plan.eval_verdict("", deterministic_checks=[])
    with pytest.raises(IntelError, match="judge_score"):
        evaluate_plan.eval_verdict(
            "s1", deterministic_checks=[], judge_score=2)
    with pytest.raises(IntelError, match="steps required"):
        evaluate_plan.plan_validate("s1", steps=[])
    with pytest.raises(IntelError, match="step id"):
        evaluate_plan.plan_validate(
            "s1", steps=[{"id": "a"}, {"id": "a"}])
    with pytest.raises(IntelError, match="risk must"):
        evaluate_plan.clarification_policy(
            "s1", missing_params=[], risk="mid", reversible=True)
    with pytest.raises(IntelError, match="record key"):
        evaluate_plan.conflict_scan(
            "s1", records=[{"key": "a"}])


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.SidecarUnavailableError):
        evaluate_plan.eval_verdict(
            "s1", deterministic_checks=[])
