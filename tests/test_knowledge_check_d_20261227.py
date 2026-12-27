"""knowledge-check-d guards: knowledge dual-engine adapters fail closed."""
import pytest

from src.dual_engine import (
    knowledge_abstention as ka,
    knowledge_chunk as kc,
    knowledge_filetype_judgement as kf,
    knowledge_gate as kg,
)
from src.dual_engine.computer import MissingSpaceError, SidecarUnavailableError

SECRET = "SECRETXYZ"
CASES = [
    (kc, "text", "KnowledgeChunkCoreError", kc.KnowledgeChunkClient,
     kc.KnowledgeChunkContractError, kc.KnowledgeChunkRefusalError),
    (kg, "gate", "KnowledgeGateCoreError", kg.KnowledgeGateClient,
     kg.KnowledgeGateContractError, kg.KnowledgeGateRefusalError),
    (kf, "knowledge_filetype_judgement", "KnowledgeFiletypeCoreError",
     kf.KnowledgeFiletypeClient, kf.KnowledgeFiletypeContractError,
     kf.KnowledgeFiletypeRefusalError),
    (ka, "assess", "KnowledgeAbstentionError", ka.KnowledgeAbstentionClient,
     ka.KnowledgeAbstentionContractError, ka.KnowledgeAbstentionRefusalError),
]


@pytest.mark.parametrize("mod,method,ts_name,client,contract,refusal", CASES)
def test_envelope_and_build_judged(mod, method, ts_name, client, contract, refusal):
    assert mod.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert mod.envelope_space_id("x" * 100000) == "global_legacy"
    assert mod.envelope_space_id(" space1 ") == "space1"
    with pytest.raises(contract) as exc:
        mod.build_request(["x"], "space1", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(contract) as exc:
        mod.build_request("nope-" + SECRET, "space1", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(contract):
        mod.build_request(method, "space1", "abc")
    req = mod.build_request(method, "space1", {"api_key": SECRET, "ok": 1})
    assert req == {"method": method, "space_id": "space1", "params": {"ok": 1}}
    with pytest.raises(MissingSpaceError):
        mod.build_request(method, {"api_key": SECRET}, {})
    with pytest.raises(MissingSpaceError):
        mod.build_request(method, "x" * 100000, {})


@pytest.mark.parametrize("mod,method,ts_name,client,contract,refusal", CASES)
def test_unwrap_judged(mod, method, ts_name, client, contract, refusal):
    with pytest.raises(contract):
        mod.unwrap_response(["x"])
    with pytest.raises(contract) as exc:
        mod.unwrap_response({"ok": False, "error": {
            "name": {"k": SECRET}, "message": {"k": SECRET},
            "reason": {"k": SECRET}, "params": {"api_key": SECRET}}})
    assert SECRET not in str(exc.value)
    with pytest.raises(refusal) as exc:
        mod.unwrap_response({"ok": False, "error": {
            "name": ts_name, "message": "refused", "reason": "bad_input",
            "params": {"api_key": SECRET, "ok": 2}}})
    assert exc.value.reason == "bad_input"
    assert SECRET not in str(getattr(exc.value, "params", {}))
    assert mod.unwrap_response({"ok": True, "result": 7}) == 7


@pytest.mark.parametrize("mod,method,ts_name,client,contract,refusal", CASES)
def test_client_and_sidecar_judged(mod, method, ts_name, client, contract, refusal):
    def boom(req):
        raise RuntimeError("boom " + SECRET)
    with pytest.raises(SidecarUnavailableError) as exc:
        client(boom).call(method, "space1", {})
    assert SECRET not in str(exc.value)

    touched = []

    class SC:
        def call(self, *a, **k):
            touched.append((a, k))
            return {"outcome": 1}

    with pytest.raises(SidecarUnavailableError):
        mod.sidecar_transport(SC())({
            "space_id": {"api_key": SECRET}, "method": method,
            "params": {"api_key": SECRET}})
    assert touched == []

    class SC2:
        def call(self, *a, **k):
            return ["notmap"]

    with pytest.raises(SidecarUnavailableError):
        mod.sidecar_transport(SC2())(
            {"space_id": "space1", "method": method, "params": {}})

    class SC3:
        def call(self, *a, **k):
            raise RuntimeError("side " + SECRET)

    with pytest.raises(SidecarUnavailableError) as exc:
        mod.sidecar_transport(SC3())(
            {"space_id": "space1", "method": method, "params": {}})
    assert SECRET not in str(exc.value)

    class SC4:
        def call(self, *a, **k):
            raise RuntimeError(f"{ts_name}[bad_input]: refused")

    out = mod.sidecar_transport(SC4())(
        {"space_id": "space1", "method": method, "params": {}})
    assert out["ok"] is False and out["error"]["reason"] == "bad_input"


def test_judge_params_judged(monkeypatch):
    # judge() must not dict() bare-string params into a crash/char-split;
    # judged params reach build_request which fails closed neutrally.
    for mod, method in [(kc, "text"), (kf, "knowledge_filetype_judgement")]:
        class FakeClient:
            def call(self, m, space, params=None):
                return mod.build_request(m, space, params)
        monkeypatch.setattr(mod, "default_client", lambda fc=FakeClient: fc())
        with pytest.raises(Exception) as exc:
            if mod is kc:
                mod.judge(method, "space1", "abc")
            else:
                mod.judge(method, "abc")
        assert SECRET not in str(exc.value)
        assert not isinstance(exc.value, (TypeError, ValueError)) or \
            "params" in str(exc.value)
