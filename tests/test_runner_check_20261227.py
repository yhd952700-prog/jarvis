"""runner-check 20261227: code-runner adapter shapes.

Residual dual-engine code-runner judgement adapter took
tampered shapes straight through (container space repr into
envelope, unhashable method crash, unknown method echo,
bare-string params crash, secret params rode, non-mapping
response/error crash + container error repr, refusal params
secret rode, transport/sidecar exception echo, garbage
envelope touched sidecar, non-mapping outcome crash, judge
bare params / non-mapping verdict crash). Garbage fails
closed; TS core stays verdict authority. Desktop _runner
(shutdown-check) and sandbox execution not redone.
"""
from __future__ import annotations

import pytest

from src.dual_engine import code_runner_judgement as m

SECRET = "runner-secret-xyz"


def test_envelope_and_build_judged():
    assert m.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(m.CodeRunnerContractError):
        m.build_request(["code_runner_judgement"], "global_legacy", {})
    with pytest.raises(m.CodeRunnerContractError) as e:
        m.build_request(SECRET + "method", "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(m.CodeRunnerContractError):
        m.build_request("code_runner_judgement", "global_legacy", "abc")
    req = m.build_request("code_runner_judgement", "global_legacy", {
        "api_key": SECRET,
        "phase": "clamp_timeout",
        "value": {"kind": "int", "value": "30"},
    })
    assert SECRET not in repr(req)
    assert req["params"]["phase"] == "clamp_timeout"
    assert req["params"]["value"] == {"kind": "int", "value": "30"}
    with pytest.raises(Exception) as e:
        m.build_request("code_runner_judgement", "x" * 100000, {})
    assert "xxxx" not in str(e.value)
    with pytest.raises(Exception):
        m.build_request(
            "code_runner_judgement", {"api_key": SECRET}, {})


def test_unwrap_judged_and_refusal_typed():
    with pytest.raises(m.CodeRunnerContractError):
        m.unwrap_response("nope")
    with pytest.raises(m.CodeRunnerContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"x": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(m.CodeRunnerContractError) as e:
        m.unwrap_response({"ok": False, "error": SECRET})
    assert SECRET not in str(e.value)
    with pytest.raises(m.CodeRunnerRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "CodeRunnerCoreError",
            "reason": "bad_phase", "message": "bad phase",
            "params": {"api_key": SECRET, "phase": "space"}}})
    assert e.value.reason == "bad_phase"
    assert SECRET not in repr(e.value.params)
    assert m.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError(f"token {SECRET} exploded")

    with pytest.raises(m.SidecarUnavailableError) as e:
        m.CodeRunnerClient(boom).call(
            "code_runner_judgement", "global_legacy", {})
    assert SECRET not in str(e.value)

    touched = []

    class Sidecar:
        def call(self, *a, **k):
            touched.append((a, k))
            return "garbage"

    transport = m.sidecar_transport(Sidecar())
    with pytest.raises(m.SidecarUnavailableError):
        transport({"space_id": {"api_key": SECRET},
                   "method": "code_runner_judgement",
                   "params": {}})
    assert touched == []
    with pytest.raises(m.SidecarUnavailableError) as e:
        transport({"space_id": "global_legacy",
                   "method": "code_runner_judgement",
                   "params": {}})
    assert SECRET not in str(e.value)

    class Refusing:
        def call(self, *a, **k):
            raise RuntimeError(
                "CodeRunnerCoreError[bad_phase]: bad phase")

    out = m.sidecar_transport(Refusing())(
        {"space_id": "global_legacy",
         "method": "code_runner_judgement", "params": {}})
    assert out["error"]["reason"] == "bad_phase"

    class Leaking:
        def call(self, *a, **k):
            raise RuntimeError(f"token {SECRET}")

    with pytest.raises(m.SidecarUnavailableError) as e:
        m.sidecar_transport(Leaking())(
            {"space_id": "global_legacy",
             "method": "code_runner_judgement", "params": {}})
    assert SECRET not in str(e.value)


def test_judge_judged(monkeypatch):
    with pytest.raises(m.CodeRunnerContractError):
        m.judge("code_runner_judgement", "abc")

    class FakeClient:
        def call(self, method, space, params):
            return "garbage"

    monkeypatch.setattr(m, "default_client", lambda: FakeClient())
    with pytest.raises(m.CodeRunnerContractError):
        m.judge("code_runner_judgement", {"phase": "x"})

    class GoodClient:
        def call(self, method, space, params):
            assert SECRET not in repr(params)
            return {"action": "clamped", "value": "30"}

    monkeypatch.setattr(m, "default_client", lambda: GoodClient())
    verdict = m.judge("code_runner_judgement", {
        "api_key": SECRET, "phase": "timeout_first",
        "value": {"kind": "int", "value": "30"}})
    assert verdict["value"] == "30"
