"""拓扑排序/环判定唯一权威单出口（委托标准库 graphlib）。

自研面清查分片 A（2026-12-19，Hughes 令不要自研先）真替换三套
手写实现：``ai/goal_task_graph`` 的 Kahn 排序 + 递归 DFS 环判定、
``pipelines/base`` 的 Kahn 环校验 + Kahn 排序。探针实测旧缺陷：
3000 节点深链 ``has_cycle`` 递归 ``RecursionError``；环时
goal 面 remaining 为 ``set`` 迭代序、非确定；pipelines
``topological_order`` 环时静默返回部分序（调用方无从知晓）。

排序与环判定全归 ``graphlib.TopologicalSorter``（PSF 标准库，
无新依赖）；本模块只做产品契约外壳，不再手写 Kahn/DFS：

- 节点须为非空 ``str``；同节点重复出现且前置依赖一致时按
  同一节点收敛（goal 面 tasks_a+tasks_b 旧契约），重复且
  依赖冲突/非 str 一律 :class:`TopoShapeError` fail-closed。
- 前置依赖指向节点集外者忽略（goal 面旧契约：外部依赖不参与
  本图排序）；pipelines 面前置恒在集内，不受影响。
- :func:`topological_order` 环时抛 :class:`TopoCycleError`
  （带环节点），绝不返回部分序冒充全序。
- :func:`topological_order_best_effort` 保 goal 面旧契约形状：
  无环部分先行（真拓扑序），环节点及其传递依赖者随后按输入
  序确定排列（旧面为 set 非确定序，此处收紧为确定序）。
"""

from __future__ import annotations

from graphlib import CycleError, TopologicalSorter
from typing import Iterable, Mapping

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
    """依赖成环；``cycle`` 为环上节点（graphlib 报告序）。"""

    def __init__(self, cycle: Iterable[str]) -> None:
        self.cycle = tuple(cycle)
        super().__init__(f"nodes are in a cycle: {list(self.cycle)}")


def _graph(
    nodes: Iterable[str], predecessors: Mapping[str, Iterable[str]]
) -> dict[str, list[str]]:
    node_list = list(nodes)
    for node in node_list:
        if not isinstance(node, str) or not node:
            raise TopoShapeError(f"拓扑节点须为非空 str：{node!r}")
    node_set = set(node_list)
    graph: dict[str, list[str]] = {}
    for node in node_list:
        deps: list[str] = []
        for dep in predecessors.get(node, ()):
            if dep in node_set and dep not in deps:
                deps.append(dep)
        if node in graph and graph[node] != deps:
            raise TopoShapeError(f"拓扑节点重复且依赖冲突：{node!r}")
        graph.setdefault(node, deps)
    return graph


def topological_order(
    nodes: Iterable[str], predecessors: Mapping[str, Iterable[str]]
) -> list[str]:
    """依赖在前的全序；成环抛 :class:`TopoCycleError`。"""
    graph = _graph(nodes, predecessors)
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise TopoCycleError(exc.args[1] if len(exc.args) > 1 else ()) from exc


def has_cycle(
    nodes: Iterable[str], predecessors: Mapping[str, Iterable[str]]
) -> bool:
    """是否存在依赖环（自环算环）；深链不递归、不爆栈。"""
    cycle = False
    try:
        topological_order(nodes, predecessors)
    except TopoCycleError:
        cycle = True
    return cycle


def topological_order_best_effort(
    nodes: Iterable[str], predecessors: Mapping[str, Iterable[str]]
) -> list[str]:
    """无环部分真拓扑序在前，环及依赖环者按输入序随后。"""
    node_list = list(nodes)
    graph = _graph(node_list, predecessors)
    blocked: set[str] = set()
    while True:
        subset = {
            node: [dep for dep in deps if dep not in blocked]
            for node, deps in graph.items()
            if node not in blocked
        }
        try:
            order = list(TopologicalSorter(subset).static_order())
            break
        except CycleError as exc:
            cycle = set(exc.args[1]) if len(exc.args) > 1 else set()
            if not cycle - blocked:
                raise TopoCycleError(cycle) from exc
            blocked |= cycle
            # 传递依赖环者一并殿后：其依赖未满足，不得排进无环前缀。
            changed = True
            while changed:
                changed = False
                for node, deps in graph.items():
                    if node not in blocked and any(d in blocked for d in deps):
                        blocked.add(node)
                        changed = True
    return order + [node for node in dict.fromkeys(node_list) if node in blocked]
