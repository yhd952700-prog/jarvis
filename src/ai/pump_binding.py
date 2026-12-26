"""S3-2: gateway default binding for the resident pump (S3-1 leftover 2).

S3-1 shipped ResidentPump with injectable executor/gate hooks but the
gateway default pump was created unbound (executor=None, gate=None):
it stayed resident and observable but never claimed work, and the
probation hard gate (src/ai/probation.py check_dispatch) was never
consulted on the pump path. This module is the binding S3-1's report
scheduled for S3-2, landing together with the agent_goal live source:

  * executor — runs one DispatchQueue goal entry through the single
    existing execution path (src/tasks/agent_goal.execute_agent_goal:
    GoalTaskGraph decomposition + TeamOrchestrator). No second
    orchestration stack.
  * gate — consults probation check_dispatch for the entry's Bot:
    a Bot still on probation does not get pump work without an
    approved dispatch slip, exactly as on the ai_management dispatch
    path. The gate is consulted before every item (the pump calls it
    per claim); a blocked item is deferred by the pump, not executed.

Bot resolution: the queue entry's bot_id / assignee_id / employee name
is looked up in the default EmployeeStore; unknown or legacy Bots have
no probation record and are treated as promoted (the probation
module's own legacy rule), so binding the gate never changes behaviour
for existing Bots.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, Optional
from src.common.bool_value import parse_bool

logger = logging.getLogger(__name__)


def _resolve_employee(bot_key: str) -> Any:
    """Load an Employee by name/id from the default store, else None."""
    if not bot_key:
        return None
    try:
        from src.ai.employee_store import EmployeeStore

        store = EmployeeStore()
        emp = store.load(bot_key)
        if emp is not None:
            return emp
        for candidate in store.load_many(None):
            if str(getattr(candidate, "name", "")) == bot_key or str(
                getattr(candidate, "id", "")
            ) == bot_key:
                return candidate
    except Exception:  # noqa: BLE001 - unresolvable Bot = legacy/promoted path
        logger.debug("pump gate employee lookup failed for %s", bot_key, exc_info=True)
    return None


def _save_employee(employee: Any) -> None:
    # Raises on failure: the gate must fail closed, never fake a pass
    # (a lost slip consumption would allow replay after reload).
    from src.ai.employee_store import EmployeeStore

    EmployeeStore().save(employee)


def build_probation_gate(
    *,
    employee_loader: Optional[Callable[[str], Any]] = None,
    employee_saver: Optional[Callable[[Any], None]] = None,
    check_dispatch_fn: Optional[Callable[..., Dict[str, Any]]] = None,
) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    """Gate callback for ResidentPump: probation check_dispatch per item.

    Returns {"allow": bool, ...}; the pump treats allow=False as
    "defer this item" — the executor is never invoked for it.
    """
    load = employee_loader or _resolve_employee
    save = employee_saver or _save_employee
    if check_dispatch_fn is None:
        from src.ai.probation import check_dispatch as check_dispatch_fn  # noqa: F811

    # One outstanding approval per Bot: check_dispatch submits a fresh
    # approval on every unapproved call, and the pump consults the gate
    # on every claim attempt — without this cache a probation Bot would
    # flood the approval flow with duplicate slips for the same wait.
    pending_by_bot: Dict[str, str] = {}

    def _pending_status(approval_id: str) -> str:
        try:
            from src.ai.probation import get_default_gate

            return str(get_default_gate().workflow.status(approval_id) or "")
        except Exception:  # noqa: BLE001
            return ""

    def gate(item: Dict[str, Any]) -> Dict[str, Any]:
        bot_key = str(
            item.get("bot_id") or item.get("assignee_id")
            or item.get("employee_name") or item.get("bot") or ""
        ).strip()
        if not bot_key:
            return {"allow": True, "reason": "no_bot_named"}
        employee = load(bot_key)
        if employee is None:
            # No employee record: probation's legacy rule (no record =
            # promoted) — check_dispatch on an empty record says the same.
            verdict = check_dispatch_fn(None, bot_key)
            return {"allow": parse_bool(verdict.get("allowed")), "reason": verdict.get("reason", "")}
        record = getattr(employee, "probation", None)
        approval_id = str(item.get("probation_approval_id") or "") or None
        if approval_id is None and bot_key in pending_by_bot:
            cached = pending_by_bot[bot_key]
            status = _pending_status(cached)
            if status == "pending":
                return {
                    "allow": False,
                    "reason": "probation_requires_approval",
                    "approval_id": cached,
                }
            if status == "approved":
                approval_id = cached  # consume the slip via check_dispatch
            del pending_by_bot[bot_key]
        verdict = check_dispatch_fn(record, bot_key, approval_id=approval_id)
        if verdict.get("approval_id"):
            pending_by_bot[bot_key] = str(verdict["approval_id"])
        if verdict.get("mutated"):
            # check_dispatch may have submitted an approval or consumed
            # a slip on the record copy; write it back onto the employee.
            # Persist failure fails closed: proceeding as allowed would
            # lose the consumption on reload and allow slip replay.
            try:
                employee.probation = record
                save(employee)
            except Exception:  # noqa: BLE001
                logger.warning(
                    "pump gate probation persist failed", exc_info=True)
                return {
                    "allow": False,
                    "reason": "probation_persist_failed",
                    "approval_id": verdict.get("approval_id"),
                }
        return {
            "allow": parse_bool(verdict.get("allowed")),
            "reason": verdict.get("reason", ""),
            "approval_id": verdict.get("approval_id"),
        }

    return gate


def build_orchestrator_executor(
    *,
    runner: Optional[Callable[..., str]] = None,
) -> Callable[[Dict[str, Any], str], Dict[str, Any]]:
    """Executor callback for ResidentPump: run one queue goal entry via
    execute_agent_goal (GoalTaskGraph + TeamOrchestrator). The entry was
    already claimed by the pump, so it is not re-submitted to the queue.
    """

    def executor(item: Dict[str, Any], route: str) -> Dict[str, Any]:
        from src.tasks.agent_goal import execute_agent_goal

        goal_text = str(
            item.get("description") or item.get("title")
            or item.get("goal") or ""
        ).strip()
        bot_id = str(item.get("bot_id") or item.get("assignee_id") or "")
        # 在途登记：泵执行段不可取消，急停期间触发时显示
        # 「停止请求中」直到本段结束（新条目已被 governance gate 延后）。
        from src.ai.governance_control import track_inflight

        with track_inflight(
            "resident_pump",
            str(item.get("goal_id") or item.get("id") or ""),
            cancellable=False,
        ):
            out = execute_agent_goal(
                goal_text,
                bot_id=bot_id,
                owner_account_id=str(item.get("owner_account_id") or ""),
                runner=runner,
                submit_to_queue=False,
            )
        status = out.get("status")
        usage_total = (out.get("aggregate") or {}).get("usage_total") or {}
        return {
            "status": "completed" if status == "completed" else "failed",
            "output": out.get("result_text", ""),
            "error": None if status == "completed" else out.get("result_text", ""),
            "route": route,
            "goal_id": out.get("goal_id"),
            "usage": {
                "total_tokens": int(out.get("tokens_used") or 0),
                "tokens_in": int(usage_total.get("tokens_in") or 0),
                "tokens_out": int(usage_total.get("tokens_out") or 0),
                "calls": int(usage_total.get("calls") or 0),
            },
        }

    return executor


def build_governance_gate(
    inner_gate: Callable[[Dict[str, Any]], Dict[str, Any]],
    *,
    control: Any = None,
) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    """S3-4 GOV: wrap a pump gate with the formal pause / emergency-stop
    check. The governance verdict is consulted BEFORE the inner gate on
    every item: paused or emergency-stopped work is deferred by the
    pump, never executed, and never self-resumes -- only an explicit
    Owner resume/clear changes the persisted control state."""

    def gate(item: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if control is not None:
                verdict = control.check_execution(
                    bot_key=str(item.get("bot_id") or item.get("assignee_id") or ""),
                    task_id=str(item.get("goal_id") or item.get("id") or ""),
                )
                blocked = None if verdict.get("allowed") else verdict
            else:
                from src.ai.governance_control import execution_blocked

                blocked = execution_blocked(
                    bot_key=str(item.get("bot_id") or item.get("assignee_id") or ""),
                    task_id=str(item.get("goal_id") or item.get("id") or ""),
                )
        except Exception:  # noqa: BLE001 - governance check must not break the pump
            blocked = None
        if blocked is not None:
            return {
                "allow": False,
                "reason": f"governance_{blocked.get('blocked_by') or 'paused'}",
                "governance": blocked,
            }
        return inner_gate(item)

    return gate


def bind_gateway_pump(pump: Any, *, runner: Optional[Callable[..., str]] = None) -> Any:
    """Bind executor + probation gate onto a ResidentPump in place."""
    pump.executor = build_orchestrator_executor(runner=runner)
    pump.gate = build_governance_gate(build_probation_gate())
    return pump


__all__ = [
    "bind_gateway_pump",
    "build_governance_gate",
    "build_orchestrator_executor",
    "build_probation_gate",
]
