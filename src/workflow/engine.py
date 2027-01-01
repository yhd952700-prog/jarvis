"""工作流运行引擎：把定义里的节点真正落到现有执行层。

三条底线
========
1. **不另造 Agent 执行引擎。** ``task`` / ``agent`` 节点只是调
   ``AIStateManager.create_and_execute_goal`` / ``assign_task``，``notify``
   只是往现有事件总线发事件。引擎自己不理解"任务怎么做"，只理解"什么时候做、
   做完没有、失败了要不要重试"。
2. **审批是流程的一部分，不是状态备注。** 审批节点会把运行置为
   ``waiting_approval`` 并真的停下来；通过后从该节点的出边继续，拒绝/超时
   则终止运行并写审计。没有"只改状态不动流程"的分支。
3. **不伪造成功。** 目标失败、超时、并行未汇聚，一律落到 ``failed``，
   错误原因原样进步骤记录和运行实例。

并发模型
========
每次运行由一个守护线程推进；节点内不阻塞 HTTP 请求。并行节点用线程池
真并发执行各分支，全部返回后在 ``join`` 处继续。同一运行用可重入锁串行化，
避免"审批通过"和"超时扫描"同时推进会话。
"""

from __future__ import annotations

import contextlib
import contextvars
import logging
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout, as_completed
from typing import Any, Callable, Dict, List, Optional, Tuple

from .definition import (
    APPROVAL_NODE_TYPES,
    evaluate_condition,
    node_by_id,
    outgoing_edges,
    resolve_field,
    start_node_id,
)
from .durable import (
    DurableSpaceError,
    DurableUnavailableError,
    cancel_durable_segment,
    ensure_durable_launched,
    is_enabled as durable_is_enabled,
    is_valid_id as durable_is_valid_id,
    recovery_status as durable_recovery_status,
    run_durable_segment,
)
from src.common.deadline_value import wait_seconds_or_default, wall_deadline
from src.common.timeout_value import (
    MAX_TIMEOUT_SECONDS, timeout_seconds_or_none)
from src.common.render_value import render_scalar, render_template
from src.common.workflow_value import (
    workflow_attribution,
    workflow_bool_or_none,
    workflow_goal_outcome,
    workflow_goal_result,
    workflow_receipt,
    workflow_retry_policy,
    workflow_space_or_none,
    workflow_id_or_none,
    workflow_label_or_none,
    workflow_max_steps_or_none,
    workflow_now_or_none,
    workflow_segment_or_none,
    workflow_text_or_none,
    workflow_timeout_or_none,
    workflow_version_or_none,
)

from .store import (
    StoreError,
    TERMINAL_RUN_STATUSES,
    WorkflowStore,
    get_workflow_store,
)

logger = logging.getLogger(__name__)


def _retry_policy(retry: Any) -> Tuple[int, int]:
    return workflow_retry_policy(retry)


def _node_config(node: Dict[str, Any]) -> Dict[str, Any]:
    config = node.get("config") if type(node) is dict else None
    return config if type(config) is dict else {}


def _branch_timeout_seconds(node: Any) -> float:
    """Parallel-branch wall bound (timeout-check-c).

    Unset (no config value, no env) keeps the shipped 0 =
    branch nodes' own timeouts decide. A present-but-garbage
    value (inf/nan/huge/bool/shadow digits, non-dict config)
    read unbounded or crashed; it now reads the day ceiling,
    never no bound.
    """
    config = node.get("config") if type(node) is dict else None
    if config is not None and type(config) is not dict:
        return MAX_TIMEOUT_SECONDS
    raw = config.get("timeout_seconds") if type(config) is dict else None
    if raw is None or (type(raw) is str and raw == "") \
            or (type(raw) in (int, float) and raw == 0):
        raw = os.environ.get(
            "JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS")
        if raw is None or raw == "":
            return 0.0
    judged = timeout_seconds_or_none(raw)
    return judged if judged is not None else MAX_TIMEOUT_SECONDS


def _config_text(config: Dict[str, Any], key: str) -> str:
    value = config.get(key) if type(config) is dict else None
    return value if type(value) is str else ""


def _bridge_result(result: Any) -> Dict[str, Any]:
    if type(result) is not dict:
        raise NodeFailure(
            "执行层返回了无效结果", code="bridge_invalid_result",
            retryable=False)
    return result


TERMINAL_GOAL_STATES = frozenset(
    {"completed", "failed", "cancelled", "interrupted", "error", "stopped"}
)
FAILED_GOAL_STATES = frozenset({"failed", "error", "interrupted"})

_TEMPLATE_PATTERN = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")


class NodeFailure(Exception):
    """节点执行失败（触发重试或终止运行）。"""

    def __init__(self, message: str, *, code: str = "node_failed", retryable: bool = True):
        super().__init__(message)
        self.message = message
        self.code = code
        self.retryable = retryable


class RunCancelled(Exception):
    """运行被人或超时终止。"""


class _AwaitApproval(Exception):
    def __init__(self, approval_id: str, step_id: str, node_id: str) -> None:
        super().__init__(f"waiting approval {approval_id}")
        self.approval_id = approval_id
        self.step_id = step_id
        self.node_id = node_id


# ── 执行层桥接 ───────────────────────────────────────────────


class ExecutionBridge:
    """引擎与执行层之间的唯一缝。测试可注入假实现，生产用 Gateway 实现。"""

    def submit_task(
        self,
        *,
        instruction: str,
        scope: str,
        project_id: str,
        owner_account_id: str,
        employee_name: str,
    ) -> Dict[str, Any]:  # pragma: no cover - 接口声明
        raise NotImplementedError

    def run_agent(
        self,
        *,
        instruction: str,
        scope: str,
        project_id: str,
        owner_account_id: str,
        employee_name: str,
        timeout_seconds: int,
        should_stop: Optional[Callable[[], bool]] = None,
    ) -> Dict[str, Any]:  # pragma: no cover - 接口声明
        raise NotImplementedError

    def notify(
        self,
        *,
        message: str,
        level: str,
        run_id: str,
        definition_name: str,
        node_name: str,
    ) -> Dict[str, Any]:  # pragma: no cover - 接口声明
        raise NotImplementedError


class GatewayExecutionBridge(ExecutionBridge):
    """复用 ``AIStateManager`` 的默认实现（延迟导入，避免拖慢网关启动）。"""

    def _manager(self):
        # ``AIStateManager`` 定义在 ``src/gateway/ai_management.py``（``src/ai/`` 下
        # 没有 ``state_manager`` 模块）。放在函数里延迟导入：网关启动时不必为此
        # 先拉起 ai_management 的整棵依赖，也避免 gateway ↔ workflow 的导入环。
        from src.gateway.ai_management import AIStateManager

        return AIStateManager()

    def submit_task(
        self,
        *,
        instruction: str,
        scope: str,
        project_id: str,
        owner_account_id: str,
        employee_name: str,
    ) -> Dict[str, Any]:
        manager = self._manager()
        result = manager.create_and_execute_goal(
            natural_language=instruction,
            scope=scope or "L1",
            background=True,
            project_id=project_id or None,
            pinned_agent=employee_name or None,
            owner_account_id=owner_account_id or "",
        )
        judged = workflow_goal_result(result)
        if judged is None:
            raise NodeFailure("执行层没有返回目标 id", code="execution_contract")
        return judged

    def run_agent(
        self,
        *,
        instruction: str,
        scope: str,
        project_id: str,
        owner_account_id: str,
        employee_name: str,
        timeout_seconds: int,
        should_stop: Optional[Callable[[], bool]] = None,
    ) -> Dict[str, Any]:
        manager = self._manager()
        result = manager.create_and_execute_goal(
            natural_language=instruction,
            scope=scope or "L1",
            background=True,
            project_id=project_id or None,
            pinned_agent=employee_name or None,
            owner_account_id=owner_account_id or "",
        )
        judged = workflow_goal_result(result)
        if judged is None:
            raise NodeFailure("执行层没有返回目标 id", code="execution_contract")
        goal_id = judged["goal_id"]
        judged_timeout = wait_seconds_or_default(timeout_seconds, 60.0, low=1.0)
        deadline = wall_deadline(judged_timeout, 60.0, low=1.0)
        last: Dict[str, Any] = result if type(result) is dict else {}
        while True:
            if should_stop is not None and should_stop():
                raise RunCancelled("运行已取消")
            outcome = workflow_goal_outcome(last, goal_id)
            state = outcome["state"] if outcome else ""
            if state in TERMINAL_GOAL_STATES:
                break
            if time.time() >= deadline:
                raise NodeFailure(
                    f"Agent 执行超过 {judged_timeout:g} 秒未结束（目标 {goal_id} 仍在运行）",
                    code="execution_timeout",
                )
            time.sleep(0.5)
            try:
                last = manager.get_goal(goal_id)
            except NodeFailure:
                raise
            except Exception:  # noqa: BLE001 - 读不到就按失败处理，不猜
                raise NodeFailure(
                    "读取目标状态失败", code="execution_read_failed")
            if type(last) is not dict:
                raise NodeFailure(
                    "执行层返回了无效结果", code="execution_contract")
        outcome = workflow_goal_outcome(last, goal_id)
        state = outcome["state"] if outcome else ""
        if state != "completed":
            raise NodeFailure(
                f"目标最终状态为 {state or 'unknown'}",
                code="execution_failed" if state in FAILED_GOAL_STATES else "execution_not_completed",
            )
        return outcome

    def notify(
        self,
        *,
        message: str,
        level: str,
        run_id: str,
        definition_name: str,
        node_name: str,
    ) -> Dict[str, Any]:
        _publish_event(
            "workflow.notification",
            {
                "message": message,
                "level": level,
                "run_id": run_id,
                "definition": definition_name,
                "node": node_name,
            },
            correlation_id=run_id,
        )
        return {"delivered": ["event"], "message": message}


# ── 审计 / 事件（失败绝不影响业务） ──────────────────────────


# ── Fail-closed audit for approval decisions (Phase 1 item 2 / #27-3) ──
# Two SQLite databases (workflow store vs audit store) admit no single
# atomic transaction, so the order is AUDIT FIRST (write-ahead), then the
# state commit. A decision is never marked complete — and never returned as
# approved — until its audit row has landed.
_AUDIT_DECIDE_ACTION = "workflow.approval.decided"
_AUDIT_WRITE_MAX_ATTEMPTS = 3
_AUDIT_WRITE_BACKOFF_BASE_SEC = 0.1
# sqlite primary codes that are transient at the engine layer. The audit
# store already retries these internally (8 attempts); the engine-level
# retry covers failures that escape the store (fresh-connection faults,
# store-construction faults). IOERR / FULL / CORRUPT are NOT retried here:
# the store quarantines on IOERR/CORRUPT and raises a clear error on FULL —
# blind retry would deepen corruption or spin on a full disk.
_TRANSIENT_SQLITE_CODES = frozenset({5, 6})  # SQLITE_BUSY, SQLITE_LOCKED


def _is_transient_audit_error(exc: BaseException) -> bool:
    """True only for transient SQLite lock contention. Anything else —
    disk I/O error, disk full, corruption, fencing — fails immediately so
    the caller can reject the decision instead of looping on a dead disk."""
    import sqlite3

    if isinstance(exc, sqlite3.OperationalError):
        code = getattr(exc, "sqlite_errorcode", None)
        if code is not None:
            return (code & 0xFF) in _TRANSIENT_SQLITE_CODES
        msg = str(exc).lower()
        return "locked" in msg or "busy" in msg
    return False


