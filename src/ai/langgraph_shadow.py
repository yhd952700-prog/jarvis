"""LangGraph shadow pilot（2026-12-17 分片2 决策落地，flag 默认关）。

决策见 docs/langgraph-decision-20261217.md：分阶段采用子集——只把
LangGraph 1.x 的 checkpoint/interrupt 语义放进 shadow 对比，**不**成为
权威、不接生产路径、不改 ENGINE_AUTHORITY。JARVIS 治理壳保留：
身份/Space/权限/审批/审计仍归现有 workflow/engine 与 permission_center，
graph state 只是派生影子，禁止双写权威。

开启：JARVIS_LANGGRAPH_SHADOW_ENABLED=1（默认关；关时本模块零
langgraph import、零行为变化，回滚=unset）。
"""
from __future__ import annotations

import os
from typing import Any, Dict, List

FLAG_ENV = "JARVIS_LANGGRAPH_SHADOW_ENABLED"
_TRUE = {"1", "true", "yes", "on"}


class ShadowDisabledError(RuntimeError):
    """flag 关闭时调用 shadow 入口。"""


def shadow_enabled() -> bool:
    return os.environ.get(FLAG_ENV, "").strip().lower() in _TRUE


def reference_transitions(decision: str) -> List[str]:
    """现行 workflow 审批语义的参照转移表（prepare→gate→execute/rejected）。

    对应 src/workflow/engine.py：节点执行→waiting_approval 真停→
    decide(approved) 从出边继续 / decide(rejected) 终止。
    """
    if decision == "approved":
        return ["prepare", "gate:approved", "execute"]
    if decision == "rejected":
        return ["prepare", "gate:rejected", "rejected"]
    raise ValueError(f"decision 必须是 approved/rejected，收到 {decision!r}")


def run_shadow_scenario(decision: str, *, space_id: str, run_id: str) -> Dict[str, Any]:
    """真实执行 LangGraph 图：interrupt 暂停→Command(resume) 恢复。

    thread_id 带 Space 前缀（SpaceContext 纪律：无 space 不跑）。
    checkpointer 用 MemorySaver——持久化（checkpoint-sqlite）是晋升门
    的前置，未过门前不引入新依赖、不落第二套状态库。
    """
    if not shadow_enabled():
        raise ShadowDisabledError(f"{FLAG_ENV} 未开启（默认关）")
    if not space_id or not run_id:
        raise ValueError("space_id 与 run_id 必填（SpaceContext 纪律）")
    expected = reference_transitions(decision)  # 先校验 decision

    from typing import TypedDict

    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command, interrupt

    class ShadowState(TypedDict):
        steps: List[str]
        decision: str

    def prepare(state: ShadowState) -> Dict[str, Any]:
        return {"steps": state["steps"] + ["prepare"]}

    def gate(state: ShadowState) -> Dict[str, Any]:
        # 注意：interrupt 节点在 resume 时整体重执行，interrupt 之前的
        # 副作用会重复——真实接入时 gate 节点必须无副作用/幂等，
        # 审批建单等副作用放 interrupt 之前的前置节点并以 run_id 去重。
        value = interrupt({"ask": "approve?", "space_id": space_id, "run_id": run_id})
        return {"decision": value, "steps": state["steps"] + [f"gate:{value}"]}

    def execute(state: ShadowState) -> Dict[str, Any]:
        return {"steps": state["steps"] + ["execute"]}

    def rejected(state: ShadowState) -> Dict[str, Any]:
        return {"steps": state["steps"] + ["rejected"]}

    graph = StateGraph(ShadowState)
    graph.add_node("prepare", prepare)
    graph.add_node("gate", gate)
    graph.add_node("execute", execute)
    graph.add_node("rejected", rejected)
    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "gate")
    graph.add_conditional_edges(
        "gate", lambda s: "execute" if s["decision"] == "approved" else "rejected"
    )
    graph.add_edge("execute", END)
    graph.add_edge("rejected", END)
    app = graph.compile(checkpointer=MemorySaver())

    config = {"configurable": {"thread_id": f"{space_id}:{run_id}"}}
    paused = app.invoke({"steps": [], "decision": ""}, config)
    interrupts = paused.get("__interrupt__") or []
    next_nodes = list(app.get_state(config).next)
    resumed = app.invoke(Command(resume=decision), config)
    history_len = len(list(app.get_state_history(config)))
    return {
        "paused_steps": paused.get("steps", []),
        "interrupt_payload": interrupts[0].value if interrupts else None,
        "next_nodes_at_pause": next_nodes,
        "final_steps": resumed.get("steps", []),
        "decision": resumed.get("decision", ""),
        "checkpoint_history_len": history_len,
        "matches_reference": resumed.get("steps", []) == expected,
        "authority": "shadow-only",  # 永不冒充 SSOT
    }
