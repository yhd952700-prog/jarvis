"""Dual-engine 106A: forecast presentation TS sole authority."""
from __future__ import annotations

from types import SimpleNamespace

import pytest


def test_insufficient_sample_honest():
    from src.common.metrics_registry import forecast_presentation

    out = forecast_presentation([1.0, 2.0], steps=7, label="日费用")
    assert out["status"] == "insufficient_sample"
    assert out["projected"] is None
    assert out["interval"] is None
    assert out["sample"] == 2
    assert out["required_sample"] == 4
    assert out["label"] == "日费用"
    assert out["steps"] == 7


def test_interval_wraps_projection_default_core():
    from src.common.metrics_registry import forecast_presentation

    out = forecast_presentation(
        [8.0, 12.0, 9.0, 11.0, 10.0], steps=3, label="日费用")
    assert out["status"] == "ok"
    assert len(out["interval"]) == 3
    assert len(out["projected"]) == 3
    for point in out["interval"]:
        assert point["low"] <= point["projected"] <= point["high"]
        assert point["low"] >= 0
    widths = [p["high"] - p["low"] for p in out["interval"]]
    assert widths[0] < widths[-1]


def test_injected_forecaster_and_unavailable():
    from src.common.metrics_registry import forecast_presentation

    def fake(values, steps=1):
        return SimpleNamespace(
            projected=[10.0] * steps,
            historical_avg=sum(values) / len(values),
            trend="stable", confidence=0.8,
            basis_points=len(values), slope=0.0)

    out = forecast_presentation(
        [8.0, 12.0, 9.0, 11.0, 10.0], steps=3, forecaster=fake)
    assert out["status"] == "ok"
    assert out["trend"] == "stable"
    assert out["projected"] == [10.0, 10.0, 10.0]

    def boom(values, steps=1):
        raise RuntimeError("sidecar down")

    out = forecast_presentation([1.0, 2.0, 3.0, 4.0], forecaster=boom)
    assert out["status"] == "unavailable"
    assert out["projected"] is None
    assert "RuntimeError" in out["note"]


def test_nonfinite_series_unavailable_not_fabricated():
    from src.common.metrics_registry import forecast_presentation

    out = forecast_presentation([1.0, 2.0, 3.0, float("inf")], steps=2)
    assert out["status"] == "unavailable"
    assert "ForecastError" in out["note"]


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.forecast_presentation as contract
    from src.common.metrics_registry import forecast_presentation

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        forecast_presentation([1.0, 2.0, 3.0, 4.0], steps=2)
