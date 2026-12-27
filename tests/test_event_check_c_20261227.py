"""event-check-c: dual event-json-safe adapter shapes fail-closed."""
import pytest

from src.dual_engine.event_json_safe_judgement import (
    EventJsonSafeClient, EventJsonSafeContractError,
    EventJsonSafeRefusalError, build_request, envelope_space_id,
    judge, sidecar_transport, unwrap_response,
)

SECRET = "SECRET-VALUE"


def test_envelope_and_build_judged():
    assert envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert envelope_space_id("x" * 100000) == "global_legacy"
    assert envelope_space_id(" s1 ") == "s1"
    with pytest.raises(EventJsonSafeContractError):
        build_request(["node"], "s1", {})
    with pytest.raises(EventJsonSafeContractError) as e:
        build_request("bogus", "s1", {})
    assert "bogus" not in str(e.value)
    with pytest.raises(EventJsonSafeContractError):
        build_request("node", "s1", "abc")
    req = build_request("node", "s1", {"api_key": SECRET, "kind": "x"})
    assert SECRET not in str(req)
    with pytest.raises(Exception) as e:  # MissingSpaceError
        build_request("node", {"api_key": SECRET}, {})
    assert SECRET not in str(e.value)


def test_unwrap_judged():
    for bad in ("nope", {"ok": False, "error": "boom"}, None):
        with pytest.raises(EventJsonSafeContractError):
            unwrap_response(bad)
    with pytest.raises(EventJsonSafeContractError) as e:
        unwrap_response({"ok": False, "error": {
            "name": {"x": SECRET}, "message": {"y": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(EventJsonSafeRefusalError) as e:
        unwrap_response({"ok": False, "error": {
            "name": "EventJsonSafeCoreError", "reason": "bad",
            "message": "refused", "params": {"api_key": SECRET}}})
    assert SECRET not in str(e.value.params)
    assert unwrap_response({"ok": True, "result": 3}) == 3


def test_client_transport_no_echo():
    def bad(req):
        raise RuntimeError(SECRET)
    with pytest.raises(Exception) as e:
        EventJsonSafeClient(bad).call("node", "s1", {})
    assert SECRET not in str(e.value)


def test_sidecar_judged():
    calls = []

    class SC:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": 1}
    t = sidecar_transport(SC())
    with pytest.raises(Exception):
        t({"space_id": {"api_key": SECRET}, "method": "node",
           "params": {}})
    assert calls == []

    class SC2:
        def call(self, *a, **k):
            raise RuntimeError(SECRET)
    with pytest.raises(Exception) as e:
        sidecar_transport(SC2())(
            {"space_id": "s1", "method": "node", "params": {}})
    assert SECRET not in str(e.value)

    class SC3:
        def call(self, *a, **k):
            return "nope"
    with pytest.raises(Exception):
        sidecar_transport(SC3())(
            {"space_id": "s1", "method": "node", "params": {}})


def test_judge_params_judged():
    with pytest.raises(EventJsonSafeContractError):
        judge("node", "s1", "abc")
