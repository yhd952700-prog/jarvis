"""LangGraph 持久 checkpoint 实测接入（2026-12-17 分片4，flag 默认关）。

背景：docs/langgraph-decision-20261217.md 晋升门第 1 条——持久
checkpoint + 杀进程重启续跑实测。本模块是该门的隔离实测载体：
真实 LangGraph 图 + langgraph-checkpoint-sqlite 的 SqliteSaver 落
隔离 SQLite 库，interrupt 审批等待跨进程重启恢复。**不**成为权威、
不接生产路径、不改 ENGINE_AUTHORITY；身份/Space/权限/审批/审计仍归
现有 workflow/engine，graph state 只是派生影子（同 shadow 纪律）。

开启：JARVIS_LANGGRAPH_CHECKPOINT_ENABLED=1（默认关；关时零
langgraph import、零行为变化，回滚=unset）。依赖走可选 extra
[langgraph-checkpoint]（langgraph-checkpoint-sqlite==3.2.0，MIT），
不进运行期依赖；未安装时抛 CheckpointUnavailableError，绝不静默
降级到 MemorySaver 冒充持久化。

实测钉死的两个上游坑（2026-12-17 子进程真跑，见
docs/langgraph-checkpoint-20261217.md）：
1. SqliteSaver.setup() 每次进程首操作执行 PRAGMA journal_mode=WAL，
   与本仓 no-mmap 章程冲突（WAL 的 -shm mmap + 配额耗尽 = SIGBUS，
   见 src/common/sqlite_no_mmap.py）。JarvisSqliteSaver 在 setup 后
   立即 apply_no_mmap 切回 DELETE 并 synchronous=FULL，切不回即抛。
2. LangGraph invoke 默认 durability="async"：节点执行中进程被杀时，
   已完成节点的 checkpoint 可能尚未落盘，重启后从更早的节点重跑
   （实测 a 已完成仍重跑 a）。本模块全部 invoke 强制
   durability="sync"；崩溃节点本身仍是 at-least-once（重进入），
   节点副作用必须幂等/以 run_id 去重，gate 节点 interrupt 前
   副作用同理（resume 时 gate 整体重执行）。
"""
from __future__ import annotations

import os
import sqlite3
from typing import Any, Callable, Dict, List, Optional

from src.ai.langgraph_shadow import reference_transitions

FLAG_ENV = "JARVIS_LANGGRAPH_CHECKPOINT_ENABLED"
_TRUE = {"1", "true", "yes", "on"}


class CheckpointDisabledError(RuntimeError):
    """flag 关闭时调用持久 checkpoint 入口。"""


class CheckpointUnavailableError(RuntimeError):
    """langgraph-checkpoint-sqlite 未安装（可选 extra 未装）。"""


def checkpoint_enabled() -> bool:
    return os.environ.get(FLAG_ENV, "").strip().lower() in _TRUE


def _require_enabled() -> None:
    if not checkpoint_enabled():
        raise CheckpointDisabledError(f"{FLAG_ENV} 未开启（默认关）")


def thread_id(space_id: str, run_id: str) -> str:
    """Space 前缀 thread_id。两者都不得含 ':'——否则
    (space='a:b', run='c') 与 (space='a', run='b:c') 撞同一 thread，
    跨 Space 可读可 resume。saver 本身无鉴权，SpaceContext 校验
    必须在这一层做（调用方身份归 JARVIS 治理壳）。"""
    if not space_id or not run_id:
        raise ValueError("space_id 与 run_id 必填（SpaceContext 纪律）")
    if ":" in space_id or ":" in run_id:
        raise ValueError("space_id/run_id 不得含 ':'（thread_id 歧义）")
    return f"{space_id}:{run_id}"


def open_saver(db_path: str):
    """打开 WAL 硬化后的 SqliteSaver（隔离库路径由调用方给）。"""
    _require_enabled()
    try:
        from langgraph.checkpoint.sqlite import SqliteSaver
    except ImportError as exc:
        raise CheckpointUnavailableError(
            "langgraph-checkpoint-sqlite 未安装：pip install '.[langgraph-checkpoint]'"
        ) from exc
    from src.common.sqlite_no_mmap import apply_no_mmap

    class JarvisSqliteSaver(SqliteSaver):
        def setup(self) -> None:
            super().setup()  # 上游在此把库切成 WAL
            # 立即切回 DELETE（no-mmap 章程）；切不回 apply_no_mmap 抛
            # RuntimeError，绝不静默留在 WAL。checkpoint 须扛进程崩溃，
            # synchronous 提到 FULL（apply_no_mmap 默认 NORMAL）。
            apply_no_mmap(self.conn, synchronous="FULL")

    conn = sqlite3.connect(db_path, check_same_thread=False)
    return JarvisSqliteSaver(conn)


