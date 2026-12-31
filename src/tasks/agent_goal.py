"""S3-2: agent_goal execution — a goal text becomes real model work.

Single execution path, reused by routines (``agent_goal`` action) and by
the resident pump's default executor binding (``src/ai/pump_binding.py``).
No second orchestration stack is created here:

  goal text
    -> GoalTaskGraph (src/ai/goal_task_graph.py) decomposes it into tasks
    -> the goal is submitted to the existing DispatchQueue
       (src/gateway/a2a.py) so it is visible on the same dispatch surface
    -> TeamOrchestrator (src/ai/orchestration.py) assigns the tasks to
       the named Bot/employee (or the lead) and runs them through the
       injected ``runner`` (production: the gateway chat path, the same
       runner kernel_tools.team_orchestrate uses; tests: a fake)
    -> the queue entry is finished and the orchestrator aggregate
       (status / per-item outcomes / token usage) is returned verbatim.

Honesty rules: an empty goal is a 422-style error, never a fake run;
if decomposition yields no tasks the run fails loudly; a partial or
failed orchestration is reported as such, never as success.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Callable, Dict, List, Optional

from src.common.coded_error import CodedError
from src.common.goal_value import (
    MAX_DESCRIPTION_CHARS, goal_count, goal_flag, goal_id_or_none,
    goal_text_or_none,
)

logger = logging.getLogger(__name__)

#: runner(bot_id, brief, *, idempotency_key) -> str (member's reply text)
RunnerFn = Callable[..., str]


class AgentGoalError(CodedError, RuntimeError):
    """目标派活拒绝（status_code / code / message 三件套）。"""


def default_chat_runner(bot_id: str, brief: str, *, idempotency_key: str) -> str:
    """Production runner: one member Bot answers one brief via the
    gateway chat path (same internal path as team_orchestrate)."""
    from src.gateway.chat import ChatRequest
    from src.gateway.chat import chat as _chat_handler

    resp = _chat_handler(
        ChatRequest(session_id=f"workbench-{bot_id}", message=brief),
        principal=None,
        idempotency_key=idempotency_key,
    )
    if getattr(resp, "status", "") != "completed":
        raise RuntimeError("member did not complete the task")
    return goal_text_or_none(getattr(resp, "reply", None), 100000) or ""


def _members_for(bot_id: str) -> List[Dict[str, Any]]:
    """Member pool for the orchestrator: the named Bot if one is given
    (looked up in the workbench store when it exists there), else the
    lead alone. The lead (jarvis) is always present so select_assignments
    can fall back to it."""
    from src.ai.orchestration import JARVIS_ID

    members: List[Dict[str, Any]] = [
        {"id": JARVIS_ID, "name": "贾维斯", "job": "lead", "hidden": False}
    ]
    bot = goal_id_or_none(bot_id) or ""
    if bot and bot != JARVIS_ID:
        name, job, space_id = bot, "general", ""
        try:
            from src.workbench.store import get_workbench_store

            store = get_workbench_store()
            for chat in store.list_group_chats(None) or []:
                if not isinstance(chat, dict):
                    continue
                member_ids = chat.get("member_bot_ids")
                for member_id in member_ids if isinstance(
                        member_ids, (list, tuple)) else []:
                    row = store.get_bot(None, member_id)
                    if isinstance(row, dict) and goal_id_or_none(
                            row.get("id")) == bot:
                        name = goal_text_or_none(row.get("name"), 256) or bot
                        job = goal_text_or_none(
                            row.get("job") or row.get("role"), 128) or "general"
                        space_id = goal_id_or_none(row.get("space_id")) or ""
        except Exception:  # noqa: BLE001 - lookup is best-effort; name still usable
            logger.debug("agent_goal member lookup failed for %s", bot, exc_info=True)
        members.append({"id": bot, "name": name, "job": job, "hidden": False,
                        "space_id": space_id})
    return members


def execute_agent_goal(
    goal_text: str,
    *,
    bot_id: str = "",
    owner_account_id: str = "",
    runner: Optional[RunnerFn] = None,
    graph: Any = None,
    queue: Any = None,
    submit_to_queue: bool = True,
) -> Dict[str, Any]:
    """Run one agent goal end to end. Returns a dict with:
    status (completed|partial|failed), result_text, goal_id,
    tokens_used, artifacts, and the raw orchestrator aggregate.
    Raises AgentGoalError(422) on an empty goal; execution failures are
    returned with status="failed" (callers record them as failed runs).
    """
    # goal-check: container/oversized goal text refused, never
    # str()-ified into a repr goal; flags only real True.
    judged_goal = goal_text_or_none(goal_text, MAX_DESCRIPTION_CHARS)
    goal = judged_goal.strip() if judged_goal else ""
    if not goal:
        raise AgentGoalError(422, "empty_goal", "agent_goal 的目标描述不能为空")
    run = runner if callable(runner) else default_chat_runner
    submit_to_queue = goal_flag(submit_to_queue)
    bot_id = goal_id_or_none(bot_id) or ""
    owner_account_id = goal_id_or_none(owner_account_id) or ""

    if graph is None:
        from src.ai.goal_task_graph import GoalDefinition, GoalTaskGraph

        graph = GoalTaskGraph(
            goal=GoalDefinition(id=f"goal_{uuid.uuid4().hex[:12]}", description=goal),
            enable_observability=False,
        )
    tasks = graph.decompose_goal()
    if not isinstance(tasks, (list, tuple)) or not tasks:
        return {
            "status": "failed",
            "result_text": f"目标「{goal}」没能拆成子任务，未执行。",
            "goal_id": goal_id_or_none(
                getattr(graph.goal, "id", None)) or "",
            "tokens_used": 0,
            "artifacts": [],
            "aggregate": None,
            "error": "decomposition_empty",
        }
    goal_id = goal_id_or_none(getattr(graph.goal, "id", None)) or ""

    queue_item_id = ""
    if submit_to_queue:
        if queue is None:
            from src.gateway.a2a import DISPATCH_QUEUE

            queue = DISPATCH_QUEUE
        submitted = queue.submit({
            "id": f"agentgoal-{goal_id}",
            "goal_id": goal_id,
            "title": goal[:120],
            "description": goal,
            "bot_id": bot_id,
            "owner_account_id": owner_account_id,
            "source": "agent_goal",
        })
        queue_item_id = (goal_id_or_none(submitted.get("id"))
                         if isinstance(submitted, dict) else None) \
            or f"agentgoal-{goal_id}"
        # Claim only our own entry (start_by_id never steals the pump's
        # FIFO head). If it cannot be claimed (queue overflowed to disk),
        # we still execute and say so in the log — execution is real,
        # only the queue claim is best-effort.
        claimed_ours = False
        try:
            if hasattr(queue, "start_by_id"):
                claimed_ours = queue.start_by_id(queue_item_id) is not None
        except Exception:  # noqa: BLE001 - queue bookkeeping must not fake execution
            logger.warning("agent_goal queue claim failed", exc_info=True)

    try:
        from src.ai.orchestration import TeamOrchestrator

        members = _members_for(bot_id)
        orch_space = next(
            (goal_id_or_none(m.get("space_id")) for m in members
             if isinstance(m, dict) and goal_id_or_none(
                 m.get("space_id"))), "")
        orch = TeamOrchestrator(graph, members, run, space_id=orch_space)
        result = orch.run(goal_id)
    finally:
        if submit_to_queue and queue is not None and claimed_ours:
            try:
                queue.finish(queue_item_id)
            except Exception:  # noqa: BLE001
                pass

    if not isinstance(result, dict):
        result = {}
    usage = result.get("usage_total")
    usage = usage if isinstance(usage, dict) else {}
    tokens = goal_count(usage.get("tokens_in")) + goal_count(
        usage.get("tokens_out"))
    status = result.get("status")
    status = status if status in ("completed", "partial", "failed") \
        else "failed"
    synthesis = goal_text_or_none(result.get("synthesis"), 20000)
    done, failed = goal_count(result.get("completed")), goal_count(
        result.get("failed"))
    if status == "completed":
        text = synthesis or f"目标「{goal}」已完成（{done} 件子任务全部完成）。"
    elif status == "partial":
        text = (
            f"目标「{goal}」部分完成：{done} 件完成、{failed} 件没成。"
            + (f"汇总：{synthesis}" if synthesis else "")
        )
    else:
        text = f"目标「{goal}」没能完成：{done} 件完成、{failed} 件失败。"
        synthesis_error = goal_text_or_none(
            result.get("synthesis_error"), 500)
        if synthesis_error:
            text += f"（汇总也失败：{synthesis_error}）"
    return {
        "status": status,
        "result_text": text,
        "goal_id": goal_id,
        "tokens_used": tokens,
        "artifacts": [f"goal:{goal_id}"] if goal_id else [],
        "aggregate": result,
    }


__all__ = ["AgentGoalError", "default_chat_runner", "execute_agent_goal"]
