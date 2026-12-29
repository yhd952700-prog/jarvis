"""Transform-check-d residual shapes (2026-12-28).

Computed containers rode nested secret/inf/evil/cycle shapes,
deep tuple keys crashed sort/join with RecursionError, a
callable group_by aggregation named group_key overwrote the
group identity, normalize fields x+x_norm overwrote the input
field, split duplicate targets silently shrank and split
materialized every part, join prefixed fields overwrote
existing fields, rename keep_original chain/swap lost the
originals it promised to keep, and int casts fabricated
imprecise integers from exponent text.
"""
import pytest

from src.pipelines.base import PipelineContext, PipelineError
from src.pipelines.transforms import (
    JoinTransform, MapTransform, NormalizeTransform,
    ReduceTransform, RenameTransform, SortTransform,
    SplitTransform, TypeCastTransform,
)
from src.common.transform_value import (
    transform_computed_ok, transform_key_or_none,
)

S = "sk-live1234567890abcdef"


def ctx():
    return PipelineContext()


def test_computed_container_deep_judged():
    assert not transform_computed_ok({"k": S})
    assert not transform_computed_ok([float("inf")])
    assert not transform_computed_ok({"k": object()})
    assert not transform_computed_ok({S: 1})
    cyc = []
    cyc.append(cyc)
    assert not transform_computed_ok(cyc)
    deep = []
    cur = deep
    for _ in range(200):
        nxt = []
        cur.append(nxt)
        cur = nxt
    assert not transform_computed_ok(deep)
    assert transform_computed_ok({"k": [1, "cafe", None, True]})
    out = MapTransform(
        add_field="x", value_func=lambda r: {"k": S}).process(
            [{"a": 1}], ctx())
    assert out == [{"a": 1}]


def test_deep_tuple_key_bounded_no_crash():
    key = (1,)
    for _ in range(3000):
        key = (key,)
    assert transform_key_or_none(key) is None
    assert transform_key_or_none(tuple(range(200000))) is None
    assert transform_key_or_none((1, "a", (True, None))) is not None
    with pytest.raises(PipelineError):
        SortTransform(key="a").process(
            [{"a": key}, {"a": (1,)}], ctx())
    out = JoinTransform("id").process(
        {"l": [{"id": key}], "r": [{"id": 1}]}, ctx())
    assert out == []


def test_reduce_group_key_collision():
    with pytest.raises(ValueError):
        ReduceTransform(
            group_by=lambda r: r["g"],
            aggregations={"group_key": ("v", lambda vs: 9)})
    red = ReduceTransform(group_by=lambda r: r["g"])
    red.aggregations = {"group_key": ("v", lambda vs: 9)}
    with pytest.raises(PipelineError):
        red.process([{"g": "a", "v": 1}], ctx())
    out = ReduceTransform(
        group_by=lambda r: r["g"],
        aggregations={"total": ("v", sum)}).process(
            [{"g": "a", "v": 2}], ctx())
    assert out == [{"count": 1, "group_key": "a", "total": 2}]


def test_normalize_output_collision_and_split_targets():
    with pytest.raises(ValueError):
        NormalizeTransform(
            fields=["x", "x_norm"],
            min_max={"x": (0, 10), "x_norm": (0, 100)})
    norm = NormalizeTransform(fields=["x"])
    norm.fields = ["x", "x_norm"]
    norm.min_max = {"x": (0, 10), "x_norm": (0, 100)}
    with pytest.raises(PipelineError):
        norm.process([{"x": 5, "x_norm": 50}], ctx())
    # Refreshing an existing _norm column stays legitimate.
    out = NormalizeTransform(
        fields=["x"], min_max={"x": (0, 10)}).process(
            [{"x": 5, "x_norm": 0.0}], ctx())
    assert out[0]["x_norm"] == 0.5
    with pytest.raises(ValueError):
        SplitTransform("s", ["a", "ａ"])
    with pytest.raises(ValueError):
        SplitTransform("s", ["a"], delimiter=type(
            "D", (str,), {})(","))
    with pytest.raises(ValueError):
        SplitTransform("s", ["a"], maxsplit=type(
            "I", (int,), {})(1))
    big = ",".join(["x"] * 300000)
    out = SplitTransform("s", ["a", "b"]).process(
        [{"s": big}], ctx())
    assert out[0]["a"] == "x" and out[0]["b"] == "x"
    out = SplitTransform("s", ["a", "b"], maxsplit=5).process(
        [{"s": "1,2,3,4"}], ctx())
    assert out[0]["b"] == "2"


def test_join_prefix_collision_and_outer_fields():
    with pytest.raises(PipelineError):
        JoinTransform("id").process(
            {"l": [{"id": 1, "x": "L", "left_x": "keep"}],
             "r": [{"id": 1, "x": "R"}]}, ctx())
    out = JoinTransform("id", join_type="left").process(
        {"l": [{"id": 1}, {"id": 2}],
         "r": [{"id": 1, "a": 1}, {"id": 3, "b": 2}]}, ctx())
    assert out[0]["a"] == 1 and out[1]["a"] is None
    assert out[1]["b"] is None


def test_rename_keep_original_chain_and_int_cast():
    with pytest.raises(ValueError):
        RenameTransform({"a": "b", "b": "c"}, keep_original=True)
    with pytest.raises(ValueError):
        RenameTransform({"a": "b", "b": "a"}, keep_original=True)
    out = RenameTransform({"a": "b"}, keep_original=True).process(
        [{"a": 1}], ctx())
    assert out == [{"a": 1, "b": 1}]
    out = RenameTransform({"a": "b", "b": "c"}).process(
        [{"a": 1, "b": 2}], ctx())
    assert out == [{"b": 1, "c": 2}]
    cast = TypeCastTransform({"a": "int"})
    out = cast.process(
        [{"a": "1e30"}, {"a": "1_0"}, {"a": "42"},
         {"a": 3.0}, {"a": 10 ** 30}], ctx())
    assert out[0]["a"] == "1e30"
    assert out[1]["a"] == "1_0"
    assert out[2]["a"] == 42
    assert out[3]["a"] == 3
    assert out[4]["a"] == 10 ** 30