def _build_graph(saver, space_id: str, run_id: str,
                 on_step: Optional[Callable[[str], None]] = None):
    """与 shadow 同构的审批图：prepare→gate(interrupt)→execute/rejected。"""
    from typing import TypedDict

    from langgraph.graph import END, START, StateGraph
    from langgraph.types import interrupt

    class CkptState(TypedDict):
        steps: List[str]
        decision: str

    def note(step: str) -> None:
        if on_step is not None:
            on_step(step)

    def prepare(state: CkptState) -> Dict[str, Any]:
        note("prepare")
        return {"steps": state["steps"] + ["prepare"]}

    def gate(state: CkptState) -> Dict[str, Any]:
        # gate 在 resume 时整体重执行：interrupt 前只许无副作用记录，
        # 审批建单等副作用放前置节点并以 run_id 去重。
        note("gate-enter")
        value = interrupt({"ask": "approve?", "space_id": space_id, "run_id": run_id})
        note(f"gate-resumed:{value}")
        return {"decision": value, "steps": state["steps"] + [f"gate:{value}"]}

    def execute(state: CkptState) -> Dict[str, Any]:
        note("execute")
        return {"steps": state["steps"] + ["execute"]}

    def rejected(state: CkptState) -> Dict[str, Any]:
        note("rejected")
        return {"steps": state["steps"] + ["rejected"]}

    graph = StateGraph(CkptState)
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
    return graph.compile(checkpointer=saver)


def _config(space_id: str, run_id: str) -> Dict[str, Any]:
    return {"configurable": {"thread_id": thread_id(space_id, run_id)}}


def start_persistent_scenario(db_path: str, *, space_id: str, run_id: str,
                              on_step: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    """启动图并停在审批 interrupt；checkpoint 已 sync 落盘，进程可退出。"""
    _require_enabled()
    config = _config(space_id, run_id)
    saver = open_saver(db_path)
    try:
        app = _build_graph(saver, space_id, run_id, on_step)
        paused = app.invoke({"steps": [], "decision": ""}, config, durability="sync")
        interrupts = paused.get("__interrupt__") or []
        return {
            "paused_steps": paused.get("steps", []),
            "interrupt_payload": interrupts[0].value if interrupts else None,
            "next_nodes_at_pause": list(app.get_state(config).next),
            "authority": "shadow-only",
        }
    finally:
        saver.conn.close()


def resume_persistent_scenario(db_path: str, *, space_id: str, run_id: str,
                               decision: str,
                               on_step: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    """新进程/新 saver 实例从 checkpoint 恢复并续跑到终态。

    thread 无 checkpoint（错 Space/错 run）直接抛 ValueError——
    不许凭空 resume 出一个执行。已完成 thread 重复 resume 为
    no-op（实测上游语义），final_steps 不变、不重复执行。
    """
    _require_enabled()
    expected = reference_transitions(decision)  # 先校验 decision
    config = _config(space_id, run_id)
    saver = open_saver(db_path)
    try:
        app = _build_graph(saver, space_id, run_id, on_step)
        before = app.get_state(config)
        if not before.values and not before.next:
            raise ValueError(
                f"thread {config['configurable']['thread_id']!r} 无 checkpoint，拒绝 resume"
            )
        from langgraph.types import Command

        resumed = app.invoke(Command(resume=decision), config, durability="sync")
        return {
            "before_next": list(before.next),
            "before_steps": before.values.get("steps", []),
            "final_steps": resumed.get("steps", []),
            "decision": resumed.get("decision", ""),
            "checkpoint_history_len": len(list(app.get_state_history(config))),
            "matches_reference": resumed.get("steps", []) == expected,
            "authority": "shadow-only",
        }
    finally:
        saver.conn.close()
