"""Agent Runtime — Goal→Plan→Execute→Observe→Evaluate→Memory orchestration.

This is an ADDITIVE orchestration layer on top of the existing, verified kernels.
It does NOT replace or modify :class:`ExecutionEngine` (the SSOT execution
orchestrator in ``src/kernels/execution/__init__.py``). It composes:

* ``ExecutionEngine`` — execution kernel, SSOT for task execution (reused, not forked)
* ``Evaluator``       — evaluation kernel; previously an orphan, wired in here
* ``MemoryKernel``    — memory kernel; persistence of runs / learnings
* ``EventBus``        — event kernel; synchronous, inline dispatch

Design constraints (project mandate):
  * No existing public API is removed or renamed.
  * All changes are rollbackable (one new file + one 3-line guard in the engine).
  * Reuse, don't duplicate: ``src/ai/goal_task_graph.py`` stays off-path (non-SSOT).

See ``docs/AGENT-RUNTIME-DESIGN.md`` for the full design (Phase 3).
"""

from __future__ import annotations

import logging
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src.kernels.execution import (
    ExecutionEngine,
    ExecutionContext,
    Goal,
    CapabilityExecutor,
    GoalCancelled,
)
from src.kernels.evaluation import (
    EvaluationOutcome,
    EvaluationResult,
    FeedbackType,
    get_evaluator,
)
from .llm_support import (
    compose_execution_summary,
    default_generate,
    failure_summary,
    goal_requires_artifact,
    task_output_facts,
)
from src.kernels.memory import (
    MemoryKernel,
    MemoryScope,
    MemoryTier,
    get_memory_kernel,
)
from .runtime_scope import bind_space_scope
from src.common.cancel_value import (
    cancel_label_or_none as _cancel_label_or_none,
    stop_event_or_none as _stop_event_or_none,
)
from src.common.agent_value import (
    agent_id_or_none as _agent_id_or_none,
    bounded_text as _bounded_text,
    clean_record as _clean_record,
    employee_name_or_none as _employee_name_or_none,
    goal_text_or_none as _goal_text_or_none,
    replan_bound as _replan_bound,
    run_id_or_none as _run_id_or_none,
    scope_or_none as _scope_or_none,
    space_id_or_none as _space_id_or_none,
    trace_text_or_none as _trace_text_or_none,
)
from src.kernels.event import (
    Event,
    EventScope,
    subscribe_event,
)

# Engine-published event types we observe to build the Execution Trace.
_OBSERVED_EVENTS = (
    "execution_started",
    "task_started",
    "task_completed",
    "task_retrying",
    "task_failed",
    "execution_completed",
    "execution_resumed",
)


class AgentRunState(str, Enum):
    """Goal-level lifecycle state machine (user's 7-state requirement).

    Individual task states still live in ``TaskStatus`` (PENDING/PLANNED/RUNNING/
    COMPLETED/FAILED/...). ``WAITING`` and ``VERIFYING`` are runtime-derived
    observations, intentionally NOT added to ``TaskStatus`` so no existing API
    is touched.
    """

    CREATED = "created"
    PLANNING = "planning"
    EXECUTING = "executing"
    WAITING = "waiting"        # derived: dependency not yet satisfied
    VERIFYING = "verifying"    # derived: during Evaluator.evaluate
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TraceEntry:
    """A single observed event in the execution trace."""

    task_id: Optional[str]
    event_type: str
    ts: datetime
    capability: Optional[str] = None
    decision: Optional[str] = None
    tool_call: Optional[Dict[str, Any]] = None
    model_call: Optional[Dict[str, Any]] = None
    output: Any = None
    error: Optional[str] = None
    correlation_id: Optional[str] = None


@dataclass
class ExecutionTrace:
    """Ordered, correlation-scoped record of what the agent actually did."""

    correlation_id: str
    entries: List[TraceEntry] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)

    def add(self, entry: TraceEntry) -> None:
        with self._lock:
            self.entries.append(entry)

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            # Tampered entries/event types crashed the summary
            # and secret errors rode it (agent-check-b).
            entries = self.entries if type(self.entries) is list else []
            by_type: Dict[str, int] = {}
            errors: List[str] = []
            count = 0
            for e in entries[:100000]:
                event_type = _trace_text_or_none(
                    getattr(e, "event_type", None), 128)
                if event_type is None:
                    continue
                count += 1
                by_type[event_type] = by_type.get(event_type, 0) + 1
                error = _trace_text_or_none(getattr(e, "error", None))
                if error and len(errors) < 100:
                    errors.append(error)
            return {
                "correlation_id": _run_id_or_none(
                    self.correlation_id) or "",
                "event_count": count,
                "by_type": by_type,
                "errors": errors,
            }


