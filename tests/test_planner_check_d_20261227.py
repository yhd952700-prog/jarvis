"""planner-check-d: intel evaluate-plan adapter residual faces."""
import pytest

from src.dual_engine.intel_evaluate_plan_judgement import (
    GLOBAL_SPACE, IntelEvaluatePlanClient,
    IntelEvaluatePlanContractError, IntelEvaluatePlanRefusalError,
    SidecarUnavailableError, build_request, envelope_space_id,
    judge, sidecar_transport, unwrap_response)

S = "secret123"


def test_envelope_judged():
    assert envelope_space_id([S]) == GLOBAL_SPACE
    assert envelope_space_id("x" * 100000) == GLOBAL_SPACE
    assert envelope_space_id(" sp1 ") == "sp1"
    assert envelope_space_id(None) == GLOBAL_SPACE


def test_build_judged():
    with pytest.raises(IntelEvaluatePlanContractError) as e:
        build_request(["eval_verdict"], "sp1", {})
    assert S not in str(e.value)
    with pytest.raises(IntelEvaluatePlanContractError) as e:
        build_request(S, "sp1", {})
    assert S not in str(e.value)
    with pytest.raises(IntelEvaluatePlanContractError):
        build_request("eval_verdict", "sp1", "abc")
    req = build_request("eval_verdict", "sp1",
                        {"api_key": S, "phase": "eval", "n": 3})
    assert req["params"] == {"phase": "eval", "n": 3}


def test_unwrap_judged():
    for bad in ("nope", {"ok": False, "error": "nope"},
                {"ok": False, "error": {"name": [S],
                                        "message": {"k": S}}}):
        with pytest.raises(IntelEvaluatePlanContractError) as e:
            unwrap_response(bad)
        assert S not in str(e.value)
    with pytest.raises(IntelEvaluatePlanRefusalError) as e:
        unwrap_response({"ok": False, "error": {
            "name": "IntelEvaluatePlanCoreError", "reason": "bad",
            "message": "m", "params": {"api_key": S, "x": 1}}})
    assert e.value.reason == "bad"
    assert e.value.params == {"x": 1}
    assert unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}


def test_transport_no_echo():
    def boom(req):
        raise RuntimeError(S)
    with pytest.raises(SidecarUnavailableError) as e:
        IntelEvaluatePlanClient(boom).call("eval_verdict", "sp1", {})
    assert S not in str(e.value)


def test_sidecar_judged():
    calls = []

    class SC:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": {"action": "ok"}}

    with pytest.raises(SidecarUnavailableError):
        sidecar_transport(SC())({"space_id": [S], "method": ["x"],
                                 "params": "abc"})
    assert calls == []
    out = sidecar_transport(SC())(
        {"space_id": "sp1", "method": "eval_verdict",
         "params": {"api_key": S, "x": 1}})
    assert out == {"ok": True, "result": {"action": "ok"}}
    assert calls[0][0][1]["payload"] == {"x": 1}

    class Bad:
        def call(self, *a, **k):
            return "nope"
    with pytest.raises(SidecarUnavailableError):
        sidecar_transport(Bad())({"space_id": "sp1",
                                  "method": "eval_verdict",
                                  "params": {}})

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError(S)
    with pytest.raises(SidecarUnavailableError) as e:
        sidecar_transport(Boom())({"space_id": "sp1",
                                   "method": "eval_verdict",
                                   "params": {}})
    assert S not in str(e.value)


def test_judge_bare_params():
    with pytest.raises(IntelEvaluatePlanContractError):
        judge("eval_verdict", "sp1", "abc")
