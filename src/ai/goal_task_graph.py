"""
Goal → Task Graph Module for Jarvis AI OS

Provides goal decomposition, task chain generation, and execution workflow management.
Supports dependency resolution, circular dependency detection, and parallel execution.
"""

from typing import Dict, List, Any, Optional, Set, Callable
from dataclasses import dataclass, field
from enum import Enum
import uuid
import time
import json
import os
import threading
from collections import defaultdict

from src.common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)
from src.common.data_paths import workspace_store_path
from src.common.goal_value import (
    MAX_DAG_TASKS, dag_canonical_id, dag_identity_key, dag_scan_rows,
    dag_state_loads,
    depends_on_list, goal_epoch, goal_flag, goal_id_or_none,
    goal_error_text, goal_metadata, goal_priority, goal_result,
    goal_status_name,
    goal_text_or_none, task_priority, task_status_name, task_type_name,
)
from src.common.limit_value import clamped_limit
from src.common.pool_bounds import bounded_workers
from src.common.timeout_value import timeout_seconds_or_none
from src.common.topo_sort import has_cycle as _topo_has_cycle
from src.common.topo_sort import topological_order_best_effort

from .providers import BaseProvider, get_provider
from ..observability.tracing import create_span, end_span, AISpanAttributes
from ..knowledge.memory import create_memory_manager, KnowledgeMemoryTier
from .observability import observe
from src.kernels._crosscutting import kernel_action
try:
    from ..observability.metrics import (
        track_goal_decomposition,
        track_task_execution,
    )
except Exception:  # pragma: no cover - metrics backend optional at import time
    # When the metrics backend (prometheus_client) is not installed the planner
    # must still import and run; metrics simply degrade to no-ops. In the normal
    # (venv) environment the import succeeds and behaviour is unchanged.

    def track_goal_decomposition(*_args, **_kwargs):
        return None

    def track_task_execution(*_args, **_kwargs):
        return None
# The kernel layer is audited via @kernel_action (Policy Controlled + Audited +
# Observable). Importing it here follows the existing src/ai -> src/kernels
# dependency pattern (src/ai/agent_runtime.py, src/ai/jarvis.py already do so).


class PlannerStateError(RuntimeError, ValueError):
    """任务图状态落盘失败（调用方不得把这次保存当成成功）。"""


#: 同进程内多实例并发保存同一状态文件时的串行锁。
_STATE_WRITE_LOCK = threading.Lock()


class GoalStatus(Enum):
    """Goal execution status."""
    PENDING = "pending"
    DECOMPOSING = "decomposing"
    DECOMPOSED = "decomposed"
    EXECUTING = "executing"
    COMPLETED = "completed"
    #: Some tasks completed, some failed. Deliberately distinct from COMPLETED:
    #: ``GoalStatus`` is what ``save_state`` persists and ``get_graph_summary``
    #: reports, so folding "partial" into COMPLETED would make a partially-failed
    #: goal indistinguishable from a clean success after a process restart.
    PARTIAL = "partial"
    FAILED = "failed"


class GraphTaskStatus(Enum):
    """Task execution status."""
    PENDING = "pending"
    READY = "ready"           # Dependencies met, waiting for execution
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class GoalDefinition:
    """Represents a high-level goal to be decomposed into tasks."""
    id: str
    description: str
    priority: str = "medium"  # low, medium, high, critical
    status: GoalStatus = GoalStatus.PENDING
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def __post_init__(self):
        # goal-check: judged shapes, garbage id/description refused
        # (never repr-riding), the rest fail closed to safe defaults.
        if self.id in (None, ""):
            self.id = f"goal_{uuid.uuid4().hex[:8]}"
        judged_id = goal_id_or_none(self.id)
        if judged_id is None:
            raise ValueError("invalid goal id")
        self.id = judged_id
        description = goal_text_or_none(self.description)
        if description is None:
            raise ValueError("invalid goal description")
        self.description = description
        self.priority = goal_priority(self.priority)
        self.status = GoalStatus(goal_status_name(self.status))
        self.metadata = goal_metadata(self.metadata)
        self.created_at = goal_epoch(self.created_at)
        self.updated_at = goal_epoch(self.updated_at)


@dataclass
class TaskNode:
    """Represents a task in the goal-task graph."""
    id: str
    description: str
    task_type: str = "general"
    depends_on: List[str] = field(default_factory=list)  # Task IDs this task depends on
    status: GraphTaskStatus = GraphTaskStatus.PENDING
    assigned_agent: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    priority: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None

    def __post_init__(self):
        # goal-check: same judgement as GoalDefinition; a bare-string
        # depends_on is one dependency, never its characters.
        if self.id in (None, ""):
            self.id = f"task_{uuid.uuid4().hex[:8]}"
        judged_id = goal_id_or_none(self.id)
        if judged_id is None:
            raise ValueError("invalid task id")
        self.id = judged_id
        description = goal_text_or_none(self.description)
        if description is None:
            raise ValueError("invalid task description")
        self.description = description
        self.task_type = task_type_name(self.task_type)
        self.depends_on = depends_on_list(self.depends_on)
        self.status = GraphTaskStatus(task_status_name(self.status))
        self.assigned_agent = goal_id_or_none(self.assigned_agent)
        self.error = goal_text_or_none(self.error, 2000)
        self.priority = task_priority(self.priority)
        self.metadata = goal_metadata(self.metadata)
        self.created_at = goal_epoch(self.created_at)
        self.started_at = goal_epoch(self.started_at, default_now=False)
        self.completed_at = goal_epoch(self.completed_at, default_now=False)


def _exact_tasks(tasks: Any) -> List[TaskNode]:
    """Exact containers/rows only, bounded (dag-check: evil
    list/task subclass hooks forged iteration and re-judgement;
    an unbounded task list materialised whole)."""
    out: List[TaskNode] = []
    seen: Set[str] = set()
    # dag-check-b: scan wider than the collect cap; a garbage
    # prefix hid every real row behind the old raw slice.
    for task in dag_scan_rows(tasks):
        if type(task) is not TaskNode:
            continue
        key = dag_identity_key(task.id)
        if key is None or key in seen:
            continue
        seen.add(key)
        out.append(task)
        if len(out) >= MAX_DAG_TASKS:
            break
    return out


def _merged_predecessors(tasks: List[TaskNode]) -> Dict[str, List[str]]:
    """同 id 任务重复出现时依赖取并集（旧手写面逐条建边同义）。

    dag-check: shadow spellings are one node -- a dep on ALICE
    resolves to the stored Alice node, never an external dep
    the topo core ignores while readiness waits forever."""
    rows = _exact_tasks(tasks)
    canonical = {dag_identity_key(t.id): t.id for t in rows}
    merged: Dict[str, List[str]] = {}
    if type(tasks) in (list, tuple):
        for task in dag_scan_rows(tasks):
            if type(task) is not TaskNode:
                continue
            task_id = canonical.get(dag_identity_key(task.id) or "")
            if task_id is None:
                continue
            deps = merged.setdefault(task_id, [])
            for dep in depends_on_list(task.depends_on):
                resolved = canonical.get(
                    dag_identity_key(dep) or "", dep)
                if resolved not in deps:
                    deps.append(resolved)
    return merged


