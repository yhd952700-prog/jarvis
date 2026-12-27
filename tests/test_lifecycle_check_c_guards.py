"""lifecycle-check-c: kernels lifecycle dual adapter + verdict refill."""
import pytest
from fastapi import HTTPException
import src.dual_engine.kernels_lifecycle_judgement as c
from src.gateway import kernels as mod

S = {"api_key": "SECRET123"}

def test_envelope_and_build_judged():
    assert c.envelope_space_id(S) == "global_legacy"
    assert c.envelope_space_id("x" * 100000) == "global_legacy"
    assert c.envelope_space_id(" space-1 ") == "space-1"
    for bad in (["drive"], "xSECRET123"):
        with pytest.raises(c.KernelsLifecycleContractError) as e:
            c.build_request(bad, "global_legacy", {})
        assert "SECRET123" not in str(e.value)
    with pytest.raises(c.KernelsLifecycleContractError):
        c.build_request("drive", "global_legacy", "ab")
    req = c.build_request("drive", "global_legacy",
                          {"phase": "entry", **S})
    assert "api_key" not in req["params"]
    with pytest.raises(Exception):
        c.build_request("drive", S, {})

def test_unwrap_judged():
    with pytest.raises(c.KernelsLifecycleContractError):
        c.unwrap_response("x")
    with pytest.raises(c.KernelsLifecycleContractError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": S, "message": S, "reason": "r", "params": S}})
    assert "SECRET123" not in str(e.value)
    with pytest.raises(c.KernelsLifecycleRefusalError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": "KernelsLifecycleCoreError",
            "message": "refused", "reason": "bad_facts",
            "params": S}})
    assert e.value.params == {}
    assert c.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}

def test_client_sidecar_no_echo_zero_touch():
    def boom(req):
        raise RuntimeError("SECRET123")
    with pytest.raises(Exception) as e:
        c.KernelsLifecycleClient(boom).call("drive", "global_legacy", {})
    assert "SECRET123" not in str(e.value)
    with pytest.raises(c.KernelsLifecycleContractError):
        c.KernelsLifecycleClient(lambda r: "x").call(
            "drive", "global_legacy", {})
    calls = []
    class Side:
        def call(self, *a, **k):
            calls.append(1); raise RuntimeError("SECRET123 boom")
    with pytest.raises(Exception) as e:
        c.sidecar_transport(Side())(
            {"space_id": "global_legacy", "method": "drive", "params": {}})
    assert "SECRET123" not in str(e.value)
    class Side2:
        def call(self, *a, **k):
            calls.append(1); return {"nope": 1}
    with pytest.raises(Exception):
        c.sidecar_transport(Side2())(
            {"space_id": "global_legacy", "method": "drive", "params": {}})
    before = len(calls)
    with pytest.raises(Exception):
        c.sidecar_transport(Side2())("x")
    with pytest.raises(Exception):
        c.sidecar_transport(Side2())(
            {"space_id": S, "method": "drive", "params": {}})
    assert len(calls) == before
    with pytest.raises(c.KernelsLifecycleContractError):
        c.judge("drive", "global_legacy", "ab")

class _Entry:
    reason = None
    def accessor(self): return None

def _drive(monkeypatch, verdicts):
    monkeypatch.setattr(mod, "get_entry", lambda n: _Entry())
    seq = iter(verdicts)
    monkeypatch.setattr(c, "judge", lambda *a, **k: next(seq))
    return mod._drive_kernel_lifecycle("memory", "pause")

def test_verdict_refill_judged(monkeypatch):
    for v in ("x", {}, {"outcome": "unknown_kernel",
                        "status_code": S, "error": S},
              {"outcome": "probe_reason", "extra": S}):
        with pytest.raises(c.KernelsLifecycleContractError) as e:
            _drive(monkeypatch, [v])
        assert "SECRET123" not in str(e.value)
    # reason_code -1 must not wrap to resume reason
    with pytest.raises(c.KernelsLifecycleContractError):
        _drive(monkeypatch, [
            {"outcome": "probe_reason"}, {"outcome": "probe_instance"},
            {"outcome": "no_instance", "status_code": 409,
             "error": "no_instance_present", "reason_code": -1}])
    # reason_code inconsistent with pause action
    with pytest.raises(c.KernelsLifecycleContractError):
        _drive(monkeypatch, [
            {"outcome": "probe_reason"}, {"outcome": "probe_instance"},
            {"outcome": "no_instance", "status_code": 409,
             "error": "no_instance_present", "reason_code": 1}])
    # true shape still refills
    with pytest.raises(HTTPException) as e:
        _drive(monkeypatch, [
            {"outcome": "probe_reason"}, {"outcome": "probe_instance"},
            {"outcome": "no_instance", "status_code": 409,
             "error": "no_instance_present", "reason_code": 0}])
    assert e.value.status_code == 409
    assert "无法恢复" not in e.value.detail["reason"]

def test_done_key_judged(monkeypatch):
    class Inst:
        lifecycle = None
        def pause(self): pass
    class E2:
        reason = None
        def accessor(self): return Inst()
    monkeypatch.setattr(mod, "get_entry", lambda n: E2())
    seq = iter([{"outcome": "probe_reason"},
                {"outcome": "probe_instance"},
                {"outcome": "proceed", "action": "pause"},
                {"outcome": "done", "done_key": S}])
    monkeypatch.setattr(c, "judge", lambda *a, **k: next(seq))
    with pytest.raises(c.KernelsLifecycleContractError):
        mod._drive_kernel_lifecycle("memory", "pause")
