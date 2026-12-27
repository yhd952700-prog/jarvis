"""trace-check-b guards: dual-engine chain-of-thought (trace_plan)
contract residual shapes fail closed, nothing echoes."""
import pytest

from src.dual_engine import reasoning_chain_of_thought_judgement as m

S = "SECRETXYZ"


def test_envelope_and_build_judged():
    assert m.envelope_space_id({"api_key": S}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(m.ReasoningChainOfThoughtContractError) as e:
        m.build_request(["trace_plan"], "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(m.ReasoningChainOfThoughtContractError):
        m.build_request("trace_plan", "global_legacy", "abc")
    req = m.build_request(
        "trace_plan", "global_legacy", {"api_key": S, "x": 1})
    assert req["params"] == {"x": 1}
    with pytest.raises(Exception) as e2:
        m.build_request("trace_plan", {"api_key": S}, {})
    assert S not in str(e2.value)


def test_unwrap_judged():
    with pytest.raises(m.ReasoningChainOfThoughtContractError):
        m.unwrap_response("nope")
    with pytest.raises(m.ReasoningChainOfThoughtContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": {"k": S}}})
    assert S not in str(e.value)
    with pytest.raises(m.ReasoningChainOfThoughtRefusalError) as e2:
        m.unwrap_response({"ok": False, "error": {
            "name": "ReasoningChainOfThoughtCoreError",
            "reason": "bad", "message": "m",
            "params": {"api_key": S, "y": 2}}})
    assert e2.value.params == {"y": 2}
    assert m.unwrap_response({"ok": True, "result": 3}) == 3


def test_transport_exceptions_neutral():
    def boom(request):
        raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        m.ReasoningChainOfThoughtClient(boom).call(
            "trace_plan", "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(Exception) as e2:
        m.ReasoningChainOfThoughtClient("nope").call(
            "trace_plan", "global_legacy", {})
    assert "not callable" not in str(e2.value)


def test_sidecar_judged():
    class Boom:
        def call(self, *a, **k):
            raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        m.sidecar_transport(Boom())({
            "space_id": "global_legacy", "method": "trace_plan",
            "params": {}})
    assert S not in str(e.value)

    class Garbage:
        def call(self, *a, **k):
            return "garbage"
    with pytest.raises(Exception):
        m.sidecar_transport(Garbage())({
            "space_id": "global_legacy", "method": "trace_plan",
            "params": {}})

    seen = {}

    class Capture:
        def call(self, op, payload, space_id=None):
            seen.update(op=op, payload=payload, space_id=space_id)
            return {"outcome": {"ok": 1}}
    # container space: garbage envelope never reaches sidecar
    with pytest.raises(Exception):
        m.sidecar_transport(Capture())({
            "space_id": {"k": S}, "method": ["x"],
            "params": {"api_key": S}})
    assert seen == {}
    out = m.sidecar_transport(Capture())({
        "space_id": "global_legacy", "method": ["x"],
        "params": {"api_key": S, "z": 1}})
    assert out == {"ok": True, "result": {"ok": 1}}
    assert seen["payload"]["op"] == ""
    assert seen["payload"]["payload"] == {"z": 1}


def test_judge_params_judged():
    with pytest.raises(m.ReasoningChainOfThoughtContractError):
        m.judge("trace_plan", "global_legacy", "abc")
