"""anomaly-check 20261227: data-anomaly adapter shapes.

Residual dual-engine data anomaly judgement adapter took
tampered shapes straight through (container space repr into
envelope, unhashable method crash, unknown method echo,
bare-string params crash, secret params rode, non-mapping
response/error crash + container error repr, refusal params
secret rode, transport/sidecar exception echo, garbage
envelope, non-mapping outcome crash, judge bare params /
non-mapping verdict crash). Garbage fails closed; TS core
stays verdict authority. Threshold adapter (threshold-check),
cost anomaly (cost-check) and monitor (monitor-check) not
redone.
"""
from __future__ import annotations

import pytest

from src.dual_engine import data_anomaly_judgement as m

SECRET = "SECRET123"


def test_envelope_and_build_judged():
    assert m.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(m.DataAnomalyContractError) as e:
        m.build_request(["evaluate"], "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(m.DataAnomalyContractError) as e:
        m.build_request(SECRET + "method", "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(m.DataAnomalyContractError):
        m.build_request("evaluate", "global_legacy", "abc")
    req = m.build_request("evaluate", "global_legacy", {
        "api_key": SECRET,
        "phase": "points_fires",
        "points": [{"kind": "num", "first": "95.0",
                    "second": "95.0"}],
        "length": 2,
    })
    assert SECRET not in repr(req)
    assert req["params"]["points"] == [
        {"kind": "num", "first": "95.0", "second": "95.0"}]
    assert req["params"]["length"] == 2
    with pytest.raises(Exception) as e:
        m.build_request("evaluate", "x" * 100000, {})
    assert "xxxx" not in str(e.value)
    with pytest.raises(Exception):
        m.build_request("evaluate", {"api_key": SECRET}, {})


def test_unwrap_judged_and_refusal_typed():
    with pytest.raises(m.DataAnomalyContractError):
        m.unwrap_response("nope")
    with pytest.raises(m.DataAnomalyContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"x": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(m.DataAnomalyContractError) as e:
        m.unwrap_response({"ok": False, "error": SECRET})
    assert SECRET not in str(e.value)
    with pytest.raises(m.DataAnomalyRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "DataAnomalyCoreError",
            "reason": "bad_phase", "message": "bad phase",
            "params": {"api_key": SECRET, "phase": "space"}}})
    assert e.value.reason == "bad_phase"
    assert SECRET not in repr(e.value.params)
    assert m.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError(f"token {SECRET} exploded")

    with pytest.raises(m.SidecarUnavailableError) as e:
        m.DataAnomalyClient(boom).call(
            "evaluate", "global_legacy", {})
    assert SECRET not in str(e.value)

    class FakeSidecar:
        def __init__(self, outcome=None, exc=None):
            self.outcome, self.exc, self.calls = outcome, exc, []

        def call(self, *a, **k):
            self.calls.append((a, k))
            if self.exc:
                raise self.exc
            return self.outcome

    fs = FakeSidecar(outcome={"outcome": {"action": "ok"}})
    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(fs)({
            "space_id": {"api_key": SECRET},
            "method": ["evaluate"], "params": "abc"})
    assert fs.calls == []

    fs = FakeSidecar(outcome="notmapping")
    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(fs)({
            "space_id": "global_legacy",
            "method": "evaluate", "params": {}})

    fs = FakeSidecar(exc=RuntimeError(f"{SECRET} raw"))
    with pytest.raises(m.SidecarUnavailableError) as e:
        m.sidecar_transport(fs)({
            "space_id": "global_legacy",
            "method": "evaluate", "params": {}})
    assert SECRET not in str(e.value)

    fs = FakeSidecar(exc=RuntimeError(
        "DataAnomalyCoreError[bad_phase]: bad phase"))
    out = m.sidecar_transport(fs)({
        "space_id": "global_legacy",
        "method": "evaluate", "params": {}})
    assert out["error"]["reason"] == "bad_phase"


def test_judge_params_and_verdict_judged(monkeypatch):
    with pytest.raises(m.DataAnomalyContractError):
        m.judge("evaluate", "global_legacy", "abc")

    class FakeClient:
        def __init__(self, verdict):
            self.verdict = verdict

        def call(self, method, space, params=None):
            return self.verdict

    monkeypatch.setattr(
        m, "default_client", lambda: FakeClient("notmapping"))
    with pytest.raises(m.DataAnomalyContractError):
        m.judge("evaluate", "global_legacy", {"phase": "space"})

    monkeypatch.setattr(m, "default_client", lambda: FakeClient(
        {"action": "refuse_space"}))
    assert m.judge("evaluate", "global_legacy",
                   {"phase": "space"}) == {"action": "refuse_space"}
