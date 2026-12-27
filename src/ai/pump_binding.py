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

Shapes are judged by ``src.common.binding_value`` (binding-check):
queue items and verdicts are caller/stock shapes -- a container
bot_id used to become its repr as the lookup key, probation
``allowed=1/"yes"`` and governance ``allowed="false"`` read as
allow, and garbage items/verdicts/outcomes crashed the gate.  Every
face fails closed: only a true ``True`` allows, garbage defers.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, Optional

from src.common.binding_value import (
    MAX_PENDING_BOTS,
    bot_key_state,
    exact_dict_or_none,
    executor_item_or_none,
    executor_out_or_none,
    gate_verdict_or_none,
    governance_block_or_none,
    judged_id_or_none,
    slip_or_none,
)

logger = logging.getLogger(__name__)


def _resolve_employee(bot_key: str) -> Any:
    """Load an Employee by name/id from the default store, else None."""
    if judged_id_or_none(bot_key) is None:
        return None
    try:
        from src.ai.employee_store import EmployeeStore

        store = EmployeeStore()
        emp = store.load(bot_key)
        if emp is not None:
            return emp
        for candidate in list(store.load_many(None))[:10000]:
            # Exact text identity only: an object whose __str__
            # returns the bot key is not that Bot.
            name = getattr(candidate, "name", None)
            ident = getattr(candidate, "id", None)
            if (type(name) is str and name == bot_key) or (
                    type(ident) is str and ident == bot_key):
                return candidate
    except Exception:  # noqa: BLE001 - unresolvable Bot = legacy/promoted path
        logger.debug("pump gate employee lookup failed", exc_info=True)
    return None


def _save_employee(employee: Any) -> None:
    # Raises on failure: the gate must fail closed, never fake a pass
    # (a lost slip consumption would allow replay after reload).
    from src.ai.employee_store import EmployeeStore

    EmployeeStore().save(employee)


