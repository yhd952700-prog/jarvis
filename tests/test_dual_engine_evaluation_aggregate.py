"""Dual-engine 111A: evaluation aggregate TS sole authority."""
from __future__ import annotations

import pytest


def test_meteor_identical_and_empty():
    from src.evaluation.metrics import meteor_score

    assert meteor_score("hello world", "hello world") == pytest.approx(
        0.9375)
    assert meteor_score("", "hello") == 0.0
    assert meteor_score("hello", "goodbye") == 0.0


def test_cost_metrics_compute():
    from src.evaluation.metrics import CostMetrics

    out = CostMetrics.compute(1000, 500, 2.0, 4.0, 1000.0)
    assert out.total_tokens == 1500
    assert out.cost == 4.0
    assert out.tokens_per_second == 1500.0
    assert CostMetrics.compute(10, 5, 1.0, 1.0, 0.0
                               ).tokens_per_second == 0.0


def test_metric_aggregator_stats():
    from src.evaluation.metrics import MetricAggregator

    agg = MetricAggregator()
    for value in (1, 2, 3, 4):
        agg.add_result("acc", value)
    assert agg.mean("acc") == 2.5
    assert agg.std_dev("acc") == pytest.approx(1.2909944487358056)
    low, high = agg.confidence_interval("acc")
    assert low < 2.5 < high
    summary = agg.summary("acc")
    assert summary["count"] == 4
    assert summary["min"] == 1
    assert summary["max"] == 4
    assert summary["p50"] == pytest.approx(2.5)
    assert agg.all_metrics()["acc"]["mean"] == 2.5
    assert agg.mean("missing") == 0.0
    assert agg.summary("missing")["count"] == 0


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.evaluation_aggregate as contract
    from src.evaluation.metrics import meteor_score

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        meteor_score("hello world", "hello world")
