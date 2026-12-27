"""eval-check 20261227 guard: llm-eval contract + benchmark
client/sidecar residual shapes fail closed, nothing echoes."""
import pytest

from src.dual_engine import benchmark_judgement as B
from src.dual_engine import llm_eval_judgement as L
from src.dual_engine.computer import SidecarUnavailableError

SECRET = {"api_key": "SECRET"}


def test_envelope_and_build_judged():
    assert L.envelope_space_id(SECRET) == "global_legacy"
    assert L.envelope_space_id("x" * 100000) == "global_legacy"
    assert L.envelope_space_id("sp-1") == "sp-1"
    with pytest.raises(L.LlmEvalContractError):
        L.build_request(["validate"], "sp")
    with pytest.raises(L.LlmEvalContractError) as e:
        L.build_request("nope SECRET", "sp")
    assert "SECRET" not in str(e.value)
    with pytest.raises(L.LlmEvalContractError):
        L.build_request("validate", "sp", "abc")
    req = L.build_request("validate", "sp", dict(SECRET, ok=1))
    assert req["params"] == {"ok": 1}


def test_unwrap_judged():
    with pytest.raises(L.LlmEvalContractError):
        L.unwrap_response("junk")
    with pytest.raises(L.LlmEvalContractError) as e:
        L.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET,
            "reason": SECRET, "params": SECRET}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(L.LlmEvalRefusalError) as e:
        L.unwrap_response({"ok": False, "error": {
            "name": "LlmEvalCoreError", "reason": "bad_metric",
            "message": "refused", "params": dict(SECRET, a=1)}})
    assert e.value.reason == "bad_metric"
    assert e.value.params == {"a": 1}
    assert L.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_fail_closed():
    def boom(_req):
        raise RuntimeError("SECRET")
    with pytest.raises(SidecarUnavailableError) as e:
        L.LlmEvalClient(boom).call("validate", "sp")
    assert "SECRET" not in str(e.value)

    touched = []

    class SC:
        def call(self, *a, **k):
            touched.append((a, k))
            return {"outcome": 1}

    with pytest.raises(SidecarUnavailableError):
        L.sidecar_transport(SC())(
            {"space_id": SECRET, "method": ["x"], "params": "abc"})
    assert touched == []

    class Junk:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(SidecarUnavailableError):
        L.sidecar_transport(Junk())(
            {"space_id": "sp", "method": "validate", "params": {}})

    class Refuse:
        def call(self, *a, **k):
            raise RuntimeError("LlmEvalCoreError[bad]: SECRET")

    out = L.sidecar_transport(Refuse())(
        {"space_id": "sp", "method": "validate", "params": {}})
    # typed refusal mapped; reason kept, message judged text
    assert out["error"]["reason"] == "bad"


def test_benchmark_client_sidecar_residual():
    def boom(_req):
        raise RuntimeError("SECRET")
    with pytest.raises(SidecarUnavailableError) as e:
        B.BenchmarkJudgementClient(boom).call("list", "sp")
    assert "SECRET" not in str(e.value)

    touched = []

    class SC:
        def call(self, *a, **k):
            touched.append((a, k))
            return {"outcome": 1}

    with pytest.raises(SidecarUnavailableError):
        B.sidecar_transport(SC())(
            {"space_id": SECRET, "method": ["x"], "params": "abc"})
    assert touched == []

    class Junk:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(SidecarUnavailableError):
        B.sidecar_transport(Junk())(
            {"space_id": "sp", "method": "list", "params": {}})
