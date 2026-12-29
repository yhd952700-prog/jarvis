"""Guard: sorted_container delegates to real sortedcontainers, fail-closed."""
import pytest

pytest.importorskip("sortedcontainers")

from src.common.sorted_container import (
    rank_of,
    sorted_dict_items,
    sorted_list,
)


def test_sorted_list_real_library():
    assert sorted_list([5, 1, 3, 2]) == [1, 2, 3, 5]
    assert sorted_list(("香蕉", "苹果", "橙子")) == ["橙子", "苹果", "香蕉"]
    assert sorted_list([]) == []


def test_rank_and_dict_real_library():
    assert rank_of([5, 1, 3], 3) == 1
    assert rank_of([5, 1, 3], 4) == 2
    assert sorted_dict_items({"b": 2, "a": 1}) == [("a", 1), ("b", 2)]


def test_garbage_none():
    assert sorted_list(None) is None
    assert sorted_list("abc") is None
    assert sorted_list([1, "a"]) is None
    assert rank_of(None, 1) is None
    assert rank_of([1, "a"], 1) is None
    assert sorted_dict_items(None) is None
    assert sorted_dict_items([("a", 1)]) is None
