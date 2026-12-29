"""aggregate-check-e residual shapes (2026-12-28).

Cancelled tasks vanished from every bucket, group operands
were unbounded in total, bidi callable results and numeric
credential fields rode output records, and output-field
collisions silently overwrote group/count keys.
"""
import pytest

from src.common.aggregate_value import (
    aggregate_result_rows, judged_aggregate_groups)
from src.common.aggregation_value import (
    aggregation_record_copy, aggregation_result_or_none)
from src.pipelines.aggregation import (
    CountAggregator, GroupByAggregator, MinMaxAggregator,
    MovingAverageAggregator, PercentileAggregator,
    SumAggregator)
from src.pipelines.base import PipelineContext, PipelineError


def ctx():
    return PipelineContext()


def test_cancelled_counts_failed():
    rows = aggregate_result_rows({
        "t1": {"status": "cancelled", "error": "boom"},
        "t2": {"status": "CANCELLED"},
        "t3": {"status": "completed"}})
    assert [r["status"] for r in rows] == [
        "failed", "failed", "completed"]
    assert rows[0]["error"] == "boom"


def test_groups_total_operands_bounded():
    assert judged_aggregate_groups(
        [(f"g{i}", [0] * 100000) for i in range(2)]) is None
    assert judged_aggregate_groups(
        [("a", [1, 2]), ("b", [3])]) == [
        ("a", [1, 2]), ("b", [3])]


def test_callable_result_invisible_refused():
    assert aggregation_result_or_none("ok\u202eevil") == (False, None)
    assert aggregation_result_or_none("plain café") == (
        True, "plain café")


def test_record_copy_numeric_credential_dropped():
    copied = aggregation_record_copy({
        "api_key": 12345, "password": 9999,
        "token_count": 42, "note": "hi"})
    assert copied == {"token_count": 42, "note": "hi"}


def test_output_field_collisions_refused():
    with pytest.raises(PipelineError):
        SumAggregator("v", output_field="count").process(
            [{"v": 5}], ctx())
    with pytest.raises(PipelineError):
        SumAggregator("v", group_by="g",
                      output_field="g").process(
            [{"v": 5, "g": "alice"}], ctx())
    with pytest.raises(PipelineError):
        CountAggregator(group_by="g", output_field="g").process(
            [{"g": "alice"}], ctx())
    with pytest.raises(PipelineError):
        GroupByAggregator("g", {"count": ("v", "sum")}).process(
            [{"g": "alice", "v": 5}], ctx())
    with pytest.raises(PipelineError):
        GroupByAggregator("g", {"g": ("v", "sum")}).process(
            [{"g": "alice", "v": 5}], ctx())
    with pytest.raises(PipelineError):
        PercentileAggregator(
            "v", percentiles=[50], group_by="count").process(
            [{"v": 5, "count": "alice"}], ctx())
    with pytest.raises(PipelineError):
        MinMaxAggregator("v", group_by="v_min").process(
            [{"v": 5, "v_min": "alice"}], ctx())
    with pytest.raises(PipelineError):
        MovingAverageAggregator(
            "v", window_size=1, output_field="v").process(
            [{"v": 5}], ctx())
    # Ordinary shapes keep working.
    assert SumAggregator("v").process(
        [{"v": 5}], ctx()) == [{"v_sum": 5.0, "count": 1}]
