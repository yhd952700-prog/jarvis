"""Graph algorithms single exit, backed by NetworkX.

NetworkX (BSD-3-Clause, NetworkX Developers) is the sole
authority for graph shortest path / topological order /
connected components; callers must not hand-roll BFS/Dijkstra/
Kahn traversals or import networkx elsewhere. Shape judgement
of code-graph documents stays with ``src/common/graph_value.py``
and fuzzy matching with jellyfish -- different jobs, no dual
authority. Fail-closed: malformed edges/nodes, bool or
non-str/int node ids, non-positive or non-finite weights, and
oversized inputs return None, never raise and never guess.
Unreachable target and cyclic topological order are None, not
an empty list pretending success. Daily entry (workbench) is
still owed -- this exit alone is not a user-facing completion.
"""
from __future__ import annotations

import math

import networkx as nx

__all__ = [
    "connected_components",
    "shortest_path",
    "topological_order",
]

_MAX_EDGES = 200_000
_MAX_NODES = 200_000


def _node(value: object) -> bool:
    return type(value) in (str, int) and value != ""


def _build(
    edges: object, nodes: object, directed: bool,
) -> nx.MultiGraph | nx.MultiDiGraph | None:
    if isinstance(edges, (str, bytes)) or edges is None:
        return None
    try:
        edge_list = list(edges)  # type: ignore[arg-type]
    except TypeError:
        return None
    if len(edge_list) > _MAX_EDGES:
        return None
    graph: nx.MultiGraph | nx.MultiDiGraph = (
        nx.MultiDiGraph() if directed else nx.MultiGraph()
    )
    if nodes is not None:
        if isinstance(nodes, (str, bytes)):
            return None
        try:
            node_list = list(nodes)  # type: ignore[arg-type]
        except TypeError:
            return None
        if len(node_list) > _MAX_NODES:
            return None
        for node in node_list:
            if not _node(node):
                return None
            graph.add_node(node)
    for edge in edge_list:
        if not isinstance(edge, (tuple, list)) or len(edge) not in (2, 3):
            return None
        src, dst = edge[0], edge[1]
        if not _node(src) or not _node(dst):
            return None
        weight = edge[2] if len(edge) == 3 else 1.0
        if type(weight) not in (int, float):
            return None
        weight_f = float(weight)
        if not math.isfinite(weight_f) or weight_f <= 0:
            return None
        graph.add_edge(src, dst, weight=weight_f)
    if graph.number_of_nodes() > _MAX_NODES:
        return None
    return graph


def shortest_path(
    edges: object, source: object, target: object,
    directed: bool = False,
) -> list | None:
    """Weighted shortest path source->target, or None.

    None for malformed input, unknown endpoints, and no path.
    """
    if not _node(source) or not _node(target):
        return None
    graph = _build(edges, None, bool(directed))
    if graph is None or source not in graph or target not in graph:
        return None
    try:
        return list(nx.shortest_path(
            graph, source, target, weight="weight",
        ))
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None


def topological_order(
    edges: object, nodes: object = None,
) -> list | None:
    """Topological order of a directed graph, or None if cyclic
    or malformed."""
    graph = _build(edges, nodes, True)
    if graph is None:
        return None
    try:
        return list(nx.topological_sort(graph))
    except nx.NetworkXUnfeasible:
        return None


def connected_components(
    edges: object, nodes: object = None,
) -> list[list] | None:
    """Undirected connected components (each sorted, components
    ordered by first node), or None if malformed."""
    graph = _build(edges, nodes, False)
    if graph is None:
        return None
    comps = [sorted(c, key=str) for c in nx.connected_components(graph)]
    comps.sort(key=lambda c: str(c[0]) if c else "")
    return comps
