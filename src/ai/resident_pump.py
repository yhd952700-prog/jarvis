"""S3-1: async resident pump + Bot self-loop + three-stop state machine.

Semantics (spec section 5, first four items only):
  * The pump lives in the desktop gateway process; when the process stops
    the pump stops. That boundary is stated in ``status()`` as
    ``resident_scope`` -- it is never disguised as a server daemon.
  * Bot self-loop: DispatchQueue claim -> execute (injected executor,
    the existing orchestration/runtime path at the call site) ->
    self-check -> TaskLedger.sync_goal accounting + budget
    record_goal_usage settlement -> claim next item, until a stop
    condition fires. No parallel ledger, no parallel budget.
  * Three stops:
      1. all tracked goals terminal -> stopped(goal_complete)
      2. require_employee_budget raises BudgetExceeded before execution,
         or the Bot monthly token cap is reached ->
         stopped(budget_exceeded), accounted in the ledger
      3. a sovereign (human-approval) matter -> suspended via the
         existing decision_approval flow; approved resumes, rejected
         disposes of that item per approval semantics and continues.
  * Failure rule: the same route failing twice must switch route
    (execution path / tool / model tier, recorded in the ledger run
    detail via the sync_goal error/detail payload and in ``tried``);
    only when the switched route also fails is the item reported,
    through the injected notify surface, with the full tried list.
  * Gate hooks: (a) before each item, try
    ``src.ai.resource_steward.pressure()``; a missing steward module
    (ImportError) means level=normal and never raises. strained pauses
    heavy work, busy stretches intervals / light work only.
    (b) an injectable ``gate`` callback, default allow; the pump does
    not implement probation logic itself.

Reuse, not reinvention: DispatchQueue (gateway/a2a), TaskLedger
(gateway/task_ledger), budget (ai/budget), decision approvals
(gateway/decision_approval). Runtime scope binding (Space/agent/actor) is the Hermes-ported
core in runtime_scope.py; this pump binds it around every item
execution and enforces its approval floor.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import time
from typing import Any, Callable, Dict, List, Optional

from src.common.background_blocking import (
    BackgroundBlockingBusy, run_background_blocking)
from src.common.duration_value import clamped_duration
from src.common.timeout_value import timeout_seconds_or_default
from src.common.bool_value import parse_bool
from src.common.pressure_value import (
    judged_heavy, judged_pressure_level, judged_pressure_result)

logger = logging.getLogger(__name__)

TERMINAL_LEDGER = frozenset({"completed", "failed", "cancelled"})
#: Route sequence: same route twice, then switch route twice.
ROUTE_SEQUENCE = ("primary", "primary", "alternate_path", "alternate_model")


class SovereignRequired(Exception):
    """Executor raises this when an item needs a human decision."""

    def __init__(self, reason: str = "", title: str = "") -> None:
        super().__init__(reason or "sovereign matter")
        self.reason = reason
        self.title = title


def steward_pressure() -> Dict[str, Any]:
    """Resource-steward hook: missing module means normal, never raises."""
    try:
        from src.ai import resource_steward

        fn = getattr(resource_steward, "pressure", None)
        if fn is None:
            return {"level": "normal"}
        if not callable(fn):
            # pressure-check-c: a present-but-tampered steward
            # read normal and heavy work ran under strain.
            return {"level": "strained"}
        # Canonical result only: shadow strained folds, garbage
        # fails closed, extra/secret keys never ride.
        return judged_pressure_result(fn())
    except ImportError:
        return {"level": "normal"}
    except Exception:  # noqa: BLE001 - steward must never break the pump
        logger.warning("resource_steward.pressure failed; failing closed as strained", exc_info=True)
        return {"level": "strained"}


class ResidentPump:
    """One Bot's resident self-loop."""

    def __init__(
        self,
        bot_id: str = "default",
        *,
        queue: Any = None,
        ledger: Any = None,
        executor: Optional[Callable[..., Any]] = None,
        employee_name: Optional[str] = None,
        bot_monthly_token_cap: Optional[int] = None,
        gate: Optional[Callable[[Dict[str, Any]], Any]] = None,
        notify: Optional[Callable[[str, Dict[str, Any]], Any]] = None,
        steward_fn: Optional[Callable[[], Dict[str, Any]]] = None,
        budget_check: Optional[Callable[[str], Any]] = None,
        budget_record: Optional[Callable[[str, Dict[str, Any]], Any]] = None,
        approval_create: Optional[Callable[[Dict[str, Any]], str]] = None,
        approval_status: Optional[Callable[[str], Optional[str]]] = None,
        poll_interval: float = 0.5,
        approval_poll_interval: float = 0.2,
        owner_account_id: str = "",
        space_id: str = "",
    ) -> None:
        self.bot_id = str(bot_id)
        if queue is None:
            from src.gateway.a2a import DISPATCH_QUEUE

            queue = DISPATCH_QUEUE
        self.queue = queue
        self.ledger = ledger
        self.executor = executor
        self.employee_name = employee_name or self.bot_id
        self.bot_monthly_token_cap = bot_monthly_token_cap
        self.gate = gate
        self.notify_fn = notify
        self.steward_fn = steward_fn or steward_pressure
        self._budget_check = budget_check
        self._budget_record = budget_record
        self._approval_create = approval_create
        self._approval_status = approval_status
        # 0/negative/nan poll = busy loop (duration-sweep).
        self.poll_interval = clamped_duration(
            poll_interval, default=0.5, low=0.05, high=3600.0)
        self.approval_poll_interval = clamped_duration(
            approval_poll_interval, default=0.2, low=0.05, high=3600.0)
        self.owner_account_id = owner_account_id
        #: Space this pump serves; empty = global_legacy bucket. An item
        #: naming a different Space is refused, never executed cross-Space.
        self.space_id = str(space_id or "").strip()

        self.state = "idle"  # idle|running|suspended|stopped
        self.stop_reason: Optional[str] = None
        self.notifications: List[Dict[str, Any]] = []
        self.tried_reports: List[Dict[str, Any]] = []
        self._wake = asyncio.Event()
        self._task: Optional[asyncio.Task] = None
        self._tracked: Dict[str, str] = {}  # goal_id -> internal status
        self._deferred: List[Dict[str, Any]] = []
        self._monthly_tokens = 0
        self._current_item: Optional[Dict[str, Any]] = None
        self._approval_id: Optional[str] = None
        self._started_at: Optional[float] = None
        self._stopped_at: Optional[float] = None
        self._last_error = ""

    # -- wake / submit ---------------------------------------------------
    def notify_work(self) -> None:
        self._wake.set()

    def submit(self, item: Dict[str, Any]) -> Dict[str, Any]:
        result = self.queue.submit(dict(item))
        gid = str(item.get("goal_id") or item.get("id") or result.get("id") or "")
        if gid:
            self._tracked.setdefault(gid, "pending")
        self.notify_work()
        return result

    # -- lifecycle ---------------------------------------------------------
    async def start(self) -> asyncio.Task:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self.run())
        return self._task

    async def stop(self) -> None:
        caller_cancelled = False
        # stop-check: tampered _task/state must not crash shutdown.
        if not isinstance(getattr(self, "_task", None), asyncio.Task):
            self._task = None
        if self._task is not None and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                # Inner task cancelled by us: normal. Caller cancelled
                # stop() itself: must propagate, not be swallowed.
                current = asyncio.current_task()
                caller_cancelled = bool(current and current.cancelling())
        if self.state != "stopped":
            self.state = "idle"
        if caller_cancelled:
            raise asyncio.CancelledError

    async def wait_stopped(self, timeout: float = 10.0) -> Dict[str, Any]:
        if self._task is not None:
            try:
                await asyncio.wait_for(asyncio.shield(self._task),
                                       timeout=timeout_seconds_or_default(timeout, 10.0, high=3600.0))
            except asyncio.TimeoutError:
                pass
            except asyncio.CancelledError:
                current = asyncio.current_task()
                if current is not None and current.cancelling():
                    raise
                # Pump task itself was cancelled: report status.
        return self.status()

    # -- status (read-only surface for S3-4) -------------------------------
    def _takeover_block(self) -> Optional[Dict[str, Any]]:
        """接管阻断覆盖 resident dispatch：被接管/暂停时不执行新活。"""
        from .takeover_gate import dispatch_block

        return dispatch_block(self.bot_id, self.employee_name)

    def status(self) -> Dict[str, Any]:
        block = self._takeover_block()
        return {
            "bot_id": self.bot_id,
            "dispatch_blocked": block is not None,
            "dispatch_block": block,
            "state": self.state,
            "stop_reason": self.stop_reason,
            "resident": self._task is not None and not self._task.done(),
            "resident_scope": (
                "gateway_process_only: pump stops when the gateway "
                "process stops (shutdown boundary, by design)"
            ),
            "executor_bound": self.executor is not None,
            "gate_bound": self.gate is not None,
            "current_item_id": (self._current_item or {}).get("id"),
            "approval_id": self._approval_id,
            "tracked_goals": dict(self._tracked),
            "monthly_tokens_used": self._monthly_tokens,
            "bot_monthly_token_cap": self.bot_monthly_token_cap,
            "deferred": len(self._deferred),
            "last_error": self._last_error,
            "started_at": self._started_at,
            "stopped_at": self._stopped_at,
            "queue": self.queue.status() if hasattr(self.queue, "status") else {},
        }

    # -- accounting ---------------------------------------------------------
    def _sync_ledger(self, item: Dict[str, Any], state: str, error: Any = None,
                     detail: Optional[Dict[str, Any]] = None) -> None:
        if self.ledger is None:
            return
        gid = str(item.get("goal_id") or item.get("id") or "")
        if not gid:
            return
        entry = {
            "goal_id": gid,
            "natural_language": str(item.get("title") or gid),
            "description": str(item.get("description") or ""),
            "state": state,
            "owner_account_id": self.owner_account_id,
            "error": None if error is None else str(error),
            "technical_detail": None if detail is None else __import__("json").dumps(detail, ensure_ascii=False, default=str),
            "tasks": item.get("tasks") or [],
            "priority": item.get("priority"),
            "assignee_id": self.bot_id,
            "assignee_name": self.employee_name,
        }
        try:
            self.ledger.sync_goal(entry, default_owner=self.owner_account_id)
        except Exception:  # noqa: BLE001 - ledger failure must not fake success
            logger.warning("resident pump ledger sync failed goal=%s", gid, exc_info=True)
            self._last_error = "ledger_sync_failed"

    def _check_budget(self) -> None:
        """Raises BudgetExceeded (real or duck-typed) when over limit."""
        if self._budget_check is not None:
            self._budget_check(self.employee_name)
        else:
            from src.ai.budget import require_employee_budget

            require_employee_budget(self.employee_name)
        if (
            self.bot_monthly_token_cap is not None
            and self._monthly_tokens >= int(self.bot_monthly_token_cap)
        ):
            from src.ai.budget import BudgetExceeded

            view = {"employee": self.employee_name, "bot_monthly_token_cap": self.bot_monthly_token_cap,
                    "monthly_tokens_used": self._monthly_tokens}
            raise BudgetExceeded(
                self.employee_name,
                [{"kind": "bot_monthly_tokens", "limit": int(self.bot_monthly_token_cap),
                  "used": self._monthly_tokens,
                  "message": "Bot monthly token cap reached"}],
                view,
            )

    def _record_usage(self, usage: Optional[Dict[str, Any]]) -> None:
        snap = dict(usage or {})
        tokens = int(snap.get("total_tokens") or 0)
        if not tokens:
            tokens = int(snap.get("tokens_in") or 0) + int(snap.get("tokens_out") or 0)
        self._monthly_tokens += max(0, tokens)
        try:
            if self._budget_record is not None:
                self._budget_record(self.employee_name, snap)
            else:
                from src.ai.budget import record_goal_usage

                record_goal_usage(self.employee_name, snap)
        except Exception:  # noqa: BLE001
            logger.warning("resident pump budget settle failed", exc_info=True)

    def _notify(self, kind: str, payload: Dict[str, Any]) -> None:
        record = {"kind": kind, "payload": payload, "at": time.time()}
        self.notifications.append(record)
        if kind == "stuck":
            self.tried_reports.append(payload)
        if self.notify_fn is not None:
            try:
                self.notify_fn(kind, payload)
            except Exception:  # noqa: BLE001
                logger.warning("resident pump notify failed", exc_info=True)

    # -- approvals (existing flow) -------------------------------------------
    def _create_approval(self, item: Dict[str, Any], reason: str) -> str:
        if self._approval_create is not None:
            return str(self._approval_create(item))
        from src.gateway.decision_approval import create_decision_approval

        out = create_decision_approval(
            title=str(item.get("title") or item.get("id") or "resident pump item"),
            operation="resident_pump.sovereign",
            reason=reason or "sovereign matter requires the owner",
            submitted_by=self.bot_id,
            owner_account_id=self.owner_account_id or self.bot_id,
            extra_inputs={"item_id": str(item.get("id") or ""), "bot_id": self.bot_id},
        )
        return str(out["approval_id"])

    def _poll_approval(self, approval_id: str) -> Optional[str]:
        if self._approval_status is not None:
            return self._approval_status(approval_id)
        from src.gateway.decision_approval import decision_status

        row = decision_status(approval_id)
        if not row:
            return None
        return str(row.get("status") or "") or None

    # -- gate / steward --------------------------------------------------------
    async def _gate_allows(self, item: Dict[str, Any]) -> bool:
        if self.gate is None:
            return True
        out = self.gate(item)
        if inspect.isawaitable(out):
            out = await out
        if isinstance(out, dict):
            return parse_bool(out.get("allow", True))
        return parse_bool(out)

    def _pressure_level(self) -> str:
        # pressure-check-c: shadow strained spellings, a raising
        # or non-callable steward and evil dict/str hooks all
        # read normal (heavy work full-speed under strain);
        # judged level, garbage fails closed strained.
        try:
            if not callable(self.steward_fn):
                return "strained"
            out = self.steward_fn()
            if type(out) is not dict:
                return "strained"
            return judged_pressure_level(out.get("level"))
        except Exception:  # noqa: BLE001
            return "strained"

    # -- execution with reroute -------------------------------------------------
    async def _execute(self, item: Dict[str, Any], route: str) -> Dict[str, Any]:
        if self.executor is None:
            raise RuntimeError("no executor bound")
        from .runtime_scope import bind_space_scope

        item_space = str(item.get("space_id") or "").strip()
        if item_space and self.space_id and item_space != self.space_id:
            raise RuntimeError(
                f"cross-Space item refused: pump serves {self.space_id!r}, "
                f"item belongs to {item_space!r}")
        with bind_space_scope(item_space or self.space_id,
                              agent_id=self.bot_id,
                              actor_id=self.owner_account_id or None,
                              system_reason="resident pump item"):
            out = self.executor(item, route)
            if inspect.isawaitable(out):
                out = await out
        if isinstance(out, dict):
            return out
        return {"status": "completed", "output": out}

    async def _run_item(self, item: Dict[str, Any]) -> str:
        """Returns final item status: completed|failed|cancelled|deferred."""
        # 接管阻断：被接管/暂停期间 defer 不执行（不失败不取消），
        # 释放接管后由主循环从 deferred 队列恢复派工。
        if self._takeover_block() is not None:
            if all(existing is not item for existing in self._deferred):
                self._deferred.append(item)
            return "deferred"
        gid = str(item.get("goal_id") or item.get("id") or "")
        # Budget gate BEFORE execution (stop condition 2).
        try:
            self._check_budget()
        except Exception as exc:  # BudgetExceeded duck-typed by name too
            if exc.__class__.__name__ != "BudgetExceeded":
                raise
            self._sync_ledger(item, "failed", error=exc,
                              detail={"stop_reason": "budget_exceeded"})
            if gid:
                self._tracked[gid] = "failed"
            self._stop("budget_exceeded")
            return "failed"
        self._sync_ledger(item, "executing")
        if gid:
            self._tracked[gid] = "running"
        # Approval floor (Hermes runtime_self_protection): deleting the
        # interpreter/venv this runtime runs from is never approvable.
        from .runtime_scope import approval_floor_block

        floor = approval_floor_block(str(item.get("command") or ""))
        if floor:
            self._sync_ledger(item, "failed", error=f"approval floor: {floor}",
                              detail={"stop_reason": "approval_floor"})
            if gid:
                self._tracked[gid] = "failed"
            return "failed"
        tried: List[Dict[str, Any]] = []
        for attempt, route in enumerate(ROUTE_SEQUENCE, start=1):
            try:
                if item.get("sovereign") or item.get("requires_approval"):
                    raise SovereignRequired(str(item.get("sovereign_reason") or "sovereign matter"))
                result = await self._execute(item, route)
                if result.get("sovereign") or result.get("requires_approval"):
                    raise SovereignRequired(str(result.get("reason") or "sovereign matter"))
                # Self-check: a result must claim completion explicitly or
                # carry output; an empty/failed result is a failure.
                status = str(result.get("status") or "")
                if status == "failed":
                    raise RuntimeError(str(result.get("error") or "executor reported failed"))
                if status not in ("completed", "ok", "done", "") and "output" not in result:
                    raise RuntimeError(f"self-check failed: unexpected result status {status!r}")
                self._record_usage(result.get("usage") if isinstance(result.get("usage"), dict) else {"calls": 1})
                self._sync_ledger(item, "completed", detail={"route": route, "attempt": attempt, "tried": tried})
                if gid:
                    self._tracked[gid] = "completed"
                return "completed"
            except SovereignRequired as sov:
                outcome = await self._await_approval(item, sov)
                if outcome == "approved":
                    # Re-run once on the primary route after approval.
                    try:
                        result = await self._execute({**item, "sovereign": False,
                                                      "requires_approval": False}, route)
                        self._record_usage(result.get("usage") if isinstance(result.get("usage"), dict) else {"calls": 1})
                        self._sync_ledger(item, "completed", detail={"approved": True, "tried": tried})
                        if gid:
                            self._tracked[gid] = "completed"
                        return "completed"
                    except Exception as exc:  # noqa: BLE001
                        tried.append({"route": route, "attempt": attempt, "error": str(exc)})
                        continue
                # rejected: dispose per approval semantics, do not retry.
                self._sync_ledger(item, "cancelled", error="approval rejected",
                                  detail={"approval": "rejected", "tried": tried})
                if gid:
                    self._tracked[gid] = "cancelled"
                return "cancelled"
            except Exception as exc:  # noqa: BLE001 - failure -> reroute rule
                tried.append({"route": route, "attempt": attempt, "error": str(exc)})
                continue
        # All routes failed: report with the full tried list.
        self._last_error = tried[-1]["error"] if tried else "unknown failure"
        self._sync_ledger(item, "failed", error=self._last_error,
                          detail={"tried": tried, "rerouted": len({t['route'] for t in tried}) > 1})
        if gid:
            self._tracked[gid] = "failed"
        self._notify("stuck", {"bot_id": self.bot_id, "item_id": item.get("id"),
                               "goal_id": gid or None, "tried": tried})
        return "failed"

    async def _await_approval(self, item: Dict[str, Any], sov: SovereignRequired) -> str:
        self.state = "suspended"
        self._sync_ledger(item, "reviewing", detail={"suspended": "sovereign"})
        try:
            self._approval_id = self._create_approval(item, sov.reason)
        except Exception:  # noqa: BLE001 - no approval backend: stay suspended briefly then treat as rejected-safe
            logger.warning("approval creation failed", exc_info=True)
            self._approval_id = None
            self.state = "running"
            return "rejected"
        while True:
            status = self._poll_approval(self._approval_id)
            if status in ("approved", "rejected"):
                self.state = "running"
                self._approval_id = None
                return status
            await asyncio.sleep(self.approval_poll_interval)

    def _stop(self, reason: str) -> None:
        self.state = "stopped"
        self.stop_reason = reason
        self._stopped_at = time.time()

    def _all_goals_terminal(self) -> bool:
        if not self._tracked:
            return False
        return all(v in TERMINAL_LEDGER for v in self._tracked.values())

    # -- main loop ---------------------------------------------------------------
    async def run(self) -> Dict[str, Any]:
        self.state = "running"
        self._started_at = time.time()
        try:
            while True:
                if self._all_goals_terminal() and not self._deferred:
                    q = self.queue.status() if hasattr(self.queue, "status") else {}
                    if not q.get("queued") and not q.get("running"):
                        self._stop("goal_complete")
                        break
                if self.executor is None:
                    # Resident but unbound: stay alive and observable, but
                    # never claim work we cannot honestly execute.
                    await self._wait_interval()
                    continue
                if self._takeover_block() is not None:
                    # 接管阻断：不领新活、不跑 deferred，释放后自动恢复。
                    await self._wait_interval(multiplier=2.0)
                    continue
                # Deferred heavy items first when pressure eases.
                item: Optional[Dict[str, Any]] = None
                # Off-loop: steward pressure reaches the dual-engine
                # supervisor, whose bounded call spawns a thread and
                # Thread.start() waits unbounded for it to run. On
                # the event-loop thread that froze the whole gateway
                # on Windows (run 50939345402 L06: watchdog stack
                # resident_pump.run -> steward_pressure ->
                # supervisor._call_client_bounded -> Thread.start,
                # loop stalled 137s+, every request HTTP 0).
                try:
                    level = await run_background_blocking(
                        self._pressure_level)
                except BackgroundBlockingBusy:
                    # Pool full of hung background work: fail closed
                    # strained (pause heavy work, retry next interval)
                    # instead of queueing another pressure thread.
                    level = "strained"
                if self._deferred and level != "strained":
                    # deferred 恢复同样按调度序（有效优先级含
                    # aging、同档 FIFO），不按 defer 先后硬排。
                    from src.common.task_priority import priority_sort_key

                    def _deferred_key(it: Dict[str, Any]) -> tuple:
                        epoch = it.get("_submitted_epoch")
                        if epoch is None:
                            epoch = it.get("created_at_epoch")
                        try:
                            epoch = float(epoch) if epoch is not None else None
                        except (TypeError, ValueError):
                            epoch = None
                        return priority_sort_key(
                            it.get("priority"), epoch,
                            str(it.get("id") or ""))

                    item = min(self._deferred, key=_deferred_key)
                    self._deferred.remove(item)
                    claimed = False
                else:
                    if level == "strained":
                        # Pause heavy work: do not claim new work while strained.
                        await self._wait_interval(multiplier=4.0)
                        continue
                    item = self.queue.start_next() if hasattr(self.queue, "start_next") else None
                    claimed = item is not None
                if item is None:
                    if self._all_goals_terminal():
                        self._stop("goal_complete")
                        break
                    await self._wait_interval(multiplier=2.0 if level == "busy" else 1.0)
                    continue
                self._current_item = item
                try:
                    if not await self._gate_allows(item):
                        # Gate closed: defer without consuming the item.
                        self._deferred.append(item)
                        await self._wait_interval(multiplier=2.0)
                        continue
                    if level == "busy" and judged_heavy(item.get("heavy")):
                        self._deferred.append(item)
                        await self._wait_interval(multiplier=2.0)
                        continue
                    await self._run_item(item)
                finally:
                    if claimed and hasattr(self.queue, "finish"):
                        try:
                            self.queue.finish(str(item.get("id")))
                        except Exception:  # noqa: BLE001
                            pass
                    self._current_item = None
                if self.state == "stopped":
                    break
        except asyncio.CancelledError:
            if self.state != "stopped":
                self.state = "idle"
            raise
        return self.status()

    async def _wait_interval(self, multiplier: float = 1.0) -> None:
        self._wake.clear()
        try:
            await asyncio.wait_for(self._wake.wait(), timeout=self.poll_interval * multiplier)
        except asyncio.TimeoutError:
            pass


# -- registry / aggregate read-only surface --------------------------------------
PUMPS: Dict[str, ResidentPump] = {}


def register_pump(pump: ResidentPump) -> ResidentPump:
    PUMPS[pump.bot_id] = pump
    return pump


def get_pump_status() -> Dict[str, Any]:
    pumps = {bid: p.status() for bid, p in PUMPS.items()}
    return {
        "resident": any(p["resident"] for p in pumps.values()),
        "resident_scope": (
            "gateway_process_only: pumps stop when the gateway process "
            "stops (shutdown boundary, by design)"
        ),
        "pumps": pumps,
        "counts": {
            "running": sum(1 for p in pumps.values() if p["state"] == "running"),
            "suspended": sum(1 for p in pumps.values() if p["state"] == "suspended"),
            "stopped": sum(1 for p in pumps.values() if p["state"] == "stopped"),
        },
    }


__all__ = [
    "PUMPS",
    "ROUTE_SEQUENCE",
    "ResidentPump",
    "SovereignRequired",
    "get_pump_status",
    "register_pump",
    "steward_pressure",
]
