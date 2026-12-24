"""Dual-engine 248A: correction judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.dual_engine.correction_judgement import build_request
from src.intelligence import correction as mod
from src.intelligence._common import IntelError


def test_contract_shape():
    request = build_request("retry_gate", "space-a", {"phase": "space"})
    assert request["method"] == "retry_gate"
    assert request["space_id"] == "space-a"


def test_retry_gate_verdicts():
    out = mod.retry_gate("space-a", attempts=[
        {"failure_class": "timeout"}, {"failure_class": "timeout"},
        {"failure_class": "auth", "space_id": "other"}],
        action_kind="read")
    assert out["verdict"] == "switch_route_same_failure_twice"
    assert out["repeated_failure_classes"] == ["timeout"]
    assert out["dropped_cross_space"] == 1
    assert out["auto_retry"] is False
    sensitive = mod.retry_gate("space-a", attempts=[],
                               action_kind="payment")
    assert sensitive["verdict"] == "approval_required_no_auto_retry"
    assert sensitive["approval_required"] is True
    capped = mod.retry_gate("space-a", attempts=[
        {"failure_class": "a"}, {"failure_class": "b"}],
        action_kind="read", max_attempts=2)
    assert capped["verdict"] == "stop_max_attempts"
    with pytest.raises(IntelError, match="space_id required"):
        mod.retry_gate(" ", attempts=[], action_kind="read")
    with pytest.raises(IntelError, match="max_attempts must be positive"):
        mod.retry_gate("space-a", attempts=[], action_kind="read",
                       max_attempts=0)


def test_postmortem_check():
    out = mod.postmortem_check("space-a", record={
        "root_cause": "x", "evidence_ref": "e",
        "preventive_action": "p", "changed_variable": ["a", "b"]})
    assert out["complete"] is False
    assert out["multiple_variables_changed"] is True
    assert out["missing"] == []
    out = mod.postmortem_check("space-a", record={"root_cause": " "})
    assert out["missing"] == [
        "root_cause", "evidence_ref", "preventive_action",
        "changed_variable"]
    with pytest.raises(IntelError, match="another space"):
        mod.postmortem_check("space-a", record={"space_id": "other"})


def test_experience_ledger():
    ledger = mod.ExperienceLedger()
    first = ledger.add("space-a", key="k", text="t1",
                       evidence_ref="e", scope="s")
    assert first["id"] == 1
    assert first["conflict"] is False
    second = ledger.add("space-a", key="k", text="t2",
                        evidence_ref="e", scope="s")
    assert second["conflict"] is True
    assert second["auto_applied"] is False
    ledger.add("space-b", key="k", text="t3",
               evidence_ref="e", scope="s")
    assert [r["id"] for r in ledger.list("space-a")] == [1, 2]
    with pytest.raises(IntelError, match="key required"):
        ledger.add("space-a", key=" ", text="t",
                   evidence_ref="e", scope="s")
