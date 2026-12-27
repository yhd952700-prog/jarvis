"""circuit-check-b guards: dual-engine circuit adapter shapes."""
from __future__ import annotations

import pytest

import src.dual_engine.circuit_value_judgement as c
from src.dual_engine.computer import MissingSpaceError

S = "SECRETXYZ"


def test_envelope_and_build_judged():
    assert c.envelope_space_id({"api_key": S}) == "global_legacy"
    assert c.envelope_space_id("x" * 100000) == "global_legacy"
    assert c.envelope_space_id(" space-1 ") == "space-1"
    assert c.envelope_space_id(None) == "global_legacy"
    with pytest.raises(c.CircuitValueContractError) as e:
        c.build_request(["count"], "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(c.CircuitValueContractError) as e:
        c.build_request(S, "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(c.CircuitValueContractError):
        c.build_request("count", "global_legacy", "abc")
    req = c.build_request("count", "global_legacy",
                          {"api_key": S, "value": {"kind": "int"}})
    assert S not in repr(req)
    assert req["params"]["value"] == {"kind": "int"}
    with pytest.raises(MissingSpaceError):
        c.build_request("count", "x" * 100000, {})
    with pytest.raises(MissingSpaceError):
        c.build_request("count", {"api_key": S}, {})


def test_unwrap_judged():
    with pytest.raises(c.CircuitValueContractError):
        c.unwrap_response("x")
    with pytest.raises(c.CircuitValueContractError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": {"k": S}}})
    assert S not in str(e.value)
    with pytest.raises(c.CircuitValueRefusalError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": "CircuitValueCoreError", "reason": "bad_value",
            "message": "refused", "params": {"api_key": S}}})
    assert e.value.reason == "bad_value"
    assert S not in repr(e.value.params)
    assert c.unwrap_response({"ok": True, "result": {"ok": True}}) == {"ok": True}


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        c.CircuitValueClient(boom).call("count", "global_legacy", {})
    assert S not in str(e.value)

    calls = []

    class SC:
        def call(self, *a, **k):
            calls.append((a, k))
            return "garbage"

    with pytest.raises(Exception) as e:
        c.sidecar_transport(SC())(
            {"method": "count", "space_id": {"api_key": S}, "params": {}})
    assert S not in str(e.value)
    assert calls == []
    with pytest.raises(Exception):
        c.sidecar_transport(SC())(
            {"method": "count", "space_id": "global_legacy", "params": {}})

    class SC2:
        def call(self, *a, **k):
            raise RuntimeError(S)

    with pytest.raises(Exception) as e:
        c.sidecar_transport(SC2())(
            {"method": "count", "space_id": "global_legacy", "params": {}})
    assert S not in str(e.value)

    class SC3:
        def call(self, *a, **k):
            raise RuntimeError("CircuitValueCoreError[bad_value]: refused")

    out = c.sidecar_transport(SC3())(
        {"method": "count", "space_id": "global_legacy", "params": {}})
    assert out["error"]["reason"] == "bad_value"
