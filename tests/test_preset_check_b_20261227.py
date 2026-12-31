"""Preset residual guards (preset-check-b 20261227).

Dual-engine MCP preset adapter shapes: registration
docs/PRESET-CHECK-B-20261227.md. First batch (20261226)
judged subscription/MCP catalog/vendor surfaces; the
hand-rolled mcp.presets adapter envelope/build/unwrap/
client/sidecar/judge shapes were not redone there.
"""
import pytest

from src.dual_engine import mcp_preset as m
from src.dual_engine.computer import MissingSpaceError

SECRET = "SECRETXYZ"


def test_envelope_and_build_shapes():
    assert m.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" sp1 ") == "sp1"
    assert m.envelope_space_id(None) == "global_legacy"
    with pytest.raises(m.McpPresetContractError) as exc:
        m.build_request(["status"], "sp1")
    assert SECRET not in str(exc.value)
    with pytest.raises(m.McpPresetContractError) as exc:
        m.build_request(SECRET, "sp1")
    assert SECRET not in str(exc.value)
    with pytest.raises(m.McpPresetContractError):
        m.build_request("status", "sp1", "abc")
    req = m.build_request(
        "status", "sp1", {"api_key": SECRET, "ok": True, "n": 3})
    assert req == {"method": "status", "space_id": "sp1",
                   "params": {"ok": True, "n": 3}}
    with pytest.raises(MissingSpaceError):
        m.build_request("status", "x" * 100000)
    with pytest.raises(MissingSpaceError):
        m.build_request("status", {"api_key": SECRET})


def test_unwrap_shapes():
    with pytest.raises(m.McpPresetContractError):
        m.unwrap_response("nope")
    with pytest.raises(m.McpPresetContractError) as exc:
        m.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"api_key": SECRET}}})
    assert SECRET not in str(exc.value)
    with pytest.raises(m.McpPresetRefusalError) as exc:
        m.unwrap_response({"ok": False, "error": {
            "name": "McpPresetCoreError", "reason": "bad_id",
            "message": "refused",
            "params": {"api_key": SECRET, "ok": True}}})
    assert exc.value.reason == "bad_id"
    assert exc.value.params == {"ok": True}
    assert m.unwrap_response({"ok": True, "result": 7}) == 7


def test_client_transport_neutral():
    def boom(request):
        raise RuntimeError(SECRET)
    with pytest.raises(Exception) as exc:
        m.McpPresetClient(boom).call("status", "sp1")
    assert SECRET not in str(exc.value)
    assert "RuntimeError" in str(exc.value)


class _Fake:
    def __init__(self, outcome):
        self.outcome = outcome
        self.calls = 0

    def call(self, *args, **kwargs):
        self.calls += 1
        return self.outcome


def test_sidecar_shapes():
    fake = _Fake({"outcome": 1})
    transport = m.sidecar_transport(fake)
    with pytest.raises(Exception) as exc:
        transport({"space_id": {"api_key": SECRET},
                   "method": "status", "params": {}})
    assert fake.calls == 0
    assert SECRET not in str(exc.value)
    with pytest.raises(Exception):
        transport({"space_id": "sp1", "method": ["status"],
                   "params": {}})
    assert fake.calls == 0
    for outcome in ("nope", {"x": 1}):
        with pytest.raises(Exception) as exc:
            m.sidecar_transport(_Fake(outcome))(
                {"space_id": "sp1", "method": "status",
                 "params": {}})
        assert SECRET not in str(exc.value)

    class Boom:
        def call(self, *args, **kwargs):
            raise RuntimeError(SECRET)
    with pytest.raises(Exception) as exc:
        m.sidecar_transport(Boom())(
            {"space_id": "sp1", "method": "status", "params": {}})
    assert SECRET not in str(exc.value)
    ok = m.sidecar_transport(_Fake({"outcome": {"a": 1}}))(
        {"space_id": "sp1", "method": "status",
         "params": {"api_key": SECRET, "ok": True}})
    assert ok == {"ok": True, "result": {"a": 1}}


def test_judge_params_judged(monkeypatch):
    seen = {}

    class Client:
        def call(self, method, space_id, params=None):
            seen.update(method=method, space_id=space_id,
                        params=params)
            return {"done": True}

    monkeypatch.setattr(m, "default_client", lambda: Client())
    with pytest.raises(m.McpPresetContractError):
        m.judge("status", "sp1", "abc")
    out = m.judge("status", {"api_key": SECRET},
                  {"api_key": SECRET, "ok": True})
    assert out == {"done": True}
    assert seen["space_id"] == "global_legacy"
    assert seen["params"] == {"ok": True}
