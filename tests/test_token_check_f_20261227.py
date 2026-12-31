"""Token-check-f guards: search-tokens contract shapes fail closed.

Residual face (token b JWT/bearer/pairing, c invite, d local
proof, e ops token report already judged): the dual-engine
search-tokens judgement envelope/build/unwrap/transport/sidecar
echoed container reprs (secrets), crashed on unhashable method /
bare params / non-mapping response or sidecar outcome, and let
secret-named params ride into IPC.  The domain ``codes`` fact
list (per-character classes, can exceed 1000) must survive.
"""
import pytest

from src.dual_engine import search_tokens_judgement as m

SECRET = {"k": "sk-guard-123"}


def test_envelope_space_judged():
    assert m.envelope_space_id(SECRET) == m.GLOBAL_SPACE
    assert m.envelope_space_id("x" * 100000) == m.GLOBAL_SPACE
    assert m.envelope_space_id(" space-1 ") == "space-1"
    assert m.envelope_space_id(None) == m.GLOBAL_SPACE


def test_build_request_judged():
    with pytest.raises(m.SearchTokensContractError):
        m.build_request(["token_runs"], "global_legacy")
    with pytest.raises(m.SearchTokensContractError) as e:
        m.build_request("banana-secret", "global_legacy")
    assert "banana" not in str(e.value)
    with pytest.raises(m.SearchTokensContractError):
        m.build_request("token_runs", "global_legacy", "abc")
    req = m.build_request(
        "token_runs", "global_legacy",
        {"api_key": "sk-guard-123", "phase": "runs",
         "codes": [1] * 5000})
    assert "api_key" not in req["params"]
    assert req["params"]["phase"] == "runs"
    assert len(req["params"]["codes"]) == 5000
    with pytest.raises(Exception) as e:
        m.build_request("token_runs", SECRET)
    assert "sk-guard" not in str(e.value)


def test_unwrap_judged():
    with pytest.raises(m.SearchTokensContractError):
        m.unwrap_response("nope")
    with pytest.raises(m.SearchTokensContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET, "reason": SECRET}})
    assert "sk-guard" not in str(e.value)
    with pytest.raises(m.SearchTokensContractError):
        m.unwrap_response({"ok": False, "error": "boom"})
    assert m.unwrap_response({"ok": True, "result": 7}) == 7
    with pytest.raises(m.SearchTokensRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "SearchTokensCoreError", "reason": "bad_shape",
            "message": "shape invalid",
            "params": {"api_key": "sk-guard-123", "x": 1}}})
    assert e.value.reason == "bad_shape"
    assert "api_key" not in e.value.params


def test_client_transport_judged():
    def boom(req):
        raise RuntimeError("dial sk-guard-123 failed")
    with pytest.raises(m.SidecarUnavailableError) as e:
        m.SearchTokensClient(boom).call("token_runs", "global_legacy")
    assert "sk-guard" not in str(e.value)
    with pytest.raises(m.SidecarUnavailableError):
        m.SearchTokensClient(None).call("token_runs", "global_legacy")
    with pytest.raises(m.SearchTokensContractError):
        m.SearchTokensClient(
            lambda r: ["x"]).call("token_runs", "global_legacy")


def test_sidecar_transport_judged():
    class Bad:
        def call(self, *a, **k):
            return "not-a-dict"
    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(Bad())(
            {"method": "token_runs", "space_id": "global_legacy",
             "params": {}})

    seen = []

    class Good:
        def call(self, *a, **k):
            seen.append((a, k))
            return {"outcome": 1}
    # Garbage envelope never reaches the sidecar.
    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(Good())(
            {"method": ["token_runs"], "space_id": SECRET,
             "params": "abc"})
    assert seen == []
    out = m.sidecar_transport(Good())(
        {"method": "token_runs", "space_id": "global_legacy",
         "params": {"api_key": "sk-guard-123", "phase": "runs"}})
    assert out == {"ok": True, "result": 1}
    assert "api_key" not in seen[0][0][1]["payload"]

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("dial sk-guard-123 failed")
    with pytest.raises(m.SidecarUnavailableError) as e:
        m.sidecar_transport(Boom())(
            {"method": "token_runs", "space_id": "global_legacy",
             "params": {}})
    assert "sk-guard" not in str(e.value)