def _judged_callable(value: Any, name: str) -> Any:
    if value is not None and not callable(value):
        raise TypeError(f"{name} must be callable")
    return value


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
    load = _judged_callable(employee_loader, "employee_loader") \
        or _resolve_employee
    save = _judged_callable(employee_saver, "employee_saver") \
        or _save_employee
    check = _judged_callable(check_dispatch_fn, "check_dispatch_fn")
    if check is None:
        from src.ai.probation import check_dispatch as check  # noqa: F811

    # One outstanding approval per Bot: check_dispatch submits a fresh
    # approval on every unapproved call, and the pump consults the gate
    # on every claim attempt — without this cache a probation Bot would
    # flood the approval flow with duplicate slips for the same wait.
    pending_by_bot: Dict[str, str] = {}

    def _pending_status(approval_id: str) -> str:
        try:
            from src.ai.probation import get_default_gate

            status = get_default_gate().workflow.status(approval_id)
            return status if type(status) is str else ""
        except Exception:  # noqa: BLE001
            return ""

    def _consult(record: Any, bot_key: str,
                 approval_id: Optional[str]) -> Optional[Dict[str, Any]]:
        try:
            verdict = check(record, bot_key, approval_id=approval_id)
        except Exception:  # noqa: BLE001 - defer, never crash/allow
            logger.warning("pump gate probation check failed",
                           exc_info=True)
            return None
        return gate_verdict_or_none(verdict)

    def gate(item: Dict[str, Any]) -> Dict[str, Any]:
        state, bot_key = bot_key_state(item)
        if state == "unnamed":
            return {"allow": True, "reason": "no_bot_named"}
        if state != "named" or bot_key is None:
            return {"allow": False, "reason": "invalid_bot_identity"}
        try:
            employee = load(bot_key)
        except Exception:  # noqa: BLE001 - loader failure != no record
            logger.warning("pump gate employee load failed",
                           exc_info=True)
            return {"allow": False, "reason": "probation_unavailable"}
        if employee is None:
            # No employee record: probation's legacy rule (no record =
            # promoted) — check_dispatch on an empty record says the same.
            verdict = _consult(None, bot_key, None)
            if verdict is None:
                return {"allow": False,
                        "reason": "probation_unavailable"}
            return {"allow": verdict["allow"], "reason": verdict["reason"],
                    "approval_id": verdict["approval_id"]}
        try:
            record = employee.probation
        except Exception:  # noqa: BLE001 - broken record fails closed
            logger.warning("pump gate probation record unreadable",
                           exc_info=True)
            return {"allow": False, "reason": "probation_unavailable"}
        judged_item = exact_dict_or_none(item) or {}
        approval_id = slip_or_none(
            judged_item.get("probation_approval_id"))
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
        verdict = _consult(record, bot_key, approval_id)
        if verdict is None:
            return {"allow": False, "reason": "probation_unavailable"}
        if verdict["approval_id"]:
            if len(pending_by_bot) >= MAX_PENDING_BOTS:
                pending_by_bot.pop(next(iter(pending_by_bot)), None)
            pending_by_bot[bot_key] = verdict["approval_id"]
        if verdict["mutated"]:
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
                    "approval_id": verdict["approval_id"],
                }
        return {
            "allow": verdict["allow"],
            "reason": verdict["reason"],
            "approval_id": verdict["approval_id"],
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
    judged_runner = _judged_callable(runner, "runner")

    def executor(item: Dict[str, Any], route: str) -> Dict[str, Any]:
        judged = executor_item_or_none(item)
        if judged is None:
            return executor_out_or_none(None, route)
        from src.tasks.agent_goal import execute_agent_goal

        # 在途登记：泵执行段不可取消，急停期间触发时显示
        # 「停止请求中」直到本段结束（新条目已被 governance gate 延后）。
        from src.ai.governance_control import track_inflight

        with track_inflight(
            "resident_pump",
            judged["goal_id"],
            cancellable=False,
        ):
            out = execute_agent_goal(
                judged["goal_text"],
                bot_id=judged["bot_id"],
                owner_account_id=judged["owner_account_id"],
                runner=judged_runner,
                submit_to_queue=False,
            )
        return executor_out_or_none(out, route)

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
    inner = _judged_callable(inner_gate, "inner_gate")
    if inner is None:
        raise TypeError("inner_gate must be callable")
    if control is not None and not callable(
            getattr(control, "check_execution", None)):
        raise TypeError("control must provide check_execution")

    def gate(item: Dict[str, Any]) -> Dict[str, Any]:
        judged_item = exact_dict_or_none(item)
        if judged_item is None:
            return {"allow": False, "reason": "invalid_item"}
        state, bot_key = bot_key_state(judged_item)
        task_id = judged_id_or_none(
            judged_item.get("goal_id")) or judged_id_or_none(
                judged_item.get("id")) or ""
        if control is not None:
            try:
                verdict = control.check_execution(
                    bot_key=bot_key or "", task_id=task_id)
            except Exception:  # noqa: BLE001 - estop gate fails closed
                logger.warning("pump governance check failed",
                               exc_info=True)
                verdict = None
            blocked = governance_block_or_none(verdict)
        else:
            from src.ai.governance_control import execution_blocked

            # execution_blocked is the documented fail-soft hot-path
            # face (None = allowed/unreadable); a returned verdict is
            # still judged -- garbage never reads as allowed.
            raw = execution_blocked(bot_key=bot_key or "",
                                    task_id=task_id)
            blocked = None if raw is None \
                else governance_block_or_none(raw)
        if blocked is not None:
            return {
                "allow": False,
                "reason": f"governance_{blocked['blocked_by']}",
                "governance": blocked,
            }
        try:
            inner_verdict = gate_verdict_or_none(inner(item))
        except Exception:  # noqa: BLE001 - inner failure defers
            logger.warning("pump inner gate failed", exc_info=True)
            inner_verdict = None
        if inner_verdict is None:
            return {"allow": False, "reason": "gate_unavailable"}
        return {"allow": inner_verdict["allow"],
                "reason": inner_verdict["reason"],
                "approval_id": inner_verdict["approval_id"]}

    return gate


def bind_gateway_pump(pump: Any, *, runner: Optional[Callable[..., str]] = None) -> Any:
    """Bind executor + probation gate onto a ResidentPump in place."""
    if pump is None or type(pump) is dict or not hasattr(pump, "executor") \
            or not hasattr(pump, "gate"):
        raise TypeError("pump must be a ResidentPump-like object")
    pump.executor = build_orchestrator_executor(runner=runner)
    pump.gate = build_governance_gate(build_probation_gate())
    return pump


__all__ = [
    "bind_gateway_pump",
    "build_governance_gate",
    "build_orchestrator_executor",
    "build_probation_gate",
]
