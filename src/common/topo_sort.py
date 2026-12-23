"""拓扑排序/环判定唯一权威单出口（TS 核心判定）。

判定唯一权威是 TS 核心
``sidecar/src/topo-sort-judgement.ts``
（双引擎 218A 真移植，判定形态 Paperclip MIT
validators，IPC ``topo.sort``）：节点形状门
（非空 str）、重复节点依赖冲突门、外部前置
忽略与去重、拓扑序、环判定与环报告、
best-effort 序（无环前缀在前，环及传递依赖
者按输入序殿后）。此前 Python 判定
（graphlib 委托 + 形状外壳）已删，本模块只做
分阶段探针适配保旧序短路：nodes、逐次出现
的 deps、order。typed facts 进 IPC（探针结果、
节点索引），节点名（任务/管线 id）原文不进
IPC，错误文案本地回填。公开 API 无 Space，
信封走 global_legacy。核心不可用上抛
fail-closed，绝不本地编造判定。冷路径
（goal 任务图规划、管线构建）。

怪癖保：排序与环报告逐字保 CPython graphlib
``TopologicalSorter.static_order`` 语义（add
插入序、ready 批次序、后继释放序；环报告
DFS 序且首节点在尾重复）；重复节点依赖一致
时收敛、冲突拒绝；前置指向节点集外者忽略；
自环算环；best-effort 逐轮封锁报告环及传递
依赖者；探针错误只在旧判定抛出处按旧序抛。
"""

from __future__ import annotations

from graphlib import CycleError
from typing import Any, Iterable, Mapping

__all__ = [
    "TopoCycleError",
    "TopoShapeError",
    "has_cycle",
    "topological_order",
    "topological_order_best_effort",
]


class TopoShapeError(ValueError):
    """拓扑图形状非法（fail-closed）。"""


class TopoCycleError(ValueError):
    """依赖成环；``cycle`` 为环上节点（TS 核心报告序）。"""

    def __init__(self, cycle: Iterable[str]) -> None:
        self.cycle = tuple(cycle)
        super().__init__(f"nodes are in a cycle: {list(self.cycle)}")


def _judge(method: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.topo_sort_judgement import GLOBAL_SPACE, judge

    verdict = judge(method, GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"topo sort probe {source} failed "
            "without a captured error")
    return verdict


def _graph_facts(
    method: str,
    nodes: Iterable[str],
    predecessors: Mapping[str, Iterable[str]],
) -> tuple[list[Any], list[int], list[list[Any]]]:
    """Probe in legacy order staged per phase; the
    TS core owns every verdict. Returns canonical
    node objects by index, occurrence indices, and
    graph facts [[index, [dep index...]], ...]."""
    errors: dict[str, BaseException] = {}
    node_list: list[Any] = []
    facts: list[dict[str, Any]] = []
    try:
        node_list = list(nodes)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["nodes_probe"] = exc
    if not errors:
        for position, node in enumerate(node_list):
            is_str = isinstance(node, str)
            nonempty: bool | None = None
            error = False
            if is_str:
                try:
                    nonempty = bool(node)
                except BaseException as exc:  # noqa: BLE001
                    errors[f"node_probe:{position}"] = exc
                    error = True
            facts.append({
                "is_str": is_str,
                "nonempty": nonempty,
                "error": error,
            })
            # Legacy raises at the first terminal node
            # fact; later nodes are never probed.
            if error or not is_str or not nonempty:
                break
    verdict = _judge(
        method,
        {"phase": "nodes", "nodes": facts,
         "error_source": "nodes_probe" if "nodes_probe" in errors
         else None},
        errors)
    if verdict.get("action") == "shape_error":
        bad = node_list[int(verdict["index"])]
        raise TopoShapeError(f"拓扑节点须为非空 str：{bad!r}")

    # Index assignment mirrors the legacy set(node_list)
    # position: after shape validation, before any
    # predecessors probing. Canonical object per index
    # is the first occurrence (legacy graph key).
    canonical: list[Any] = []
    index_by_node: dict[Any, int] = {}
    occurrence_indices: list[int] = []
    try:
        for node in node_list:
            if node not in index_by_node:
                index_by_node[node] = len(canonical)
                canonical.append(node)
            occurrence_indices.append(index_by_node[node])
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["index_probe"] = exc
    _judge(
        method,
        {"phase": "index",
         "error_source": "index_probe" if "index_probe" in errors
         else None},
        errors)

    graph: list[list[Any]] = []
    seen_in_graph: set[int] = set()
    for position, node in enumerate(node_list):
        occurrence = occurrence_indices[position]
        dep_indices: list[int] = []
        dep_error = False
        try:
            deps_iterable = predecessors.get(node, ())
            for dep in deps_iterable:
                dep_indices.append(index_by_node.get(dep, -1))
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["deps_probe"] = exc
            dep_error = True
        verdict = _judge(
            method,
            {"phase": "deps",
             "occurrence": occurrence,
             "dep_indices": dep_indices,
             "prior_graph": graph,
             "error_source": "deps_probe" if dep_error else None},
            errors)
        if verdict.get("action") == "conflict":
            raise TopoShapeError(
                f"拓扑节点重复且依赖冲突：{node!r}")
        if occurrence not in seen_in_graph:
            seen_in_graph.add(occurrence)
            graph.append([occurrence, list(verdict["deps"])])
    return canonical, occurrence_indices, graph


def _run(
    method: str,
    mode: str,
    nodes: Iterable[str],
    predecessors: Mapping[str, Iterable[str]],
) -> Any:
    canonical, occurrence_indices, graph = _graph_facts(
        method, nodes, predecessors)
    verdict = _judge(
        method,
        {"phase": "order", "mode": mode, "graph": graph,
         "input_indices": occurrence_indices},
        {})
    action = verdict.get("action")
    if action == "has_cycle":
        return bool(verdict["value"])
    if action == "cycle":
        cycle = [canonical[int(i)] for i in verdict["cycle"]]
        raise TopoCycleError(cycle) from CycleError(
            "nodes are in a cycle", cycle)
    return [canonical[int(i)] for i in verdict["order"]]


def topological_order(
    nodes: Iterable[str], predecessors: Mapping[str, Iterable[str]]
) -> list[str]:
    """依赖在前的全序；成环抛 :class:`TopoCycleError`。"""
    return _run(
        "topological_order", "order", nodes, predecessors)


def has_cycle(
    nodes: Iterable[str], predecessors: Mapping[str, Iterable[str]]
) -> bool:
    """是否存在依赖环（自环算环）；深链不递归、不爆栈。"""
    return _run("has_cycle", "has_cycle", nodes, predecessors)


def topological_order_best_effort(
    nodes: Iterable[str], predecessors: Mapping[str, Iterable[str]]
) -> list[str]:
    """无环部分真拓扑序在前，环及依赖环者按输入序随后。"""
    return _run(
        "topological_order_best_effort", "best_effort",
        nodes, predecessors)
