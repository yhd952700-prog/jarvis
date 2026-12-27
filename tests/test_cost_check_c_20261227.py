"""CostTracker residual shapes (cost-check-c 2026-12-27).

Probe-proven: metadata secret keys stored and exported to
JSON, object/huge metadata accepted, metadata=[] silently
read empty; tampered amount NaN/negative poisoned totals
and crashed JSON, junk category crashed CSV, inf timestamp
crashed aggregation, container provider crashed by_provider
and rode secret repr into CSV; suggestion/forecast junk
crashed to_dict; tampered budget spend crashed properties;
junk aggregate period silently read monthly; junk rows
crashed total/JSON; junk alerts_fired / NaN spend crashed
record_cost after the record was appended.
"""
import json

import pytest

from src.cost.cost_tracker import (
    AggregationPeriod, CostCategory, CostForecast, CostRecord,
    CostTracker, OptimizationSuggestion)


def _tracker():
    tracker = CostTracker()
    tracker.record_cost(
        CostCategory.API_CALLS, 5.0, "openai",
        metadata={"model": "gpt-x", "api_key": "SECRET123"})
    return tracker


def test_metadata_secret_dropped_and_shape_judged():
    tracker = _tracker()
    assert "SECRET123" not in tracker.to_json()
    assert tracker.records[0].metadata == {"model": "gpt-x"}
    record = CostRecord(
        CostCategory.API_CALLS, 1.0, "p",
        metadata={"x": object(), "y": "z" * 100000})
    assert record.metadata["x"] is None
    assert len(record.metadata["y"]) <= 20000
    for bad in ([], "x", 42):
        with pytest.raises(ValueError):
            CostTracker().record_cost(
                CostCategory.API_CALLS, 1.0, "p", metadata=bad)


def test_tampered_record_reads_skip_not_poison():
    tracker = _tracker()
    good = tracker.records[0]
    for field, value in (
            ("amount", float("nan")), ("amount", -100.0),
            ("category", "junk"), ("timestamp", float("inf")),
            ("provider", {"api_key": "SECRET123"})):
        original = getattr(good, field)
        setattr(good, field, value)
        assert tracker.total_cost() == 0.0
        assert tracker.aggregate() == {}
        assert tracker.by_category() == {}
        assert tracker.by_provider() == {}
        assert "SECRET123" not in tracker.to_csv()
        assert "SECRET123" not in tracker.to_json()
        setattr(good, field, original)
    assert tracker.total_cost() == 5.0


def test_junk_rows_and_period_judged():
    tracker = _tracker()
    tracker.records.extend(["junk", None, 42])
    tracker.alerts.append("junk")
    assert tracker.total_cost() == 5.0
    data = json.loads(tracker.to_json())
    assert data["total_records"] == 1
    assert data["alerts"] == []
    for bad in ("junk", {"x": 1}, None, 42):
        with pytest.raises(ValueError):
            tracker.aggregate(period=bad)
    assert tracker.aggregate(
        period=AggregationPeriod.MONTHLY)


def test_suggestion_and_forecast_judged():
    for kwargs in (
            {"title": {"k": "SECRET123"}},
            {"estimated_savings": float("nan")},
            {"category": "junk"},
            {"priority": {"x": 1}},
            {"action_items": "abc"}):
        base = {"title": "t", "description": "d",
                "estimated_savings": 1.0,
                "category": CostCategory.API_CALLS}
        base.update(kwargs)
        with pytest.raises(ValueError) as exc:
            OptimizationSuggestion(**base)
        assert "SECRET123" not in str(exc.value)
    suggestion = OptimizationSuggestion(
        "t", "d", 1.0, CostCategory.API_CALLS)
    suggestion.estimated_savings = float("inf")
    assert suggestion.to_dict()["estimated_savings"] == 0.0
    for args in (
            ("junk", 1.0, 1.0, "stable", 0.5, 3),
            (AggregationPeriod.MONTHLY, float("inf"), 1.0,
             "stable", 0.5, 3),
            (AggregationPeriod.MONTHLY, 1.0, -1.0,
             {"x": 1}, 99, -5)):
        with pytest.raises(ValueError):
            CostForecast(*args)
    forecast = CostForecast(
        AggregationPeriod.MONTHLY, 2.0, 1.0, "stable", 0.5, 3)
    forecast.projected_cost = float("nan")
    assert forecast.to_dict()["projected_cost"] == 0.0


def test_tampered_budget_fail_closed_not_crash():
    tracker = CostTracker()
    budget = tracker.set_budget("b", 100.0)
    for value in (float("nan"), "x", {"k": "SECRET123"}, -1.0):
        budget.current_spend = value
        assert budget.is_over_budget is True
        assert budget.remaining == 0.0
        assert budget.utilization == 1.0
    budget.current_spend = 10.0
    assert budget.is_over_budget is False
    # record_cost must not crash after append on tampered
    # alerts_fired / spend; tampered budget is skipped.
    budget.alerts_fired = "junk"
    tracker.record_cost(CostCategory.API_CALLS, 9.0, "p")
    budget.current_spend = float("nan")
    tracker.record_cost(CostCategory.API_CALLS, 9.0, "p")
    assert tracker.total_cost() == 18.0
    assert "SECRET123" not in tracker.to_json()


def test_thresholds_and_export_path_judged(tmp_path):
    for bad in (None, "0.5", 42, [True], [float("nan")]):
        with pytest.raises(ValueError):
            CostTracker(alert_thresholds=bad)
    tracker = _tracker()
    for bad in ({"x": 1}, ["x"], None, 42):
        with pytest.raises(ValueError):
            tracker.export_to_file(bad)
    out = tracker.export_to_file(tmp_path / "cost.json")
    assert "SECRET123" not in out.read_text(encoding="utf-8")
