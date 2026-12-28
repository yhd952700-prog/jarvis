"""aggregate-check-d guard: identity shape, encoded secret,
garbage-prefix, evil containers, typed groups, overflow and
tampered aggregator state fail closed."""
import math

import pytest

from src.common.aggregate_value import (
    aggregate_result_rows, aggregate_text, judged_aggregate_groups,
    judged_aggregate_space,
)
from src.common.aggregation_value import (
    aggregation_aggregations_or_none, aggregation_percentiles_or_none,
    aggregation_positive_int_or_none,
)
from src.pipelines.aggregation import (
    AverageAggregator, CountAggregator, GroupByAggregator,
    MovingAverageAggregator, PercentileAggregator, SumAggregator,
    WindowedAggregator,
)
from src.pipelines.base import PipelineContext, PipelineError

S = "sk-" + "a" * 24


def ctx():
    return PipelineContext()


def test_identity_shape_second_identities_refused():
    for key in (".alice", "-alice", "(alice)", "a..b", "alice//bob",
                "&#97;lice", "%61lice", "conin$", "alice:ads.txt",
                "(null)", "../alice", "!!!1"):
        assert aggregate_result_rows(
            {key: {"status": "completed"}}) == [], key
        assert judged_aggregate_groups([(key, [1.0])]) is None, key
    for space in ("&#97;lice", "conin$", "(global_legacy)"):
        assert judged_aggregate_space(space) is None, space
    # Ordinary identities keep.
    assert len(aggregate_result_rows(
        {"task-1": {"status": "completed"}})) == 1
    assert judged_aggregate_groups([("accuracy", [1.0])])
    assert judged_aggregate_space("global_legacy") == "global_legacy"
    assert judged_aggregate_space("alice") == "alice"


def test_garbage_prefix_and_encoded_secret_text():
    registry = {f"!!!{i}": {"status": "completed"}
                for i in range(100000)}
    registry["real-task"] = {"status": "completed", "result": "done"}
    rows = aggregate_result_rows(registry)
    assert rows == [{"status": "completed", "result": "done",
                     "error": "", "latency_ms": 0.0}]
    assert aggregate_text("&#115;k-" + "a" * 24) == ""
    assert aggregate_text("%73k-" + "a" * 24) == ""
    assert aggregate_text("ordinary prose, 100% coverage") != ""


def test_evil_containers_and_exact_config():
    class EvilList(list):
        def __iter__(self):
            raise AssertionError("hook ran")

    class EvilDict(dict):
        def items(self):
            raise AssertionError("hook ran")

    class EvilInt(int):
        def __le__(self, other):
            raise AssertionError("hook ran")

    assert aggregation_percentiles_or_none(EvilList([50])) is None
    assert aggregation_aggregations_or_none(
        EvilDict({"out": ("v", "sum")})) is None
    assert aggregation_positive_int_or_none(EvilInt(5)) is None
    assert aggregation_percentiles_or_none([50]) == [50]
    with pytest.raises(PipelineError):
        SumAggregator(field=".alice")
    with pytest.raises(PipelineError):
        SumAggregator(field="../alice")
    with pytest.raises(PipelineError):
        CountAggregator(group_by="&#103;")


def test_typed_and_shadow_group_identity():
    out = CountAggregator(group_by="g").process(
        [{"g": "alice"}, {"g": "ａｌｉｃｅ"}, {"g": True},
         {"g": 1}, {"g": 1.0}, {"g": S}, {"g": ".alice"}],
        ctx())
    by_key = {(type(row["g"]).__name__, row["g"]): row["count"]
              for row in out}
    assert by_key == {("str", "alice"): 2, ("bool", True): 1,
                      ("int", 1): 1, ("float", 1.0): 1}
    assert S not in repr(out)


def test_overflow_and_callable_result_judged():
    big = [{"v": 1e308}, {"v": 1e308}]
    assert SumAggregator("v").process(big, ctx()) == [
        {"v_sum": None, "count": 2}]
    assert AverageAggregator("v").process(big, ctx()) == [
        {"v_avg": 1e308, "count": 2}]
    grouped = [{"g": "a", "v": 1e308}, {"g": "a", "v": 1e308}]
    assert GroupByAggregator(
        "g", {"out": ("v", "avg")}).process(grouped, ctx())[0][
            "out"] == 1e308
    assert GroupByAggregator(
        "g", {"out": ("v", "sum")}).process(grouped, ctx())[0][
            "out"] is None
    assert WindowedAggregator(
        "v", window_size=2, agg_func="avg").process(
            big, ctx())[0]["avg"] == 1e308
    ma = MovingAverageAggregator(
        "v", window_size=2, min_periods=2).process(big, ctx())
    assert ma[1]["v_ma2"] == 1e308
    for result in (S, float("inf"), {"k": S}, [S]):
        out = GroupByAggregator(
            "g", {"out": ("v", lambda vs, r=result: r)}).process(
                [{"g": "a", "v": 1}], ctx())
        assert out[0]["out"] is None
        assert S not in repr(out)
    secret_key = GroupByAggregator(
        lambda record: S, {"out": ("v", "sum")}).process(
            [{"v": 1}], ctx())
    assert secret_key == []


def test_moving_average_copy_and_tampered_state():
    out = MovingAverageAggregator("v", window_size=2).process(
        [{"v": 1, "api_key": S, "note": "keep", "blob": {"k": S},
          "echo": S}], ctx())
    assert out[0]["note"] == "keep"
    assert "api_key" not in out[0] and "blob" not in out[0]
    assert "echo" not in out[0] and S not in repr(out)

    agg = SumAggregator("v")
    agg.field = ".alice"
    with pytest.raises(PipelineError):
        agg.process([{".alice": 5}], ctx())
    pct = PercentileAggregator("v", percentiles=[50])
    pct.percentiles = [500]
    with pytest.raises(PipelineError):
        pct.process([{"v": 1}], ctx())
    ma = MovingAverageAggregator("v", window_size=2)
    ma.window_size = "x"
    with pytest.raises(PipelineError):
        ma.process([{"v": 1}], ctx())
    win = WindowedAggregator("v", window_size=2)
    win.window_size = 10 ** 9
    with pytest.raises(PipelineError):
        win.process([{"v": 1}], ctx())
    gb = GroupByAggregator("g", {"out": ("v", "sum")})
    gb.aggregations = {"out": ("v", lambda vs: float("inf"))}
    assert gb.process([{"g": "a", "v": 1}], ctx())[0]["out"] is None
    assert math.isfinite(
        AverageAggregator("v").process(
            [{"v": 1e308}, {"v": -1e308}], ctx())[0]["v_avg"])
