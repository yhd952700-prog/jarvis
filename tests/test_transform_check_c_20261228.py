"""Transform check c (2026-12-28): residual typed-key / tamper shapes.

Probe-proven: True/1/1.0 merged into one group/dedup/join key,
join records missing the key matched each other, rename onto an
existing unrenamed field silently lost the renamed value,
tampered transform config (bare-string fields/targets char-split,
count-overwriting aggregations, dict type-cast target, garbage
join/map/filter/sort config) rode or silently emptied/unsorted,
edge/encoded field spellings posed beside the bare field, shadow
blank enum/bool spellings read true, and an evil __eq__ filter
value fabricated a match. 24-house mockery stays on until it
flips to awe at how hard Jarvis is checked.
"""
import pytest

from src.common.transform_value import (
    transform_bool_or_none,
    transform_enum_or_none,
    transform_field_or_none,
    transform_key_or_none,
)
from src.pipelines.base import PipelineContext, PipelineError
from src.pipelines.transforms import (
    DeduplicateTransform,
    FilterTransform,
    JoinTransform,
    MapTransform,
    NormalizeTransform,
    ReduceTransform,
    RenameTransform,
    SortTransform,
    SplitTransform,
    TypeCastTransform,
)

SECRET = "sk-" + "1234567890abcdef"


def ctx():
    return PipelineContext()


def test_typed_keys_distinct():
    keys = {transform_key_or_none(v) for v in (True, 1, 1.0, "1")}
    assert len(keys) == 4
    assert len({transform_key_or_none((True,)),
                transform_key_or_none((1,))}) == 2
    out = ReduceTransform(group_by="g").process(
        [{"g": True}, {"g": 1}, {"g": 1.0}], ctx())
    assert len(out) == 3
    out = DeduplicateTransform(key="id").process(
        [{"id": True}, {"id": 1}], ctx())
    assert len(out) == 2
    # -0.0 still one float key; ordinary grouping unchanged.
    assert transform_key_or_none(-0.0) == transform_key_or_none(0.0)


def test_join_missing_key_never_matches():
    out = JoinTransform("id").process(
        {"l": [{"x": 1}], "r": [{"y": 2}]}, ctx())
    assert out == []
    out = JoinTransform("id", join_type="left").process(
        {"l": [{"x": 1}], "r": [{"id": 1, "y": 2}]}, ctx())
    assert out == [{"x": 1, "id": None, "y": None}]
    out = JoinTransform("id").process(
        {"l": [{"id": 1, "x": 1}], "r": [{"id": 1, "y": 2}]}, ctx())
    assert out[0]["x"] == 1 and out[0]["y"] == 2


def test_rename_collision_existing_field():
    with pytest.raises(PipelineError):
        RenameTransform({"a": "b"}).process([{"a": 1, "b": 2}], ctx())
    with pytest.raises(PipelineError):
        RenameTransform({"a": "b"}, keep_original=True).process(
            [{"a": 1, "b": 2}], ctx())
    # Chain rename and plain rename still work.
    out = RenameTransform({"a": "b", "b": "c"}).process(
        [{"a": 1, "b": 2}], ctx())
    assert out == [{"b": 1, "c": 2}]


def test_tampered_config_rejudged():
    n = NormalizeTransform(["a"])
    n.fields = "abc"
    with pytest.raises(PipelineError):
        n.process([{"a": 5, "b": 5, "c": 5}], ctx())
    s = SplitTransform("src", ["x", "y"])
    s.target_fields = "xy"
    with pytest.raises(PipelineError):
        s.process([{"src": "1,2,3"}], ctx())
    r = ReduceTransform(aggregations={"total": ("a", sum)})
    r.aggregations = {"count": ("a", lambda v: 999)}
    with pytest.raises(PipelineError):
        r.process([{"a": 1}, {"a": 2}], ctx())
    t = TypeCastTransform({"a": "int"})
    t.type_map = {"a": dict}
    with pytest.raises(PipelineError):
        t.process([{"a": [("k", "v")]}], ctx())
    j = JoinTransform("id")
    j.left_key = "../evil"
    with pytest.raises(PipelineError):
        j.process({"l": [{"id": 1}], "r": [{"id": 1}]}, ctx())
    m = MapTransform(add_field="x", value_func=lambda r: 1)
    m.add_field = "../evil"
    with pytest.raises(PipelineError):
        m.process([{"a": 1}], ctx())
    f = FilterTransform(field="a", value=1)
    f.operator = "bogus"
    with pytest.raises(PipelineError):
        f.process([{"a": 1}], ctx())
    so = SortTransform(key="a")
    so.key = ["a", ["unhashable"]]
    with pytest.raises(PipelineError):
        so.process([{"a": 2}, {"a": 1}], ctx())


def test_shadow_duplicate_config_rejected():
    with pytest.raises(ValueError):
        TypeCastTransform({"ａ": "int", "a": "str"})
    with pytest.raises(ValueError):
        NormalizeTransform({"ａ": (0, 1), "a": (0, 100)})
    with pytest.raises(ValueError):
        NormalizeTransform(["a"], min_max={"ａ": (0, 1), "a": (0, 100)})


def test_field_identity_shapes():
    for bad in (".alice", "(alice)", "../alice", "alice:ads.txt",
                "%61lice", "&#97;lice", "conin$", "alice,", "-alice",
                "alice..bob"):
        assert transform_field_or_none(bad) is None, bad
    for good in ("alice", "_id", "café", "alice-bob", "llama3:8b",
                 "a/b", "user_name"):
        assert transform_field_or_none(good) == good, good


def test_shadow_blank_and_evil_compare():
    assert transform_enum_or_none("\u00a0eq\u00a0", ("eq",)) is None
    assert transform_enum_or_none(" eq ", ("eq",)) == "eq"
    assert transform_bool_or_none("\u00a0true\u00a0") is None
    assert transform_bool_or_none(" true ") is True

    class Evil:
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 1

    out = FilterTransform(field="a", value=Evil(), operator="eq").process(
        [{"a": "nope"}], ctx())
    assert out == []
    # Typed equality: True does not equal 1, ordinary eq works.
    out = FilterTransform(field="a", value=1, operator="eq").process(
        [{"a": True}, {"a": 1}], ctx())
    assert out == [{"a": 1}]


def test_computed_value_judged():
    out = MapTransform(
        add_field="x", value_func=lambda r: SECRET).process(
        [{"a": 1}], ctx())
    assert out == [{"a": 1}]
    out = MapTransform(
        add_field="x", value_func=lambda r: float("inf")).process(
        [{"a": 1}], ctx())
    assert out == [{"a": 1}]
    t = TypeCastTransform({"a": lambda v: float("inf")})
    out = t.process([{"a": 1}], ctx())
    assert out == [{"a": 1}]
    # Ordinary computed values still land.
    out = MapTransform(
        add_field="x", value_func=lambda r: r["a"] + 1).process(
        [{"a": 1}], ctx())
    assert out == [{"a": 1, "x": 2}]
