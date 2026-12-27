"""model-check-b guard: dual-engine model-pick adapter shapes."""
import pytest

from src.dual_engine import model_pick as mp
from src.dual_engine.computer import MissingSpaceError, SidecarUnavailableError

S = "SECRETXYZ"


def test_envelope_space_judged():
    assert mp.envelope_space_id({"api_key": S}) == "global_legacy"
    assert mp.envelope_space_id("x" * 100000) == "global_legacy"
    assert mp.envelope_space_id(" space-1 ") == "space-1"
    assert mp.envelope_space_id(None) == "global_legacy"


def test_build_request_judged():
    with pytest.raises(mp.ModelPickContractError) as e:
        mp.build_request(["pick"], "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(mp.ModelPickContractError) as e:
        mp.build_request(S, "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(mp.ModelPickContractError):
        mp.build_request("pick", "global_legacy", "abc")
    req = mp.build_request(
        "pick", "global_legacy",
        {"api_key": S, "difficulty": "light"})
    assert "api_key" not in req["params"]
    assert req["params"]["difficulty"] == "light"
    with pytest.raises(MissingSpaceError):
        mp.build_request("pick", "x" * 100000, {})


def test_unwrap_judged():
    with pytest.raises(mp.ModelPickContractError):
        mp.unwrap_response("nope")
    with pytest.raises(mp.ModelPickContractError) as e:
        mp.unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": {"k": S}}})
    assert S not in str(e.value)
    with pytest.raises(mp.ModelPickContractError) as e:
        mp.unwrap_response({"ok": False, "error": "boom" + S})
    assert S not in str(e.value)
    # true TS refusal stays typed with reason
    with pytest.raises(mp.ModelPickRefusalError) as e:
        mp.unwrap_response({"ok": False, "error": {
            "name": "ModelPickCoreError", "reason": "empty_pool",
            "message": "no candidates"}})
    assert e.value.reason == "empty_pool"
    assert mp.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}


def test_client_transport_no_echo():
    def boom(req):
        raise RuntimeError("down " + S)
    with pytest.raises(SidecarUnavailableError) as e:
        mp.ModelPickClient(boom).call("pick", "global_legacy", {})
    assert S not in str(e.value)


def test_sidecar_judged():
    class SC:
        def call(self, *a, **k):
            raise RuntimeError("down " + S)
    with pytest.raises(SidecarUnavailableError) as e:
        mp.sidecar_transport(SC())(
            {"method": "pick", "space_id": "global_legacy", "params": {}})
    assert S not in str(e.value)

    class SC2:
        def call(self, *a, **k):
            return "notmap"
    with pytest.raises(SidecarUnavailableError):
        mp.sidecar_transport(SC2())(
            {"method": "pick", "space_id": "global_legacy", "params": {}})

    class SC3:
        called = False

        def call(self, *a, **k):
            SC3.called = True
            return {"outcome": {}}
    with pytest.raises(SidecarUnavailableError):
        mp.sidecar_transport(SC3())(
            {"method": ["x"], "space_id": {"api_key": S}, "params": "abc"})
    assert SC3.called is False

    class SC4:
        def call(self, *a, **k):
            raise RuntimeError("ModelPickCoreError[empty_pool]: none")
    out = mp.sidecar_transport(SC4())(
        {"method": "pick", "space_id": "global_legacy", "params": {}})
    assert out["error"]["reason"] == "empty_pool"
