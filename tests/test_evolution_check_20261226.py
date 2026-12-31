"""evolution-check guard: gateway body coercion + engine residual faces.

experiment-check judged the lifecycle shapes; residual: pydantic
coerced owner_approved=1/"true" to True (fake HIGH owner approval),
inf/nan/bool/string metrics and inf/negative/huge rehearse timeout
passed the body, container store_path crashed, duplicate stored ids
overwrote the original row, a raising deploy-gate creator crashed
deploy, garbage golden decision allowed deploy, one tampered status
crashed the whole list, and _record rode raw unbounded details so
replay of its own record broke.
"""
import json

import pytest
from pydantic import ValidationError

from src.ai.evolution import EvolutionEngine
from src.gateway.evolution_api import (
    ApproveBody, BenchmarkBody, ProposeBody, RehearseBody,
)


def _approved(tier_category="preference", **engine_kw):
    eng = EvolutionEngine(**engine_kw)
    exp_id = eng.propose("d", 1.0, "c", category=tier_category,
                         proposer="p")
    eng.benchmark(exp_id, 2.0)
    assert eng.approve(exp_id, "owner", owner_approved=True) is True
    return eng, exp_id


def test_api_bodies_reject_coerced_metrics_and_owner_flag():
    for bad in (float("inf"), float("nan"), True, "1.5"):
        with pytest.raises(ValidationError):
            ProposeBody(description="d", baseline_metric=bad,
                        proposed_change="c")
        with pytest.raises(ValidationError):
            BenchmarkBody(observed_metric=bad)
    for bad in (1, "true", "false"):
        with pytest.raises(ValidationError):
            ApproveBody(approver="a", owner_approved=bad)
    assert ApproveBody(approver="a", owner_approved=True).owner_approved
    assert ProposeBody(description="d", baseline_metric=2,
                       proposed_change="c").baseline_metric == 2.0


def test_api_rehearse_body_judged():
    for bad_timeout in (float("inf"), float("nan"), -5, 0, 1e18, "30"):
        with pytest.raises(ValidationError):
            RehearseBody(command=["true"], cwd="/tmp",
                         timeout_seconds=bad_timeout)
    with pytest.raises(ValidationError):
        RehearseBody(command=[{"x": 1}], cwd="/tmp")
    with pytest.raises(ValidationError):
        RehearseBody(command=[], cwd="/tmp")
    ok = RehearseBody(command=["true"], cwd="/tmp", timeout_seconds=30)
    assert ok.timeout_seconds == 30.0


def test_store_path_judged_and_duplicate_ids_first_wins(tmp_path):
    for bad in ({"x": 1}, 123, ["p"]):
        with pytest.raises(ValueError):
            EvolutionEngine(store_path=bad)
    store = tmp_path / "evo.json"
    rows = [
        {"id": "exp-1", "description": "orig", "status": "PROPOSED",
         "baseline_metric": 1, "proposed_change": "c"},
        {"id": "exp-1", "description": "fake", "status": "APPLIED",
         "baseline_metric": 1, "proposed_change": "c",
         "observed_metric": 2, "approver": "x"},
    ]
    store.write_text(json.dumps(rows), encoding="utf-8")
    eng = EvolutionEngine(store_path=str(store))
    listed = eng.list_experiments()
    assert len(listed) == 1
    assert listed[0]["description"] == "orig"
    assert listed[0]["status"] == "PROPOSED"


def test_deploy_gate_creator_failure_fails_closed():
    def boom(exp):
        raise RuntimeError("gate down")

    eng, exp_id = _approved("core_code", deploy_gate_creator=boom)
    eng.get(exp_id).rehearsal = {"passed": True}
    assert eng.deploy(exp_id) is False
    assert eng.get(exp_id).status.value == "APPROVED"
    assert eng.history(exp_id)[-1]["event"] == "deploy_gate_unavailable"

    eng2, exp2 = _approved("core_code", deploy_gate_creator="not-callable")
    eng2.get(exp2).rehearsal = {"passed": True}
    assert eng2.deploy(exp2) is False


def test_garbage_golden_decision_blocks_deploy():
    eng, exp_id = _approved(
        golden_status_provider=lambda: {"allowed": "false"})
    assert eng.deploy(exp_id) is False
    assert eng.get(exp_id).status.value == "APPROVED"


def test_tampered_status_read_faces_do_not_crash():
    eng, exp_id = _approved()
    eng.get(exp_id).status = "GARBAGE"
    rows = eng.list_experiments()
    assert rows[0]["status"] == "unknown"
    assert eng.deploy(exp_id) is False
    assert eng.rollback(exp_id) is False
    assert eng.reject(exp_id) is False


def test_record_details_cleaned_and_replay_ok():
    eng, exp_id = _approved()
    eng._record(eng.get(exp_id), "note",
                detail={"api_key": "s3cr3t-value"}, big="A" * 100000)
    tail = eng.history(exp_id)[-1]
    assert "s3cr3t-value" not in json.dumps(tail)
    assert len(json.dumps(tail)) < 20000
    assert eng.replay(exp_id)["ok"] is True
