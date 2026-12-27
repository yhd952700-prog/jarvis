"""Session-check-c guards: dual-engine session lifecycle contract shapes.

Probe-proven residual defects (2026-12-27): container space str()
repr (with secret) into the IPC envelope, astronomical space
accepted, unhashable method crash, unknown method echoed, bare
string params crash, secret-key params into the request, non-
mapping response / sidecar outcome crash, container error repr
and transport/sidecar exception text echoed, refusal params
secret riding. Judgement delegates to session_value (sole
authority, itself delegating failure_value); garbage fails
closed neutral, never repr into IPC/errors.
"""
from __future__ import annotations

import pytest

from src.dual_engine import session_lifecycle_judgement as c

SECRET = "SECRETXYZ"
M = "session_lifecycle"


def test_envelope_and_build_shapes():
    assert c.envelope_space_id([SECRET]) == c.GLOBAL_SPACE
    assert c.envelope_space_id("x" * 100000) == c.GLOBAL_SPACE
    assert c.envelope_space_id(" space-1 ") == "space-1"
    assert c.envelope_space_id(None) == c.GLOBAL_SPACE
    with pytest.raises(c.SessionLifecycleContractError) as e:
        c.build_request([SECRET], c.GLOBAL_SPACE, {})
    assert SECRET not in str(e.value)
    with pytest.raises(c.SessionLifecycleContractError) as e:
        c.build_request(SECRET, c.GLOBAL_SPACE, {})
    assert SECRET not in str(e.value)
    with pytest.raises(c.SessionLifecycleContractError):
        c.build_request(M, c.GLOBAL_SPACE, "abc")
    req = c.build_request(
        M, c.GLOBAL_SPACE, {"api_key": SECRET, "ok": 1})
    assert req["params"] == {"ok": 1}
    assert SECRET not in repr(req)
    with pytest.raises(Exception) as e:
        c.build_request(M, [SECRET], {})
    assert SECRET not in str(e.value)
    with pytest.raises(Exception):
        c.build_request(M, "x" * 100000, {})


def test_unwrap_shapes():
    with pytest.raises(c.SessionLifecycleContractError):
        c.unwrap_response("junk")
    with pytest.raises(c.SessionLifecycleContractError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": [SECRET], "message": {"k": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(c.SessionLifecycleRefusalError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": "SessionLifecycleCoreError", "reason": "bad",
            "message": "refused",
            "params": {"api_key": SECRET, "ok": 2}}})
    assert e.value.params == {"ok": 2}
    assert c.unwrap_response({"ok": True, "result": 7}) == 7


def test_client_transport_shapes():
    def boom(request):
        raise RuntimeError(SECRET)
    with pytest.raises(Exception) as e:
        c.SessionLifecycleClient(boom).call(M, c.GLOBAL_SPACE, {})
    assert SECRET not in str(e.value)
    with pytest.raises(Exception) as e:
        c.SessionLifecycleClient(None).call(M, c.GLOBAL_SPACE, {})
    assert SECRET not in str(e.value)
    ok = c.SessionLifecycleClient(
        lambda r: {"ok": True, "result": r["params"]})
    assert ok.call(M, c.GLOBAL_SPACE, {"api_key": SECRET}) == {}


def test_sidecar_shapes():
    calls = []

    class Fake:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": 1}

    t = c.sidecar_transport(Fake())
    with pytest.raises(Exception) as e:
        t({"space_id": [SECRET], "method": M, "params": {}})
    assert SECRET not in str(e.value)
    assert calls == []
    out = t({"space_id": c.GLOBAL_SPACE, "method": [SECRET],
             "params": "abc"})
    assert out == {"ok": True, "result": 1}
    _, kwargs = calls[-1]
    assert SECRET not in repr(calls[-1])
    assert kwargs["space_id"] == c.GLOBAL_SPACE

    class FakeBad:
        def call(self, *a, **k):
            return "junk"
    with pytest.raises(Exception) as e:
        c.sidecar_transport(FakeBad())(
            {"space_id": c.GLOBAL_SPACE, "method": M, "params": {}})
    assert SECRET not in str(e.value)

    class FakeExc:
        def call(self, *a, **k):
            raise RuntimeError(SECRET)
    with pytest.raises(Exception) as e:
        c.sidecar_transport(FakeExc())(
            {"space_id": c.GLOBAL_SPACE, "method": M, "params": {}})
    assert SECRET not in str(e.value)


def test_judge_params_shape(monkeypatch):
    seen = {}

    class FakeClient:
        def call(self, method, space_id, params=None):
            seen.update(method=method, space_id=space_id,
                        params=params)
            return {"ok": True}

    monkeypatch.setattr(c, "default_client", lambda: FakeClient())
    with pytest.raises(c.SessionLifecycleContractError):
        c.judge(M, "abc")
    assert c.judge(M, {"api_key": SECRET, "ok": 3}) == {"ok": True}
    assert seen["params"] == {"ok": 3}