class AgentObserver:
    """Subscribes to EventBus for one correlation_id and builds an ExecutionTrace.

    The handler is intentionally defensive: ``EventBus.publish`` runs handlers
    *synchronously and swallows exceptions into DeadLetter* (see
    ``src/kernels/event/__init__.py:150``), so a raising handler would silently
    lose the event. We never raise.
    """

    def __init__(self, correlation_id: str) -> None:
        self.correlation_id = correlation_id
        self.trace = ExecutionTrace(correlation_id=correlation_id)
        self._sub_ids: List[str] = []

    def subscribe(self) -> None:
        # Subscribe at the widest scope (L7) so we receive every event
        # regardless of the goal's own scope. EventBus filters
        # `subscription_scope < event_scope` (see src/kernels/event/__init__.py:102),
        # so a narrow L0 subscription would silently drop L1+ events. The
        # correlation_id filter already restricts us to this goal's chain.
        for event_type in _OBSERVED_EVENTS:
            sid = subscribe_event(
                event_type,
                self._on_event,
                scope=EventScope.L7,
                correlation_id=self.correlation_id,
            )
            self._sub_ids.append(sid)

    def unsubscribe(self) -> None:
        # Best-effort cleanup; EventBus is process-global.
        try:
            from src.kernels.event import get_event_bus

            bus = get_event_bus()
            for sid in self._sub_ids:
                try:
                    bus.unsubscribe(sid)
                except Exception:
                    pass
        except Exception:
            pass
        self._sub_ids.clear()

    def _on_event(self, event: Event) -> None:
        try:
            # Exact dict only: a list payload lost the event,
            # container ids and secret errors rode the trace
            # (agent-check-b).
            raw = getattr(event, "data", None)
            data = raw if type(raw) is dict else {}
            event_type = _trace_text_or_none(
                getattr(event, "type", None), 128)
            if event_type is None:
                return
            entry = TraceEntry(
                task_id=_run_id_or_none(data.get("task_id")),
                event_type=event_type,
                ts=getattr(event, "timestamp", None),
                capability=_employee_name_or_none(
                    data.get("name") or data.get("capability_id")),
                decision=event_type,
                output=_clean_record(data),
                correlation_id=_run_id_or_none(
                    getattr(event, "correlation_id", None)),
            )
            if event_type == "task_failed":
                entry.error = _trace_text_or_none(data.get("error"))
            self.trace.add(entry)
        except Exception:
            # Swallow: never break the synchronous EventBus dispatch.
            pass


def _record_employee(
    task: Any,
    resolver: Optional[Callable[[str], Optional[str]]],
    pinned_agent: Optional[str],
) -> Optional[str]:
    """Who really did this task, as recordable evidence.

    On a pinned (user-named) run the decomposer may already have stamped the
    task with *someone else's* name; the pinned agent resolved against the live
    roster is the only truthful source. No resolver => no name, never a guess.
    """
    # Judged identities only: container/secret names rode the
    # summary as who-did-it evidence (agent-check-b).
    pinned = _agent_id_or_none(pinned_agent)
    if pinned_agent:
        if pinned is None or not callable(resolver):
            return None
        try:
            return _employee_name_or_none(resolver(pinned))
        except Exception:  # noqa: BLE001 - unresolvable claim => no name
            return None
    try:
        employee = getattr(task, "assigned_employee", None)
        agent_id = getattr(task, "assigned_agent", None)
    except Exception:
        return None
    judged_employee = _employee_name_or_none(employee)
    if judged_employee:
        return judged_employee
    judged_agent = _agent_id_or_none(agent_id)
    if judged_agent and callable(resolver):
        try:
            return _employee_name_or_none(resolver(judged_agent))
        except Exception:  # noqa: BLE001 - unresolvable claim => no name
            return None
    return None


@dataclass
class AgentRunResult:
    """Outcome of one ``run_goal`` (or ``replan``/``recover``) call."""

    goal_id: str
    correlation_id: str
    state: AgentRunState
    context: Optional[ExecutionContext]
    evaluation: Optional[EvaluationResult]
    trace: ExecutionTrace
    memory_keys: List[str] = field(default_factory=list)
    persist_errors: List[str] = field(default_factory=list)
    replan_count: int = 0
    replan_suggested: bool = False
    error: Optional[str] = None
    #: 派活前的能力边界提示（例如"需要写文件但 file_write 不可用"）。这些
    #: 提示在执行开始前就产生并上报，不能等跑完再解释。
    preflight_notices: List[str] = field(default_factory=list)
    #: 本次任务计划是谁拆的：model / model_retry / keyword。
    #: None 表示这次运行没有经过拆解器（例如单任务重试），不能假装是模型拆的。
    decomposition_source: Optional[str] = None


