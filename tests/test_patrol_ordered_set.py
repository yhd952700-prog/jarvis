"""Patrol takeover77 guard: ordered-set single exit."""
from src.common.ordered_unique import ordered_index, ordered_unique


def test_ordered_unique_real():
    assert ordered_unique([3, 1, 3, 2, 1]) == [3, 1, 2]
    assert ordered_unique(("b", "a", "b", "c", "a")) == ["b", "a", "c"]
    assert ordered_unique([]) == []
    assert ordered_index([3, 1, 3, 2], 2) == 2
    assert ordered_index(["b", "a", "b"], "a") == 1


def test_ordered_unique_fail_closed():
    assert ordered_unique([True, 1]) is None  # bool/int silent collision
    assert ordered_unique([1.0, 1]) is None  # float/int silent collision
    assert ordered_unique("abca") is None  # str would split into chars
    assert ordered_unique([[1], [1]]) is None  # unhashable raises upstream
    assert ordered_unique([1, "a"]) is None  # mixed kinds
    assert ordered_unique(None) is None
    assert ordered_index([1, 2], 9) is None
    assert ordered_index([1, 2], True) is None
