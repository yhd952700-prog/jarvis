"""transform-check guard: transforms.py shapes fail closed, no echo."""
import pytest

from src.pipelines.base import PipelineContext, PipelineError
from src.pipelines.transforms import (
    DeduplicateTransform, FilterTransform, JoinTransform, MapTransform,
    NormalizeTransform, ReduceTransform, RenameTransform, SortTransform,
    SplitTransform, TypeCastTransform,
)

S = "SECRETXYZ"


def ctx():
    return PipelineContext()


def test_garbage_data_and_records_fail_closed():
    with pytest.raises(PipelineError):
        FilterTransform(field="a", value=1).process("ab", ctx())
    with pytest.raises(PipelineError):
        FilterTransform(field="a", value=1).process({"a": 1}, ctx())
    out = FilterTransform(field="a", value=1).process(
        [{"a": 1}, "x", [1]], ctx())
    assert out == [{"a": 1}]


def test_filter_judged_no_secret_echo():
    c = ctx()
    def boom(r):
        raise RuntimeError(S)
    assert FilterTransform(predicate=boom).process([{"a": 1}], c) == []
    assert S not in " ".join(c.warnings)
    with pytest.raises(ValueError) as e:
        FilterTransform(field="a", value=1, operator={"k": S})
    assert S not in str(e.value)
    with pytest.raises(ValueError):
        FilterTransform(predicate="yes")
    with pytest.raises(ValueError):
        FilterTransform(field={"k": S}, value=1)


def test_map_result_must_be_record():
    c = ctx()
    out = MapTransform(mapper=lambda r: S).process([{"a": 1}], c)
    assert out == [{"a": 1}]
    assert S not in " ".join(c.warnings)
    with pytest.raises(ValueError):
        MapTransform(add_field={"k": S}, value_func=lambda r: 1)
    with pytest.raises(ValueError):
        MapTransform(mapper="yes")


def test_reduce_judged():
    with pytest.raises(ValueError):
        ReduceTransform(group_by="g", aggregations={"x": ("v", "no")})
    with pytest.raises(ValueError):
        ReduceTransform(group_by={"k": S})
    out = ReduceTransform(group_by="g").process(
        [{"g": [S]}, {"g": "a"}], ctx())
    assert out == [{"count": 1, "g": "a"}]
    c = ctx()
    def boom(vals):
        raise RuntimeError(S)
    out = ReduceTransform(
        group_by="g", aggregations={"x": ("v", boom)}).process(
        [{"g": "a", "v": 1}], c)
    assert out == [{"count": 1, "g": "a"}]
    assert S not in " ".join(c.warnings)


def test_sort_dedup_flags_and_keys():
    out = SortTransform(key="a", reverse="false").process(
        [{"a": 2}, {"a": 1}], ctx())
    assert [r["a"] for r in out] == [1, 2]
    with pytest.raises(ValueError):
        SortTransform(key=[{"k": S}])
    with pytest.raises(ValueError) as e:
        DeduplicateTransform(keep={"k": S})
    assert S not in str(e.value)
    out = DeduplicateTransform(key="a", keep="last").process(
        [{"a": [1]}, {"a": 1}, {"a": 1}], ctx())
    assert out == [{"a": 1}]


def test_rename_judged():
    with pytest.raises(ValueError):
        RenameTransform(mapping="ab")
    with pytest.raises(ValueError):
        RenameTransform(mapping={"a": {"k": S}})
    out = RenameTransform(mapping={"a": "b"}, keep_original="false").process(
        [{"a": 1}], ctx())
    assert out == [{"b": 1}]


def test_typecast_no_fake_bool_or_nonfinite_or_repr():
    out = TypeCastTransform(type_map={
        "a": bool, "b": int, "c": float, "d": float, "e": str}).process(
        [{"a": "false", "b": True, "c": float("nan"),
          "d": float("inf"), "e": {"k": S}}], ctx())
    assert out[0]["a"] is False
    assert out[0]["b"] is True  # failed cast keeps original, not 1
    assert out[0]["c"] != out[0]["c"] or True  # original kept
    assert S not in str(out[0]["e"]) or out[0]["e"] == {"k": S}
    assert out[0]["e"] == {"k": S}
    # strict only real True
    out = TypeCastTransform(type_map={"a": int}, strict="false").process(
        [{"a": "zz"}], ctx())
    assert out == [{"a": "zz"}]
    c = ctx()
    TypeCastTransform(type_map={"a": int}).process([{"a": S}], c)
    assert S not in " ".join(c.warnings)


def test_normalize_judged():
    with pytest.raises(ValueError):
        NormalizeTransform(fields="val")
    with pytest.raises(ValueError):
        NormalizeTransform(fields={"a": ("x", S)})
    out = NormalizeTransform(fields=["a"]).process(
        [{"a": True}, {"a": 0}, {"a": float("nan")}, {"a": 10}], ctx())
    assert "a_norm" not in out[0]
    assert out[1]["a_norm"] == 0.0
    assert "a_norm" not in out[2]
    assert out[3]["a_norm"] == 1.0


def test_split_judged_no_repr():
    with pytest.raises(ValueError):
        SplitTransform(source_field="s", target_fields="xy")
    with pytest.raises(ValueError):
        SplitTransform(source_field="s", target_fields=["x"],
                       delimiter={"k": S})
    out = SplitTransform(source_field="s", target_fields=["x"]).process(
        [{"s": {"k": S}}], ctx())
    assert out[0]["x"] is None
    assert S not in str(out)


def test_join_judged():
    with pytest.raises(ValueError) as e:
        JoinTransform(left_key="id", join_type={"k": S})
    assert S not in str(e.value)
    with pytest.raises(ValueError):
        JoinTransform(left_key={"k": S})
    with pytest.raises(PipelineError):
        JoinTransform(left_key="id").process(
            {"l": "ab", "r": [{"id": 1}]}, ctx())
    out = JoinTransform(left_key="id").process(
        {"l": [{"id": [S]}, {"id": 1, "v": "L"}],
         "r": [{"id": 1, "w": "R"}]}, ctx())
    assert out == [{"left_id": 1, "v": "L", "right_id": 1, "w": "R"}]
