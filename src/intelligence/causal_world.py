"""因果可识别守卫 / 确定性状态沙盘（智能20 之 3/4）。

因果：成熟开源 DoWhy MIT / CausalML Apache-2.0 / causal-learn MIT 为
隔离分析工具触发位（E POC，未引入）；本切片只做可识别性守卫，
绝不估效应、绝不让 LLM 编因果结论。EconML 许可两说待原文核，H。
世界模型：无成熟开源通用实现，H 观察不自研冒充；scenario_sim
（numpy 蒙特卡洛）为情景推演权威保留。本切片是调用方显式转移的
确定性状态沙盘，明确标注 is_world_model=False。
"""
from __future__ import annotations

from typing import Any

from ._common import IntelError, finite_number, nonneg_int, require_space

MIN_CAUSAL_SAMPLES = 30


def causal_check(space_id: str, *, edges: Any, treatment: str, outcome: str,
                 confounders_declared: Any, sample_count: Any,
                 refutation_done: Any) -> dict:
    space = require_space(space_id)
    if not isinstance(edges, list):
        raise IntelError("edges must be a list")
    graph: dict[str, set[str]] = {}
    for edge in edges:
        if (not isinstance(edge, (list, tuple)) or len(edge) != 2
                or not all(isinstance(x, str) and x.strip() for x in edge)):
            raise IntelError("edges must be [from, to] string pairs")
        graph.setdefault(edge[0], set()).add(edge[1])
        graph.setdefault(edge[1], set())
    for name in (treatment, outcome):
        if not isinstance(name, str) or name not in graph:
            raise IntelError("treatment/outcome must appear in graph")
    # cycle detection (iterative DFS)
    state: dict[str, int] = {}

    def visit(node: str) -> bool:
        state[node] = 1
        for nxt in graph[node]:
            if state.get(nxt) == 1:
                return True
            if state.get(nxt, 0) == 0 and visit(nxt):
                return True
        state[node] = 2
        return False

    cyclic = any(state.get(n, 0) == 0 and visit(n) for n in list(graph))
    samples = nonneg_int(sample_count, "sample_count")
    reasons = []
    if cyclic:
        reasons.append("graph_has_cycle")
    if samples < MIN_CAUSAL_SAMPLES:
        reasons.append("insufficient_samples")
    if not confounders_declared:
        reasons.append("confounders_not_declared")
    if not refutation_done:
        reasons.append("refutation_not_done")
    return {"space_id": space, "identifiable": not reasons,
            "reasons": reasons, "effect_estimate": None,
            "needs_symbolic_library": True,
            "library_trigger": "DoWhy (MIT) isolated analysis POC"}


def state_sandbox(space_id: str, *, initial: Any, transitions: Any,
                  nonnegative_keys: Any = ()) -> dict:
    """Deterministic what-if over caller-declared transitions. Not a
    world model: no learned dynamics, no prediction claim."""
    space = require_space(space_id)
    if not isinstance(initial, dict) or not initial:
        raise IntelError("initial state required")
    state = {str(k): finite_number(v, f"initial[{k}]")
             for k, v in initial.items()}
    if not isinstance(transitions, list):
        raise IntelError("transitions must be a list")
    guard = set(nonnegative_keys or ())
    trace = [dict(state)]
    for step in transitions:
        if not isinstance(step, dict) or not isinstance(step.get("deltas"), dict):
            raise IntelError("each transition needs deltas object")
        for key, delta in step["deltas"].items():
            if key not in state:
                raise IntelError(f"unknown state key {key}")
            state[key] += finite_number(delta, f"delta[{key}]")
            if key in guard and state[key] < 0:
                raise IntelError(f"{key} would go negative")
        trace.append(dict(state))
    return {"space_id": space, "kind": "deterministic_sandbox",
            "is_world_model": False, "final": state, "trace": trace}
