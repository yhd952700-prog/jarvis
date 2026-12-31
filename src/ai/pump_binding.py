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

import itertools
import unicodedata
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
    shadow_key_present,
    slip_or_none,
)

logger = logging.getLogger(__name__)


def _employee_matches(employee: Any, bot_key: str) -> bool:
    """Stored-field identity only (b): candidate property hooks
    never run, and the stable ``employee_id`` matches -- the scan
    used to check ``name``/``id`` only, so a queue item naming a
    probation Bot by its stable id resolved to nobody and read
    as legacy/promoted past the probation gate."""
    try:
        fields = vars(employee)
    except TypeError:
        return False
    if type(fields) is not dict:
        return False
    # Stored shadow spelling (fullwidth/homoglyph name) is the
    # same employee: it resolved to nobody and read legacy/
    # promoted past the probation gate (bind-check).  NFKC
    # canonical first, principal shadow-fold judgement second.
    from src.common.principal_names import shadow_fold_text
    for key in ("name", "employee_id", "id"):
        value = fields.get(key)
        if type(value) is not str or len(value) > 320:
            continue
        if unicodedata.normalize(
                "NFKC", unicodedata.normalize("NFC", value)
        ).strip() == bot_key:
            return True
        if shadow_fold_text(value).strip() == \
                shadow_fold_text(bot_key).strip():
            return True
    return False


def _resolve_employee(bot_key: str) -> Any:
    """Load an Employee by name/id from the default store, else None."""
    if judged_id_or_none(bot_key) is None:
        return None
    from src.ai.employee_store import EmployeeStore

    store = EmployeeStore()
    emp = store.load(bot_key)
    if emp is not None:
        if _employee_matches(emp, bot_key):
            return emp
        # A record stored under this key naming somebody else is
        # a tampered row, not absence: raise so the gate defers
        # instead of reading legacy/promoted (b).
        raise ValueError("employee record identity mismatch")
    # Bounded wide scan (e): 10000 garbage stock rows ahead of
    # the real record hid a probation Bot, which then read
    # legacy/promoted past the gate; load_many already
    # materialises the roster, so matching wider is bounded.
    for candidate in itertools.islice(store.load_many(None), 100000):
        if _employee_matches(candidate, bot_key):
            return candidate
    return None


def _save_employee(employee: Any) -> None:
    # Raises on failure: the gate must fail closed, never fake a pass
    # (a lost slip consumption would allow replay after reload).
    from src.ai.employee_store import EmployeeStore

    EmployeeStore().save(employee)