class AgentRuntime:
    """Orchestrates a full agent run by composing the existing kernels.

    The engine remains the SSOT for execution; this class adds the Observer,
    Evaluator wiring, MemoryUpdate, and the replan/rollback hooks that were
    previously no-ops or orphans.
    """

    def __init__(
        self,
        scope: str = "L1",
        capability_executor: Optional[CapabilityExecutor] = None,
        journal: Any = None,
        evaluator: Optional[Any] = None,
        memory: Optional[MemoryKernel] = None,
        max_replans: int = 2,
        executable_capabilities: Optional[Any] = None,
        artifact_index: Any = None,
        enable_model_planning: bool = False,
        model_generator: Optional[Callable[[str], str]] = None,
        space_id: str = "",
    ) -> None:
        # Judged shapes (agent-check-b): garbage scope reads
        # the documented L1 default, never a wider scope; a
        # container space_id str()-ified into a repr Space and
        # a shadow spelling addressed a second bucket.
        self.scope = _scope_or_none(scope) or "L1"
        #: B-11：运行记忆所属 Space；空 = global_legacy 桶（不进
        #: 任何 Space，学习指令也不跨 Space 生效）。
        judged_space = _space_id_or_none(space_id)
        if judged_space is None:
            raise ValueError("invalid space_id")
        self.space_id = judged_space
        scope = self.scope
        self.engine = ExecutionEngine(
            scope=scope,
            capability_executor=capability_executor,
            journal=journal,
            artifact_index=artifact_index,
        )
        # Capability provider for both the planner contract and the LLM planner.
        provider = None
        if executable_capabilities is not None:
            provider = (
                executable_capabilities
                if callable(executable_capabilities)
                else lambda: executable_capabilities
            )
        # Kept for the *preflight* check: before a goal runs we can already tell
        # the user "this needs file_write / network_bus, and it is not available".
        self._capability_provider: Optional[Callable[[], Any]] = provider

        # Model-first decomposition (opt-in). It sits INSIDE the executable-aware
        # wrapper below, so a model plan is still validated against the real
        # capability registry before any task runs. Every failure inside the
        # LLM planner degrades to the deterministic keyword plan.
        # Exact True only: "false" used to enable model planning.
        self.enable_model_planning = enable_model_planning is True
        enable_model_planning = self.enable_model_planning
        self._model_generator: Optional[Callable[[str], str]] = (
            model_generator
            if model_generator is not None
            else (default_generate if enable_model_planning else None)
        )
        self._llm_decomposer = None
        if enable_model_planning:
            from .llm_decomposer import LLMTaskDecomposer

            self._llm_decomposer = LLMTaskDecomposer(
                self.engine.decomposer,
                generator=self._model_generator,
                capability_provider=provider,
                space_id=self.space_id,
            )
            self.engine.decomposer = self._llm_decomposer

        # Planner ↔ executor contract (2026-10-04). Opt-in: a set of capability
        # ids, or a zero-arg callable returning them. When supplied, the plan is
        # validated BEFORE any task runs, so a goal needing an unregistered
        # capability fails fast with a named reason instead of executing part of
        # the work and failing afterwards. Unsupplied => unchanged behaviour.
        if provider is not None:
            from .planner_contract import ExecutableAwareDecomposer

            self.engine.decomposer = ExecutableAwareDecomposer(
                self.engine.decomposer, capability_provider=provider
            )
        self.evaluator = evaluator or get_evaluator()
        self.memory = memory or get_memory_kernel()
        self.max_replans = _replan_bound(max_replans)
        #: agent id → 员工名。网关注入后，汇总才能写清"谁做了什么"；未注入时
        #: 汇总只用 agent id（不编造员工名）。
        self.agent_employee_resolver: Optional[Callable[[str], Optional[str]]] = None
        # Remember the goal text for each goal_id so ``replan``/``recover`` can
        # actually re-run the *same* goal (deterministic task names -> the
        # engine's journal resumes completed tasks). Guarded by no lock: a
        # runtime drives one goal at a time through ``run_goal``.
        self._goal_texts: Dict[str, str] = {}
        # Per-goal stop flags (threading.Event) for cooperative cancellation.
        # Keyed by goal_id; set by :meth:`request_stop` so the execution loop
        # can abort a running goal cleanly.
        self._stop_events: Dict[str, threading.Event] = {}
        # Route the evaluation kernel's ``execute_replan`` action to a real
        # re-execution instead of a status flip. The evaluation kernel stays
        # layering-clean: it only holds a callable.
        try:
            self.evaluator.set_replan_executor(self._replan_for_evaluator)
        except Exception:
            # A non-Evaluator (e.g. a test double) may not implement the hook.
            pass

    # ------------------------------------------------------------------ #
    # Public entry point
    # ------------------------------------------------------------------ #
    def run_goal(self, goal_text: str, *args: Any, **kwargs: Any) -> AgentRunResult:
        """Run one goal under the bound runtime Space scope (Hermes core).

        The scope is bound for the whole run so every downstream reader
        (memory, events, tools) sees the same Space/agent; a run attempted
        inside a different Space's scope is refused fail-closed
        (``ScopeSwitchRefused``) before any planning or execution.
        """
        agent_id = _agent_id_or_none(kwargs.get("pinned_agent")) \
            or _agent_id_or_none(kwargs.get("avatar_agent_id")) or "jarvis"
        with bind_space_scope(self.space_id, agent_id=agent_id,
                              system_reason="agent goal run"):
            return self._run_goal_bound(goal_text, *args, **kwargs)

    def _run_goal_bound(
        self,
        goal_text: str,
        *,
        goal_id: Optional[str] = None,
        scope: Optional[str] = None,
        plan_mode: str = "auto",
        verification_criteria: Optional[Dict[str, Any]] = None,
        persist: bool = True,
        correlation_id: Optional[str] = None,
        stop_event: Optional[threading.Event] = None,
        on_task_progress: Optional[Callable[[List[Dict[str, Any]]], None]] = None,
        pinned_agent: Optional[str] = None,
        only_task_name: Optional[str] = None,
        only_task_names: Optional[Sequence[str]] = None,
        pinned_tasks: Optional[Sequence[Dict[str, Any]]] = None,
        on_notice: Optional[Callable[[str], None]] = None,
        avatar_agent_id: Optional[str] = None,
    ) -> AgentRunResult:
        """Run one goal end-to-end: plan → execute → evaluate → (persist).

        Failure recovery is *reported* via ``replan_suggested``; call
        :meth:`replan` explicitly to act on it (avoids hidden recursion / loops).

        ``stop_event`` is an optional :class:`threading.Event` (keyed by
        ``goal_id``); when it is set, the execution loop raises
        :class:`GoalCancelled` and this returns a CANCELLED result -- a real,
        cooperative abort rather than a faked stop.
        """
        scope = _scope_or_none(scope) or self.scope
        # Judged entry shapes (agent-check-b): a list goal_id
        # crashed the caller before the try, a container/secret
        # goal str()-ified into execution and memory, and
        # persist="false" persisted.  Garbage refuses honestly
        # as FAILED without executing anything.
        judged_goal = _goal_text_or_none(goal_text)
        judged_goal_id = _run_id_or_none(goal_id) if goal_id else None
        judged_correlation = _run_id_or_none(correlation_id) \
            if correlation_id else None
        if judged_goal is None \
                or (goal_id and judged_goal_id is None) \
                or (correlation_id and judged_correlation is None):
            safe_id = judged_goal_id or str(uuid.uuid4())[:8]
            safe_corr = judged_correlation or str(uuid.uuid4())
            return AgentRunResult(
                goal_id=safe_id,
                correlation_id=safe_corr,
                state=AgentRunState.FAILED,
                context=None,
                evaluation=self._failed_evaluation(
                    safe_id, safe_corr,
                    "未完成：目标或运行标识不合法，本次没有执行。",
                    "invalid goal or run identity"),
                trace=ExecutionTrace(correlation_id=safe_corr),
                error="invalid goal or run identity",
            )
        goal_text = judged_goal
        goal_id = judged_goal_id or str(uuid.uuid4())[:8]
        correlation_id = judged_correlation or str(uuid.uuid4())
        persist = persist is True
        pinned_agent = _agent_id_or_none(pinned_agent)
        avatar_agent_id = _agent_id_or_none(avatar_agent_id)
        if not isinstance(self._goal_texts, dict):
            self._goal_texts = {}
        if not isinstance(self._stop_events, dict):
            self._stop_events = {}
        while len(self._goal_texts) >= 1000:
            self._goal_texts.pop(next(iter(self._goal_texts)), None)
        self._goal_texts[goal_id] = goal_text
        if stop_event is None or not hasattr(stop_event, "is_set"):
            stop_event = threading.Event()
        self._stop_events[goal_id] = stop_event

        observer = AgentObserver(correlation_id)
        observer.subscribe()
        # 能力边界前置：在拆解/执行之前就把"做不到的事"说清楚。跑完再解释
        # 会被用户当成事后找借口，而且会让人误以为已经做了。
        preflight_notices = self._preflight_capability_notices(goal_text)
        if callable(on_notice):
            for notice in preflight_notices:
                try:
                    on_notice(notice)
                except Exception:  # noqa: BLE001 - 通知失败不能拖垮目标
                    pass
        state = AgentRunState.CREATED
        decomposition_source: Optional[str] = None
        # 取消时也要把已经跑出来的任务快照交回调用方；不能因为异常路径就丢。
        ctx: Optional[ExecutionContext] = None
        try:
            state = AgentRunState.PLANNING
            goal = Goal(
                id=goal_id,
                natural_language=goal_text,
                scope=scope,
                correlation_id=correlation_id,
            )

            # --- MEMORY RECALL: apply learned directives before planning ---
            # This is what makes memory CAUSAL, not just a write-only log.
            # Learned directives (e.g. "NEVER write files") can change the
            # outcome of a run. Without this step, memory is decorative.
            blocked_reason = self._check_learning_blockers(goal, scope)
            if blocked_reason is not None:
                # The run is blocked by a learned directive. Return a
                # FAILED result honestly — the memory changed the outcome.
                state = AgentRunState.FAILED
                blocked_error = f"blocked by learned directive: {blocked_reason}"
                return AgentRunResult(
                    goal_id=goal_id,
                    correlation_id=correlation_id,
                    state=state,
                    context=None,
                    evaluation=self._failed_evaluation(
                        goal_id,
                        correlation_id,
                        "未完成：本次执行被已记住的规则阻止。"
                        "本次没有生成任何文件，也没有任何可交付的产物路径。"
                        "请调整目标或修改该规则后重试。",
                        blocked_error,
                    ),
                    trace=observer.trace,
                    memory_keys=[],
                    persist_errors=[],
                    error=blocked_error,
                    preflight_notices=preflight_notices,
                )

            state = AgentRunState.EXECUTING
            ctx = self.engine.execute_goal(
                goal,
                plan_mode=plan_mode,
                verification_criteria=verification_criteria,
                stop_event=stop_event,
                on_task_progress=on_task_progress,
                pinned_agent=pinned_agent,
                avatar_agent_id=avatar_agent_id,
                only_task_name=only_task_name,
                only_task_names=only_task_names,
                pinned_tasks=pinned_tasks,
            )
            decomposition_source = _trace_text_or_none(
                goal.metadata.get("decomposition_source")
                if isinstance(goal.metadata, dict) else None, 64)
            if decomposition_source is None and not self.enable_model_planning:
                # 未启用模型拆解时，计划只可能来自关键词拆解器；这不是"未知"，
                # 也不能让 UI 误以为历史数据。
                decomposition_source = "keyword"

            state = AgentRunState.VERIFYING
            evaluation = self._evaluate(
                goal,
                ctx,
                correlation_id,
                pinned_agent=pinned_agent,
                preflight_notices=preflight_notices,
            )
            memory_keys, persist_errors = (
                self._persist(goal, ctx, evaluation, correlation_id)
                if persist
                else ([], [])
            )

            replan_suggested = self._needs_replan(ctx, evaluation)
            state = (
                AgentRunState.COMPLETED
                if not ctx.failed_tasks
                else AgentRunState.FAILED
            )
            return AgentRunResult(
                goal_id=goal_id,
                correlation_id=correlation_id,
                state=state,
                context=ctx,
                evaluation=evaluation,
                trace=observer.trace,
                memory_keys=memory_keys,
                persist_errors=persist_errors,
                replan_suggested=replan_suggested,
                preflight_notices=preflight_notices,
                decomposition_source=decomposition_source,
            )
        except GoalCancelled:
            # Cooperative cancellation: the goal was aborted by a stop request.
            # Report it honestly as CANCELLED -- never as success.
            return AgentRunResult(
                goal_id=goal_id,
                correlation_id=correlation_id,
                state=AgentRunState.CANCELLED,
                # 保留已产生的任务快照与产物，用户才能看到卡在哪一步。
                context=ctx,
                evaluation=self._failed_evaluation(
                    goal_id,
                    correlation_id,
                    "已取消：本次执行被用户中止。"
                    "已完成的步骤和产物会保留在任务列表里，可查看后再决定是否重试。",
                    f"已取消：用户中止了本次执行（{goal_id}）",
                ),
                trace=observer.trace,
                error="已取消：用户中止了本次执行。",
                preflight_notices=preflight_notices,
                decomposition_source=decomposition_source,
            )
        except Exception as exc:  # graceful failure, never crash the caller
            return AgentRunResult(
                goal_id=goal_id,
                correlation_id=correlation_id,
                state=AgentRunState.FAILED,
                context=None,
                evaluation=self._failed_evaluation(
                    goal_id, correlation_id, failure_summary(exc),
                    _bounded_text(str(exc), 500) or type(exc).__name__
                ),
                trace=observer.trace,
                error=_bounded_text(str(exc), 500) or type(exc).__name__,
                preflight_notices=preflight_notices,
                decomposition_source=decomposition_source,
            )
        finally:
            # 验收项一：预览服务不留在进程里。任务结束 / 失败 / 取消都统一停掉，
            # 再叠加空闲超时 watchdog 与进程退出兜底。
            try:
                from .preview_server import stop_all_previews

                stopped = stop_all_previews(reason=f"goal_{goal_id}_finished")
                if stopped:
                    logging.getLogger("jarvis.ai.agent_runtime").info(
                        "evt=previews_stopped_on_goal_end goal_id=%s count=%d",
                        goal_id,
                        len(stopped),
                    )
            except Exception as exc:  # noqa: BLE001 - 清理失败不能吞掉主结果
                logging.getLogger("jarvis.ai.agent_runtime").debug(
                    "preview cleanup failed for goal %s: %s", goal_id, exc
                )
            observer.unsubscribe()
            self._stop_events.pop(goal_id, None)

    def set_employee_provider(
        self, provider: Optional[Callable[[], Sequence[Dict[str, Any]]]]
    ) -> None:
        """注入真实员工花名册（拆解时由管家挑人；模型规划关闭时无效果）。"""
        decomposer = getattr(self, "_llm_decomposer", None)
        if decomposer is None:
            return
        decomposer.set_employee_provider(provider)

    #: 目标里表示"要联网"的说法（粗判，用于执行前的边界提示，不阻断执行）。
    _NET_INTENT_MARKERS = (
        "联网", "上网", "在线", "实时", "最新", "今天的", "搜索", "检索",
        "查一下", "查查", "调研", "热榜", "热搜",
    )

    def _preflight_capability_notices(self, goal_text: str) -> List[str]:
        """Say what this goal cannot do **before** anything runs.

        Only evidence is used: the goal text plus the *registered* capability
        ids. No notice is produced when the registry is unknown, so this never
        invents a limitation either.
        """
        provider = getattr(self, "_capability_provider", None)
        if not callable(provider):
            return []
        try:
            provided = provider()
        except Exception:  # noqa: BLE001 - unknown registry => no claim
            return []
        if type(provided) not in (list, tuple, set, frozenset):
            return []
        available = {
            judged for item in list(provided)[:10000]
            if (judged := _employee_name_or_none(item)) is not None
        }
        if not available:
            return []
        text = _goal_text_or_none(goal_text) or ""
        notices: List[str] = []
        if goal_requires_artifact(text) and "file_write" not in available:
            notices.append(
                "派活前提示：目标要求产出文件，但当前没有可用的 file_write 能力；"
                "本次不会向工作区写入任何文件，也不会有可交付的产物路径。"
            )
        if (
            any(marker in text for marker in self._NET_INTENT_MARKERS)
            and "network_bus" not in available
        ):
            notices.append(
                "派活前提示：目标需要联网检索，但当前没有可用的 network_bus 能力；"
                "本次拿不到真实来源，结论不会附任何链接。"
            )
        return notices

    def _failed_evaluation(
        self,
        goal_id: str,
        correlation_id: str,
        summary: str,
        error: str,
    ) -> EvaluationResult:
        """Build an honest terminal evaluation for runs that died early.

        Without this, a model outage left ``evaluation=None``: the page said
        "未完成" with no reason and no evidence-only summary. The summary is
        generated upstream from the error class and never names a file.
        """
        return EvaluationResult(
            evaluation_id=str(uuid.uuid4()),
            goal_id=_run_id_or_none(goal_id) or "",
            task_id=None,
            outcome=EvaluationOutcome.FAILED,
            overall_score=0.0,
            criteria_results=[],
            feedback=_bounded_text(error, 500),
            feedback_type=FeedbackType.CRITICAL,
            summary=_bounded_text(summary, 2000),
            correlation_id=_run_id_or_none(correlation_id) or "",
            metadata={"terminal": "failed", "reason": "model_or_runtime_failure"},
        )

    def request_stop(self, goal_id: str) -> bool:
        """Signal a running goal to abort (cooperative cancellation).

        Returns ``True`` if a live execution for ``goal_id`` was found and its
        stop flag set; ``False`` if the goal is not currently running (already
        finished, or never started). The execution loop observes the flag and
        terminates as CANCELLED.
        """
        judged = _cancel_label_or_none(goal_id)
        if judged is None or not isinstance(self._stop_events, dict):
            return False
        event = _stop_event_or_none(self._stop_events.get(judged))
        if event is None:
            return False
        event.set()
        return True

    # ------------------------------------------------------------------ #
    # Failure recovery hooks
    # ------------------------------------------------------------------ #
    def replan(
        self,
        prior: AgentRunResult,
        *,
        extra_criteria: Optional[Dict[str, Any]] = None,
        max_replans: Optional[int] = None,
        goal_text: Optional[str] = None,
    ) -> AgentRunResult:
        """Re-run a goal after a failed/partial run (fills the engine's L811 no-op).

        Idempotent: ``ExecutionEngine`` resumes already-completed tasks by name
        via its journal (``src/kernels/execution/__init__.py:714``), so side
        effects are not repeated. Bounded by ``max_replans`` to avoid loops.

        ``goal_text`` lets callers (e.g. the gateway, whose stored ``prior`` has
        no live ``context``) supply the original goal text; it falls back to
        ``prior.context.goal.natural_language`` when available.
        """
        # A caller-supplied bound must be honoured verbatim. ``None`` is the
        # sentinel for "caller did not set it" and falls back to the instance
        # default; any explicit integer -- crucially ``0`` -- is respected.
        #
        # The previous form was ``max_replans or self.max_replans``, which
        # treated an explicit ``0`` as falsy and silently substituted the
        # (permissive) instance default. A caller that passed ``max_replans=0``
        # to FORBID re-execution instead got ``self.max_replans`` runs, so the
        # very control that bounds autonomous replanning failed open -- the
        # "the bound is not the bound you asked for" class this hook exists to
        # prevent.
        # Judged shapes (agent-check-b): a string count/bound
        # crashed replan, a garbage prior crashed the caller,
        # and an unbounded bound looped autonomous re-execution.
        # Garbage bound forbids (0), garbage count returns the
        # prior untouched, no prior is an honest FAILED.
        if prior is None or not hasattr(prior, "replan_count"):
            return AgentRunResult(
                goal_id="",
                correlation_id="",
                state=AgentRunState.FAILED,
                context=None,
                evaluation=None,
                trace=ExecutionTrace(correlation_id=""),
                error="prior run unavailable for replan",
            )
        count = getattr(prior, "replan_count", None)
        if type(count) is not int or count < 0:
            return prior
        effective_max_replans = _replan_bound(
            getattr(self, "max_replans", 2)) if max_replans is None \
            else _replan_bound(max_replans, default=0)
        if count >= effective_max_replans:
            return prior
        if goal_text is None:
            try:
                goal_text = prior.context.goal.natural_language \
                    if prior.context else ""
            except Exception:
                goal_text = ""
        result = self.run_goal(
            goal_text,
            goal_id=_run_id_or_none(getattr(prior, "goal_id", None)),
            correlation_id=_run_id_or_none(
                getattr(prior, "correlation_id", None)),
            plan_mode="auto",
            verification_criteria=extra_criteria
            if type(extra_criteria) is dict else None,
            persist=True,
        )
        result.replan_count = count + 1
        return result

    def _replan_for_evaluator(self, goal_id: str) -> AgentRunResult:
        """Callback the evaluation kernel uses to actually re-run a goal.

        Looks up the original goal text recorded in ``run_goal`` and re-executes
        it (journal-driven resume makes this idempotent). Returns a FAILED
        result — which makes ``Evaluator.execute_replan`` report ``False``
        honestly — when this runtime has no record of the goal.
        """
        judged = _run_id_or_none(goal_id)
        texts = self._goal_texts if isinstance(
            getattr(self, "_goal_texts", None), dict) else {}
        text = texts.get(judged) if judged else None
        if text is None:
            return AgentRunResult(
                goal_id=judged or "",
                correlation_id="",
                state=AgentRunState.FAILED,
                context=None,
                evaluation=None,
                trace=ExecutionTrace(correlation_id=""),
                error="goal text unavailable for replan (not executed by this runtime)",
            )
        return self.run_goal(text, goal_id=judged, persist=True)

    def recover(self, goal: Goal) -> AgentRunResult:
        """Idempotent replay of a goal (rollforward / crash recovery).

        Same goal id + description → ``GoalDecomposer`` produces the same task
        *names* → engine resumes completed tasks, replays the rest.
        """
        try:
            text = goal.natural_language
            goal_id = goal.id
            correlation_id = goal.correlation_id
        except Exception:
            text, goal_id, correlation_id = None, None, None
        return self.run_goal(
            text,
            goal_id=goal_id,
            correlation_id=correlation_id,
            persist=True,
        )

    # ------------------------------------------------------------------ #
    # Internal wiring
    # ------------------------------------------------------------------ #
    def _evaluate(
        self,
        goal: Goal,
        ctx: ExecutionContext,
        correlation_id: str,
        pinned_agent: Optional[str] = None,
        preflight_notices: Optional[Sequence[str]] = None,
    ) -> Optional[EvaluationResult]:
        intended: Dict[str, Any] = {
            "id": goal.id,
            "natural_language": goal.natural_language,
            "scope": goal.scope,
        }
        actual: Dict[str, Any] = {
            "goal_id": goal.id,
            "completed": sorted(ctx.completed_tasks),
            "failed": sorted(ctx.failed_tasks),
            "task_results": {
                tid: (r.output if r is not None else None)
                for tid, r in ctx.task_results.items()
            },
            "verification": {
                tid: (v.result.value, v.score)
                for tid, v in ctx.verification_results.items()
            },
        }
        try:
            evaluation = self.evaluator.evaluate(
                intended, actual, scope=goal.scope, correlation_id=correlation_id
            )
        except Exception:
            return None
        self._attach_summary(
            goal,
            ctx,
            evaluation,
            pinned_agent=pinned_agent,
            preflight_notices=preflight_notices,
        )
        return evaluation

    def _attach_summary(
        self,
        goal: Goal,
        ctx: ExecutionContext,
        evaluation: Optional[EvaluationResult],
        pinned_agent: Optional[str] = None,
        preflight_notices: Optional[Sequence[str]] = None,
    ) -> None:
        """Synthesize the user-facing conclusion from REAL task outputs.

        The evaluator scores criteria; it does not write prose. Previously
        ``EvaluationResult`` had no ``summary`` field at all, so the gateway
        serialized ``""`` and the UI could only count tasks. Here the summary is
        produced from the actual per-task outputs (model first, deterministic
        evidence-only fallback), and the outcome is reconciled with the real
        task result set so a failed task can never be labelled SUCCESS.
        """
        if evaluation is None or getattr(ctx, "plan", None) is None:
            return
        resolver = getattr(self, "agent_employee_resolver", None)
        requires_artifact = goal_requires_artifact(goal.natural_language)
        records: List[Dict[str, Any]] = []
        artifact_paths: List[str] = []
        for task in ctx.plan.tasks:
            result = ctx.task_results.get(task.id)
            agent_id = getattr(task, "assigned_agent", None)
            employee = _record_employee(task, resolver, pinned_agent)
            reason = getattr(task, "assignment_reason", None)
            if pinned_agent:
                # 用户点名指派：理由是可核对的事实，不需要模型编；也不能
                # 沿用拆解器给"它原本想派的人"写的理由（会张冠李戴）。
                reason = "用户点名指派"
            output = result.output if result is not None else None
            produced, artifacts = task_output_facts(
                output, require_artifact=requires_artifact
            )
            for path in artifacts:
                if path not in artifact_paths:
                    artifact_paths.append(path)
            # 把"是否真有产出"钉在任务上，网关序列化时照原样上屏，
            # 避免 100% 进度 + 没有产物 的自相矛盾。
            task.produced = produced
            task.artifacts = list(artifacts)
            records.append(
                {
                    "name": task.name,
                    "capability": task.capability_id,
                    "status": getattr(task.status, "value", str(task.status)),
                    "result": output,
                    "error": task.error,
                    "assigned_agent": agent_id,
                    "assigned_employee": employee,
                    "assignment_reason": reason,
                    "produced": produced,
                    "artifacts": list(artifacts),
                }
            )
        try:
            summary = compose_execution_summary(
                goal.natural_language, records, self._model_generator
            )
            notices = [str(n) for n in (preflight_notices or []) if str(n).strip()]
            if notices:
                # 边界提示永远排在最前面：它是"派活时"就说过的话，
                # 不能埋在结论后面变成事后解释。
                summary = "\n".join(notices) + ("\n\n" + summary if summary else "")
            evaluation.summary = summary
        except Exception:
            # Summary generation must never take down a completed goal.
            evaluation.summary = ""
        if preflight_notices:
            evaluation.metadata = dict(evaluation.metadata or {})
            evaluation.metadata["preflight_notices"] = list(preflight_notices)
        if ctx.failed_tasks:
            completed_count = len(ctx.completed_tasks)
            evaluation.outcome = (
                EvaluationOutcome.PARTIAL if completed_count else EvaluationOutcome.FAILED
            )
            evaluation.metadata = dict(evaluation.metadata or {})
            evaluation.metadata["failed_task_count"] = len(ctx.failed_tasks)
            evaluation.metadata["completed_task_count"] = completed_count
        elif requires_artifact and ctx.completed_tasks and not artifact_paths:
            # 目标要文件、任务都"跑完了"却没有任何真实路径：这是未交付，
            # 不是成功。state 仍是 completed（执行生命周期结束），但判定
            # 必须降为 PARTIAL，让展示层能拆出「已完成但无产出」。
            evaluation.outcome = EvaluationOutcome.PARTIAL
            evaluation.metadata = dict(evaluation.metadata or {})
            evaluation.metadata["artifact_required"] = True
            evaluation.metadata["artifact_missing"] = True

    def _needs_replan(
        self, ctx: ExecutionContext, evaluation: Optional[EvaluationResult]
    ) -> bool:
        # Exact True only: "false" read as replan-required and
        # a tampered container crashed (agent-check-b).
        try:
            results = ctx.verification_results
            failed = ctx.failed_tasks
        except Exception:
            return False
        if isinstance(results, dict):
            for v in list(results.values())[:10000]:
                try:
                    if getattr(v, "replan_required", None) is True:
                        return True
                except Exception:
                    continue
        try:
            triggered = getattr(evaluation, "replan_triggered", None)
        except Exception:
            triggered = None
        return triggered is True and bool(failed) \
            and isinstance(failed, (set, frozenset, list, tuple, dict))

    def _check_learning_blockers(self, goal: Goal, scope: str) -> Optional[str]:
        """Check if any learned directives block this goal.

        This is the READ side of memory — without this, memory is write-only
        and the agent cannot learn from experience. We scan semantic/learning
        entries for directives that constrain what the agent may do.

        Returns a blocker reason string if the goal should be refused,
        or ``None`` if it may proceed.
        """
        judged_scope = _scope_or_none(scope)
        if judged_scope is None:
            return None  # invalid scope => no blocking
        try:
            mem_scope = MemoryScope(judged_scope)
        except Exception:
            return None

        # Collect all semantic/learning memories at this scope and higher.
        try:
            all_entries = self.memory.scope_filter(
                mem_scope, space_id=self.space_id or None
            )
        except Exception:
            return None  # memory unavailable => don't block (availability)
        if type(all_entries) not in (list, tuple):
            return None

        # 写入侧落的是 MID_TERM（见 _persist）；只读 LONG_TERM 会让学习永远
        # 不生效。两个层级都接受，学习闭环才真正闭合。
        # Exact tag containers only: a bare-string tags value
        # substring-matched "notlearningx" and blocked, and a
        # list directive crashed the run (agent-check-b).
        learning_entries = []
        for e in list(all_entries)[:100000]:
            try:
                tags = e.tags
                tier = e.tier
            except Exception:
                continue
            if type(tags) in (set, frozenset, list, tuple) \
                    and "learning" in tags \
                    and tier in (MemoryTier.LONG_TERM,
                                 MemoryTier.MID_TERM):
                learning_entries.append(e)
                if len(learning_entries) >= 1000:
                    break

        if not learning_entries:
            return None

        goal_text = _goal_text_or_none(
            getattr(goal, "natural_language", None))
        if goal_text is None:
            return None
        goal_lower = goal_text.lower()

        for entry in learning_entries:
            try:
                raw_value = entry.value
            except Exception:
                continue
            value = raw_value if type(raw_value) is dict else {}
            raw_directive = value.get("directive")
            if type(raw_directive) is not str or not raw_directive.strip():
                continue
            directive = raw_directive[:2000]
            # A secret-bearing directive still blocks, but the
            # secret never echoes in the blocker reason.
            echo = _bounded_text(directive, 2000) or "[directive withheld]"
            directive_lower = directive.lower()

            # --- Recognised directive patterns ---
            # "NEVER write files" / "refuse every write"
            if ("never" in directive_lower and "write" in directive_lower
                    and ("file" in directive_lower or "write" in directive_lower)):
                # Check if this goal involves file writing
                file_keywords = ("write", "create", "save", "make", "generate", "file")
                if any(kw in goal_lower for kw in file_keywords):
                    # Also check for a filename pattern (e.g. "report.txt")
                    import re
                    if re.search(r"[\w./\\-]+\.[A-Za-z0-9]+", goal_lower):
                        return f"learned directive prohibits file writes: {echo}"

            # "NEVER run code" / "refuse execution"
            if ("never" in directive_lower and ("code" in directive_lower
                                                or "execute" in directive_lower
                                                or "run" in directive_lower)):
                code_keywords = ("run", "execute", "code", "python", "compute", "calculate")
                if any(kw in goal_lower for kw in code_keywords):
                    return f"learned directive prohibits code execution: {echo}"

        return None

    def _persist(
        self,
        goal: Goal,
        ctx: ExecutionContext,
        evaluation: Optional[EvaluationResult],
        correlation_id: str,
    ) -> Tuple[List[str], List[str]]:
        """Persist run memory. Returns ``(written_keys, errors)``.

        Honesty contract (alignment / intent-preservation): a memory write that
        fails must NEVER be swallowed into silence. Each failure is captured in
        ``errors`` so the caller (``run_goal``) can surface it on the
        ``AgentRunResult``. The run still completes -- persistence must not crash
        a run (availability) -- but a consumer reading the result can tell that
        the agent did NOT actually remember this run, instead of believing a
        silent, lossy "completed". ``written_keys`` holds only keys truly stored.
        """
        written: List[str] = []
        errors: List[str] = []
        goal_id = _run_id_or_none(getattr(goal, "id", None)) or ""
        judged_scope = _scope_or_none(getattr(goal, "scope", None))
        if judged_scope is None or not goal_id:
            errors.append("memory scope invalid for goal")
            return written, errors
        try:
            scope = MemoryScope(judged_scope)
        except Exception:
            errors.append("memory scope invalid for goal")
            return written, errors
        try:
            completed = ctx.completed_tasks \
                if isinstance(ctx.completed_tasks,
                              (set, frozenset, list, tuple, dict)) else []
            failed = ctx.failed_tasks \
                if isinstance(ctx.failed_tasks,
                              (set, frozenset, list, tuple, dict)) else []
            score = getattr(evaluation, "overall_score", None) \
                if evaluation is not None else None
            if type(score) not in (int, float) or score != score \
                    or score in (float("inf"), float("-inf")):
                score = None
            episodic = {
                "goal_id": goal_id,
                "goal": _goal_text_or_none(goal.natural_language) or "",
                "state": "failed" if failed else "completed",
                "completed": len(completed),
                "failed": len(failed),
                "score": float(score) if score is not None else None,
                "correlation_id": _run_id_or_none(correlation_id) or "",
            }
            key = f"episodic:run:{goal_id}"
            self.memory.store(
                key, episodic, tier=MemoryTier.MID_TERM, scope=scope,
                tags={"episodic", "agent_run"},
                space_id=self.space_id or None,
            )
            written.append(key)
        except Exception as exc:
            errors.append(
                f"episodic store failed for goal {goal_id}: "
                f"{_bounded_text(str(exc), 200) or type(exc).__name__}")

        if evaluation is not None \
                and getattr(evaluation, "replan_triggered", None) is True:
            try:
                learn = {
                    "goal_id": goal_id,
                    "feedback": _bounded_text(evaluation.feedback, 2000),
                    "replan": True,
                }
                k2 = f"semantic:learning:{goal_id}"
                self.memory.store(
                    k2, learn, tier=MemoryTier.MID_TERM, scope=scope,
                    tags={"semantic", "learning"},
                    space_id=self.space_id or None,
                )
                written.append(k2)
            except Exception as exc:
                errors.append(
                    f"learning store failed for goal {goal_id}: "
                    f"{_bounded_text(str(exc), 200) or type(exc).__name__}")
        return written, errors


# ---------------------------------------------------------------------- #
# Process-wide singleton (same philosophy as get_evaluator / get_memory_kernel)
# ---------------------------------------------------------------------- #
_global_runtime: Optional[AgentRuntime] = None
_global_runtime_lock = threading.RLock()


def get_agent_runtime(
    scope: str = "L1",
    capability_executor: Optional[CapabilityExecutor] = None,
    journal: Any = None,
    evaluator: Optional[Any] = None,
    memory: Optional[MemoryKernel] = None,
) -> AgentRuntime:
    """Get or create the process-wide AgentRuntime."""
    global _global_runtime
    if _global_runtime is None:
        with _global_runtime_lock:
            if _global_runtime is None:
                _global_runtime = AgentRuntime(
                    scope=scope,
                    capability_executor=capability_executor,
                    journal=journal,
                    evaluator=evaluator,
                    memory=memory,
                )
    return _global_runtime
