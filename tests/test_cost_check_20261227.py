"""Cost-check 2026-12-27 guards: CostOptimizer residual shapes.

Probe-proven defects: container model/entity ids crashed or rode
repr (with secrets) into state; negative/NaN record cost pulled
budget spent down / poisoned the verdict into "within_budget";
NaN budget limit and NaN request cost read allowed; cache_hit
"false" counted as a hit; plan_batch batch_size=0 crashed;
detect_anomalies/get_usage crashed on garbage window/timestamp/
filter shapes; tampered records poisoned aggregates.
"""
import math

import pytest

from src.model_gateway.cost_optimizer import (
    CostOptimizer,
    TokenUsageRecord,
)

SECRET = {"api_key": "SECRET"}


def test_model_cost_identity_and_price_shapes():
    opt = CostOptimizer()
    with pytest.raises(ValueError):
        opt.set_model_cost(SECRET, 1.0, 1.0)
    with pytest.raises(ValueError):
        opt.set_model_cost("m", -1.0, 1.0)
    with pytest.raises(ValueError):
        opt.set_model_cost("m", float("nan"), 1.0)
    with pytest.raises(ValueError):
        opt.set_model_cost("m", True, 1.0)
    assert opt.get_model_cost(SECRET) is None
    with pytest.raises(ValueError):
        opt.calculate_cost(SECRET, 1, 1)
    opt.set_model_cost("m", 0.001, 0.001)
    with pytest.raises(ValueError):
        opt.calculate_cost("m", -1, 0)
    with pytest.raises(ValueError):
        opt.calculate_cost("m", True, 0)


def test_track_usage_rejects_garbage_and_never_pulls_spent_down():
    opt = CostOptimizer()
    opt.set_budget("p", 10.0)
    for bad in (
        TokenUsageRecord(model_id=SECRET, cost=1.0, project_id="p"),
        TokenUsageRecord(model_id="m", cost=-50.0, project_id="p"),
        TokenUsageRecord(model_id="m", cost=float("nan"), project_id="p"),
        TokenUsageRecord(model_id="m", cost=float("inf"), project_id="p"),
        TokenUsageRecord(model_id="m", input_tokens=-1, cost=1.0),
        TokenUsageRecord(model_id="m", input_tokens=True, cost=1.0),
        TokenUsageRecord(model_id="m", cost=1.0, user_id=SECRET),
        TokenUsageRecord(model_id="m", cost=1.0, timestamp=SECRET),
        SECRET,
    ):
        with pytest.raises(ValueError):
            opt.track_usage(bad)
    assert opt.get_stats()["total_usage_records"] == 0
    assert opt.get_budget("p").spent == 0.0
    result = opt.check_budget("p", request_cost=59.0)
    assert result["allowed"] is False


def test_cache_hit_only_true_and_metadata_secret_dropped():
    opt = CostOptimizer()
    record = TokenUsageRecord(
        model_id="m", cost=2.0, cache_hit="false",
        metadata={"api_key": "SECRET", "note": "ok"},
    )
    opt.track_usage(record)
    assert record.cache_hit is False
    assert opt.get_stats()["cache_hits"] == 0
    assert "SECRET" not in repr(record.metadata)


def test_budget_shapes_fail_closed():
    opt = CostOptimizer()
    with pytest.raises(ValueError):
        opt.set_budget(SECRET, 10.0)
    with pytest.raises(ValueError):
        opt.set_budget("p", float("nan"))
    with pytest.raises(ValueError):
        opt.set_budget("p", -1.0)
    with pytest.raises(ValueError):
        opt.set_budget("p", 10.0, threshold=float("nan"))
    with pytest.raises(ValueError):
        opt.set_budget("p", 10.0, threshold=80)
    with pytest.raises(ValueError):
        opt.set_budget("p", 10.0, period="yearly-ish")
    assert opt.get_budget(SECRET) is None
    opt.set_budget("p", 10.0)
    for bad_cost in (float("nan"), float("inf"), -5.0, SECRET, True):
        result = opt.check_budget("p", request_cost=bad_cost)
        assert result["allowed"] is False
    # Tampered spent must not read within budget.
    opt.get_budget("p").spent = float("nan")
    assert opt.check_budget("p", request_cost=1.0)["allowed"] is False
    assert opt.get_budget("p").is_over_budget is True


def test_project_and_plan_shapes():
    opt = CostOptimizer()
    opt.set_model_cost("m", 0.001, 0.001)
    with pytest.raises(ValueError):
        opt.project_cost("m", -5, 100, 100)
    with pytest.raises(ValueError):
        opt.project_cost("m", True, 100, 100)
    with pytest.raises(ValueError):
        opt.plan_batch("m", 10, 100, 100, batch_size=0)
    with pytest.raises(ValueError):
        opt.plan_batch("m", -10, 100, 100)
    plan = opt.plan_batch("m", 10, 100, 100, batch_size=3)
    assert plan.batched_requests == 4
    assert math.isfinite(plan.estimated_savings)


def test_read_faces_skip_tampered_rows():
    opt = CostOptimizer()
    opt.track_usage(TokenUsageRecord(
        model_id="m", input_tokens=10, output_tokens=10, cost=1.0,
        timestamp="2026-12-27T00:00:00+00:00"))
    bad = TokenUsageRecord(model_id="m", cost=1.0)
    bad.timestamp = SECRET
    bad.cost = float("nan")
    opt._usage_history.append(bad)
    usage = opt.get_usage(start_time="2026-01-01")
    assert usage["request_count"] == 1
    assert usage["total_cost"] == pytest.approx(1.0)
    assert opt.detect_anomalies(window_days="7") == []
    assert opt.detect_anomalies(threshold_ratio=float("nan")) == []
    stats = opt.get_stats()
    assert stats["total_cost"] == pytest.approx(1.0)
    assert "SECRET" not in repr(stats)