class GoalTaskGraph:
    """
    Goal → Task Graph - Decomposes goals into executable task graphs.

    Features:
    - AI-powered goal decomposition
    - Dependency graph construction
    - Topological sorting for execution order
    - Circular dependency detection
    - Parallel execution support
    - Progress tracking
    - Observability integration (metrics, tracing, memory)
    """

    def __init__(
        self,
        provider: Optional[BaseProvider] = None,
        goal: Optional[GoalDefinition] = None,
        max_decomposition_depth: int = 3,
        max_tasks_per_goal: int = 20,
        enable_observability: bool = True,
    ):
        """
        Initialize GoalTaskGraph.

        Args:
            provider: AI provider for decomposition
            goal: Initial goal (can be set later)
            max_decomposition_depth: Maximum recursion depth for decomposition
            max_tasks_per_goal: Maximum tasks to generate per goal
            enable_observability: Enable metrics/tracing/memory integration
        """
        self.provider = provider or get_provider()
        self.goal = goal
        self.max_decomposition_depth = clamped_limit(max_decomposition_depth, default=3, high=10)
        self.max_tasks_per_goal = clamped_limit(max_tasks_per_goal, default=20, high=200)
        self.enable_observability = goal_flag(enable_observability)

        # Task graph storage
        self.tasks: Dict[str, TaskNode] = {}
        self.goal_tasks: Dict[str, List[str]] = defaultdict(list)  # goal_id -> task_ids
        self.task_dependencies: Dict[str, Set[str]] = defaultdict(set)  # task_id -> dependent task_ids

        # Execution state
        self.execution_order: List[str] = []
        self.completed_tasks: Set[str] = set()
        self.failed_tasks: Set[str] = set()
        # R2 竞态治本：任务状态迁移串行锁。超时定案（_fail_task_timeout）、
        # 执行入口的 RUNNING 迁移与迟到回写复核必须在同一把锁下做
        # check-and-set，否则 @kernel_action 前置耗时可让函数体在超时
        # 定案之后才进入、无条件回写 RUNNING 复活终态（实测根因）。
        self._task_state_lock = threading.Lock()

        # Observability
        if self.enable_observability:
            self._memory = create_memory_manager(user_id="goal_task_graph", use_mem0=False)
        else:
            self._memory = None

        # Decomposition prompts
        self.decomposition_prompt_template = """You are an expert task planner. Decompose the following goal into specific, actionable tasks.

Goal: {goal_description}
Priority: {priority}

Generate a JSON array of tasks. Each task should have:
- "id": unique identifier (e.g., "task_1")
- "description": clear, actionable task description
- "type": task type (research, implementation, testing, documentation, review, etc.)
- "depends_on": list of task IDs this task depends on (empty if no dependencies)
- "priority": integer priority (0-10, higher = more important)

Constraints:
- Maximum {max_tasks} tasks
- Tasks should be logically ordered with clear dependencies
- Each task should be independently executable once dependencies are met
- Avoid circular dependencies

Example output format:
[
    {{"id": "task_1", "description": "Research best practices", "type": "research", "depends_on": [], "priority": 8}},
    {{"id": "task_2", "description": "Design architecture", "type": "design", "depends_on": ["task_1"], "priority": 9}},
    {{"id": "task_3", "description": "Implement core module", "type": "implementation", "depends_on": ["task_2"], "priority": 10}}
]"""

    def set_goal(self, goal: GoalDefinition):
        """Set the goal to decompose."""
        if not isinstance(goal, GoalDefinition):
            raise ValueError("invalid goal")
        goal.__post_init__()  # re-judge tampered fields
        self.goal = goal
        self.goal.status = GoalStatus.PENDING

    @observe("goal_task_graph.decompose_goal")
    def decompose_goal(self, goal: Optional[GoalDefinition] = None) -> List[TaskNode]:
        """
        Decompose a goal into a list of tasks using AI.

        Args:
            goal: Goal to decompose (uses self.goal if not provided)

        Returns:
            List of TaskNode objects
        """
        if goal:
            self.set_goal(goal)

        if not self.goal:
            raise ValueError("No goal set for decomposition")
        if not isinstance(self.goal, GoalDefinition):
            raise ValueError("invalid goal")
        self.goal.__post_init__()  # re-judge tampered fields
        self.goal.status = GoalStatus.DECOMPOSING

        # Build prompt (template-check: judged template/scalars,
        # tampered template falls back to bounded goal text)
        from src.common.render_value import render_scalar
        from src.common.template_value import render_judged_template

        prompt = render_judged_template(
            self.decomposition_prompt_template,
            {"goal_description": self.goal.description,
             "priority": self.goal.priority,
             "max_tasks": self.max_tasks_per_goal},
            ("goal_description", "priority", "max_tasks"),
            max_chars=20000) or (
                "Decompose the following goal into tasks.\nGoal: "
                + render_scalar(self.goal.description)[:2000])

        # Use tracing for decomposition
        span = create_span(
            "goal.decompose",
            attributes={
                AISpanAttributes.GOAL_ID: self.goal.id,
                "goal.description": self.goal.description[:200],
                "goal.priority": self.goal.priority,
            }
        )

        start_time = time.time()
        try:
            # Call AI provider with retry
            response = self.provider.generate_with_retry(prompt, temperature=0.3)

            # Parse response
            tasks = self._parse_decomposition_response(response)

            # Create TaskNodes (goal-check: LLM rows judged, garbage
            # rows skipped, duplicate ids first-wins, count capped at
            # max_tasks_per_goal; none surviving -> honest fallback)
            task_nodes = []
            seen_ids = set()
            for task_data in tasks if isinstance(tasks, list) else []:
                if len(task_nodes) >= self.max_tasks_per_goal:
                    break
                if not isinstance(task_data, dict):
                    continue
                try:
                    task = TaskNode(
                        id=task_data.get("id") or f"task_{len(task_nodes)}",
                        description=task_data.get("description", ""),
                        task_type=task_data.get("type", "general"),
                        depends_on=task_data.get("depends_on", []),
                        priority=task_data.get("priority", 0),
                    )
                except ValueError:
                    continue
                if not task.description.strip() \
                        or dag_identity_key(task.id) in seen_ids:
                    continue
                seen_ids.add(dag_identity_key(task.id))
                task_nodes.append(task)
            if not task_nodes:
                for task_data in self._fallback_decomposition():
                    task_nodes.append(TaskNode(
                        id=task_data["id"],
                        description=task_data["description"],
                        task_type=task_data["type"],
                        depends_on=task_data["depends_on"],
                        priority=task_data["priority"],
                    ))

            # Store tasks
            self._store_tasks(self.goal.id, task_nodes)

            self.goal.status = GoalStatus.DECOMPOSED
            self.goal.updated_at = time.time()

            # Track metrics
            duration = time.time() - start_time
            track_goal_decomposition("success", duration, len(task_nodes))

            # Persist to memory
            if self.enable_observability and self._memory:
                self._memory.remember(
                    content=f"Goal decomposed: {self.goal.description}",
                    tier=KnowledgeMemoryTier.SEMANTIC,
                    importance=0.9,
                    tags=["goal", "decomposition"],
                    metadata={"goal_id": self.goal.id, "task_count": len(task_nodes)}
                )

            if span:
                end_span(span)

            return task_nodes

        except Exception as e:
            self.goal.status = GoalStatus.FAILED
            self.goal.updated_at = time.time()

            # Track metrics
            duration = time.time() - start_time
            track_goal_decomposition("failed", duration, 0)

            if span:
                end_span(span, error=e)

            # Provider error text may carry secrets: redacted real
            # reason rides, never raw, never class-name-only.
            raise RuntimeError(
                f"Goal decomposition failed: {goal_error_text(e)}") from None

    def _parse_decomposition_response(self, response: str) -> List[Dict[str, Any]]:
        """Parse AI response into task list.

        提取+畸形修复唯一权威 src.common.llm_json（json-repair 单出口，
        2026-12-20 小众线 B 分片 A 真替换手写正则提取）；修复结果须为
        dict 列表才采用，否则回落通用任务（旧契约不变）。
        """
        from src.common.llm_json import parse_llm_json

        try:
            value = parse_llm_json(response)
        except ValueError:
            return self._fallback_decomposition()
        except Exception as exc:
            # Judgement core / repair lib transiently unavailable
            # (CI load): decomposition already has a generic-task
            # fallback for unparseable replies; failing the whole
            # goal here meant the promoted pump item never ran.
            # Domain errors still surface via the caller.
            if type(exc).__name__ not in (
                    "SidecarUnavailableError", "ModuleNotFoundError",
                    "ImportError"):
                raise
            return self._fallback_decomposition()
        if isinstance(value, list) and value and all(
            isinstance(item, dict) for item in value
        ):
            return value
        return self._fallback_decomposition()

    def _fallback_decomposition(self) -> List[Dict[str, Any]]:
        """Create fallback tasks when AI parsing fails."""
        return [
            {"id": "task_1", "description": f"Analyze goal: {self.goal.description}", "type": "analysis", "depends_on": [], "priority": 10},
            {"id": "task_2", "description": "Plan implementation approach", "type": "planning", "depends_on": ["task_1"], "priority": 9},
            {"id": "task_3", "description": "Execute core work", "type": "implementation", "depends_on": ["task_2"], "priority": 8},
            {"id": "task_4", "description": "Verify results", "type": "testing", "depends_on": ["task_3"], "priority": 7},
        ]

    def _canonical_goal_key(self, goal_id: Any) -> Optional[str]:
        judged = goal_id_or_none(goal_id)
        if judged is None:
            return None
        if type(self.goal_tasks) in (dict, defaultdict):
            existing = dag_canonical_id(judged, self.goal_tasks)
            if existing is not None:
                return existing
        return judged

    def _rebuild_dependencies(self) -> None:
        self.task_dependencies = defaultdict(set)
        canonical = {dag_identity_key(tid): tid
                     for tid in list(self.tasks)[:MAX_DAG_TASKS]}
        for task in list(self.tasks.values())[:MAX_DAG_TASKS]:
            if type(task) is not TaskNode:
                continue
            for dep in depends_on_list(task.depends_on):
                resolved = canonical.get(
                    dag_identity_key(dep) or "", dep)
                self.task_dependencies[resolved].add(task.id)

    def _store_tasks(self, goal_id: str, tasks: List[TaskNode]):
        """Store tasks in the graph.

        dag-check: shadow duplicates first-win (Alice/ALICE/
        fullwidth were three nodes); re-storing a goal drops
        its orphan tasks/edges and stale completion sets (a
        pending re-store read its dependent ready off the old
        completed set); dep spellings resolve to the canonical
        stored node so order/readiness/execution agree."""
        judged_goal = self._canonical_goal_key(goal_id)
        if judged_goal is None:
            return
        rows = _exact_tasks(tasks)
        for task in rows:
            task.__post_init__()
        rows = _exact_tasks(rows)
        known = {dag_identity_key(tid): tid for tid in
                 list(self.tasks)[:MAX_DAG_TASKS]
                 + [t.id for t in rows]}
        task_ids = []
        for task in rows:
            task.depends_on = [
                known.get(dag_identity_key(dep) or "", dep)
                for dep in depends_on_list(task.depends_on)]
            # A shadow spelling already stored under another
            # goal is that node, never a second copy.
            existing = known.get(dag_identity_key(task.id) or "")
            if existing is not None and existing != task.id \
                    and existing in self.tasks:
                task.id = existing
            self.tasks[task.id] = task
            task_ids.append(task.id)
            self.completed_tasks.discard(task.id)
            self.failed_tasks.discard(task.id)
            if task.status == GraphTaskStatus.COMPLETED:
                self.completed_tasks.add(task.id)
            elif task.status == GraphTaskStatus.FAILED:
                self.failed_tasks.add(task.id)
        old_ids = self.goal_tasks.get(judged_goal, [])
        self.goal_tasks[judged_goal] = task_ids
        referenced = {
            tid for gid, ids in self.goal_tasks.items()
            if gid != judged_goal and type(ids) in (list, tuple)
            for tid in ids[:MAX_DAG_TASKS]}
        if type(old_ids) in (list, tuple):
            for tid in old_ids[:MAX_DAG_TASKS]:
                if tid not in task_ids and tid not in referenced:
                    self.tasks.pop(tid, None)
                    self.completed_tasks.discard(tid)
                    self.failed_tasks.discard(tid)
        self._rebuild_dependencies()

    def get_tasks_for_goal(self, goal_id: str) -> List[TaskNode]:
        """Get all tasks for a specific goal."""
        judged = self._canonical_goal_key(goal_id)
        if judged is None or type(self.goal_tasks) not in (dict, defaultdict):
            return []
        task_ids = self.goal_tasks.get(judged, [])
        if type(task_ids) not in (list, tuple) \
                or type(self.tasks) is not dict:
            return []
        out, seen = [], set()
        canonical_map = {dag_identity_key(tid): tid
                         for tid in list(self.tasks)[:MAX_DAG_TASKS]}
        for tid in dag_scan_rows(task_ids):
            canonical = canonical_map.get(
                dag_identity_key(tid) or "")
            if canonical is None or canonical in seen:
                continue
            seen.add(canonical)
            task = self.tasks[canonical]
            if type(task) is TaskNode:
                out.append(task)
                if len(out) >= MAX_DAG_TASKS:
                    break
        return out

    def get_execution_order(self, tasks: Optional[List[TaskNode]] = None) -> List[TaskNode]:
        """
        Get topological execution order for tasks.

        Args:
            tasks: Specific tasks to order (defaults to all tasks)

        Returns:
            Tasks in execution order (dependencies first)
        """
        if tasks is None:
            tasks = list(self.tasks.values())

        # 拓扑排序唯一权威 src.common.topo_sort（graphlib）；
        # 环时 best-effort：无环前缀真拓扑序，环及依赖环者按
        # 输入序殿后（旧手写 Kahn + set remaining 非确定序已删）。
        # dag-check: order the rows given, never look them up
        # in self.tasks (external rows vanished to []).
        rows = _exact_tasks(tasks)
        predecessors = _merged_predecessors(tasks)
        order = topological_order_best_effort(
            [t.id for t in rows], predecessors)
        by_id = {t.id: t for t in rows}
        return [by_id[tid] for tid in order if tid in by_id]

    def has_cycle(self, tasks: Optional[List[TaskNode]] = None) -> bool:
        """
        Detect if there are circular dependencies in the task graph.

        Args:
            tasks: Specific tasks to check (defaults to all tasks)

        Returns:
            True if cycle detected, False otherwise
        """
        if tasks is None:
            tasks = list(self.tasks.values())
        # 环判定唯一权威 src.common.topo_sort（graphlib，迭代式）；
        # 旧递归 DFS 深链 RecursionError 已删。
        rows = _exact_tasks(tasks)
        return _topo_has_cycle(
            [t.id for t in rows], _merged_predecessors(tasks)
        )

    def get_ready_tasks(self, tasks: Optional[List[TaskNode]] = None) -> List[TaskNode]:
        """Get tasks that are ready to execute (dependencies met)."""
        if tasks is None:
            tasks = list(self.tasks.values())

        rows = _exact_tasks(tasks)
        # dag-check-b: external rows judge against themselves too
        # (a completed external dep never counted), and a ready
        # task stays ready -- the old pending-only read made
        # get_ready_tasks consume its own answer and the graph
        # then failed the task as blocked.
        external_done = {
            dag_identity_key(t.id) for t in rows
            if task_status_name(t.status) == "completed"}
        ready = []
        for task in rows:
            if task_status_name(task.status) not in ("pending", "ready"):
                continue
            deps_met = all(
                self._dep_completed(dep_id)
                or dag_identity_key(dep_id) in external_done
                for dep_id in depends_on_list(task.depends_on)
            )

            if deps_met:
                task.status = GraphTaskStatus.READY
                ready.append(task)

        return ready

    def _state_lock(self) -> threading.Lock:
        """任务状态迁移锁（兼容绕过 __init__ 构造的实例：惰性补建）。"""
        from src.common.mutex_value import is_real_lock
        lock = getattr(self, "_task_state_lock", None)
        if not is_real_lock(lock):
            with _STATE_WRITE_LOCK:
                lock = getattr(self, "_task_state_lock", None)
                if not is_real_lock(lock):
                    lock = threading.Lock()
                    self._task_state_lock = lock
        return lock

    @observe("goal_task_graph.execute_task")
    def execute_task(self, task_id: str, agent_executor: Callable, *, pass_task: bool = False) -> Dict[str, Any]:
        """
        Execute a single task via the audited ``@kernel_action`` path.

        The real execution work (status transitions + the agent callback) is
        performed by :meth:`_execute_task_audited`, which is decorated with
        ``@kernel_action("ai.execute_planner_task")`` so the planner's
        task-execution loop is now covered by the audit (previously it called
        ``agent_executor`` directly and was orphaned from the audited path).

        ``pass_task`` (第二季 V8): when True the executor is called as
        ``agent_executor(agent_id, description, task)`` so orchestration
        executors can read the task's dependencies/metadata (upstream results,
        member binding). Default False keeps every existing caller untouched.
        """
        return self._execute_task_audited(task_id, agent_executor, pass_task=pass_task)

    @kernel_action("ai.execute_planner_task")
    def _execute_task_audited(self, task_id: str, agent_executor: Callable, *, pass_task: bool = False) -> Dict[str, Any]:
        """
        Audited core of a single task's execution.

        Decorated with ``@kernel_action`` so every task run records an honest
        audit event (``outcome`` / ``policy_decision``) via the same
        cross-cutting path used by the kernel layer. The policy posture stays
        record-only (``enforce=False``) -- this is honest auditing, not blocking.
        """
        # dag-check-b: a shadow spelling executes the stored node
        # (ALICE read "Task not found" beside Alice everywhere
        # else); tampered fields re-judge before any transition.
        canonical = dag_canonical_id(task_id, self.tasks) \
            if type(self.tasks) is dict else None
        if canonical is None or type(self.tasks.get(canonical)) is not TaskNode:
            return {"task_id": goal_id_or_none(task_id) or task_id,
                    "status": "failed", "error": "Task not found"}
        task_id = canonical
        task = self.tasks[task_id]
        try:
            task.__post_init__()
        except ValueError:
            return {"task_id": task_id, "status": "failed",
                    "error": "invalid task"}
        task.id = task_id
        # R2 竞态治本（入口守卫）：本函数体经 @kernel_action 前置（策略/
        # 审计）后才真正进入，前置耗时可越过 execute_graph 的超时门——
        # 超时定案可能已在本函数体进入之前落盘。旧代码在此无条件写
        # RUNNING/started_at，把已定案的 FAILED 复活，且事后迟到守卫只丢
        # 结果不恢复状态，任务永久停在 RUNNING（completed_at 早于
        # started_at 即此路径的指纹）。故入口迁移必须在状态锁内先复核：
        # 已超时定案 → 不做 RUNNING 迁移（执行器照常跑完、回写处丢弃）；
        # 已终态（COMPLETED/FAILED/SKIPPED，非超时）→ 不可逆，原样返回不重跑。
        with self._state_lock():
            if task.status in (GraphTaskStatus.COMPLETED, GraphTaskStatus.FAILED, GraphTaskStatus.SKIPPED) and not task.metadata.get("_timed_out"):
                return {
                    "task_id": task_id,
                    "status": task.status.value,
                    "error": task.error,
                    "result": task.result,
                    "terminal": True,
                }
            # 代际守卫（I/J v6）：reset_timed_out_task 恢复超时任务时
            # 代际 +1；本轮执行捕获代际，迟到回写时若代际已变说明
            # 任务已被恢复重派，本轮产出必须丢弃且不许改写新一轮状态。
            run_generation = task.metadata.get("_run_generation", 0)
            if not task.metadata.get("_timed_out"):
                task.status = GraphTaskStatus.RUNNING
                task.started_at = time.time()
            # 已超时定案才进入函数体时：不写 RUNNING/started_at（终态全程
            # 不被触碰），执行器照常跑完（其线程本已派发、杀不掉），产出
            # 由下方回写守卫按 _timed_out 丢弃并重申 FAILED。

        # Use tracing for task execution
        span = create_span(
            "task.execute",
            attributes={
                AISpanAttributes.TASK_ID: task_id,
                AISpanAttributes.AGENT_TASK: task.description[:200],
            }
        )

        try:
            # Execute via agent executor -- now inside the audited wrapper.
            # 任务内部的模型调用（prose/network_bus 等）按 task_id 打标签，
            # 这样派活账本可以"总额 = 各任务分项之和"，并落到对应员工/账号。
            from src.ai.usage_meter import label_scope

            with label_scope(f"task:{task_id}"):
                if pass_task:
                    result = agent_executor(task.assigned_agent or "default", task.description, task)
                else:
                    result = agent_executor(task.assigned_agent or "default", task.description)

            # 第二季 V8 超时收尾：本任务已被 execute_graph 按超时判失败时，
            # 迟到的结果直接丢弃——不许覆盖已落盘的失败状态（线程杀不掉，
            # 任其自然结束，但它的产出不算数，任务行保持超时口径）。
            # R2：复核与回写在状态锁内原子完成；迟到分支同时重申 FAILED，
            # 即使状态曾被任何路径改动，终态也不可逆。
            with self._state_lock():
                if task.metadata.get("_timed_out") or task.metadata.get(
                        "_run_generation", 0) != run_generation:
                    if task.metadata.get("_timed_out"):
                        task.status = GraphTaskStatus.FAILED
                    return {
                        "task_id": task_id,
                        "status": "failed",
                        "error": task.error or "任务超时，迟到结果已丢弃",
                        "late_result_discarded": True,
                    }

                task.result = result
                task.status = GraphTaskStatus.COMPLETED
                task.completed_at = time.time()
                self.completed_tasks.add(task_id)

            # Track metrics
            latency_ms = (task.completed_at - task.started_at) * 1000
            track_task_execution(task.task_type, "completed", latency_ms / 1000)

            # Persist to memory
            if self.enable_observability and self._memory:
                self._memory.remember(
                    content=f"Task executed: {task.description}",
                    tier=KnowledgeMemoryTier.EPISODIC,
                    importance=0.7,
                    tags=["task", task.task_type, "completed"],
                    metadata={"task_id": task_id, "result": str(result)[:500]}
                )

            if span:
                end_span(span)

            return {
                "task_id": task_id,
                "status": "completed",
                "result": result,
                "latency_ms": latency_ms,
            }

        except Exception as e:
            # 同上：已按超时收尾的任务，迟到线程的异常同样不许改写状态。
            # R2：同成功路径，锁内复核 + 迟到分支重申 FAILED 终态。
            with self._state_lock():
                if task.metadata.get("_timed_out") or task.metadata.get(
                        "_run_generation", 0) != run_generation:
                    if task.metadata.get("_timed_out"):
                        task.status = GraphTaskStatus.FAILED
                    return {
                        "task_id": task_id,
                        "status": "failed",
                        "error": task.error or "任务超时，迟到结果已丢弃",
                        "late_result_discarded": True,
                    }
                task.error = goal_error_text(e)
                task.status = GraphTaskStatus.FAILED
                task.completed_at = time.time()
                self.failed_tasks.add(task_id)

            # Track metrics
            latency_ms = (task.completed_at - task.started_at) * 1000
            track_task_execution(task.task_type, "failed", latency_ms / 1000)

            # Persist to memory
            if self.enable_observability and self._memory:
                self._memory.remember(
                    content=f"Task failed: {task.description}",
                    tier=KnowledgeMemoryTier.EPISODIC,
                    importance=0.8,
                    tags=["task", task.task_type, "failed"],
                    metadata={"task_id": task_id,
                              "error": goal_error_text(e)}
                )

            if span:
                end_span(span, error=e)

            return {
                "task_id": task_id,
                "status": "failed",
                "error": goal_error_text(e),
                "latency_ms": latency_ms,
            }

    @observe("goal_task_graph.execute_graph")
    def execute_graph(
        self,
        goal_id: str,
        agent_executor: callable,
        max_parallel: int = 3,
        *,
        task_timeout_seconds: Optional[float] = None,
        pass_task: bool = False,
    ) -> Dict[str, Any]:
        """
        Execute the full task graph for a goal.

        Args:
            goal_id: Goal ID to execute
            agent_executor: Function(agent_id, task_description) -> result
                (with ``pass_task=True``: Function(agent_id, description, task))
            max_parallel: Maximum parallel executions
            task_timeout_seconds: 第二季 V8 新增。单个任务的墙钟上限（同一波
                任务同时开始，按波次粒度执行）；超时任务按 failed 收尾
                （原因写明超时、迟到结果丢弃），整图不陪等。None = 不启用
                （旧行为，其余调用方不受影响）。
            pass_task: 透传给 execute_task，见其 docstring。

        Returns:
            Execution results
        """
        import concurrent.futures
        import contextvars

        # timeout-check-b: garbage task timeout crashed
        # as_completed / int() in the timeout-failure path; inf
        # never timed out; 0 read unbounded. None stays None
        # (opt-in), garbage reads the orchestration default.
        if task_timeout_seconds is not None:
            task_timeout_seconds = timeout_seconds_or_none(
                task_timeout_seconds, high=86400.0) or 300.0

        tasks = self.get_tasks_for_goal(goal_id)
        canonical_goal = self._canonical_goal_key(goal_id)
        if not tasks:
            return {"goal_id": canonical_goal or goal_id,
                    "status": "no_tasks", "results": {}}

        # dag-check-b: only the resident goal is stamped (another
        # goal's run stamped it, goal=None crashed); completion
        # sets sync for THIS goal's tasks only (clearing both
        # wiped every other goal's ledger); terminal tasks are
        # results, never remaining work -- a re-execution failed
        # every completed task as blocked.
        resident = (
            type(self.goal) is GoalDefinition
            and canonical_goal is not None
            and dag_identity_key(self.goal.id)
            == dag_identity_key(canonical_goal))
        if resident:
            self.goal.status = GoalStatus.EXECUTING
        results = {}
        remaining = set()
        for task in tasks:
            self.completed_tasks.discard(task.id)
            self.failed_tasks.discard(task.id)
            status = task_status_name(task.status)
            if status == "completed":
                self.completed_tasks.add(task.id)
                results[task.id] = {
                    "task_id": task.id, "status": "completed",
                    "result": task.result, "terminal": True}
            elif status in ("failed", "skipped"):
                if status == "failed":
                    self.failed_tasks.add(task.id)
                results[task.id] = {
                    "task_id": task.id, "status": status,
                    "error": task.error, "terminal": True}
            else:
                if status == "running" \
                        and not (type(task.metadata) is dict
                                 and task.metadata.get("_timed_out")):
                    task.status = GraphTaskStatus.PENDING
                remaining.add(task.id)

        # Assign agents to tasks (simple round-robin). 第二季 V8：编排层已
        # 预绑定 assigned_agent（真实成员 Bot）的任务不许被轮换占位覆盖。
        max_parallel = bounded_workers(max_parallel, default=3)
        agent_ids = [f"agent_{i}" for i in range(max_parallel)]
        for i, task in enumerate(tasks):
            if not task.assigned_agent:
                task.assigned_agent = agent_ids[i % len(agent_ids)]

        executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_parallel)
        try:
            while remaining:
                # Get ready tasks
                ready = [t for t in tasks if t.id in remaining and self._is_ready(t.id)]

                if not ready:
                    # No task is ready but work remains => the remaining tasks can
                    # never become ready. There are exactly two causes, and BOTH
                    # are terminal:
                    #   (a) a dependency reached a non-completed terminal state
                    #       (failed) -- ``_is_ready`` only accepts deps in
                    #       ``completed_tasks``, so a failed dep blocks forever;
                    #   (b) a dependency cycle.
                    # The previous code only handled (b) and otherwise did
                    # ``time.sleep(0.1); continue`` -- an UNBOUNDED busy-wait that
                    # never terminates: proven hang (a goal whose first task fails
                    # while a second task depends on it spins forever at 10Hz,
                    # holding the thread pool open and the caller never returns).
                    #
                    # Note this is a *provable* deadlock, not a race: every future
                    # submitted in the previous iteration is fully collected by the
                    # ``as_completed`` loop below before control returns here, so
                    # "no ready task" can never be a transient in-flight state.
                    # There is nothing to wait for -- we must terminate honestly.
                    self._fail_blocked_tasks(
                        remaining, tasks, results, cycle=self.has_cycle(
                            [t for t in tasks if t.id in remaining]
                        )
                    )
                    break

                # Submit ready tasks
                future_to_task = {}
                for task in ready[:max_parallel]:
                    remaining.remove(task.id)
                    # 线程池不继承 ContextVar；复制当前上下文，让任务内 provider
                    # 上报的真实 usage 回到本次 Goal 的记账作用域。
                    ctx = contextvars.copy_context()
                    future = executor.submit(
                        ctx.run, self.execute_task, task.id, agent_executor,
                        pass_task=pass_task,
                    )
                    future_to_task[future] = task.id

                # Collect results（V8：启用超时时按波次上限收，超时任务
                # 走 _fail_task_timeout 收尾，未完成的 future 尽力 cancel；
                # 已在跑的线程杀不掉，其迟到结果由 _execute_task_audited
                # 的 _timed_out 守卫丢弃）。
                collected: Set[str] = set()
                try:
                    wave_iter = concurrent.futures.as_completed(
                        future_to_task,
                        timeout=task_timeout_seconds if task_timeout_seconds else None,
                    )
                    for future in wave_iter:
                        tid = future_to_task[future]
                        collected.add(tid)
                        try:
                            result = future.result()
                            results[tid] = result
                        except Exception as e:
                            results[tid] = {"task_id": tid, "status": "failed",
                                            "error": goal_error_text(e)}
                except concurrent.futures.TimeoutError:
                    for future, tid in future_to_task.items():
                        if tid in collected:
                            continue
                        future.cancel()
                        task_obj = self.tasks.get(tid)
                        if task_obj is not None:
                            self._fail_task_timeout(task_obj, results, task_timeout_seconds)

        finally:
            # wait=False：超时收尾后不许陪等迟到线程（其结果已被丢弃）；
            # 正常路径下所有 future 已收齐，wait 与否无差别。
            executor.shutdown(wait=False)
        # Determine overall status
        completed_count = sum(1 for r in results.values() if r.get("status") == "completed")
        failed_count = sum(1 for r in results.values()
                           if r.get("status") in ("failed", "skipped"))

        if failed_count == 0:
            if resident:
                self.goal.status = GoalStatus.COMPLETED
            overall_status = "completed"
        elif completed_count == 0:
            if resident:
                self.goal.status = GoalStatus.FAILED
            overall_status = "failed"
        else:
            # Partial success must NOT be recorded as COMPLETED: ``goal.status`` is
            # what ``save_state`` persists and what ``get_graph_summary`` reports,
            # so stamping COMPLETED on a partially-failed goal makes a partial
            # failure indistinguishable from a clean success after a restart.
            if resident:
                self.goal.status = GoalStatus.PARTIAL
            overall_status = "partial"

        if resident:
            self.goal.updated_at = time.time()

        return {
            "goal_id": canonical_goal or goal_id,
            "goal_description": (self.goal.description
                                 if resident else "unknown"),
            "status": overall_status,
            "total_tasks": len(tasks),
            "completed": completed_count,
            "failed": failed_count,
            "results": results,
            "execution_order": [t.id for t in self.get_execution_order(tasks)],
        }

    def _fail_task_timeout(
        self,
        task: TaskNode,
        results: Dict[str, Any],
        timeout_seconds: Optional[float],
    ) -> None:
        """第二季 V8：把一个超时未归的任务按 failed 终局收尾。

        置 ``_timed_out`` 标记后，迟到线程无论成功失败都不许改写本任务的
        状态/结果（守卫在 ``_execute_task_audited`` 的写回路径上）。
        """
        limit = int(timeout_seconds_or_none(
            timeout_seconds, high=86400.0) or 0)
        # R2：定案在状态锁内完成，与执行入口/回写的 check-and-set 互斥，
        # 杜绝「定案与 RUNNING 迁移交错」的残余窗口。
        with self._state_lock():
            task.metadata["_timed_out"] = True
            task.status = GraphTaskStatus.FAILED
            task.error = (
                f"任务超时（超过 {limit} 秒未完成），已按失败收尾；"
                "迟到的结果会被丢弃，不计入汇总。"
            )
            task.completed_at = time.time()
            self.failed_tasks.add(task.id)
        results[task.id] = {
            "task_id": task.id,
            "status": "failed",
            "error": task.error,
            "timed_out": True,
        }

    def reset_timed_out_task(self, task_id: str) -> bool:
        """恢复一个超时定案的任务为 pending，可重新执行（I/J v6）。

        审批等待类任务超时后审批迟到批准、或外部条件恢复时，此前
        无任何恢复路径：任务终态 failed、重跑零执行、已批准的工作
        被丢弃（2026-12-31 实测）。本方法只恢复 ``_timed_out`` 定案
        的任务（普通 failed/completed 不可逆，返回 False）；代际 +1
        使仍在跑的迟到线程回写被丢弃且不改写新一轮状态；超时记入
        attempts，编排层据此推进 idempotency attempt 序号，不与
        上一轮副作用同键。
        """
        canonical = dag_canonical_id(task_id, self.tasks) \
            if type(self.tasks) is dict else None
        if canonical is None or type(self.tasks.get(canonical)) is not TaskNode:
            return False
        task = self.tasks[canonical]
        with self._state_lock():
            if task.status != GraphTaskStatus.FAILED \
                    or not task.metadata.get("_timed_out"):
                return False
            attempts = task.metadata.get("attempts")
            if type(attempts) is not list:
                attempts = []
                task.metadata["attempts"] = attempts
            attempts.append({
                "bot_id": task.metadata.get("bot_id"),
                "bot_name": task.metadata.get("bot_name"),
                "error": task.error or "任务超时",
            })
            task.metadata["_timed_out"] = False
            generation = task.metadata.get("_run_generation", 0)
            task.metadata["_run_generation"] = (
                generation + 1 if type(generation) is int else 1)
            task.status = GraphTaskStatus.PENDING
            task.error = None
            task.result = None
            task.completed_at = None
            self.failed_tasks.discard(task.id)
            self.completed_tasks.discard(task.id)
            return True

    def _fail_blocked_tasks(
        self,
        remaining: Set[str],
        tasks: List[TaskNode],
        results: Dict[str, Any],
        *,
        cycle: bool,
    ) -> None:
        """Terminally fail every task that can never become ready.

        Called from :meth:`execute_graph` when no remaining task is ready. Each
        blocked task is failed with the *actual* reason it is blocked -- a failed
        dependency (transitively), a dependency that does not exist, or a cycle --
        rather than a single blanket message. "Marked failed" is not the same as
        "we know why it failed", and the reason is what makes the resulting goal
        failure diagnosable from the outside.
        """
        for tid in sorted(remaining):
            task = self.tasks[tid]
            if cycle:
                error = "Circular dependency detected"
            else:
                error = self._describe_block(tid)
            task.status = GraphTaskStatus.FAILED
            task.error = error
            task.completed_at = time.time()
            self.failed_tasks.add(tid)
            results[tid] = {"task_id": tid, "status": "failed", "error": error}

    def _set_has_identity(self, values: Any, canonical: Any) -> bool:
        # dag-check-b: a shadow spelling in a completion set is
        # the same identity, never a second ledger entry.
        key = dag_identity_key(canonical)
        if key is None or type(values) not in (set, frozenset):
            return False
        if canonical in values:
            return True
        return any(dag_identity_key(v) == key
                   for v in list(values)[:MAX_DAG_TASKS])

    def _dep_completed(self, dep_id: Any) -> bool:
        """dag-check: a shadow dep spelling reaches the stored
        node, and a completed-status dep counts even when the
        completion set was cleared for another goal's run."""
        canonical = dag_canonical_id(dep_id, self.tasks) \
            if type(self.tasks) is dict else None
        if canonical is not None:
            if self._set_has_identity(self.completed_tasks, canonical):
                return True
            dep_task = self.tasks.get(canonical)
            return type(dep_task) is TaskNode and \
                task_status_name(dep_task.status) == "completed"
        judged = goal_id_or_none(dep_id)
        return judged is not None and self._set_has_identity(
            self.completed_tasks, judged)

    def _describe_block(self, task_id: str) -> str:
        """Explain why ``task_id`` can never run, naming the offending dep."""
        canonical = dag_canonical_id(task_id, self.tasks) \
            if type(self.tasks) is dict else None
        task = self.tasks.get(canonical) if canonical else None
        if type(task) is not TaskNode:
            return "Task not found"
        for dep in depends_on_list(task.depends_on):
            dep_canonical = dag_canonical_id(dep, self.tasks)
            if dep_canonical is not None and self._set_has_identity(
                    self.failed_tasks, dep_canonical):
                return f"Blocked: dependency '{dep}' failed"
            dep_task = self.tasks.get(dep_canonical) \
                if dep_canonical else None
            if type(dep_task) is not TaskNode:
                if not self._dep_completed(dep):
                    return f"Blocked: dependency '{dep}' does not exist"
                continue
            if task_status_name(dep_task.status) != "completed" \
                    and not self._set_has_identity(
                        self.completed_tasks, dep_canonical):
                return (
                    f"Blocked: dependency '{dep}' is "
                    f"{task_status_name(dep_task.status)}, "
                    "never completed"
                )
        return "Blocked: dependencies can never be satisfied"

    def _is_ready(self, task_id: str) -> bool:
        """Check if task is ready to execute."""
        canonical = dag_canonical_id(task_id, self.tasks) \
            if type(self.tasks) is dict else None
        task = self.tasks.get(canonical) if canonical else None
        if type(task) is not TaskNode or task_status_name(
                task.status) not in ("pending", "ready"):
            return False
        return all(self._dep_completed(dep_id)
                   for dep_id in depends_on_list(task.depends_on))

    def get_graph_summary(self, goal_id: str) -> Dict[str, Any]:
        """Get summary of the task graph for a goal."""
        tasks = self.get_tasks_for_goal(goal_id)

        if not tasks:
            return {"goal_id": goal_id, "task_count": 0}

        type_counts = defaultdict(int)
        for task in tasks:
            type_counts[task_type_name(task.task_type)] += 1

        return {
            "goal_id": goal_id_or_none(goal_id),
            "goal_description": (goal_text_or_none(self.goal.description)
                                 if self.goal else None) or "unknown",
            "goal_status": (goal_status_name(self.goal.status)
                            if self.goal else "unknown"),
            "task_count": len(tasks),
            "task_types": dict(type_counts),
            "has_cycle": self.has_cycle(tasks),
            "execution_order": [t.id for t in self.get_execution_order(tasks)],
            # dag-check-b: status is the truth; shadow/cleared
            # completion sets read completed work as zero.
            "completed": len([t for t in tasks if task_status_name(
                t.status) == "completed"]),
            "failed": len([t for t in tasks if task_status_name(
                t.status) == "failed"]),
            "skipped": len([t for t in tasks if task_status_name(
                t.status) == "skipped"]),
            "pending": len([t for t in tasks
                            if task_status_name(t.status) == "pending"]),
            # 目标的步骤记录：目标本身没有独立的 steps 表，步骤就是分解出的
            # TaskNode（B组第二轮透出）。每一步含状态/优先级/负责人/依赖，
            # 调用方不用再拼 get_tasks_for_goal 才能看到步骤明细。
            "steps": [
                {
                    "id": goal_id_or_none(t.id),
                    "description": goal_text_or_none(t.description) or "",
                    "task_type": task_type_name(t.task_type),
                    "status": task_status_name(t.status),
                    "priority": task_priority(t.priority),
                    "assigned_agent": goal_id_or_none(t.assigned_agent),
                    "depends_on": depends_on_list(t.depends_on),
                    "started_at": goal_epoch(t.started_at,
                                             default_now=False),
                    "completed_at": goal_epoch(t.completed_at,
                                               default_now=False),
                }
                for t in tasks
            ],
        }

    # ------------------------------------------------------------------ #
    # Durable persistence (restart recovery) -- stdlib json only, no deps.
    # ------------------------------------------------------------------ #

    @staticmethod
    def _default_state_path() -> str:
        """Default location for the persisted planner state.

        ``JARVIS_WORKSPACE_ROOT`` > ``JARVIS_DATA_DIR`` > repo-root fallback
        (see ``src.common.data_paths``), so isolation runs never write to the
        shared development tree.
        """
        return workspace_store_path("planner_state.json")

    def _serialize_goal(self, goal: Optional[GoalDefinition]) -> Optional[Dict[str, Any]]:
        if goal is None:
            return None
        return {
            "id": goal_id_or_none(goal.id),
            "description": goal_text_or_none(goal.description) or "",
            "priority": goal_priority(goal.priority),
            "status": goal_status_name(goal.status),
            "metadata": goal_metadata(goal.metadata),
            "created_at": goal_epoch(goal.created_at),
            "updated_at": goal_epoch(goal.updated_at),
        }

    def _serialize_task(self, task: TaskNode) -> Dict[str, Any]:
        # result may be an arbitrary object; keep it JSON-safe or fall back to a
        # stringified form so the dump never raises during restart recovery.
        # goal-check: result/metadata cleaned (secret keys dropped,
        # NaN/containers never persisted), fields judged.
        return {
            "id": goal_id_or_none(task.id),
            "description": goal_text_or_none(task.description) or "",
            "task_type": task_type_name(task.task_type),
            "depends_on": depends_on_list(task.depends_on),
            "status": task_status_name(task.status),
            "assigned_agent": goal_id_or_none(task.assigned_agent),
            "result": goal_result(task.result),
            "error": goal_text_or_none(task.error, 2000),
            "priority": task_priority(task.priority),
            "metadata": goal_metadata(task.metadata),
            "created_at": goal_epoch(task.created_at),
            "started_at": goal_epoch(task.started_at, default_now=False),
            "completed_at": goal_epoch(task.completed_at,
                                       default_now=False),
        }

    @staticmethod
    def _read_persisted_state(path: str) -> Dict[str, Any]:
        """写事务内重读磁盘状态。

        读不到（不存在）返回空字典；读失败/损坏必须抛错 —— 用空快照覆盖
        唯一副本会让整张任务图消失。
        """
        if not os.path.exists(path):
            return {}
        # dag-check-b: duplicate keys silently swapped the task
        # ledger on read/merge; strict judgement delegates to
        # goal_value, never a second parser copy.
        try:
            ok, data = dag_state_loads(read_text_with_retry(path))
        except Exception as exc:  # noqa: BLE001 - corrupt state must fail closed
            raise PlannerStateError(
                f"读取任务图状态失败（{path}）：{type(exc).__name__}: {exc}；"
                "为避免覆盖唯一副本，本次写入已拒绝"
            ) from exc
        if not ok:
            raise PlannerStateError(
                f"读取任务图状态失败（{path}）：状态不是严格 JSON；"
                "为避免覆盖唯一副本，本次写入已拒绝")
        if not isinstance(data, dict):
            raise PlannerStateError(
                f"任务图状态结构不合法（{path}）：期望 JSON 对象，"
                f"实际 {type(data).__name__}；本次写入已拒绝"
            )
        return data

    @staticmethod
    def _merge_state_documents(
        disk: Dict[str, Any], memory: Dict[str, Any]
    ) -> Dict[str, Any]:
        """把本实例的目标态合并进磁盘现状。

        * 同一个 goal id（或磁盘为空/无 goal）：按 task id 合并 —— 磁盘上
          另一个写入者新增、本实例还不知道的任务保留，同一 id 以内存为准
          （内存是这个图当前的目标态，完成/失败状态不会被磁盘旧值回退）；
        * 不同 goal id：这是另一个任务的图，整份替换。把上一个目标的任务
          混进新目标会破坏依赖图，比"后写者覆盖"更糟；
        * **终态不可回退**：任务的 COMPLETED/FAILED/SKIPPED、目标的
          COMPLETED/FAILED/PARTIAL 一旦落盘就不能被一个持旧快照的并发写入者
          改回 PENDING/RUNNING。状态流转本身是单向的，单调合并既防止已完成
          的任务被回退，又不阻塞"PENDING → COMPLETED"这类正常推进。
        """
        if not isinstance(disk, dict) or not disk:
            return memory
        disk_goal = disk.get("goals")
        memory_goal = memory.get("goals")
        # dag-check: a shadow goal spelling is the same goal --
        # G1 on disk vs g1 in memory read as a different goal
        # and the terminal disk state was discarded whole.
        same_goal = (
            type(disk_goal) is dict and type(memory_goal) is dict
            and dag_identity_key(disk_goal.get("id")) is not None
            and dag_identity_key(disk_goal.get("id"))
            == dag_identity_key(memory_goal.get("id")))
        if (
            type(disk_goal) is dict
            and type(memory_goal) is dict
            and not same_goal
        ):
            return memory

        terminal_task = {
            GraphTaskStatus.COMPLETED.value,
            GraphTaskStatus.FAILED.value,
            GraphTaskStatus.SKIPPED.value,
        }
        tasks: Dict[str, Dict[str, Any]] = {}
        for item in dag_scan_rows(disk.get("tasks")):
            key = dag_identity_key(item.get("id")) \
                if type(item) is dict else None
            if key is not None and key not in tasks:
                tasks[key] = item
                if len(tasks) >= MAX_DAG_TASKS:
                    break
        for item in dag_scan_rows(memory.get("tasks")):
            key = dag_identity_key(item.get("id")) \
                if type(item) is dict else None
            if key is None:
                continue
            existing = tasks.get(key)
            # 磁盘已是终态，而内存持有的是非终态旧快照：保留磁盘，不回退。
            # dag-check: shadow task spelling cannot roll it back.
            if (
                type(existing) is dict
                and task_status_name(existing.get("status"))
                in terminal_task
                and task_status_name(item.get("status"))
                not in terminal_task
            ):
                continue
            if existing is None and len(tasks) >= MAX_DAG_TASKS:
                continue
            tasks[key] = item

        terminal_goal = {
            GoalStatus.COMPLETED.value,
            GoalStatus.FAILED.value,
            GoalStatus.PARTIAL.value,
        }
        if (
            same_goal
            and goal_status_name(disk_goal.get("status"))
            in terminal_goal
            and goal_status_name(memory_goal.get("status"))
            not in terminal_goal
        ):
            merged_goal = disk_goal
        else:
            merged_goal = memory_goal if memory_goal is not None else disk_goal

        return {
            "version": memory.get("version", 1),
            "goals": merged_goal,
            "tasks": list(tasks.values()),
        }

    def save_state(self, path: Optional[str] = None) -> str:
        """Persist goals + tasks to a JSON file.

        Returns the path written. Uses only the stdlib ``json`` module so no
        third-party dependency is introduced. Call this after (or during)
        execution so a process restart can recover the graph via
        :meth:`load_state`.

        写入事务：进程锁 → OS 文件锁 → 锁内重读磁盘并按 task id 做目标态合并
        → 唯一临时文件 + fsync + 重试 replace。失败抛
        :class:`PlannerStateError`，不会"返回路径但文件是半截/被覆盖"。
        """
        path = path or self._default_state_path()
        data = {
            "version": 1,
            "goals": self._serialize_goal(self.goal),
            "tasks": [self._serialize_task(t) for t in self.tasks.values()],
        }
        with _STATE_WRITE_LOCK:
            with exclusive_file_lock(f"{path}.lock", description="任务图状态"):
                merged = self._merge_state_documents(
                    self._read_persisted_state(path), data
                )
                try:
                    atomic_write_text(
                        path, json.dumps(merged, ensure_ascii=False, indent=2)
                    )
                except Exception as exc:  # noqa: BLE001
                    raise PlannerStateError(
                        f"任务图状态写入失败（{path}）：{type(exc).__name__}: "
                        f"{exc}；本次修改未落盘"
                    ) from exc
        return path

    @classmethod
    def load_state(
        cls, path: Optional[str] = None, **init_kwargs: Any
    ) -> "GoalTaskGraph":
        """Load a previously saved planner state into a fresh instance.

        The restored instance carries the same goal id, task ids, statuses,
        dependency edges and completion sets, enabling recovery across a
        process restart. ``**init_kwargs`` are forwarded to the constructor
        (e.g. ``enable_observability=False``).
        """
        resolved = path or cls._default_state_path()
        if not os.path.exists(resolved):
            raise FileNotFoundError(f"planner state not found: {resolved}")
        ok, data = dag_state_loads(read_text_with_retry(resolved))
        if not ok:
            raise PlannerStateError(
                "planner state is not valid JSON")
        if not isinstance(data, dict):
            raise PlannerStateError("planner state is not an object")
        graph = cls(**init_kwargs)
        goal_data = data.get("goals")
        if isinstance(goal_data, dict):
            try:
                graph.goal = GoalDefinition(
                    id=goal_data.get("id"),
                    description=goal_data.get("description", ""),
                    priority=goal_data.get("priority", "medium"),
                    status=goal_data.get("status", "pending"),
                    metadata=goal_data.get("metadata", {}),
                    created_at=goal_data.get("created_at"),
                    updated_at=goal_data.get("updated_at"),
                )
            except ValueError:
                graph.goal = None  # stock bad goal row: skip, no rewrite
        seen_keys: Set[str] = set()
        for td in dag_scan_rows(data.get("tasks")):
            if type(td) is not dict:
                continue
            # dag-check: shadow/duplicate stock rows first-win;
            # a later pending Alice overwrote the completed
            # Alice while the completion set kept her, and
            # goal_tasks listed her twice.
            row_key = dag_identity_key(td.get("id"))
            if row_key is None or row_key in seen_keys:
                continue
            try:
                task = TaskNode(
                    id=td.get("id"),
                    description=td.get("description", ""),
                    task_type=td.get("task_type", "general"),
                    depends_on=td.get("depends_on", []),
                    status=td.get("status", "pending"),
                    assigned_agent=td.get("assigned_agent"),
                    result=goal_result(td.get("result")),
                    error=td.get("error"),
                    priority=td.get("priority", 0),
                    metadata=td.get("metadata", {}),
                    created_at=td.get("created_at"),
                    started_at=td.get("started_at"),
                    completed_at=td.get("completed_at"),
                )
            except ValueError:
                continue  # stock bad task row: skip, no rewrite
            # dag-check-b: a crashed run's running/ready tasks
            # recover as pending work; loaded verbatim they were
            # failed as blocked on the first re-execution.
            if task.status in (GraphTaskStatus.RUNNING,
                               GraphTaskStatus.READY):
                task.status = GraphTaskStatus.PENDING
            seen_keys.add(row_key)
            graph.tasks[task.id] = task
            if graph.goal is not None:
                graph.goal_tasks[graph.goal.id].append(task.id)
            if task.status == GraphTaskStatus.COMPLETED:
                graph.completed_tasks.add(task.id)
            elif task.status == GraphTaskStatus.FAILED:
                graph.failed_tasks.add(task.id)
            if len(graph.tasks) >= MAX_DAG_TASKS:
                break
        if graph.goal is not None and graph.goal.status in (
                GoalStatus.EXECUTING, GoalStatus.DECOMPOSING):
            graph.goal.status = (GoalStatus.DECOMPOSED if graph.tasks
                                 else GoalStatus.PENDING)
        canonical_map = {dag_identity_key(tid): tid
                         for tid in graph.tasks}
        for task in graph.tasks.values():
            task.depends_on = [
                canonical_map.get(dag_identity_key(dep) or "", dep)
                for dep in depends_on_list(task.depends_on)]
        graph._rebuild_dependencies()
        return graph


# Convenience function for quick goal decomposition


def decompose_goal(
    description: str,
    priority: str = "medium",
    provider: Optional[BaseProvider] = None,
) -> List[TaskNode]:
    """
    Quick function to decompose a goal into tasks.

    Args:
        description: Goal description
        priority: Goal priority
        provider: AI provider (optional)

    Returns:
        List of TaskNode objects
    """
    graph = GoalTaskGraph(provider=provider)
    goal = GoalDefinition(
        id=f"goal_{uuid.uuid4().hex[:8]}",
        description=description,
        priority=priority,
    )
    return graph.decompose_goal(goal)
