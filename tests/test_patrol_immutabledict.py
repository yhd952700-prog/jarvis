"""Patrol takeover76 guard: immutabledict single exit."""
from src.common.frozen_mapping import freeze_mapping, is_frozen


def test_freeze_real():
    frozen = freeze_mapping({"a": 1, "b": "x", "c": (1, "y")})
    assert frozen is not None
    assert dict(frozen) == {"a": 1, "b": "x", "c": (1, "y")}
    assert hash(frozen) == hash(freeze_mapping({"b": "x", "a": 1, "c": (1, "y")}))
    assert is_frozen(frozen)
    try:
        frozen["a"] = 9
    except TypeError:
        pass
    else:
        raise AssertionError("frozen mapping accepted assignment")


def test_freeze_fail_closed():
    assert freeze_mapping({"a": {"x": 1}}) is None  # nested mutable leak
    assert freeze_mapping({"a": [1]}) is None  # unhashable value
    assert freeze_mapping({1: "x"}) is None  # non-str key
    assert freeze_mapping([("a", 1), ("a", 2)]) is None  # dup silent overwrite
    assert freeze_mapping("nope") is None
    assert freeze_mapping(None) is None
    assert not is_frozen({"a": 1})
