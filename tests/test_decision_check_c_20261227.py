"""decision-check-c 20261227: residual exact/secret/unbounded."""
import pytest

SECRET = "sk-proj-" + "A" * 40


def test_space_kind_params_secret_unsafe():
    from src.common.decision_value import (
        decision_kind_fact, judged_decision_params,
        judged_decision_space, judged_intel_decision_params)
    from src.dual_engine import decision_twin as dtc

    assert judged_decision_space(" s1 ") == "s1"
    assert judged_decision_space(None) == "global_legacy"
    for bad in (SECRET, "space\u202eevil", "space\ud800",
                " " * 200000, "s1 " + " " * 200000):
        assert judged_decision_space(bad) is None
        with pytest.raises(dtc.DecisionTwinContractError) as e:
            dtc.envelope_space_id(bad)
        assert SECRET not in str(e.value)
    assert decision_kind_fact("boundary") == {
        "kind": "text", "text": "boundary"}
    for bad in (SECRET, "boundary\u202e", "kind\ud800"):
        fact = decision_kind_fact(bad)
        assert fact["kind"] != "text" and SECRET not in repr(fact)
    # secret-shaped values under innocent keys never ride IPC
    for fn in (judged_decision_params,
               judged_intel_decision_params):
        assert fn({"note": SECRET}) is None
        assert fn({"rows": [{"text": SECRET}]}) is None
        assert fn({"note": "x\u202ey"}) is None
        assert fn({"phase": "body", "n": 3}) == {
            "phase": "body", "n": 3}
    with pytest.raises(dtc.DecisionTwinContractError):
        dtc.build_request("add", "s1", {"note": SECRET})


def test_delete_verdict_consistent_and_copied():
    from src.common.decision_value import decision_verdict_or_none as dv

    good = {"deleted": True, "kept_indices": [0, 2],
            "clear_key": False}
    out = dv(good, "delete")
    assert out == good
    out["kept_indices"].append(99)
    assert good["kept_indices"] == [0, 2]  # no alias backfill
    assert dv({"deleted": True, "kept_indices": [],
               "clear_key": True}, "delete") is not None
    assert dv({"deleted": False, "kept_indices": [0],
               "clear_key": False}, "delete") is not None
    for bad in (
            {"deleted": True, "kept_indices": [0, 1],
             "clear_key": True},
            {"deleted": False, "kept_indices": [0],
             "clear_key": True},
            {"deleted": True, "kept_indices": [],
             "clear_key": False},
            {"deleted": True, "kept_indices": [2, 0],
             "clear_key": False}):
        assert dv(bad, "delete") is None


def test_intel_huge_int_never_crashes():
    from src.common.decision_value import (
        intel_decision_verdict_or_none as iv)

    huge = 10 ** 400
    assert iv({"action": "forecast", "decision_ready": True,
               "reasons": [], "confidence": huge,
               "approval_required": True,
               "sensitive_action": False,
               "executed": False}) is None
    assert iv({"action": "score", "weights_norm": [huge],
               "order": [0], "scores": [1.0],
               "breakdowns": [[1.0]], "dropped_cross_space": 0,
               "recommendation_index": 0,
               "decided_by_hughes": False}) is None
    assert iv({"action": "opportunity", "order": [0],
               "age_days_rounded": [huge], "stale": [False],
               "rejected": 0, "dropped_cross_space": 0,
               "contacted_anyone": False}) is None


def test_intel_verdict_reconciles():
    from src.common.decision_value import (
        intel_decision_verdict_or_none as iv)

    # raise source only from the adapter's real probe set
    assert iv({"action": "raise",
               "source": "space_probe"}) is not None
    assert iv({"action": "raise",
               "source": "sk_proj_" + "a" * 40}) is None
    assert iv({"action": "raise", "source": "anything"}) is None
    # score: breakdown sums to score, order ranks by score desc
    good = {"action": "score", "weights_norm": [1.0],
            "order": [1, 0], "scores": [1.0, 9.0],
            "breakdowns": [[1.0], [9.0]],
            "dropped_cross_space": 0, "recommendation_index": 1,
            "decided_by_hughes": False}
    assert iv(good) is not None
    bad = dict(good, order=[0, 1], recommendation_index=0)
    assert iv(bad) is None
    bad = dict(good, breakdowns=[[0.0], [9.0]])
    assert iv(bad) is None
    # opportunity: stale is age > 30 (future age may be negative)
    opp = {"action": "opportunity", "order": [0, 1],
           "age_days_rounded": [5.0, 40.0],
           "stale": [False, True], "rejected": 0,
           "dropped_cross_space": 0, "contacted_anyone": False}
    assert iv(opp) is not None
    assert iv(dict(opp, age_days_rounded=[-5.0, 40.0])) is not None
    assert iv(dict(opp, age_days_rounded=[-5.0, 40.0],
                   stale=[True, True])) is None
    assert iv(dict(opp, stale=[True, True])) is None
    assert iv(dict(opp, stale=[False, False])) is None


def test_error_params_never_ride():
    from src.common.decision_value import decision_error_parts

    parts = decision_error_parts({
        "name": "DecisionTwinCoreError", "reason": "invalid_fact",
        "message": SECRET, "params": {"note": SECRET}})
    assert parts["reason"] == "invalid_fact"
    assert SECRET not in repr(parts)
