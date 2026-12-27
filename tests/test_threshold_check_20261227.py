"""threshold-check 20261227: anomaly-thresholds adapter shapes.

Residual dual-engine anomaly thresholds adapter took tampered
shapes straight through (container space repr into envelope,
unhashable method crash, unknown method echo, bare-string
params crash, secret params rode, non-mapping response/error
crash + container error repr, transport/sidecar exception
echo, garbage envelope, non-mapping outcome crash, judge
input/verdict tamper crash + error echo). Garbage fails
closed; TS core stays verdict authority.
"""
from __future__ import annotations

import pytest

from src.dual_engine import anomaly_thresholds as m

SECRET = "SECRET123"


def test_envelope_and_build_judged():
    assert m.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(m.AnomalyThresholdsContractError) as e:
        m.build_request(["daily"], "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(m.AnomalyThresholdsContractError) as e:
        m.build_request(SECRET + "method", "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(m.AnomalyThresholdsContractError):
        m.build_request("daily", "global_legacy", "abc")
    req = m.build_request("daily", "global_legacy", {
        "api_key": SECRET,
        "parts": [{"t": "float", "v": 1.5}],
        "p90": {"t": "value", "v": 2.0},
    })
    assert SECRET not in repr(req)
    assert req["params"]["parts"] == [{"t": "float", "v": 1.5}]
    assert req["params"]["p90"] == {"t": "value", "v": 2.0}
    with pytest.raises(Exception) as e:
        m.build_request("daily", "x" * 100000, {})
    assert "xxxx" not in str(e.value)
    with pytest.raises(Exception):
        m.build_request("daily", {"api_key": SECRET}, {})


def test_unwrap_judged_and_refusal_typed():
    with pytest.raises(m.AnomalyThresholdsContractError):
        m.unwrap_response("nope")
    with pytest.raises(m.AnomalyThresholdsContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"x": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(m.AnomalyThresholdsContractError) as e:
        m.unwrap_response({"ok": False, "error": SECRET})
    assert SECRET not in str(e.value)
    with pytest.raises(m.AnomalyThresholdsRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "AnomalyThresholdsCoreError",
            "reason": "bad_parts", "message": "bad parts"}})
    assert e.value.reason == "bad_parts"
    assert m.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_judged():
    def boom(req):
        raise RuntimeError(f"token {SECRET} exploded")

    with pytest.raises(m.SidecarUnavailableError) as e:
        m.AnomalyThresholdsClient(boom).call(
            "daily", "global_legacy", {})
    assert SECRET not in str(e.value)

    class FakeSidecar:
        def __init__(self, outcome=None, exc=None):
            self.outcome, self.exc, self.calls = outcome, exc, []

        def call(self, *a, **k):
            self.calls.append((a, k))
            if self.exc:
                raise self.exc
            return self.outcome

    fs = FakeSidecar(outcome={"outcome": {"status": "ok"}})
    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(fs)({
            "space_id": {"api_key": SECRET},
            "method": ["daily"], "params": "abc"})
    assert fs.calls == []

    fs = FakeSidecar(outcome="notmapping")
    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(fs)({
            "space_id": "global_legacy",
            "method": "daily", "params": {}})

    fs = FakeSidecar(exc=RuntimeError(f"{SECRET} raw"))
    with pytest.raises(m.SidecarUnavailableError) as e:
        m.sidecar_transport(fs)({
            "space_id": "global_legacy",
            "method": "daily", "params": {}})
    assert SECRET not in str(e.value)

    fs = FakeSidecar(exc=RuntimeError(
        "AnomalyThresholdsCoreError[bad_parts]: bad parts"))
    out = m.sidecar_transport(fs)({
        "space_id": "global_legacy",
        "method": "daily", "params": {}})
    assert out["error"]["reason"] == "bad_parts"


class _FakeClient:
    def __init__(self, verdicts):
        self.verdicts = list(verdicts)

    def call(self, method, space, params=None):
        return self.verdicts.pop(0)


_SPEND = {"daily": [{"cost_known_part": 1.0,
                     "date": "2026-12-01"}]}


def test_judge_verdict_tamper_fail_closed(monkeypatch):
    monkeypatch.setattr(
        m, "default_client", lambda: _FakeClient(["notmapping"]))
    with pytest.raises(m.AnomalyThresholdsContractError):
        m.judge_anomalies(_SPEND, [], [], lambda t: None, "done")

    monkeypatch.setattr(m, "default_client", lambda: _FakeClient([{
        "status": "ok", "sample_days": 1,
        "threshold_known_cost": {"api_key": SECRET},
        "flagged_indices": [99]}]))
    with pytest.raises(m.AnomalyThresholdsContractError) as e:
        m.judge_anomalies(_SPEND, [], [], lambda t: None, "done")
    assert SECRET not in str(e.value)

    monkeypatch.setattr(m, "default_client", lambda: _FakeClient([{
        "status": "ok", "sample_days": True,
        "threshold_known_cost": 1.0, "flagged_indices": ["0"]}]))
    with pytest.raises(m.AnomalyThresholdsContractError):
        m.judge_anomalies(_SPEND, [], [], lambda t: None, "done")


def test_judge_input_and_error_judged(monkeypatch):
    with pytest.raises(m.AnomalyThresholdsContractError):
        m.judge_anomalies("nope", [], [], lambda t: None, "done")
    with pytest.raises(m.AnomalyThresholdsContractError):
        m.judge_anomalies({"daily": "abc"}, [], [],
                          lambda t: None, "done")
    with pytest.raises(m.AnomalyThresholdsContractError):
        m.judge_anomalies(_SPEND, "abc", [], lambda t: None, "done")
    with pytest.raises(m.AnomalyThresholdsContractError):
        m.judge_anomalies(_SPEND, [], [{"open": 1}],
                          lambda t: None, "done")

    monkeypatch.setattr(m, "default_client", lambda: _FakeClient([{
        "error": "ValueError", "message": {"api_key": SECRET}}]))
    with pytest.raises(ValueError) as e:
        m.judge_anomalies(_SPEND, [], [], lambda t: None, "done")
    assert SECRET not in str(e.value)


def test_judge_happy_path_typed_facts(monkeypatch):
    verdicts = [
        # TS roundDecimal verdict text is the real shape.
        {"status": "ok", "sample_days": 8,
         "threshold_known_cost": "5.0", "flagged_indices": [0]},
        {"status": "ok", "sample": 3, "p90_hours": "72.0",
         "over_p90_count": 1},
        {"threshold_open": "5.0", "overloaded_indices": [0]},
    ]
    client = _FakeClient(verdicts)
    monkeypatch.setattr(m, "default_client", lambda: client)
    out = m.judge_anomalies(
        _SPEND,
        [{"status": "done"}],
        [{"open": 9, "assignee_id": "emp-1"}],
        lambda t: 24.0, "done")
    assert out["daily_cost"]["flagged_dates"] == ["2026-12-01"]
    assert out["daily_cost"]["threshold_known_cost"] == 5.0
    assert out["cycle"]["over_p90_count"] == 1
    assert out["load"] == {"threshold_open": 5.0,
                            "overloaded": ["emp-1"]}
