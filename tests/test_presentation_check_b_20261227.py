"""presentation-check-b 20261227 guards: forecast presentation
residual exact/secret/bounded shapes (metrics_value sole
authority)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

SECRET = "sk-" + "a" * 40
BASE = {"error": None, "status": "ok", "sample": 5,
        "trend": "increasing", "confidence": "0.5",
        "historical_avg": "1.5", "projected": ["2"],
        "interval": [{"step": 1, "projected": "2",
                      "low": "1", "high": "3"}],
        "basis": "5 个时间点最小二乘趋势投影（forecast 单出口）；区间=投影±1.96×残差σ 预测区间，下限钳 0"}


def _fp():
    import src.dual_engine.forecast_presentation as fp
    return fp


def test_verdict_residual_shapes():
    from src.common.metrics_value import (
        presentation_gate_or_none as gate,
        presentation_verdict_or_none as verdict)
    assert verdict(dict(BASE))["status"] == "ok"
    # finite decimal text overflowing to inf is not canonical
    for mod in ({"confidence": "1e999"},
                {"historical_avg": "-1e999"},
                {"projected": ["1e999"]}):
        assert verdict({**BASE, **mod}) is None
    # ok needs the minimum sample; insufficient is below it
    # with the core's required_sample
    assert verdict({**BASE, "sample": 0}) is None
    assert verdict({**BASE, "sample": 3}) is None
    assert verdict({"error": None, "status": "insufficient_sample",
                    "sample": 100, "required_sample": 4,
                    "note": "n"}) is None
    assert verdict({"error": None, "status": "insufficient_sample",
                    "sample": 2, "required_sample": 999,
                    "note": "n"}) is None
    assert verdict({"error": None, "status": "insufficient_sample",
                    "sample": 2, "required_sample": 4,
                    "projected": None, "interval": None,
                    "note": "样本 2 个，少于 4 个，不给假预测"}
                   )["sample"] == 2
    assert gate({"error": None, "proceed": True,
                 "sample": 2}) is None
    assert gate({"error": None, "proceed": True,
                 "sample": 4})["proceed"] is True
    # evil-eq status/error subclasses never ride the verdict
    class EvilEq(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return hash(str(self))
    out = verdict({**BASE, "status": EvilEq("ok")})
    assert out is None or type(out["status"]) is str
    out = verdict({"error": EvilEq("ValueError"),
                   "message": "m"})
    assert out is None or type(out["error"]) is str


def test_error_parts_secret_neutral():
    fp = _fp()
    for resp in (
            {"ok": False, "error": {
                "name": "E", "message": "down " + SECRET,
                "reason": SECRET}},
            {"ok": False, "error": {
                "name": "ForecastPresentationCoreError",
                "reason": SECRET, "message": "x " + SECRET}},
            {"ok": False, "error": {
                "name": SECRET, "message": "m\u202e" + SECRET}}):
        with pytest.raises(Exception) as e:
            fp.unwrap_response(resp)
        assert SECRET not in str(e.value)
        assert SECRET not in repr(getattr(e.value, "reason", ""))
    # true refusal still typed
    with pytest.raises(fp.ForecastPresentationRefusalError) as e:
        fp.unwrap_response({"ok": False, "error": {
            "name": "ForecastPresentationCoreError",
            "reason": "space_mismatch", "message": "mismatch"}})
    assert e.value.reason == "space_mismatch"

    class Boom:
        @staticmethod
        def call(*a, **k):
            raise RuntimeError(
                "ForecastPresentationCoreError[" + SECRET
                + "]: down " + SECRET)
    out = fp.sidecar_transport(Boom())(
        {"method": "present", "space_id": "s1", "params": {}})
    assert SECRET not in repr(out)


def test_evil_mapping_and_refill():
    fp = _fp()

    class EvilMap(dict):
        def get(self, key, default=None):
            if key == "ok":
                return True
            return {"api_key": SECRET}
    with pytest.raises(Exception) as e:
        fp.unwrap_response(EvilMap())
    assert SECRET not in str(e.value)

    class FakeClient:
        @staticmethod
        def call(method, space, params):
            return dict(BASE)
    orig = fp.default_client
    fp.default_client = lambda: FakeClient()
    try:
        class EvilStr(str):
            def __len__(self):
                return 1
        class EvilInt(int):
            pass
        out = fp.judge_presentation([1, 2, 3, 4], label=SECRET)
        assert SECRET not in repr(out)
        out = fp.judge_presentation(
            [1, 2, 3, 4], label=EvilStr("x" * 5000),
            steps=EvilInt(7))
        assert out["label"] == "" and out["steps"] is None
        out = fp.judge_presentation(
            [1, 2, 3, 4], label="a\u202eb")
        assert out["label"] == ""
        out = fp.judge_presentation(
            [1, 2, 3, 4], label="日已知费用", steps=7)
        assert out["label"] == "日已知费用" and out["steps"] == 7
    finally:
        fp.default_client = orig


def test_fact_capture_bounded_and_names_judged():
    fp = _fp()
    result = SimpleNamespace(
        slope=1, historical_avg=1,
        projected=[1.0] * 1_000_001, trend="up",
        confidence=0.5)
    facts, _ = fp._result_facts(result)
    assert facts["projected"]["t"] == "error"
    # secret-shaped class/module names never cross IPC facts
    weird = type(SECRET, (), {})
    weird.__module__ = SECRET
    assert SECRET not in fp._type_name(weird())
    assert SECRET not in repr(fp._error_fact(
        type(SECRET, (Exception,), {})()))
    # ordinary names survive
    assert fp._type_name(ValueError()) == "ValueError"
    assert fp._error_fact(ValueError("x"))["error"] == "ValueError"