def _judged_callable(value: Any, name: str) -> Any:
    if value is None:
        return value
    try:
        ok = callable(value)
    except Exception:  # noqa: BLE001 - hook text never rides (b)
        ok = False
    if not ok:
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
            logger.warning("pump gate probation check failed")
            return None
        return gate_verdict_or_none(verdict)

    def gate(item: Dict[str, Any]) -> Dict[str, Any]:
        state, bot_key = bot_key_state(item)
        if state == "unnamed":
            return {"allow": True, "reason": "no_bot_named",
                    "approval_id": None}
        if state != "named" or bot_key is None:
            return {"allow": False, "reason": "invalid_bot_identity",
                    "approval_id": None}
        try:
            employee = load(bot_key)
        except Exception:  # noqa: BLE001 - loader failure != no record
            logger.warning("pump gate employee load failed")
            return {"allow": False, "reason": "probation_unavailable",
                    "approval_id": None}
        if employee is None:
            # No employee record: probation's legacy rule (no record =
            # promoted) — check_dispatch on an empty record says the same.
            verdict = _consult(None, bot_key, None)
            if verdict is None:
                return {"allow": False,
                        "reason": "probation_unavailable",
                        "approval_id": None}
            return {"allow": verdict["allow"], "reason": verdict["reason"],
                    "approval_id": verdict["approval_id"]}
        try:
            record = employee.probation
        except Exception:  # noqa: BLE001 - broken record fails closed
            logger.warning("pump gate probation record unreadable")
            return {"allow": False, "reason": "probation_unavailable",
                    "approval_id": None}
        judged_item = exact_dict_or_none(item) or {}
        if shadow_key_present(
                judged_item,
                ("probation_approval_id", "approval_id")):
            # Shadow slip key was ignored and a fresh slip-less
            # consult ran (d).
            return {"allow": False, "reason": "invalid_approval_id",
                    "approval_id": None}
        raw_slip = judged_item.get("probation_approval_id")
        raw_alias = judged_item.get("approval_id")
        approval_id = slip_or_none(raw_slip)
        alias_id = slip_or_none(raw_alias)
        if approval_id is not None and alias_id is not None \
                and approval_id != alias_id:
            return {"allow": False, "reason": "invalid_approval_id",
                    "approval_id": None}
        if approval_id is None and (raw_slip is None or (
                type(raw_slip) is str and not raw_slip.strip())):
            # Alias is a fallback face only; a present-but-garbage
            # primary slip is never masked by it (c/d).
            raw_slip, approval_id = raw_alias, alias_id
        if raw_slip is not None and not (
                type(raw_slip) is str and not raw_slip.strip()) \
                and approval_id is None:
            # Present-but-garbage slip was silently masked by the
            # pending cache / a fresh consult (c).
            return {"allow": False, "reason": "invalid_approval_id",
                    "approval_id": None}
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
            return {"allow": False, "reason": "probation_unavailable",
                    "approval_id": approval_id}
        if verdict["approval_id"] and not verdict["allow"]:
            # An allowed verdict's slip is consumed; caching it
            # replayed it into a later consult (c).
            if bot_key not in pending_by_bot and \
                    len(pending_by_bot) >= MAX_PENDING_BOTS:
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
                logger.warning("pump gate probation persist failed")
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
        try:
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
        except Exception as exc:  # noqa: BLE001
            # Exception text (secret included) never rides the
            # outcome/ledger; a judged failed outcome reroutes
            # exactly as a raised failure did (b).
            logger.warning("pump executor failed: %s",
                           type(exc).__name__)
            return executor_out_or_none(
                {"status": "failed",
                 "result_text": "executor failed",
                 "goal_id": judged["goal_id"]}, route)
        judged_out = executor_out_or_none(out, route)
        # Attribution is the judged item identity; an outcome
        # naming another goal misfiled ledger/inflight (c).
        judged_out["goal_id"] = judged["goal_id"] or None
        return judged_out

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
    if control is not None:
        try:
            check_execution = getattr(control, "check_execution", None)
            ok = callable(check_execution)
        except Exception:  # noqa: BLE001 - descriptor hook (b)
            ok = False
        if not ok:
            raise TypeError("control must provide check_execution")

    def gate(item: Dict[str, Any]) -> Dict[str, Any]:
        judged_item = exact_dict_or_none(item)
        if judged_item is None:
            return {"allow": False, "reason": "invalid_item",
                    "approval_id": None}
        state, bot_key = bot_key_state(judged_item)
        if state == "invalid":
            # Garbage identity passed to the inner gate, which
            # could allow it as unnamed (c).
            return {"allow": False, "reason": "invalid_bot_identity",
                    "approval_id": None}
        if shadow_key_present(judged_item, ("goal_id", "id")):
            # Shadow goal_id read task-less, bypassing the
            # per-task pause face (d).
            return {"allow": False, "reason": "invalid_item",
                    "approval_id": None}
        raw_task = judged_item.get("goal_id")
        if raw_task is None or (type(raw_task) is str
                                and not raw_task.strip()):
            raw_task = judged_item.get("id")
        task_id = judged_id_or_none(raw_task) or ""
        if raw_task is not None and not (
                type(raw_task) is str and not raw_task.strip()) \
                and not task_id:
            # Garbage goal_id fell back to id, masking identity (c).
            return {"allow": False, "reason": "invalid_item",
                    "approval_id": None}
        if control is not None:
            try:
                verdict = control.check_execution(
                    bot_key=bot_key or "", task_id=task_id)
            except Exception:  # noqa: BLE001 - estop gate fails closed
                logger.warning("pump governance check failed")
                verdict = None
            blocked = governance_block_or_none(verdict)
        else:
            from src.ai.governance_control import execution_blocked

            # execution_blocked is the documented fail-soft hot-path
            # face (None = allowed/unreadable); a returned verdict is
            # still judged -- garbage never reads as allowed.
            try:
                raw = execution_blocked(bot_key=bot_key or "",
                                        task_id=task_id)
            except Exception:  # noqa: BLE001
                # The estop face raising must defer, never crash
                # the pump loop or read as allowed (b).
                logger.warning("pump governance check failed")
                raw = {"allowed": False, "blocked_by": "unavailable"}
            blocked = None if raw is None \
                else governance_block_or_none(raw)
        if blocked is not None:
            return {
                "allow": False,
                "reason": f"governance_{blocked['blocked_by']}",
                "approval_id": None,
                "governance": blocked,
            }
        try:
            inner_verdict = gate_verdict_or_none(
                inner(dict(judged_item)))
        except Exception:  # noqa: BLE001 - inner failure defers
            logger.warning("pump inner gate failed")
            inner_verdict = None
        if inner_verdict is None:
            return {"allow": False, "reason": "gate_unavailable",
                    "approval_id": None}
        return {"allow": inner_verdict["allow"],
                "reason": inner_verdict["reason"],
                "approval_id": inner_verdict["approval_id"]}

    return gate


def bind_gateway_pump(pump: Any, *, runner: Optional[Callable[..., str]] = None) -> Any:
    """Bind executor + probation gate onto a ResidentPump in place."""
    if pump is None or isinstance(pump, dict):
        raise TypeError("pump must be a ResidentPump-like object")
    try:
        fields = vars(pump)
    except TypeError:
        fields = None
    if type(fields) is not dict or "executor" not in fields \
            or "gate" not in fields:
        # Stored fields only: a property hook naming executor/gate
        # exploded with its own text at bind time (b).
        raise TypeError("pump must be a ResidentPump-like object")
    for klass in type(pump).__mro__:
        for name in ("executor", "gate"):
            if name in vars(klass) and isinstance(
                    vars(klass)[name], property):
                raise TypeError(
                    "pump must be a ResidentPump-like object")
    executor = build_orchestrator_executor(runner=runner)
    gate = build_governance_gate(build_probation_gate())
    old_executor, old_gate = fields["executor"], fields["gate"]
    try:
        pump.executor = executor
        pump.gate = gate
    except Exception:  # noqa: BLE001 - never half-bound (b)
        try:
            fields["executor"] = old_executor
            fields["gate"] = old_gate
        except Exception:  # noqa: BLE001
            pass
        raise TypeError(
            "pump must be a ResidentPump-like object") from None
    return pump


__all__ = [
    "bind_gateway_pump",
    "build_governance_gate",
    "build_orchestrator_executor",
    "build_probation_gate",
]
