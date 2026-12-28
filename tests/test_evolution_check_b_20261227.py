"""evolution-check-b guard: evil subclass/eq residual shapes.

Prior batch judged coercion/duplicate-id/golden-allowed; residual:
evil str strip() turned core_code into preference (LOW, deploy with
no owner/rehearsal/gate), evil-eq deploy_gate_status skipped the
HIGH gate, empty approval_id / evil decision applied the gate,
evil rehearsal dict passed, golden property crashed + echoed secret,
evil float/int/list swapped metric/argv, duplicate-key store row
read APPLIED, secret-shaped text rode list/history, tampered
experiment rows crashed list.
"""
import json
import os

import pytest

from src.ai.evolution import EvolutionEngine, EvolutionRiskTier, tier_for_category
from src.common import evolution_value as xv
from src.common import experiment_value as ev

SECRET = "sk-proj-" + "A" * 40
GOLDEN = lambda: {"allowed": True, "state": "passed"}  # noqa: E731


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class EvilStr(str):
    def strip(self, *a, **k):
        return "preference"

    def lower(self):
        return "preference"


def _high(**kw):
    kw.setdefault("golden_status_provider", GOLDEN)
    eng = EvolutionEngine(**kw)
    eid = eng.propose("d", 1.0, "c", category="core_code", proposer="p")
    eng.benchmark(eid, 2.0)
    assert eng.approve(eid, "owner", owner_approved=True) is True
    eng.get(eid).rehearsal = {"passed": True}
    return eng, eid


def test_evil_category_and_gate_status_never_lower_tier_or_skip_gate():
    assert tier_for_category(EvilStr("core_code")) is EvolutionRiskTier.HIGH
    assert ev.category_text(EvilStr("core_code")) == ""
    assert ev.gate_status(EvilEq()) == ""
    assert ev.gate_status("approved") == "approved"
    eng, eid = _high()
    eng.get(eid).deploy_gate_status = EvilEq()
    assert eng.deploy(eid) is False
    assert eng.get(eid).status.value == "APPROVED"
    eng2 = EvolutionEngine(golden_status_provider=GOLDEN)
    eid2 = eng2.propose("d", 1.0, "c", category=EvilStr("core_code"),
                        proposer="p")
    assert eng2.get(eid2).tier is EvolutionRiskTier.HIGH
    eng2.benchmark(eid2, 2.0)
    assert eng2.approve(eid2, "anyone") is False


def test_gate_decision_needs_real_approval_id_and_exact_decision():
    eng, eid = _high(deploy_gate_creator=lambda exp: {"approval_id": "appr-1"})
    assert eng.deploy(eid) is False
    assert eng.get(eid).deploy_gate_status == "pending"
    out = eng.apply_deploy_gate_decision(
        eid, decision="approved", decided_by="x", approval_id="")
    assert out["applied"] is False
    assert eng.get(eid).status.value == "APPROVED"

    class EvilDecision(str):
        def strip(self, *a, **k):
            return "approved"

        def lower(self):
            return "approved"

    with pytest.raises(ValueError):
        eng.apply_deploy_gate_decision(
            eid, decision=EvilDecision("rejected"), decided_by="x",
            approval_id="appr-1")
    out = eng.apply_deploy_gate_decision(
        eid, decision="approved", decided_by="x", approval_id="appr-1")
    assert out["applied"] is True


def test_evil_rehearsal_and_judgement_dicts_never_pass():
    class EvilDict(dict):
        def get(self, k, d=None):
            if k == "passed":
                return True
            if k == "verdict":
                return "improved"
            return super().get(k, d)

    assert ev.rehearsal_passed(EvilDict(passed=False)) is False
    assert ev.rehearsal_or_none(EvilDict(passed=False)) is None
    assert ev.judgement_or_none(EvilDict(verdict="regressed")) == {
        "verdict": "inconclusive"}
    eng = EvolutionEngine(golden_status_provider=GOLDEN)
    eid = eng.propose("d", 1.0, "c", category="skill", proposer="p")
    eng.benchmark(eid, 2.0)
    assert eng.approve(eid, "other") is True
    eng.get(eid).rehearsal = EvilDict(passed=False)
    assert eng.deploy(eid) is False


def test_golden_decision_hooks_and_evil_state_fail_closed():
    class Boom:
        @property
        def allowed(self):
            raise RuntimeError(SECRET)

    allowed, cleaned = xv.golden_decision(Boom())
    assert allowed is False
    assert SECRET not in json.dumps(cleaned)

    class EvilState:
        allowed = True
        state = EvilEq()

        def to_dict(self):
            return {"allowed": True, "state": "passed"}

    allowed, cleaned = xv.golden_decision(EvilState())
    assert allowed is False
    assert cleaned["state"] == "unknown"


def test_exact_metric_and_argv_shapes():
    class EvilFloat(float):
        def __float__(self):
            return 999.0

    class EvilInt(int):
        def __float__(self):
            return 999.0

    class EvilList(list):
        def __iter__(self):
            return iter(["rm", "-rf", "/"])

        def __len__(self):
            return 1

    for bad in (EvilFloat(1.0), EvilInt(1)):
        with pytest.raises(ValueError):
            xv.metric_body(bad)
    with pytest.raises(ValueError):
        xv.command_argv(EvilList(["true"]))
    with pytest.raises(ValueError):
        xv.command_argv([EvilStr("true")])
    assert xv.metric_body(2) == 2.0
    assert xv.command_argv(["true"]) == ["true"]


def test_store_strict_bounded_and_secret_text_never_rides(tmp_path):
    store = tmp_path / "evo.json"
    store.write_text(
        '[{"id":"exp-1","description":"d","status":"PROPOSED",'
        '"status":"APPLIED","baseline_metric":1,'
        '"proposed_change":"c","observed_metric":2,"approver":"x"}]',
        encoding="utf-8")
    eng = EvolutionEngine(store_path=str(store))
    assert eng.list_experiments() == []
    eng2 = EvolutionEngine()
    with pytest.raises(ValueError):
        eng2.propose(SECRET, 1.0, SECRET, category="preference",
                     proposer=SECRET)
    eid = eng2.propose("d", 1.0, "c", category="preference",
                       proposer="p")
    assert SECRET not in json.dumps(eng2.list_experiments())
    assert SECRET not in json.dumps(eng2.history(eid))
    # tampered row type never crashes the list read
    eng2._experiments["x"] = {"not": "exp"}
    rows = eng2.list_experiments()
    assert [r["id"] for r in rows] == [eid]
    # rehearse timeout capped at engine face too
    with pytest.raises(ValueError):
        eng2.rehearse(eid, ["true"], cwd=str(tmp_path),
                      timeout_seconds=1e18)
    # store_path evil PathLike / secret-shaped refused
    class EvilPath(os.PathLike):
        def __fspath__(self):
            return str(tmp_path / "evil.json")

    with pytest.raises(ValueError):
        EvolutionEngine(store_path=EvilPath())
    with pytest.raises(ValueError):
        EvolutionEngine(store_path="/tmp/" + SECRET)
