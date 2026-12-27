"""aggregation-check guard: aggregation.py shapes fail closed, no echo."""
import math

import pytest

from src.pipelines.aggregation import (
    AverageAggregator, CountAggregator, GroupByAggregator,
    MinMaxAggregator, MovingAverageAggregator, PercentileAggregator,
    SumAggregator, WindowedAggregator,
)
from src.pipelines.base import PipelineContext, PipelineError

S = "SECRETXYZ"


def ctx():
    return PipelineContext()


def test_garbage_data_and_rows_fail_closed():
    for data in ("abc", {"v": 1}, 42):
        with pytest.raises(PipelineError):
            SumAggregator(field="v").process(data, ctx())
        with pytest.raises(PipelineError):
            CountAggregator().process(data, ctx())
    rows = [{"v": 1}, "x", None, {"v": 2}]
    assert SumAggregator(field="v").process(rows, ctx()) == [
        {"v_sum": 3.0, "count": 2}]
    assert CountAggregator().process(rows, ctx()) == [{"count": 2}]
    out = MovingAverageAggregator(field="v", window_size=2).process(
        [{"v": 1}, "x"], ctx())
    assert len(out) == 1


def test_bool_nan_inf_not_numbers():
    rows = [{"v": True}, {"v": float("nan")}, {"v": float("inf")},
            {"v": "2.5"}, {"v": 1}]
    assert SumAggregator(field="v").process(rows, ctx()) == [
        {"v_sum": 3.5, "count": 2}]
    assert AverageAggregator(field="v").process(rows, ctx())[0][
        "v_avg"] == 1.75
    assert MinMaxAggregator(field="v").process(rows, ctx()) == [
        {"v_min": 1.0, "v_max": 2.5, "count": 2}]
    out = MovingAverageAggregator(
        field="v", window_size=2, min_periods=1).process(
            [{"v": float("nan")}, {"v": 2}], ctx())
    assert out[0]["v_ma2"] is None and out[1]["v_ma2"] == 2.0


def test_garbage_config_neutral_at_construction():
    for make in (
        lambda: SumAggregator(field={"k": S}),
        lambda: SumAggregator(field="v", group_by=[S]),
        lambda: SumAggregator(field="v", output_field={"k": S}),
        lambda: CountAggregator(group_by=[S]),
        lambda: MinMaxAggregator(field=""),
        lambda: PercentileAggregator(field="v", percentiles="50"),
        lambda: PercentileAggregator(field="v", percentiles=[True]),
        lambda: PercentileAggregator(field="v", percentiles=[101]),
        lambda: PercentileAggregator(field="v", percentiles=[[S]]),
        lambda: MovingAverageAggregator(field="v", window_size=True),
        lambda: MovingAverageAggregator(field="v", window_size=0),
        lambda: MovingAverageAggregator(field="v", window_size="2"),
        lambda: MovingAverageAggregator(
            field="v", window_size=2, min_periods=0),
        lambda: WindowedAggregator(field="v", agg_func=S),
        lambda: WindowedAggregator(field="v", window_type=S),
        lambda: WindowedAggregator(field="v", window_size=True),
        lambda: WindowedAggregator(field="v", window_size="2"),
        lambda: WindowedAggregator(
            field="v", window_type="sliding", slide=0),
        lambda: GroupByAggregator("g", {"out": "x"}),
        lambda: GroupByAggregator("g", {"out": ("v", S)}),
        lambda: GroupByAggregator([S], {"out": ("v", "sum")}),
        lambda: GroupByAggregator("g", "nope"),
    ):
        with pytest.raises(PipelineError) as exc:
            make()
        assert S not in str(exc.value)


def test_group_keys_scalar_only_no_ride():
    rows = [{"v": 1, "g": [S]}, {"v": 2, "g": (S,)},
            {"v": 3, "g": "a"}, {"v": 4, "g": None}]
    out = SumAggregator(field="v", group_by="g").process(rows, ctx())
    assert {r["g"]: r["v_sum"] for r in out} == {"a": 3.0, None: 4.0}
    out = CountAggregator(group_by="g").process(rows, ctx())
    assert S not in repr(out)
    out = GroupByAggregator("g", {"total": ("v", "sum")}).process(
        rows, ctx())
    assert S not in repr(out)


def test_groupby_exceptions_neutral():
    def boom(values):
        raise RuntimeError(S)

    c = ctx()
    out = GroupByAggregator("g", {"out": ("v", boom)}).process(
        [{"g": "a", "v": 1}], c)
    assert out[0]["out"] is None
    assert S not in repr(c.warnings)

    def bad_key(record):
        raise RuntimeError(S)

    out = GroupByAggregator(bad_key, {"out": ("v", "sum")}).process(
        [{"v": 1}, {"v": 2}], ctx())
    assert out == []


def test_groupby_builtin_empty_not_nan():
    out = GroupByAggregator(
        "g", {"lo": ("v", "min"), "hi": ("v", "max"),
              "med": ("v", "median")}).process(
                  [{"g": "a", "v": "junk"}], ctx())
    assert out[0]["lo"] is None and out[0]["hi"] is None
    assert out[0]["med"] is None
    assert not any(isinstance(v, float) and math.isnan(v)
                   for v in out[0].values())
