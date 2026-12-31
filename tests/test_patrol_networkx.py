from src.common.graph_algo import (
    connected_components,
    shortest_path,
    topological_order,
)

EDGES = [("a", "b", 1), ("b", "c", 2), ("a", "c", 10), ("c", "d", 1)]


def test_shortest_path_weighted_and_unreachable():
    assert shortest_path(EDGES, "a", "d") == ["a", "b", "c", "d"]
    assert shortest_path(EDGES, "a", "a") == ["a"]
    # 无向默认可逆行
    assert shortest_path(EDGES, "d", "a") == ["d", "c", "b", "a"]
    # 有向不可逆行
    assert shortest_path(EDGES, "d", "a", directed=True) is None
    assert shortest_path(EDGES, "a", "zzz") is None


def test_topological_order_and_cycle():
    order = topological_order(EDGES)
    assert order is not None
    pos = {n: i for i, n in enumerate(order)}
    assert pos["a"] < pos["b"] < pos["c"] < pos["d"]
    assert topological_order([("a", "b"), ("b", "a")]) is None
    assert topological_order([], nodes=["x"]) == ["x"]


def test_components_and_fail_closed():
    comps = connected_components(
        [("a", "b"), ("c", "d")], nodes=["a", "b", "c", "d", "e"],
    )
    assert comps == [["a", "b"], ["c", "d"], ["e"]]
    assert shortest_path([("a", "b", -1)], "a", "b") is None
    assert shortest_path([("a",)], "a", "b") is None
    assert shortest_path("ab", "a", "b") is None
    assert shortest_path(EDGES, True, "d") is None
    assert topological_order([("a", None)]) is None
    assert connected_components(None) is None