def _audit_receipt(event: Any) -> Dict[str, Any]:
    return workflow_receipt(event)


def _find_decided_audit_event(
    approval_id: str, decision: str, correlation_id: str
) -> Optional[Dict[str, Any]]:
    """A decided event already on the chain for this approval + decision.

    Write-ahead residue: a previous attempt landed the audit row but the
    process died before the state commit (kill -9 window). Reusing it keeps
    the retry from writing a duplicate decided event; the receipt is the
    original row's and stays verifiable. A decision mismatch is NOT reused
    (the residue belongs to a different decision) — the caller writes a
    fresh event and reconciliation flags the pair.
    """
    try:
        from src.kernels.audit import audit_query

        for event in audit_query(correlation_id=correlation_id, limit=500):
            details = event.get("details") or {}
            if (
                details.get("action") == _AUDIT_DECIDE_ACTION
                and details.get("approval_id") == approval_id
                and details.get("decision") == decision
            ):
                return event
    except Exception:  # noqa: BLE001 - a failed lookup must not block the write
        logger.warning(
            "decided-event dedupe lookup failed for %s", approval_id, exc_info=True
        )
    return None


def _audit(
    action: str,
    *,
    principal_id: str,
    outcome: str,
    details: dict[str, Any],
    correlation_id: str,
) -> dict[str, Any]:
    """Write a workflow audit event; return whether it landed.

    Fail-closed (Phase 1 item 2 / #27-3). The 2026-12-02 loss was a
    warning-only swallow here: ``log_event`` raised ``disk I/O error``,
    the decision proceeded, and the ``workflow.approval.decided`` event
    never landed. This function now:
      * retries transient write failures with backoff,
      * reuses an already-landed decided event for the same approval
        (crash residue) instead of writing a duplicate,
      * escalates an ultimate failure through ``record_audit_failure``
        (durable alert file, survives the process) plus an ERROR log,
        and reports it in the return value.
    The decision path treats ``{"ok": False}`` as "the decision did NOT
    happen" and raises before any state change. Fire-and-forget callers
    (expiry) keep running but the failure is now visible instead of a
    single warning line.
    """
    approval_id = details.get("approval_id") if isinstance(details, dict) else None
    decision = details.get("decision") if isinstance(details, dict) else None
    last_error: Optional[BaseException] = None
    try:
        from src.kernels.audit import get_audit_failure_count
    except Exception:  # noqa: BLE001 - observability must not break writes
        get_audit_failure_count = None  # type: ignore[assignment]
    failures_before = get_audit_failure_count() if get_audit_failure_count else None
    for attempt in range(_AUDIT_WRITE_MAX_ATTEMPTS):
        # Dedupe first: a previous attempt may have committed while its
        # caller still saw a failure (or the process died right after).
        if action == _AUDIT_DECIDE_ACTION and approval_id and decision:
            existing = _find_decided_audit_event(
                str(approval_id), str(decision), correlation_id
            )
            if existing is not None:
                return {
                    "ok": True,
                    "error": None,
                    "receipt": _audit_receipt(existing),
                    "reused": True,
                }
        try:
            from src.kernels.audit import AuditEventType, AuditScope, log_event

            event = log_event(
                AuditEventType.STATE_CHANGE,
                principal_id or "system",
                AuditScope.L1,
                outcome,
                {"action": action, **details},
                correlation_id=correlation_id,
            )
            return {
                "ok": True,
                "error": None,
                "receipt": _audit_receipt(event),
                "reused": False,
            }
        except Exception as exc:  # noqa: BLE001 - audit failure is data, not a crash
            last_error = exc
            if _is_transient_audit_error(exc) and attempt + 1 < _AUDIT_WRITE_MAX_ATTEMPTS:
                logger.warning(
                    "workflow audit write transient failure (%s), retry %d/%d: %s",
                    action, attempt + 1, _AUDIT_WRITE_MAX_ATTEMPTS, exc,
                )
                time.sleep(_AUDIT_WRITE_BACKOFF_BASE_SEC * (2 ** attempt))
                continue
            break
    # Ultimate failure: escalate. The store records failures raised from
    # inside its own write path; escalate here only when it did not (e.g.
    # store-construction faults), judged by the monotonic failure counter
    # — otherwise one failed write would be counted twice.
    try:
        from src.kernels import audit as _audit_mod

        db_path = None
        try:
            db_path = _audit_mod.get_audit_store()._db_path
        except Exception:  # noqa: BLE001 - escalation must not mask the error
            db_path = None
        if failures_before is None or (
            _audit_mod.get_audit_failure_count() == failures_before
        ):
            _audit_mod.record_audit_failure(db_path, kind=action, error=last_error)
    except Exception:  # noqa: BLE001 - escalation failure must not mask the error
        logger.warning("workflow audit failure escalation failed", exc_info=True)
    logger.error("workflow audit failed: %s (%s)", last_error, action)
    return {
        "ok": False,
        "error": (
            f"{type(last_error).__name__}: {last_error}"
            if last_error is not None
            else "audit write failed"
        ),
        "receipt": None,
        "reused": False,
    }


def _approval_avatar_attribution(run: Any) -> Dict[str, Any]:
    return workflow_attribution(run)


def _publish_event(event_type: str, data: Dict[str, Any], *, correlation_id: str) -> None:
    try:
        from src.kernels.event import publish_event

        publish_event(
            type=event_type,
            source="workflow",
            data=data,
            correlation_id=correlation_id,
        )
    except Exception as exc:  # noqa: BLE001 - 事件总线不可用时只记日志
        logger.warning("workflow event publish failed: %s (%s)", exc, event_type)


# ── 推进线程准入（I/J v59）──────────────────────────────────
# 每个后台 run 一条守护线程推进，启动/恢复/审批续跑五处裸 spawn
# 无上限：慢/挂死节点让线程只增不减（探针 20 个慢 run = 20 条
# 线程全准入），同一 run 重复恢复还会再起一条线程排队重走节点。
# 准入进程级登记：同 run 单飞、全局有界，满员在建 run/碰节点前
# 快速拒绝（workflow_busy 可重试），槽位只在推进线程真结束时释放。

_ADVANCE_GUARD = threading.Lock()
_ADVANCE_IN_FLIGHT: set[str] = set()


def _workflow_max_in_flight() -> int:
    raw = (os.environ.get("JARVIS_WORKFLOW_MAX_IN_FLIGHT") or "").strip()
    try:
        value = int(raw) if raw else 32
    except ValueError:
        value = 32
    return max(1, min(1024, value))


def _claim_advance(key: str) -> bool:
    with _ADVANCE_GUARD:
        if key in _ADVANCE_IN_FLIGHT:
            return False
        if len(_ADVANCE_IN_FLIGHT) >= _workflow_max_in_flight():
            return False
        _ADVANCE_IN_FLIGHT.add(key)
        return True


def _release_advance(key: str) -> None:
    with _ADVANCE_GUARD:
        _ADVANCE_IN_FLIGHT.discard(key)


def _rekey_advance(old: str, new: str) -> bool:
    with _ADVANCE_GUARD:
        if old not in _ADVANCE_IN_FLIGHT or new in _ADVANCE_IN_FLIGHT:
            return False
        _ADVANCE_IN_FLIGHT.discard(old)
        _ADVANCE_IN_FLIGHT.add(new)
        return True


# ── 运行上下文 ───────────────────────────────────────────────


class _RunContext:
    def __init__(self, run: Dict[str, Any]) -> None:
        self.run = run if type(run) is dict else {}
        self.run_id = workflow_id_or_none(self.run.get("run_id")) or ""
        # durable 身份只认 store 里服务端盖章的 space_id，不认 inputs。
        self.space_id = workflow_space_or_none(
            self.run.get("space_id")) or ""
        self.durable = False
        self.checkpoint: Optional[Callable[..., Dict[str, Any]]] = None
        self.durable_sleep: Optional[Callable[[float], None]] = None
        self.visits: Dict[str, int] = {}
        self.visits_lock = threading.Lock()
        definition = self.run.get("definition")
        self.definition = definition if type(definition) is dict else {}
        nodes = self.definition.get("nodes")
        self.by_id: Dict[str, Dict[str, Any]] = {}
        if type(nodes) is list:
            for node in nodes[:200]:
                if type(node) is not dict:
                    continue
                node_id = workflow_id_or_none(node.get("id"))
                if node_id and node_id not in self.by_id:
                    self.by_id[node_id] = node
        variables = self.run.get("variables")
        self.variables = dict(variables) if type(variables) is dict else {}
        if type(self.variables.get("steps")) is not dict:
            self.variables["steps"] = {}
        if type(self.variables.get("input")) is not dict:
            inputs = self.run.get("inputs")
            self.variables["input"] = inputs if type(inputs) is dict else {}
        name = self.definition.get("name")
        self.variables["definition"] = {
            "name": name if type(name) is str else ""}
        self.variables["run"] = {"id": self.run_id}
        self.seq = 0
        self.seq_lock = threading.Lock()
        self.cancelled = False

    def next_seq(self) -> int:
        with self.seq_lock:
            self.seq += 1
            return self.seq

    def next_visit(self, node_id: str) -> int:
        with self.visits_lock:
            self.visits[node_id] = self.visits.get(node_id, 0) + 1
            return self.visits[node_id]


def _render(template: str, context: Dict[str, Any]) -> str:
    """极简模板：``{{a.b}}`` 取不到就留空，不做表达式求值。"""

    def _replace(match: "re.Match[str]") -> str:
        return render_scalar(resolve_field(context, match.group(1)))

    return _TEMPLATE_PATTERN.sub(_replace, render_template(template))


def _next_node_id(
    definition: Dict[str, Any], node: Dict[str, Any], context: Dict[str, Any]
) -> Optional[str]:
    node_id = workflow_id_or_none(
        node.get("id")) if type(node) is dict else None
    if not node_id:
        return None
    edges = outgoing_edges(definition, node_id)
    for edge in edges:
        if type(edge) is not dict:
            continue
        target = workflow_id_or_none(edge.get("to"))
        if not target:
            continue
        condition = edge.get("condition")
        if condition and evaluate_condition(condition, context):
            return target
    for edge in edges:
        if type(edge) is not dict or edge.get("condition"):
            continue
        target = workflow_id_or_none(edge.get("to"))
        if target:
            return target
    return None


# ── 引擎 ─────────────────────────────────────────────────────


