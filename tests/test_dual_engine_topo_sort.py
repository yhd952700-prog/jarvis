"""Dual-engine 218A: topo sort judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.topo_sort import (
    TopoCycleError,
    TopoShapeError,
    has_cycle,
    topological_order,
    topological_order_best_effort,
)
from src.dual_engine.topo_sort_judgement import build_request


def test_contract_shape():
    request = build_request(
        "topological_order", "global_legacy", {"phase": "nodes"})
    assert request["method"] == "topological_order"
    assert request["space_id"] == "global_legacy"


def test_order_matches_graphlib_batching():
    assert topological_order(
        ["a", "b", "c"], {"a": ["b"], "b": ["c"]}) == ["c", "b", "a"]
    assert topological_order(
        ["a", "b", "c", "d"],
        {"a": ["c"], "b": ["c"], "d": []}) == ["c", "d", "a", "b"]
    assert topological_order([], {}) == []
    # external predecessors ignored, duplicates deduped
    assert topological_order(
        ["a", "b"], {"a": ["zzz", "b", "b"]}) == ["b", "a"]
    # duplicate node with consistent deps converges
    assert topological_order(
        ["x", "x", "y"], {"x": ["y"], "y": []}) == ["y", "x"]


def test_cycle_error_shape_and_cause():
    with pytest.raises(TopoCycleError) as caught:
        topological_order(["a", "b"], {"a": ["b"], "b": ["a"]})
    assert caught.value.cycle == ("a", "b", "a")
    assert str(caught.value) == "nodes are in a cycle: ['a', 'b', 'a']"
    assert type(caught.value.__cause__).__name__ == "CycleError"
    with pytest.raises(TopoCycleError) as self_loop:
        topological_order(["a"], {"a": ["a"]})
    assert self_loop.value.cycle == ("a", "a")


def test_shape_gates_fail_closed():
    with pytest.raises(TopoShapeError):
        topological_order(["a", ""], {})
    with pytest.raises(TopoShapeError):
        topological_order(["a", 3], {})
    with pytest.raises(TopoShapeError):
        topological_order([None], {})


def test_has_cycle_and_best_effort():
    assert has_cycle(["a", "b"], {"a": ["b"], "b": ["a"]}) is True
    assert has_cycle(["a", "b"], {"a": ["b"]}) is False
    assert topological_order_best_effort(
        ["a", "b", "c", "d"],
        {"a": ["b"], "b": ["a"], "c": ["a"], "d": []},
    ) == ["d", "a", "b", "c"]
    assert topological_order_best_effort(
        ["a", "b"], {"a": ["b"], "b": ["a"]}) == ["a", "b"]
