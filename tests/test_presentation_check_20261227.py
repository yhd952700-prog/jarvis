"""presentation-check 20261227 guards: forecast presentation
adapter envelope/build/unwrap/transport/sidecar + verdict
backfill judged fail-closed (metrics_value sole authority)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

SECRET = "SECRETXYZ"


def _fp():
    import src.dual_engine.forecast_presentation as fp
    return fp


def test_envelope_and_build_judged():
    fp = _fp()
    assert fp.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert fp.envelope_space_id("x" * 100000) == "global_legacy"
    assert fp.envelope_space_id("s1") == "s1"
    with pytest.raises(fp.ForecastPresentationContractError) as e:
        fp.build_request(["present"], "s1")
    assert SECRET not in str(e.value)
    with pytest.raises(fp.ForecastPresentationContractError) as e:
        fp.build_request(SECRET, "s1")
    assert SECRET not in str(e.value)
    with pytest.raises(fp.ForecastPresentationContractError):
        fp.build_request("present", "s1", "abc")
    req = fp.build_request(
        "present", "s1", {"api_key": SECRET, "values": []})
    assert SECRET not in repr(req)
    with pytest.raises(Exception):
        fp.build_request("present", "x" * 100000)


def test_unwrap_and_transport_judged():
    fp = _fp()
    with pytest.raises(fp.ForecastPresentationContractError):
        fp.unwrap_response("nope")
    with pytest.raises(fp.ForecastPresentationContractError) as e:
        fp.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"token": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(fp.ForecastPresentationContractError):
        fp.unwrap_response({"ok": False, "error": "boom" + SECRET})
    # true TS refusal still typed with reason
    with pytest.raises(fp.ForecastPresentationRefusalError) as e:
        fp.unwrap_response({"ok": False, "error": {
            "name": "ForecastPresentationCoreError",
            "reason": "space_mismatch", "message": "mismatch"}})
    assert e.value.reason == "space_mismatch"

    def boom(request):
        raise RuntimeError("down " + SECRET)

    client = fp.ForecastPresentationClient(boom)
    with pytest.raises(Exception) as e:
        client.call("present", "s1", {})
    assert SECRET not in str(e.value)


def test_sidecar_judged_zero_touch():
    fp = _fp()
    touched = []

    class SC:
        @staticmethod
        def call(*a, **k):
            touched.append(a)
            return {"outcome": {"ok": 1}}

    transport = fp.sidecar_transport(SC())
    with pytest.raises(Exception) as e:
        transport({"method": ["x"], "space_id": {"api_key": SECRET},
                   "params": "abc"})
    assert SECRET not in str(e.value)
    assert touched == []

    class BadOutcome:
        @staticmethod
        def call(*a, **k):
            return "nope"

    with pytest.raises(Exception):
        fp.sidecar_transport(BadOutcome())(
            {"method": "present", "space_id": "s1", "params": {}})

    class Boom:
        @staticmethod
        def call(*a, **k):
            raise RuntimeError("down " + SECRET)

    with pytest.raises(Exception) as e:
        fp.sidecar_transport(Boom())(
            {"method": "present", "space_id": "s1", "params": {}})
    assert SECRET not in str(e.value)


class _Fake:
    def __init__(self, verdict):
        self.verdict = verdict

    def call(self, *a, **k):
        return self.verdict


def _judge(monkeypatch, verdict, **kw):
    fp = _fp()
    fake = _Fake(verdict)
    monkeypatch.setattr(fp, "default_client", lambda: fake)
    return fp.judge_presentation([1, 2, 3, 4, 5], **kw)


def test_verdict_backfill_judged(monkeypatch):
    for verdict in [
        "nope",
        {"error": None, "status": "insufficient_sample",
         "sample": {"api_key": SECRET}, "required_sample": 4,
         "note": {"token": SECRET}},
        {"error": None, "status": "weird", "sample": 5,
         "confidence": "0.5", "historical_avg": "1",
         "projected": [], "interval": [], "basis": "b",
         "trend": "increasing"},
        {"error": None, "status": "ok", "sample": 5,
         "confidence": "0.5", "historical_avg": "1",
         "projected": "123", "interval": [], "basis": "b",
         "trend": "increasing"},
        {"error": {"api_key": SECRET}, "message": {"token": SECRET}},
        {"error": None, "status": "ok", "sample": 5,
         "confidence": "0.5", "historical_avg": "1",
         "projected": [{"api_key": SECRET}],
         "interval": [{"step": 1, "projected": "1",
                       "low": "0", "high": "2"}],
         "basis": "b", "trend": "increasing"},
    ]:
        with pytest.raises(Exception) as e:
            _judge(monkeypatch, verdict, label={"api_key": SECRET})
        assert SECRET not in str(e.value)


def test_verdict_true_shapes_alive(monkeypatch):
    out = _judge(monkeypatch, {
        "error": None, "status": "insufficient_sample", "sample": 2,
        "required_sample": 4, "projected": None, "interval": None,
        "note": "样本 2 个，少于 4 个，不给假预测"}, label="日费用")
    assert out["status"] == "insufficient_sample"
    assert out["label"] == "日费用" and out["sample"] == 2
    out = _judge(monkeypatch, {
        "error": None, "status": "ok", "sample": 5, "trend": "increasing",
        "confidence": "0.8", "historical_avg": "10",
        "projected": ["11", None],
        "interval": [
            {"step": 1, "projected": "11",
             "low": "9", "high": "13"},
            {"step": 2, "projected": None,
             "low": "0", "high": "inf"}],
        "basis": "5 个时间点最小二乘趋势投影（forecast 单出口）；区间=投影±1.96×残差σ 预测区间，下限钳 0"})
    assert out["projected"] == [11.0, None]
    assert out["interval"][1]["high"] == float("inf")
    # error verdict raises typed, message bounded
    with pytest.raises(ValueError):
        _judge(monkeypatch, {"error": "ValueError",
                             "message": "could not convert"})


def test_gate_proceed_exact_bool(monkeypatch):
    fp = _fp()
    ran = []

    class GateFake:
        def call(self, method, *a, **k):
            if method == "gate":
                return {"error": None, "proceed": "false",
                        "sample": 5}
            return {"error": None, "status": "ok", "sample": 5,
                    "confidence": "0.5", "historical_avg": "1",
                    "projected": [], "interval": [], "basis": "b"}

    fake = GateFake()
    monkeypatch.setattr(fp, "default_client", lambda: fake)

    def forecaster(values, steps=1):
        ran.append(1)
        return SimpleNamespace(projected=[], historical_avg=1,
                               trend="up", confidence=0.5, slope=0)

    with pytest.raises(Exception):
        fp.judge_presentation([1, 2, 3, 4, 5],
                              forecaster=forecaster)
    assert ran == []


def test_fact_capture_no_secret_repr(monkeypatch):
    fp = _fp()
    captured = {}

    class Capture:
        def call(self, method, space, params):
            captured.update(params)
            return {"error": "ValueError", "message": "bad"}

    fake = Capture()
    monkeypatch.setattr(fp, "default_client", lambda: fake)
    with pytest.raises(ValueError):
        fp.judge_presentation([SECRET], steps={"api_key": SECRET})
    assert SECRET not in repr(captured)