class WorkflowRuntime:
    def __init__(
        self,
        store: Optional[WorkflowStore] = None,
        bridge: Optional[ExecutionBridge] = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
        max_steps: int = 500,
        durable_db_dir: Optional[str] = None,
    ) -> None:
        if store is not None and not hasattr(store, "create_run"):
            raise TypeError("workflow store shape invalid")
        if bridge is not None and not hasattr(bridge, "run_agent"):
            raise TypeError("workflow bridge shape invalid")
        if not callable(sleep):
            raise TypeError("workflow sleep shape invalid")
        judged_steps = workflow_max_steps_or_none(max_steps)
        if judged_steps is None:
            raise ValueError("workflow max_steps shape invalid")
        if durable_db_dir is not None and (
                not isinstance(durable_db_dir, (str, os.PathLike))
                or not str(durable_db_dir).strip()):
            raise ValueError("workflow durable_db_dir shape invalid")
        self.store = store or get_workflow_store()
        self.bridge = bridge or GatewayExecutionBridge()
        self._durable_db_dir = (
            str(durable_db_dir) if durable_db_dir is not None else None)
        self._sleep = sleep
        self._max_steps = judged_steps
        self._locks: Dict[str, threading.RLock] = {}
        self._locks_guard = threading.Lock()
        # Fail-closed decisions (Phase 1 item 2): the audit-first write +
        # the state commit in apply_approval_decision are serialised per
        # process so the dedupe check cannot race a concurrent decide.
        # Approvals are human-paced; one lock for the decision path is cheap.
        self._decide_lock = threading.Lock()
        self._cancelled: set[str] = set()
        # In-flight parallel branch futures per run. A parallel timeout
        # (or a user cancel) only abandons the wait: branch threads keep
        # running and must keep seeing the cancellation mark at their
        # next node / should_stop check, so the mark may only be
        # discarded once every branch thread has truly finished.
        self._branch_futures: dict[str, set] = {}
        self._branch_guard = threading.Lock()

    def _register_branch_futures(self, run_id: str, futures: list) -> None:
        with self._branch_guard:
            self._branch_futures.setdefault(run_id, set()).update(futures)
        for future in futures:
            future.add_done_callback(
                lambda done, rid=run_id: self._branch_future_done(rid, done))

    def _branch_future_done(self, run_id: str, future: Any) -> None:
        with self._branch_guard:
            pending = self._branch_futures.get(run_id)
            if pending is not None:
                pending.discard(future)
                if pending:
                    return
                del self._branch_futures[run_id]
        # Last branch thread truly finished: the cancellation mark has
        # done its work. Only discard once the run is terminal, so a
        # branch finishing early cannot un-cancel a main walk that has
        # not observed the cancel yet.
        try:
            run = self.store.get_run(run_id)
        except Exception:  # noqa: BLE001 - cleanup must not raise in callback
            return
        if run is not None and run["status"] in TERMINAL_RUN_STATUSES:
            self._cancelled.discard(run_id)

    def _discard_cancelled_if_no_branches(self, run_id: str) -> None:
        with self._branch_guard:
            if self._branch_futures.get(run_id):
                return
        self._cancelled.discard(run_id)

    # ── 对外：启动 / 恢复 / 取消 ──────────────────────────────

    def start_run(
        self,
        definition_record: Dict[str, Any],
        *,
        trigger_type: str = "manual",
        trigger_payload: Optional[Dict[str, Any]] = None,
        inputs: Optional[Dict[str, Any]] = None,
        submitted_by: str = "",
        owner_account_id: str = "",
        background: bool = True,
        space_id: str = "",
    ) -> Dict[str, Any]:
        # Space 身份由服务端入口盖章传入（gateway/scheduler 从员工
        # 记录解析），客户端 inputs 里的 space 键不作数。durable
        # 登记在建 run 时定版：启用+合法 Space 才 active；启用但
        # 无/非法 Space 如实登记 no_space/invalid_space 走非
        # durable，绝不伪造 Space；未启用登记为空、行为不变。
        if not isinstance(definition_record, dict):
            raise StoreError(400, "invalid_definition_record",
                             "流程定义记录形状不合法")
        if workflow_bool_or_none(
                definition_record.get("enabled", True)) is not True:
            raise StoreError(409, "workflow_disabled", "流程已停用，不能运行")
        def_id = workflow_id_or_none(definition_record.get("def_id"))
        definition = definition_record.get("definition")
        def_version = workflow_version_or_none(
            definition_record.get("version", 1))
        judged_background = workflow_bool_or_none(background)
        # ci38: space:evil is an invalid Space to register
        # (invalid_space, non-durable), not a malformed
        # definition record -- label judgement refused the
        # namespace spelling before durable validity ran.
        judged_space = space_id if type(space_id) is str \
            and len(space_id) <= 256 else None
        if def_id is None or not isinstance(definition, dict) \
                or def_version is None or judged_background is None \
                or judged_space is None:
            raise StoreError(400, "invalid_definition_record",
                             "流程定义记录形状不合法")
        space_id = judged_space.strip()
        durable_state = ""
        if durable_is_enabled():
            if not space_id:
                durable_state = "no_space"
            elif not durable_is_valid_id(space_id):
                durable_state = "invalid_space"
            else:
                durable_state = "active"
        elif space_id and not durable_is_valid_id(space_id):
            # Never store a namespace/garbage Space identity.
            space_id = ""
        # 准入先于建 run：满员快速拒绝不建孤儿 run（v59）。
        claim_key = (f"pending:{id(self)}:{threading.get_ident()}:"
                     f"{time.time_ns()}")
        if not _claim_advance(claim_key):
            raise StoreError(
                503, "workflow_busy",
                "在途工作流已达上限，请稍后重试")
        try:
            run = self.store.create_run(
                definition,
                def_id=def_id,
                def_version=def_version,
                trigger_type=trigger_type,
                trigger_payload=trigger_payload or {},
                inputs=inputs or {},
                owner_account_id=owner_account_id
                or str(definition_record.get("owner_account_id") or ""),
                submitted_by=submitted_by,
                space_id=space_id if durable_state != "invalid_space" else "",
                durable_state=durable_state,
            )
        except BaseException:
            _release_advance(claim_key)
            raise
        if not _rekey_advance(claim_key, str(run["run_id"])):
            _release_advance(claim_key)
            raise StoreError(
                503, "workflow_busy",
                "在途工作流已达上限，请稍后重试")
        if durable_state in ("no_space", "invalid_space"):
            _audit(
                "workflow.durable.skipped",
                principal_id=submitted_by,
                outcome="failure",
                details={
                    "run_id": run["run_id"],
                    "definition": run.get("name", ""),
                    "durable_state": durable_state,
                    "reason": "无合法 Space 身份，如实不用 durable，不伪造 Space",
                },
                correlation_id=run["run_id"],
            )
        if judged_background:
            self._start_claimed_advance(
                str(run["run_id"]), start_node_id(definition),
                f"workflow-{run['run_id']}")
        else:
            try:
                self._advance_run(run["run_id"], start_node_id(definition))
            finally:
                _release_advance(str(run["run_id"]))
            run = self.store.get_run(run["run_id"]) or run
        return run

    def _spawn_advance(self, run_id: str, start: str, name: str) -> bool:
        """准入后起推进线程；同 run 已在推进或全局满员返回 False
        不起第二条线程（调用方如实报 busy/未恢复，不假装已续跑）。"""
        if not _claim_advance(run_id):
            return False
        return self._start_claimed_advance(run_id, start, name)

    def _start_claimed_advance(self, run_id: str, start: str,
                               name: str) -> bool:
        def _target() -> None:
            try:
                self._advance_thread(run_id, start)
            finally:
                _release_advance(run_id)

        thread = threading.Thread(target=_target, name=name, daemon=True)
        try:
            thread.start()
        except BaseException:
            _release_advance(run_id)
            raise
        return True

    def _advance_thread(self, run_id: str, start: str) -> None:
        try:
            self._advance_run(run_id, start)
        except Exception:  # noqa: BLE001 - 线程里的异常必须自己兜住
            logger.exception("workflow run thread crashed: %s", run_id)
            try:
                self.store.finish_run(
                    run_id,
                    status="failed",
                    outcome="error",
                    error="工作流线程异常退出",
                    error_code="runtime_crash",
                )
            except Exception:  # noqa: BLE001
                pass
            else:
                self._feed_workflow_retrospective(run_id)

    def _feed_workflow_retrospective(self, run_id: str) -> None:
        """运行终态（completed/failed）→ 技能草稿复盘漏斗。

        flag 先行：JARVIS_SKILL_DRAFT_AUTO_ENABLED 关（默认）时
        直接返回，不读 steps、不组装，关时零影响。开启后组装/
        去重/限频/校验/blocked 无卡/批准才生效全沿用草稿链，
        绝不绕审批；任何失败只记日志，不影响已落盘的运行终态。
        cancelled（取消/拒绝/超时）不调用本钩子。
        """
        try:
            from src.gateway.skill_draft_auto import auto_enabled

            if not auto_enabled():
                return
            run = self.store.get_run(run_id)
            if run is None:
                return
            from src.gateway.skill_draft_review import (
                on_workflow_run_retrospective,
            )

            on_workflow_run_retrospective(
                run,
                self.store.list_steps(run_id),
                approval_store=self.store,
            )
        except Exception:  # noqa: BLE001 - 复盘不拖垮运行终态
            logger.warning(
                "workflow retrospective feed failed: %s", run_id,
                exc_info=True,
            )

    @contextlib.contextmanager
    def _lock_for(self, run_id: str):
        # mutex-check: garbage run ids crashed unhashable or shared one
        # lock (None/True==1/empty), whitespace spellings split exclusion,
        # and the table grew unbounded per run. Judge the key, refcount
        # the entry, and drop it when the last user leaves — a waiter
        # holds a ref, so removal can never split exclusion.
        from src.common.mutex_value import is_real_lock, mutex_key_or_none
        judged = mutex_key_or_none(run_id)
        if judged is None:
            raise ValueError("invalid run lock id")
        if type(getattr(self, "_locks", None)) is not dict:
            self._locks = {}
        if not is_real_lock(getattr(self, "_locks_guard", None)):
            self._locks_guard = threading.Lock()
        with self._locks_guard:
            entry = self._locks.get(judged)
            if not (type(entry) is list and len(entry) == 2
                    and is_real_lock(entry[0])
                    and type(entry[1]) is int and entry[1] >= 0):
                entry = [threading.RLock(), 0]
                self._locks[judged] = entry
            entry[1] += 1
            lock = entry[0]
        try:
            with lock:
                yield lock
        finally:
            with self._locks_guard:
                entry[1] -= 1
                if entry[1] <= 0 and self._locks.get(judged) is entry:
                    del self._locks[judged]

    def _durable_db_dir_resolved(self) -> str:
        if self._durable_db_dir:
            return self._durable_db_dir
        env_dir = os.environ.get("JARVIS_DBOS_DB_DIR", "").strip()
        if env_dir:
            return env_dir
        return os.path.join(
            os.path.dirname(os.path.abspath(self.store.path)), "dbos-workflow"
        )

    def _is_durable_run(self, run: Dict[str, Any]) -> bool:
        return str(run.get("durable_state") or "") == "active"

    def _advance_run(self, run_id: str, start_node_id_value: str) -> None:
        run = self.store.get_run(run_id)
        if run is not None and self._is_durable_run(run):
            self._advance_run_durable(run, start_node_id_value)
            return
        self._advance_run_plain(run_id, start_node_id_value)

    def _advance_run_plain(self, run_id: str, start_node_id_value: str) -> None:
        with self._lock_for(run_id):
            run = self.store.get_run(run_id)
            if run is None:
                raise StoreError(404, "run_not_found", f"运行实例不存在：{run_id}")
            if run["status"] in TERMINAL_RUN_STATUSES:
                return
            ctx = _RunContext(run)
            ctx.cancelled = run_id in self._cancelled
            first_start = run.get("started_at") is None
            self.store.mark_run_running(run_id, current_node_id=start_node_id_value)
            if first_start:
                _audit(
                    "workflow.run.started",
                    principal_id=run.get("submitted_by", ""),
                    outcome="success",
                    details={
                        "run_id": run_id,
                        "definition": run.get("name", ""),
                        "definition_id": run.get("def_id", ""),
                        "trigger": run.get("trigger_type", "manual"),
                    },
                    correlation_id=run_id,
                )
            try:
                self._walk(ctx, start_node_id_value)
            except _AwaitApproval:
                return
            except RunCancelled as exc:
                self._finish_cancelled(run_id, str(exc) or "运行已取消", code="cancelled")
                return
            except NodeFailure as exc:
                self._finish_failed(run_id, exc)
                return
            except StoreError:
                raise
            except Exception as exc:  # noqa: BLE001
                logger.exception("workflow run failed: %s", run_id)
                self._finish_failed(
                    run_id, NodeFailure(f"运行异常：{exc}", code="runtime_error", retryable=False)
                )
                return
            else:
                self.store.finish_run(run_id, status="completed", outcome="completed")
                _audit(
                    "workflow.run.completed",
                    principal_id=run.get("submitted_by", ""),
                    outcome="success",
                    details={"run_id": run_id, "definition": run.get("name", "")},
                    correlation_id=run_id,
                )
                _publish_event(
                    "workflow.run.completed",
                    {"run_id": run_id, "definition_id": run.get("def_id", ""),
                     **_approval_avatar_attribution(run)},
                    correlation_id=run_id,
                )
                self._feed_workflow_retrospective(run_id)
            finally:
                # Abandoned branch threads (parallel timeout / cancel)
                # must keep seeing the mark until they truly finish;
                # their done-callback discards it at terminal state.
                self._discard_cancelled_if_no_branches(run_id)

    # ── durable 分段（DBOS checkpoint，store 仍是业务真相） ──

    def _advance_run_durable(
        self, run: Dict[str, Any], start_node_id_value: str
    ) -> None:
        """驱动当前分段：启动/重驱 DBOS 分段 workflow 并等结局。

        分段 body 负责 store 收尾（完成/失败/等待），本方法只
        翻译结局：waiting/completed 正常返回；NodeFailure 已由
        body 落 store 后重抛，此处确认终态即返回；durable 层
        本身不可用（开关关/依赖缺失/Space 不符）如实把 run
        置失败，绝不静默降级为非 durable 继续跑。
        """
        run_id = str(run["run_id"])
        if run["status"] in TERMINAL_RUN_STATUSES:
            return
        segment = int(run.get("durable_segment") or 0)
        # 段首登记先于 DBOS 启动落 store：崩溃在启动前，恢复据此重驱。
        self.store.set_run_durable_segment(
            run_id, segment=segment, segment_start=start_node_id_value
        )
        try:
            run_durable_segment(
                space_id=str(run.get("space_id") or ""),
                run_id=run_id,
                segment=segment,
                start_node_id=start_node_id_value,
                db_dir=self._durable_db_dir_resolved(),
                body_factory=self._segment_body_factory,
                body=self._make_segment_body(
                    str(run.get("space_id") or ""), run_id, segment,
                    start_node_id_value,
                ),
            )
        except _AwaitApproval:
            return
        except (NodeFailure, RunCancelled):
            current = self.store.get_run(run_id)
            if current is not None and current["status"] in TERMINAL_RUN_STATUSES:
                return
            raise
        except (DurableUnavailableError, DurableSpaceError) as exc:
            logger.error("workflow durable unavailable for %s: %s", run_id, exc)
            self._finish_failed(
                run_id,
                NodeFailure(
                    f"durable 持久续跑不可用，拒绝静默降级：{exc}",
                    code="durable_unavailable",
                    retryable=False,
                ),
            )
            return
        finally:
            self._discard_cancelled_if_no_branches(run_id)

    def _segment_body_factory(
        self, space_id: str, run_id: str, segment: int, start_node_id: str
    ) -> Callable[..., str]:
        return self._make_segment_body(space_id, run_id, segment, start_node_id)

    def _make_segment_body(
        self, space_id: str, run_id: str, segment: int, start_node_id: str
    ) -> Callable[..., str]:
        def body(checkpoint: Any, durable_sleep: Any) -> str:
            return self._run_segment_body(
                space_id, run_id, segment, start_node_id,
                checkpoint=checkpoint, durable_sleep=durable_sleep,
            )

        return body

    def _run_segment_body(
        self,
        space_id: str,
        run_id: str,
        segment: int,
        start_node_id: str,
        *,
        checkpoint: Any,
        durable_sleep: Any,
    ) -> str:
        """分段遍历本体：首跑与硬杀恢复重放走同一代码。

        重放时已完成 attempt 凭 DBOS checkpoint 跳过；store
        收尾只在 run 非终态时做，崩溃在收尾后、checkpoint 前
        重放不会重复审计/事件。Space 与 store 记录不符直接
        拒绝（跨 Space 续跑负测），不执行任何节点。
        """
        run = self.store.get_run(run_id)
        if run is None:
            raise StoreError(404, "run_not_found", f"运行实例不存在：{run_id}")
        if str(run.get("space_id") or "") != space_id or not space_id:
            raise DurableSpaceError(
                f"分段 Space {space_id!r} 与 run 记录 "
                f"{run.get('space_id')!r} 不符，拒绝跨 Space 续跑"
            )
        if run["status"] in TERMINAL_RUN_STATUSES:
            return str(run["status"])
        ctx = _RunContext(run)
        ctx.durable = True
        ctx.checkpoint = checkpoint
        ctx.durable_sleep = durable_sleep
        ctx.cancelled = run_id in self._cancelled
        first_start = run.get("started_at") is None
        self.store.mark_run_running(run_id, current_node_id=start_node_id)
        if first_start:
            _audit(
                "workflow.run.started",
                principal_id=run.get("submitted_by", ""),
                outcome="success",
                details={
                    "run_id": run_id,
                    "definition": run.get("name", ""),
                    "definition_id": run.get("def_id", ""),
                    "trigger": run.get("trigger_type", "manual"),
                    "space_id": space_id,
                    "durable_segment": segment,
                },
                correlation_id=run_id,
            )
        try:
            self._walk(ctx, start_node_id)
        except _AwaitApproval:
            # 审批待办与 waiting_approval 状态已在 attempt 内落
            # store；分段正常结束，不把审批吞进 checkpoint 异常。
            return "waiting_approval"
        except RunCancelled as exc:
            current = self.store.get_run(run_id)
            if current is None or current["status"] not in TERMINAL_RUN_STATUSES:
                self._finish_cancelled(
                    run_id, str(exc) or "运行已取消", code="cancelled"
                )
            raise
        except NodeFailure as exc:
            current = self.store.get_run(run_id)
            if current is None or current["status"] not in TERMINAL_RUN_STATUSES:
                self._finish_failed(run_id, exc)
            raise
        current = self.store.get_run(run_id)
        if current is not None and current["status"] in TERMINAL_RUN_STATUSES:
            return str(current["status"])
        self.store.finish_run(run_id, status="completed", outcome="completed")
        _audit(
            "workflow.run.completed",
            principal_id=run.get("submitted_by", ""),
            outcome="success",
            details={"run_id": run_id, "definition": run.get("name", "")},
            correlation_id=run_id,
        )
        _publish_event(
            "workflow.run.completed",
            {"run_id": run_id, "definition_id": run.get("def_id", ""),
             **_approval_avatar_attribution(run)},
            correlation_id=run_id,
        )
        self._feed_workflow_retrospective(run_id)
        return "completed"

    def _reconcile_stuck_runs(
        self, *, durable_recoverable: bool
    ) -> tuple[List[str], List[Dict[str, str]]]:
        """CAP-11 重启对账：不可续跑的 pending/running run 不永久卡住。

        非 durable run（未启用/无 Space 身份）进程死后没有 checkpoint
        可续，旧行为是永远停在 running/pending——工作页假装还在跑。
        此处如实收敛为 failed/interrupted_restart（结果未知、不自动
        重跑，避免外部写重复；可人工重发），逐条审计。durable 已启用
        时 active run 交 DBOS 恢复路径，不在此收敛；未启用时 active
        run 同样无从续跑，一并收敛。waiting_approval 不动——决定
        才是它的驱动，重启不丢审批。仅限启动期调用（lifespan），
        运行中调用会误伤本进程在跑的 plain run。
        """
        reconciled: List[str] = []
        errors: List[Dict[str, str]] = []
        for status in ("pending", "running"):
            for _page in range(50):
                runs = [
                    run for run in self.store.list_runs(
                        status=status, limit=200)
                    if not (durable_recoverable
                            and self._is_durable_run(run))
                ]
                if not runs:
                    break
                progressed = False
                for run in runs:
                    run_id = str(run["run_id"])
                    try:
                        self.store.finish_run(
                            run_id,
                            status="failed",
                            outcome="interrupted",
                            error="进程重启时运行未完成，结果未知，"
                                  "未自动重跑（防外部写重复）；可重新发起。",
                            error_code="interrupted_restart",
                        )
                        _audit(
                            "workflow.run.interrupted_restart",
                            principal_id=str(run.get("submitted_by") or ""),
                            outcome="failure",
                            details={
                                "run_id": run_id,
                                "previous_status": status,
                                "durable_state": str(
                                    run.get("durable_state") or ""),
                            },
                            correlation_id=run_id,
                        )
                        reconciled.append(run_id)
                        progressed = True
                    except Exception as exc:  # noqa: BLE001
                        logger.exception(
                            "stuck run reconcile failed: %s", run_id)
                        errors.append(
                            {"run_id": run_id, "error": str(exc)})
                if not progressed:
                    break
        return reconciled, errors

    def recover_durable(self) -> Dict[str, Any]:
        """进程重启后恢复 durable 分段（gateway lifespan 调用）。

        未启用不触 DBOS，但仍对账卡死的非 durable run（CAP-11）。
        启用时先 launch（DBOS 自动重放 PENDING 分段），再对账
        store：running/pending 的 active run 若分段未在 DBOS
        启动（崩溃在启动前）或审批已批准但分段未推进（崩溃在
        决定提交后），在此重驱/推进；非 active 的卡死 run 收敛
        interrupted_restart。waiting_approval 且审批仍 pending
        的 run 不动——决定才是它的驱动。单 run 失败不阻断其余。
        """
        if not durable_is_enabled():
            reconciled, errors = self._reconcile_stuck_runs(
                durable_recoverable=False)
            return {"enabled": False, "recovered": [],
                    "reconciled": reconciled, "errors": errors}
        ensure_durable_launched(
            db_dir=self._durable_db_dir_resolved(),
            body_factory=self._segment_body_factory,
        )
        recovered: List[str] = []
        errors: List[Dict[str, str]] = []
        for status in ("pending", "running", "waiting_approval"):
            for run in self.store.list_runs(status=status, limit=200):
                if not self._is_durable_run(run):
                    continue
                run_id = str(run["run_id"])
                try:
                    if self._reconcile_approved_segment(run):
                        recovered.append(run_id)
                        continue
                    if status == "waiting_approval":
                        continue
                    start = str(run.get("durable_segment_start") or "") or (
                        start_node_id(run["definition"])
                    )
                    if self._spawn_advance(
                            run_id, start, f"workflow-{run_id}-recover"):
                        recovered.append(run_id)
                    else:
                        errors.append({
                            "run_id": run_id,
                            "error": "workflow_busy: 在途工作流已达上限"
                                     "或该运行已在推进，未重复恢复"})
                except Exception as exc:  # noqa: BLE001 - 单 run 不阻断恢复
                    logger.exception("durable recover failed: %s", run_id)
                    errors.append({"run_id": run_id, "error": str(exc)})
        reconciled, reconcile_errors = self._reconcile_stuck_runs(
            durable_recoverable=True)
        return {"enabled": True, "recovered": recovered,
                "reconciled": reconciled,
                "errors": errors + reconcile_errors}

    def _reconcile_approved_segment(self, run: Dict[str, Any]) -> bool:
        """审批已批准但分段未推进的崩溃窗对账。

        apply_approval_decision 在决定提交后、推进分段前崩溃时，
        run 停在审批节点、审批已 approved。此处补齐 step/variables
        并推进到下一分段；正常等待（pending）与已推进（当前节点
        非审批节点）返回 False 不动。
        """
        run_id = str(run["run_id"])
        node_id = str(run.get("current_node_id") or "")
        node = node_by_id(run["definition"], node_id) if node_id else None
        if node is None or node["type"] not in APPROVAL_NODE_TYPES:
            return False
        approvals = [
            item for item in self.store.list_approvals(run_id=run_id, limit=50)
            if str(item.get("node_id") or "") == node_id
        ]
        # Binding (approval sweep2): only the node's LATEST approval
        # may advance the current wait. list_approvals is created_at
        # DESC, so approvals[0] is newest; an older approved slip
        # must never bypass a newer pending/rejected wait when the
        # node is revisited (loop/retry).
        if not approvals or approvals[0].get("status") != "approved":
            return False
        approval = approvals[0]
        outputs = {
            "outcome": "approved",
            "approval_id": approval["approval_id"],
            "decided_by": approval.get("decided_by", ""),
            "comment": approval.get("comment", ""),
            "decided_at": approval.get("decided_at"),
        }
        variables = run.get("variables") or {}
        if not isinstance(variables.get("steps"), dict):
            variables["steps"] = {}
        variables["steps"][node_id] = outputs
        self.store.update_run_variables(run_id, variables)
        step = self.store.get_step_by_node(run_id, node_id)
        if step is not None and step["status"] != "completed":
            self.store.finish_step(step["step_id"], status="completed", outputs=outputs)
        next_id = _next_node_id(run["definition"], node, variables)
        if next_id is None:
            self.store.finish_run(run_id, status="completed", outcome="completed")
            self._feed_workflow_retrospective(run_id)
            return True
        segment = workflow_segment_or_none(run.get("durable_segment")) + 1
        self.store.set_run_durable_segment(
            run_id, segment=segment, segment_start=next_id
        )
        self.store.mark_run_running(run_id, current_node_id=next_id)
        return self._spawn_advance(
            run_id, next_id, f"workflow-{run_id}-reconcile")

    def _assert_run_space(
        self, run: Dict[str, Any], claimed_space_id: str
    ) -> None:
        judged = workflow_label_or_none(claimed_space_id)
        if judged is None:
            raise DurableSpaceError("Space 身份形状不合法，拒绝读取/续跑")
        claimed = judged.strip()
        if claimed and claimed != str(run.get("space_id") or ""):
            raise DurableSpaceError(
                "运行实例不属于声明的 Space，拒绝跨 Space 读取/续跑")

    def recovery_status(
        self, run_id: str, *, space_id: str = ""
    ) -> Dict[str, Any]:
        """run 级恢复状态（工作页契约的 engine 入口）。

        Space 只认 store 记录；调用方声明的 space 与记录不符
        直接拒绝。无 Space 身份的 run 如实报 no_space（未用
        durable），不编 checkpoint 状态。
        """
        if workflow_id_or_none(run_id) is None:
            raise StoreError(400, "invalid_run_id", "运行实例标识形状不合法")
        run = self.store.get_run(run_id)
        if run is None:
            raise StoreError(404, "run_not_found", "运行实例不存在")
        self._assert_run_space(run, space_id)
        run_space = str(run.get("space_id") or "")
        base: Dict[str, Any] = {
            "run_id": run_id,
            "space_id": run_space,
            "run_status": run.get("status", ""),
            "durable_state": str(run.get("durable_state") or ""),
            "durable_enabled": durable_is_enabled(),
            "segment": workflow_segment_or_none(run.get("durable_segment")),
            "workflow_id": None,
        }
        if not self._is_durable_run(run):
            state = (
                "no_space"
                if base["durable_state"] in ("no_space", "invalid_space")
                else "disabled"
            )
            return {**base, "state": state}
        status = durable_recovery_status(
            space_id=run_space,
            run_id=run_id,
            db_dir=self._durable_db_dir_resolved(),
        )
        state = status["state"]
        # store 是业务真相：run 已终态而 DBOS 分段状态还停在
        # pending/not_started 只是 SUCCESS 落盘滞后（body 先写
        # store 再返回），以 run 终态为准，不向工作页报假 pending。
        if run["status"] in TERMINAL_RUN_STATUSES and state in (
            "pending", "not_started",
        ):
            state = str(run["status"])
        return {
            **base,
            "workflow_id": status["workflow_id"],
            "segment": status.get("segment"),
            "state": state,
        }

    def resume_run(
        self, run_id: str, *, space_id: str = ""
    ) -> Dict[str, Any]:
        """手动重驱 durable run 当前分段（跨 Space 拒绝）。

        只对 active durable 且非终态、非等待审批的 run 有效；
        其余如实 409，不假装续跑。重驱幂等：已完成 attempt
        凭 checkpoint 跳过。
        """
        if workflow_id_or_none(run_id) is None:
            raise StoreError(400, "invalid_run_id", "运行实例标识形状不合法")
        run = self.store.get_run(run_id)
        if run is None:
            raise StoreError(404, "run_not_found", "运行实例不存在")
        self._assert_run_space(run, space_id)
        if not self._is_durable_run(run):
            raise StoreError(
                409, "not_durable",
                "该运行未启用 durable（无 Space 身份或未开启），不能 durable 续跑",
            )
        if run["status"] in TERMINAL_RUN_STATUSES:
            raise StoreError(409, "run_finished", f"运行已结束（{run['status']}）")
        if run["status"] == "waiting_approval":
            if self._reconcile_approved_segment(run):
                return self.store.get_run(run_id) or run
            raise StoreError(
                409, "waiting_approval", "运行在等审批决定，决定后自动续跑"
            )
        start = str(run.get("durable_segment_start") or "") or start_node_id(
            run["definition"]
        )
        if not self._spawn_advance(
                run_id, start, f"workflow-{run_id}-resume"):
            raise StoreError(
                503, "workflow_busy",
                "在途工作流已达上限或该运行已在推进，请稍后重试")
        return self.store.get_run(run_id) or run

    # ── 遍历 ────────────────────────────────────────────────

    def _walk(self, ctx: _RunContext, node_id: Optional[str]) -> None:
        steps = 0
        while node_id:
            steps += 1
            if steps > self._max_steps:
                raise NodeFailure("流程执行步数超过上限，疑似死循环", code="too_many_steps", retryable=False)
            if ctx.cancelled or ctx.run_id in self._cancelled:
                raise RunCancelled("运行已取消")
            if ctx.durable:
                current = self.store.get_run(ctx.run_id)
                if current is not None and current["status"] == "cancelled":
                    raise RunCancelled("运行已取消")
            node = ctx.by_id.get(node_id)
            if node is None:
                raise NodeFailure(f"节点不存在：{node_id}", code="invalid_graph", retryable=False)
            self.store.set_run_node(ctx.run_id, node_id)
            if node["type"] == "end":
                return
            if node["type"] == "join":
                # 单线程走到 join（非并行汇聚）时按"已满足"处理，直接往下走。
                node_id = _next_node_id(ctx.definition, node, ctx.variables)
                continue
            if node["type"] == "parallel":
                node_id = self._run_parallel(ctx, node)
                continue
            outputs = self._execute_with_retry(ctx, node)
            ctx.variables["steps"][node["id"]] = outputs
            self.store.update_run_variables(ctx.run_id, ctx.variables)
            node_id = _next_node_id(ctx.definition, node, ctx.variables)

    def _execute_with_retry(self, ctx: _RunContext, node: Dict[str, Any]) -> Dict[str, Any]:
        """节点 attempt 循环：durable 与非 durable 共用同一实现。

        每次 attempt 的结局先落成标记 dict（completed / failed /
        waiting_approval / cancelled），循环再按标记决定重试、
        挂起或抛出。durable 时 attempt 经 DBOS checkpoint 执行，
        标记即 checkpoint 记录——恢复重放时已完成 attempt 直接
        返回标记，不重跑节点；审批标记不抛进 step，审批语义
        （_AwaitApproval）在循环层原样保留。非 durable 时直调，
        行为与接线前一致。
        """
        config = node.get("config") or {}
        max_attempts, backoff = _retry_policy(config.get("retry"))
        visit = ctx.next_visit(str(node["id"]))
        last_error: Optional[NodeFailure] = None
        for attempt in range(1, max_attempts + 1):
            inputs = self._step_inputs(ctx, node)
            if ctx.durable and ctx.checkpoint is not None:
                key = f"{node['id']}#{visit}#{attempt}"
                marker = ctx.checkpoint(
                    key,
                    lambda: self._attempt_once(ctx, node, attempt, inputs),
                )
            else:
                marker = self._attempt_once(ctx, node, attempt, inputs)
            status = str(marker.get("status") or "")
            if status == "completed":
                return dict(marker.get("outputs") or {})
            if status == "waiting_approval":
                raise _AwaitApproval(
                    str(marker.get("approval_id") or ""),
                    str(marker.get("step_id") or ""),
                    str(marker.get("node_id") or node["id"]),
                )
            if status == "cancelled":
                raise RunCancelled(str(marker.get("message") or "运行已取消"))
            failure = NodeFailure(
                str(marker.get("message") or "节点执行失败"),
                code=str(marker.get("code") or "node_failed"),
                retryable=bool(marker.get("retryable", True)),
            )
            last_error = failure
            if not failure.retryable or attempt >= max_attempts:
                raise failure
            _audit(
                "workflow.step.retry",
                principal_id=ctx.run.get("submitted_by", ""),
                outcome="failure",
                details={
                    "run_id": ctx.run_id,
                    "node_id": node["id"],
                    "attempt": attempt,
                    "error": failure.message,
                },
                correlation_id=ctx.run_id,
            )
            if backoff:
                if ctx.durable and ctx.durable_sleep is not None:
                    ctx.durable_sleep(backoff)
                else:
                    self._sleep(backoff)
        raise last_error or NodeFailure("节点执行失败", code="node_failed")

    def _attempt_once(
        self,
        ctx: _RunContext,
        node: Dict[str, Any],
        attempt: int,
        inputs: Dict[str, Any],
    ) -> Dict[str, Any]:
        """单次 attempt：落 step 记录、执行节点、落结局标记。

        durable 时先查 store 幂等：同 inputs 的已完成/已失败/
        等审批 step 直接返回记录结局——关掉「step 已落 store、
        checkpoint 未提交」崩溃窗的重跑/重复审批。store 是
        业务真相，checkpoint 只是凭据，两处任一在位都不重跑。
        """
        if ctx.durable:
            existing = self.store.get_step_by_node(ctx.run_id, str(node["id"]))
            if existing is not None and existing.get("inputs") == inputs:
                if existing["status"] == "completed":
                    return {
                        "status": "completed",
                        "outputs": dict(existing.get("outputs") or {}),
                    }
                if existing["status"] == "failed" and int(
                    existing.get("attempt") or 0
                ) == attempt:
                    retryable = existing.get("retryable")
                    return {
                        "status": "failed",
                        "message": str(existing.get("error") or "节点执行失败"),
                        "code": str(existing.get("error_code") or "node_failed"),
                        "retryable": True if retryable is None else bool(retryable),
                    }
                if existing["status"] == "waiting_approval":
                    pending = [
                        item
                        for item in self.store.list_approvals(
                            run_id=ctx.run_id, limit=50
                        )
                        if str(item.get("node_id") or "") == str(node["id"])
                        and item.get("status") == "pending"
                    ]
                    if pending:
                        return {
                            "status": "waiting_approval",
                            "approval_id": pending[-1]["approval_id"],
                            "step_id": existing["step_id"],
                            "node_id": str(node["id"]),
                        }
        step = self.store.begin_step(
            ctx.run_id,
            node=node,
            seq=ctx.next_seq(),
            inputs=inputs,
            attempt=attempt,
        )
        try:
            outputs = self._execute_node(ctx, node, step)
        except _AwaitApproval as exc:
            # 步骤已在 _request_approval 里落成 waiting_approval（先落步骤再建待办，
            # 否则审批刚出现就被处理时会把 rejected 覆盖回 waiting）。
            return {
                "status": "waiting_approval",
                "approval_id": exc.approval_id,
                "step_id": exc.step_id,
                "node_id": exc.node_id,
            }
        except RunCancelled as exc:
            self.store.finish_step(step["step_id"], status="cancelled", error="运行已取消")
            return {"status": "cancelled", "message": str(exc) or "运行已取消"}
        except NodeFailure as exc:
            self.store.finish_step(
                step["step_id"],
                status="failed",
                error=exc.message,
                error_code=exc.code,
                retryable=exc.retryable,
            )
            return {
                "status": "failed",
                "message": exc.message,
                "code": exc.code,
                "retryable": exc.retryable,
            }
        except Exception as exc:  # noqa: BLE001 - 未预期异常也要落到步骤上
            failure = NodeFailure(f"节点执行异常：{exc}", code="node_exception", retryable=False)
            self.store.finish_step(
                step["step_id"],
                status="failed",
                error=failure.message,
                error_code=failure.code,
                retryable=False,
            )
            return {
                "status": "failed",
                "message": failure.message,
                "code": failure.code,
                "retryable": False,
            }
        return {
            "status": "completed",
            "outputs": self.store.finish_step(
                step["step_id"], status="completed", outputs=outputs
            ).get("outputs", outputs),
        }

    def _step_inputs(self, ctx: _RunContext, node: Dict[str, Any]) -> Dict[str, Any]:
        config = _node_config(node)
        inputs: Dict[str, Any] = {
            "node_id": node["id"],
            "node_type": node["type"],
            "node_name": node.get("name", ""),
        }
        if node["type"] in ("task", "agent"):
            inputs["instruction"] = _render(_config_text(config, "instruction"), ctx.variables)
            inputs["employee_name"] = _config_text(config, "employee_name")
            inputs["scope"] = _config_text(config, "scope") or "L1"
            inputs["project_id"] = _config_text(config, "project_id")
        elif node["type"] in APPROVAL_NODE_TYPES:
            inputs["operation"] = _render(_config_text(config, "operation"), ctx.variables)
            inputs["approvers"] = config.get("approvers", [])
            inputs["timeout_seconds"] = config.get("timeout_seconds")
        elif node["type"] == "notify":
            inputs["message"] = _render(_config_text(config, "message"), ctx.variables)
        return inputs

    def _execute_node(
        self, ctx: _RunContext, node: Dict[str, Any], step: Dict[str, Any]
    ) -> Dict[str, Any]:
        node_type = node["type"]
        config = _node_config(node)
        if node_type == "start":
            return {"started": True, "at": time.time()}
        if node_type == "archive":
            return {
                "archived": True,
                "note": _config_text(config, "note")[:500],
                "inputs": ctx.run.get("inputs") or {},
                "at": time.time(),
            }
        if node_type == "notify":
            message = _render(_config_text(config, "message"), ctx.variables).strip()
            if not message:
                raise NodeFailure("通知内容为空", code="notify_empty", retryable=False)
            result = self.bridge.notify(
                message=message,
                level=_config_text(config, "level") or "info",
                run_id=ctx.run_id,
                definition_name=str(ctx.definition.get("name") or ""),
                node_name=str(node.get("name") or ""),
            )
            return {"message": message, **_bridge_result(result)}
        if node_type == "task":
            instruction = _render(_config_text(config, "instruction"), ctx.variables).strip()
            if not instruction:
                raise NodeFailure(
                    "任务指令为空；请检查节点配置或上游变量",
                    code="instruction_empty",
                    retryable=False,
                )
            result = self.bridge.submit_task(
                instruction=instruction,
                scope=_config_text(config, "scope") or "L1",
                project_id=_config_text(config, "project_id"),
                owner_account_id=str(ctx.run.get("owner_account_id") or ""),
                employee_name=_config_text(config, "employee_name"),
            )
            return {"instruction": instruction, **_bridge_result(result)}
        if node_type == "agent":
            instruction = _render(_config_text(config, "instruction"), ctx.variables).strip()
            if not instruction:
                raise NodeFailure(
                    "Agent 指令为空；请检查节点配置或上游变量",
                    code="instruction_empty",
                    retryable=False,
                )
            timeout_seconds = workflow_timeout_or_none(
                config.get("timeout_seconds"), default=600)
            result = self.bridge.run_agent(
                instruction=instruction,
                scope=_config_text(config, "scope") or "L1",
                project_id=_config_text(config, "project_id"),
                owner_account_id=str(ctx.run.get("owner_account_id") or ""),
                employee_name=_config_text(config, "employee_name"),
                timeout_seconds=timeout_seconds,
                should_stop=lambda: ctx.run_id in self._cancelled,
            )
            return {"instruction": instruction, **_bridge_result(result)}
        if node_type in APPROVAL_NODE_TYPES:
            return self._request_approval(ctx, node, step)
        raise NodeFailure(
            f"节点类型 {node_type} 没有执行器", code="unsupported_node", retryable=False
        )

    def _request_approval(
        self, ctx: _RunContext, node: Dict[str, Any], step: Dict[str, Any]
    ) -> Dict[str, Any]:
        config = _node_config(node)
        # 先把步骤置为 waiting_approval，再创建待办：这样待办一出现，
        # 步骤状态就已经是终态前的稳定值，不会被并发处理覆盖。
        self.store.mark_step_waiting(step["step_id"])
        raw_approvers = config.get("approvers")
        approvers = [
            label for label in (
                workflow_label_or_none(item)
                for item in raw_approvers)
            if label] if isinstance(raw_approvers, list) else []
        if not approvers:
            approvers = [str(ctx.run.get("owner_account_id") or "")]
        title = _config_text(config, "title").strip() or str(node.get("name") or "人工审批")
        operation = _render(_config_text(config, "operation"), ctx.variables).strip()
        if not operation:
            operation = f"运行流程「{ctx.definition.get('name', '')}」到节点「{node.get('name', '')}」"
        reason = _config_text(config, "reason").strip() or "流程在此节点需要人工确认，未通过则终止。"
        # 同 run+node 已有 pending 待办则复用，绝不重复创建：
        # durable checkpoint 提交窗崩溃重放、非 durable 重入都走此闸。
        pending = [
            item
            for item in self.store.list_approvals(run_id=ctx.run_id, limit=50)
            if str(item.get("node_id") or "") == str(node["id"])
            and item.get("status") == "pending"
        ]
        if pending:
            approval = pending[-1]
            self.store.set_run_waiting_approval(ctx.run_id, node["id"])
            raise _AwaitApproval(approval["approval_id"], step["step_id"], node["id"])
        approval = self.store.create_approval(
            run_id=ctx.run_id,
            step_id=step["step_id"],
            node_id=node["id"],
            def_id=str(ctx.run.get("def_id") or ""),
            title=title,
            operation=operation,
            reason=reason,
            approvers=[item for item in approvers if item],
            submitted_by=str(ctx.run.get("submitted_by") or ""),
            owner_account_id=str(ctx.run.get("owner_account_id") or ""),
            timeout_seconds=workflow_timeout_or_none(
                config.get("timeout_seconds"), default=0, low=0),
            space_id=ctx.space_id,
        )
        self.store.set_run_waiting_approval(ctx.run_id, node["id"])
        _audit(
            "workflow.approval.requested",
            principal_id=str(ctx.run.get("submitted_by") or ""),
            outcome="pending",
            details={
                "run_id": ctx.run_id,
                "approval_id": approval["approval_id"],
                "node_id": node["id"],
                "operation": operation,
                "expires_at": approval.get("expires_at"),
            },
            correlation_id=ctx.run_id,
        )
        _publish_event(
            "workflow.approval.requested",
            {
                "run_id": ctx.run_id,
                "approval_id": approval["approval_id"],
                "title": title,
                "operation": operation,
                **_approval_avatar_attribution(ctx.run),
            },
            correlation_id=ctx.run_id,
        )
        raise _AwaitApproval(approval["approval_id"], step["step_id"], node["id"])

    # ── 并行 ────────────────────────────────────────────────

    def _run_parallel(self, ctx: _RunContext, node: Dict[str, Any]) -> Optional[str]:
        edges = outgoing_edges(ctx.definition, node["id"])
        targets: List[str] = []
        for edge in edges:
            condition = edge.get("condition")
            if condition is None or evaluate_condition(condition, ctx.variables):
                targets.append(str(edge["to"]))
        if not targets:
            return _next_node_id(ctx.definition, node, ctx.variables)
        if len(targets) == 1:
            return targets[0]

        results: List[Tuple[str, Optional[str], Optional[NodeFailure]]] = []
        branch_step = self.store.begin_step(
            ctx.run_id,
            node=node,
            seq=ctx.next_seq(),
            inputs={"branches": targets},
        )
        # 分支总等待墙钟界：节点 config.timeout_seconds 优先（直构定义），
        # 否则环境变量 JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS（定义判定
        # TS 唯一权威会剥 parallel config，运营界走 env 不改判定面）。
        # 未设置时靠分支内节点自身超时（agent 默认 600s）；设置后超时
        # 置取消标记（分支在节点间/agent should_stop 处停），不陪等迟到分支。
        branch_timeout = _branch_timeout_seconds(node)
        pool = ThreadPoolExecutor(max_workers=min(8, len(targets)))
        try:
            if ctx.durable:
                # DBOS step 上下文经 contextvar 传播到分支线程，
                # 否则分支内 checkpoint 找不到分段上下文。
                futures = [
                    pool.submit(
                        contextvars.copy_context().run,
                        self._run_branch, ctx, target,
                    )
                    for target in targets
                ]
            else:
                futures = [pool.submit(self._run_branch, ctx, target) for target in targets]
            self._register_branch_futures(ctx.run_id, futures)
            if branch_timeout > 0:
                collected = {}
                try:
                    for future in as_completed(futures, timeout=branch_timeout):
                        collected[future] = future.result()
                except FuturesTimeout:
                    self._cancelled.add(ctx.run_id)
                    for future in futures:
                        future.cancel()
                    raise NodeFailure(
                        f"并行分支执行超时（{branch_timeout:g} 秒）未汇聚",
                        code="parallel_timeout",
                        retryable=False,
                    ) from None
                results.extend(collected[future] for future in futures)
            else:
                for future in futures:
                    results.append(future.result())
        except Exception as exc:  # noqa: BLE001
            self.store.finish_step(
                branch_step["step_id"],
                status="failed",
                error=str(exc),
                error_code=getattr(exc, "code", None) or "parallel_failed",
            )
            raise
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

        for status, _, failure in results:
            if status == "failed" and failure is not None:
                self.store.finish_step(
                    branch_step["step_id"],
                    status="failed",
                    outputs={"branches": len(targets)},
                    error=failure.message,
                    error_code=failure.code,
                )
                raise failure
        join_ids = {value for status, value, _ in results if status == "join" and value}
        ended = [item for item in results if item[0] == "end"]
        if not join_ids:
            self.store.finish_step(
                branch_step["step_id"],
                status="completed",
                outputs={"branches": len(targets), "join": None},
            )
            return None
        if len(join_ids) > 1:
            self.store.finish_step(
                branch_step["step_id"],
                status="failed",
                error="并行分支汇聚到了不同节点",
                error_code="join_mismatch",
            )
            raise NodeFailure(
                f"并行分支汇聚到了不同节点：{', '.join(sorted(join_ids))}",
                code="join_mismatch",
                retryable=False,
            )
        join_id = join_ids.pop()
        join_node = ctx.by_id.get(join_id or "")
        if join_node is None:
            raise NodeFailure(f"汇聚节点不存在：{join_id}", code="invalid_graph", retryable=False)
        mode = str((join_node.get("config") or {}).get("mode") or "all")
        if mode == "all" and ended:
            self.store.finish_step(
                branch_step["step_id"],
                status="failed",
                error="并行分支没有全部汇聚",
                error_code="join_incomplete",
            )
            raise NodeFailure(
                "并行分支没有全部汇聚到同一个 join 节点",
                code="join_incomplete",
                retryable=False,
            )
        self.store.finish_step(
            branch_step["step_id"],
            status="completed",
            outputs={"branches": len(targets), "join": join_id},
        )
        join_outputs = {
            "branches": len(targets),
            "joined": len(results) if mode == "all" else len(results) - len(ended),
            "mode": mode,
            "completed": int(time.time()),
        }
        ctx.variables["steps"][join_node["id"]] = join_outputs
        self.store.update_run_variables(ctx.run_id, ctx.variables)
        join_step = self.store.begin_step(
            ctx.run_id,
            node=join_node,
            seq=ctx.next_seq(),
            inputs={"mode": mode, "branches": len(targets)},
        )
        self.store.finish_step(join_step["step_id"], status="completed", outputs=join_outputs)
        return _next_node_id(ctx.definition, join_node, ctx.variables)

    def _run_branch(
        self, ctx: _RunContext, start: str
    ) -> Tuple[str, Optional[str], Optional[NodeFailure]]:
        try:
            node_id: Optional[str] = start
            guard = 0
            while node_id:
                guard += 1
                if guard > self._max_steps:
                    raise NodeFailure("并行分支步数超限", code="too_many_steps", retryable=False)
                if ctx.run_id in self._cancelled:
                    raise RunCancelled("运行已取消")
                node = ctx.by_id.get(node_id)
                if node is None:
                    raise NodeFailure(f"节点不存在：{node_id}", code="invalid_graph", retryable=False)
                if node["type"] == "end":
                    return ("end", None, None)
                if node["type"] == "join":
                    return ("join", node["id"], None)
                if node["type"] == "parallel":
                    node_id = self._run_parallel(ctx, node)
                    continue
                self.store.set_run_node(ctx.run_id, node["id"])
                outputs = self._execute_with_retry(ctx, node)
                ctx.variables["steps"][node["id"]] = outputs
                self.store.update_run_variables(ctx.run_id, ctx.variables)
                node_id = _next_node_id(ctx.definition, node, ctx.variables)
            return ("end", None, None)
        except NodeFailure as exc:
            return ("failed", None, exc)
        except _AwaitApproval:
            return (
                "failed",
                None,
                NodeFailure(
                    "并行分支内的人工审批暂不支持，请把审批节点移到并行之外",
                    code="approval_in_parallel",
                    retryable=False,
                ),
            )
        except RunCancelled as exc:
            return ("failed", None, NodeFailure(str(exc) or "运行已取消", code="cancelled", retryable=False))

    # ── 审批结果 → 驱动流程 ─────────────────────────────────

    def apply_approval_decision(
        self,
        approval_id: str,
        *,
        decision: str,
        decided_by: str,
        comment: str = "",
    ) -> Dict[str, Any]:
        """Decide an approval — FAIL CLOSED on the audit write (Phase 1 item 2).

        Order (two databases admit no single atomic transaction):
          1. WRITE-AHEAD: the ``workflow.approval.decided`` audit row lands
             first (with retry/backoff; a crash-residue row is reused, never
             duplicated). If it ultimately fails, raise StoreError 503
             ``audit_unavailable`` BEFORE any state change — the approval
             stays pending, nothing executes, the caller retries.
          2. State commit: ``store.decide_approval`` (atomic pending-check
             + UPDATE; a re-decide raises 409, so execution is exactly-once).
          3. Drive the run (finish step / finish or resume run).
        Kill -9 windows after this change: before (1) nothing happened;
        between (1) and (2) an orphan decided event sits on the chain with
        the approval still pending (reconciliation reports it; the retry
        reuses the row); after (2) decision + audit are both present.
        NEVER decided-without-audit — that was the #27-3 loss.
        The returned ``"audit"`` dict carries the durable receipt
        (``receipt``: event_id + event_hash + link_hash); the gateway
        returns it to the caller as ``audit_receipt``.
        """
        if decision not in ("approved", "rejected"):
            raise StoreError(400, "invalid_decision", "审批结论只能是 approved 或 rejected")
        if workflow_id_or_none(approval_id) is None \
                or not workflow_label_or_none(decided_by) \
                or workflow_text_or_none(comment) is None:
            raise StoreError(400, "invalid_decision_shape",
                             "审批决定形状不合法")
        with self._decide_lock:
            current = self.store.get_approval(approval_id)
            if current is None:
                raise StoreError(404, "approval_not_found", "审批不存在")
            if current["status"] != "pending":
                raise StoreError(
                    409,
                    "approval_already_decided",
                    f"该审批已是 {current['status']}，不能重复处理",
                )
            if str(current.get("kind") or "") == "ai_gate":
                # B21 single ledger, separate counting authority: gate
                # rows live in workflow_approvals but only
                # ProbationGate.decide may decide them (streak/promotion
                # counting). Direct engine decision would bypass it.
                raise StoreError(
                    409,
                    "gate_approval_not_decidable_here",
                    "闸门审批（apr_*）请走 /v1/gate-approvals 决定，"
                    "本面不直批（试用期计数不绕过）",
                )
            if str(current.get("kind") or "") == "host_command":
                # B21 remainder: host-command rows live in the same
                # ledger but only ApprovalInterface may decide them
                # (request fingerprint + one-shot consume + no
                # self-approval). Direct engine decision would mint
                # a grant the broker never fingerprint-matches.
                raise StoreError(
                    409,
                    "host_approval_not_decidable_here",
                    "主机命令审批请走主机命令批准入口决定，"
                    "本面不直批（指纹/一次性消费不绕过）",
                )
            from src.common.expiry import epoch_expired

            if epoch_expired(current.get("expires_at")):
                # 过期预检必须在写决定审计之前：旧顺序先落审计再由
                # store 判过期，注定失败的决定留孤儿 decided 事件。
                raise StoreError(
                    409,
                    "approval_expired",
                    "该审批已超时自动失效，不能再处理",
                )
            run_id = str(current["run_id"] or "")
            node_id = str(current["node_id"] or "")
            step_id = str(current["step_id"] or "")
            if run_id and self.store.get_run(run_id) is None:
                raise StoreError(404, "run_not_found", f"运行实例不存在：{run_id}")
            # 1. Write-ahead audit row — BEFORE the state commit.
            audit = _audit(
                _AUDIT_DECIDE_ACTION,
                principal_id=decided_by,
                outcome="success" if decision == "approved" else "deny",
                details={
                    "run_id": run_id,
                    "approval_id": approval_id,
                    "kind": current.get("kind", ""),
                    "ref_id": current.get("ref_id", ""),
                    "node_id": node_id,
                    "decision": decision,
                    "comment": comment,
                    "submitted_by": current.get("submitted_by", ""),
                    "operation": current.get("operation", ""),
                },
                correlation_id=run_id or approval_id,
            )
            if not audit["ok"]:
                raise StoreError(
                    503,
                    "audit_unavailable",
                    "审批决定未执行：审计事件写失败（"
                    f"{audit['error']}），请稍后重试。决定未落库，可原样重试。",
                )
            # 2. State commit (atomic; re-checks pending, 409 on a race).
            approval = self.store.decide_approval(
                approval_id, decision=decision, decided_by=decided_by, comment=comment
            )
            # FULLMARKS Phase 4：决定已原子提交（exactly-once），此处才计入
            # /v1/metrics 的审批决定计数；审计先行失败/409 重放均不计。
            try:
                from ..gateway.metrics_counters import note_approval_decision
                from ..logging_config import log_event

                note_approval_decision(decision)
                # 审批决定是关键事件，必须有结构化事件（与计数同一临界区）。
                log_event(
                    logger, "approval.decision",
                    f"审批决定：{approval_id} -> {decision}（{decided_by}）",
                    approval_id=approval_id,
                    decision=decision,
                    decided_by=decided_by,
                    run_id=run_id,
                )
            except Exception:  # noqa: BLE001 - 计数/事件失败绝不拖垮决定流程
                pass
            # 审批决定真生产者：带员工归属时适配层发 approval.granted/
            # rejected 解除 awaiting_approval 锁定（delegate/human
            # decision 此前只进不出，员工卡死等待审批）。无归属事件
            # 适配层丢弃计数，不猜员工。
            _decided_run = self.store.get_run(run_id) if run_id else None
            _publish_event(
                "workflow.approval.decided",
                {
                    "run_id": run_id,
                    "approval_id": approval_id,
                    "decision": decision,
                    "operation": str(current.get("operation") or ""),
                    **_approval_avatar_attribution(_decided_run),
                },
                correlation_id=run_id or approval_id,
            )
        if not run_id:
            # 临时卡片 / 计划审批不挂任何工作流运行：决定已落库（计划状态已在
            # decide_approval 里同事务同步），不找运行、不续跑。
            result = {"approval": approval, "run": None, "audit": audit}
            # F 线 Skill 草稿链：kind=skill_draft 的决定在此落到草稿
            # （批准注册为可用 Skill / 拒绝留痕）。决定与审计已提交，
            # 注册失败只留痕不回滚审批，技能保持未生效，可经直批
            # 端点重试——绝不出现已批准却半生效的技能。
            if str(current.get("kind") or "") == "skill_draft" and str(
                current.get("ref_id") or ""
            ):
                try:
                    from src.gateway.skill_draft_chain import (
                        apply_approval_decision_to_draft,
                    )

                    result["skill_draft"] = apply_approval_decision_to_draft(
                        str(current["ref_id"]),
                        decision=decision,
                        decided_by=decided_by,
                        approval_id=approval_id,
                        comment=comment,
                    )
                except Exception as exc:  # noqa: BLE001 - 留痕不回滚决定
                    logger.exception(
                        "skill draft decision apply failed: %s", approval_id
                    )
                    result["skill_draft_error"] = (
                        f"{type(exc).__name__}: {exc}"
                    )
                    try:
                        from src.gateway.skill_store import SkillStore

                        SkillStore().set_metadata(
                            str(current["ref_id"]),
                            {
                                "approval_status": "decision_apply_failed",
                                "decision_error": result["skill_draft_error"],
                            },
                        )
                    except Exception:  # noqa: BLE001
                        logger.exception(
                            "skill draft decision error stamp failed: %s",
                            approval_id,
                        )
            # V3-V10 收口分片 B：review escalate 裁决回落任务账本
            # （批准=完成/拒绝=打回 running，清 human_hold）；进化
            # 高风险 deploy 发布门裁决回落 EvolutionEngine（批准才
            # 真应用，拒绝不应用）。决定与审计已提交，应用失败只
            # 留痕不回滚审批（同 skill_draft 先例），任务/实验保持
            # 原态可重试，绝不假装已推进。
            _kind = str(current.get("kind") or "")
            _ref = str(current.get("ref_id") or "")
            if _kind in ("review_escalation", "task_review") and _ref:
                try:
                    from src.gateway.review_orchestration import (
                        apply_escalation_decision,
                    )

                    result["review_escalation"] = apply_escalation_decision(
                        _ref, decision=decision, decided_by=decided_by,
                        approval_id=approval_id, comment=comment,
                        space_id=str(current.get("space_id") or ""))
                except Exception as exc:  # noqa: BLE001 - 留痕不回滚决定
                    logger.exception(
                        "review escalation apply failed: %s", approval_id)
                    result["review_escalation_error"] = (
                        f"{type(exc).__name__}: {exc}")
            if _kind == "evolution_deploy" and _ref:
                try:
                    from src.gateway.evolution_api import (
                        apply_deploy_gate_decision,
                    )

                    result["evolution_deploy"] = apply_deploy_gate_decision(
                        _ref, decision=decision, decided_by=decided_by,
                        approval_id=approval_id, comment=comment)
                except Exception as exc:  # noqa: BLE001 - 留痕不回滚决定
                    logger.exception(
                        "evolution deploy gate apply failed: %s",
                        approval_id)
                    result["evolution_deploy_error"] = (
                        f"{type(exc).__name__}: {exc}")
            return result
        run = self.store.get_run(run_id)
        if run is None:
            raise StoreError(404, "run_not_found", f"运行实例不存在：{run_id}")
        definition = run["definition"]
        node = node_by_id(definition, node_id)
        outputs = {
            "outcome": decision,
            "approval_id": approval_id,
            "decided_by": decided_by,
            "comment": comment,
            "decided_at": approval.get("decided_at"),
        }
        variables = run.get("variables") or {}
        if not isinstance(variables.get("steps"), dict):
            variables["steps"] = {}
        variables["steps"][node_id] = outputs
        self.store.update_run_variables(run_id, variables)

        if decision != "approved":
            self.store.finish_step(
                step_id,
                status="rejected",
                outputs=outputs,
                error=f"审批被 {decided_by} 拒绝" + (f"：{comment}" if comment else ""),
                error_code="approval_rejected",
            )
            self.store.finish_run(
                run_id,
                status="cancelled",
                outcome="rejected",
                error=f"审批被 {decided_by} 拒绝" + (f"：{comment}" if comment else ""),
                error_code="approval_rejected",
            )
            _publish_event(
                "workflow.run.cancelled",
                {"run_id": run_id, "reason": "approval_rejected"},
                correlation_id=run_id,
            )
            result = dict(self.store.get_run(run_id) or run)
            result["audit"] = audit
            return result

        self.store.finish_step(step_id, status="completed", outputs=outputs)
        if node is None:
            raise StoreError(409, "invalid_graph", f"审批节点的定义已缺失：{node_id}")
        next_id = _next_node_id(definition, node, variables)
        if next_id is None:
            self.store.finish_run(run_id, status="completed", outcome="completed")
            self._feed_workflow_retrospective(run_id)
            result = dict(self.store.get_run(run_id) or run)
            result["audit"] = audit
            return result
        self.store.mark_run_running(run_id, current_node_id=next_id)
        if self._is_durable_run(run):
            self.store.set_run_durable_segment(
                run_id,
                segment=int(run.get("durable_segment") or 0) + 1,
                segment_start=next_id,
            )
        if not self._spawn_advance(
                run_id, next_id, f"workflow-{run_id}-resume"):
            # 决定已提交、分段已登记：满员不假装已续跑，恢复路径
            # 后续可重驱同一分段（不重复决定）。
            logger.warning(
                "workflow resume deferred busy: %s", run_id)
        result = dict(self.store.get_run(run_id) or run)
        result["audit"] = audit
        return result

    # ── 超时 / 取消 ─────────────────────────────────────────

    def expire_overdue(self, *, now: Optional[float] = None) -> List[str]:
        judged_now = None if now is None else workflow_now_or_none(now)
        if now is not None and judged_now is None:
            raise StoreError(400, "invalid_now", "过期扫描时刻形状不合法")
        expired = self.store.expire_overdue_approvals(now=judged_now)
        affected: List[str] = []
        for approval in expired:
            if not approval:
                continue
            run_id = str(approval["run_id"])
            step_id = str(approval["step_id"])
            try:
                if run_id:
                    self.store.finish_step(
                        step_id,
                        status="failed",
                        outputs={"outcome": "expired", "approval_id": approval["approval_id"]},
                        error="审批超时自动失效",
                        error_code="approval_expired",
                    )
                    self.store.finish_run(
                        run_id,
                        status="cancelled",
                        outcome="expired",
                        error="审批超时自动失效，流程已终止",
                        error_code="approval_expired",
                    )
                # run_id 为空的是临时卡片：过期只置状态，不终结任何运行。
                # 超时默认拒绝：卡片过期即什么都没执行，聊天里由调用方如实说明。
                # Skill 草稿卡过期：草稿仍在待审队列未生效，标 expired
                # 留痕，Hughes 可经直批端点处理（不自动拒绝草稿本身）。
                if str(approval.get("kind") or "") == "skill_draft" and str(
                    approval.get("ref_id") or ""
                ):
                    try:
                        from src.gateway.skill_store import SkillStore

                        SkillStore().set_metadata(
                            str(approval["ref_id"]),
                            {"approval_status": "expired"},
                        )
                    except Exception:  # noqa: BLE001
                        logger.exception(
                            "skill draft expire stamp failed: %s",
                            approval.get("approval_id"),
                        )
                _audit(
                    "workflow.approval.expired",
                    principal_id="system",
                    outcome="deny",
                    details={
                        "run_id": run_id,
                        "approval_id": approval["approval_id"],
                        "kind": approval.get("kind", ""),
                        "expires_at": approval.get("expires_at"),
                    },
                    correlation_id=run_id or str(approval["approval_id"]),
                )
                _publish_event(
                    "workflow.approval.expired",
                    {"run_id": run_id,
                     "approval_id": approval["approval_id"],
                     **_approval_avatar_attribution(
                         self.store.get_run(run_id) if run_id else None)},
                    correlation_id=run_id or str(approval["approval_id"]),
                )
                affected.append(run_id or str(approval["approval_id"]))
            except Exception:  # noqa: BLE001 - 单条失败不阻断其它过期
                logger.exception("expire approval failed: %s", approval.get("approval_id"))
        return affected

    def cancel_run(self, run_id: str, *, cancelled_by: str, reason: str = "") -> Dict[str, Any]:
        if workflow_id_or_none(run_id) is None \
                or not workflow_label_or_none(cancelled_by) \
                or workflow_text_or_none(reason) is None:
            raise StoreError(400, "invalid_cancel_shape", "取消形状不合法")
        run = self.store.get_run(run_id)
        if run is None:
            raise StoreError(404, "run_not_found", "运行实例不存在")
        if run["status"] in TERMINAL_RUN_STATUSES:
            raise StoreError(409, "run_finished", f"运行已结束（{run['status']}），不能取消")
        self._cancelled.add(run_id)
        message = f"被 {cancelled_by} 取消" + (f"：{reason}" if reason else "")
        self.store.cancel_pending_approvals(run_id, comment=message)
        current = run.get("current_node_id")
        if current:
            step = self.store.get_step_by_node(run_id, str(current))
            if step and step["status"] in ("running", "waiting_approval", "pending"):
                self.store.finish_step(
                    step["step_id"], status="cancelled", error=message, error_code="cancelled"
                )
        self.store.finish_run(
            run_id, status="cancelled", outcome="cancelled", error=message, error_code="cancelled"
        )
        _audit(
            "workflow.run.cancelled",
            principal_id=cancelled_by,
            outcome="deny",
            details={"run_id": run_id, "reason": reason},
            correlation_id=run_id,
        )
        _publish_event(
            "workflow.run.cancelled", {"run_id": run_id, "reason": reason}, correlation_id=run_id
        )
        if self._is_durable_run(run) and durable_is_enabled():
            # store 已是取消真相；DBOS 分段取消是 best-effort，
            # 在途 attempt 返回后 body 终态守卫也不会覆写。
            cancel_durable_segment(
                space_id=str(run.get("space_id") or ""),
                run_id=run_id,
                segment=workflow_segment_or_none(run.get("durable_segment")),
                db_dir=self._durable_db_dir_resolved(),
            )
        return self.store.get_run(run_id) or run

    # ── 失败收尾 ────────────────────────────────────────────

    def _finish_failed(self, run_id: str, failure: NodeFailure) -> None:
        run = self.store.get_run(run_id) or {}
        current = run.get("current_node_id")
        if current:
            step = self.store.get_step_by_node(run_id, str(current))
            if step and step["status"] in ("running", "waiting_approval", "pending"):
                self.store.finish_step(
                    step["step_id"],
                    status="failed",
                    error=failure.message,
                    error_code=failure.code,
                )
        self.store.finish_run(
            run_id,
            status="failed",
            outcome="failed",
            error=failure.message,
            error_code=failure.code,
        )
        _audit(
            "workflow.run.failed",
            principal_id=str(run.get("submitted_by") or ""),
            outcome="failure",
            details={"run_id": run_id, "error": failure.message, "code": failure.code},
            correlation_id=run_id,
        )
        _publish_event(
            "workflow.run.failed",
            {"run_id": run_id, "error": failure.message, "code": failure.code},
            correlation_id=run_id,
        )
        self._feed_workflow_retrospective(run_id)

    def _finish_cancelled(self, run_id: str, message: str, *, code: str) -> None:
        self.store.finish_run(
            run_id, status="cancelled", outcome="cancelled", error=message, error_code=code
        )


# ── 单例 ─────────────────────────────────────────────────────

_runtime: Optional[WorkflowRuntime] = None
_runtime_lock = threading.Lock()


def get_workflow_runtime() -> WorkflowRuntime:
    global _runtime
    if _runtime is None:
        with _runtime_lock:
            if _runtime is None:
                _runtime = WorkflowRuntime()
    return _runtime


def reset_workflow_runtime() -> None:
    global _runtime
    with _runtime_lock:
        _runtime = None
