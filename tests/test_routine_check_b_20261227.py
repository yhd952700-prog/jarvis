"""routine-check-b: routine-config contract judgement."""
import pytest

from src.dual_engine import routine_config as c

S = "SECRETXYZ"


def test_envelope_and_build_judged():
    assert c.envelope_space_id({"api_key": S}) == "global_legacy"
    assert c.envelope_space_id("x" * 100000) == "global_legacy"
    assert c.envelope_space_id(" sp ") == "sp"
    with pytest.raises(c.RoutineConfigContractError) as e:
        c.build_request(["window"], "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(c.RoutineConfigContractError) as e:
        c.build_request("nope-" + S, "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(c.RoutineConfigContractError):
        c.build_request("window", "global_legacy", "abc")
    req = c.build_request("window", "global_legacy",
                          {"api_key": S, "n": 1})
    assert req["params"] == {"n": 1}
    with pytest.raises(Exception):
        c.build_request("window", {"k": S}, {})


def test_unwrap_judged():
    with pytest.raises(c.RoutineConfigContractError):
        c.unwrap_response("x")
    with pytest.raises(c.RoutineConfigContractError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": {"k": S}}})
    assert S not in str(e.value)
    with pytest.raises(c.RoutineConfigRefusalError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": "RoutineConfigCoreError", "reason": "bad_window",
            "message": "bad", "params": {"api_key": S, "n": 2}}})
    assert e.value.reason == "bad_window"
    assert e.value.params == {"n": 2}
    assert c.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_exc_neutral():
    def boom(req):
        raise RuntimeError(S)
    with pytest.raises(c.SidecarUnavailableError) as e:
        c.RoutineConfigClient(boom).call("window", "global_legacy", {})
    assert S not in str(e.value) and "RuntimeError" in str(e.value)
    with pytest.raises(c.SidecarUnavailableError):
        c.RoutineConfigClient(None).call("window", "global_legacy", {})


def test_sidecar_judged_zero_touch():
    calls = []

    class SC:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": {"ok": 1}}

    with pytest.raises(c.SidecarUnavailableError):
        c.sidecar_transport(SC())({"space_id": {"k": S},
                                   "method": ["window"],
                                   "params": {"api_key": S}})
    assert calls == []

    class SC2:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(c.SidecarUnavailableError):
        c.sidecar_transport(SC2())({"space_id": "global_legacy",
                                    "method": "window", "params": {}})

    class SC3:
        def call(self, *a, **k):
            raise RuntimeError(S)

    with pytest.raises(c.SidecarUnavailableError) as e:
        c.sidecar_transport(SC3())({"space_id": "global_legacy",
                                    "method": "window", "params": {}})
    assert S not in str(e.value)

    out = c.sidecar_transport(SC())({"space_id": "global_legacy",
                                     "method": "window",
                                     "params": {"api_key": S, "n": 1}})
    assert out == {"ok": True, "result": {"ok": 1}}
    assert calls[-1][0][1]["payload"] == {"n": 1}
