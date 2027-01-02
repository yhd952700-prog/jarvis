"""
AI Employee Module for Jarvis AI OS

Provides multi-agent coordination framework for complex task execution.
Supports agent pools, task distribution, result aggregation, and KPI reporting.
"""

from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout, as_completed

from ..common.pool_bounds import bounded_workers
from ..common.agent_value import (
    agent_count_judged, bounded_text, clean_record, counter_judged,
    employee_name_or_none, entries_or_empty, epoch_judged,
    id_list_or_empty, judged_task_rows, last_activity_clean,
    outcome_judged, priority_judged, response_clean,
    MAX_POOL_EMPLOYEES, pool_employee_key, pool_employee_name,
    pool_employee_or_none, pool_result_clean,
    pool_task_rows, prompts_clean,
    registry_or_empty, result_row_clean, task_ids_or_empty,
    timeout_or_default)
from .providers import BaseProvider, get_provider

# 重依赖一律按需导入 —— 本模块会被 ``EmployeeStore`` 拉进名册读取路径，而名册
# 只需要 JSON 摘要。实测把 ``knowledge.memory``（mem0 → openai → qdrant_client）
# 与本模块的 observability 依赖放在顶层，会让首个 ``/v1/dashboard/roster``
# 请求付 6–12 秒的一次性导入成本。指标/追踪/长期记忆都只服务"真正执行任务"，
# 放到首次使用时再加载，语义不变，失败仍降级为无操作。
_metrics_module: Any = None
_tracing_module: Any = None


def _metrics():
    """首次调用时导入指标模块；不可用则永久降级为 None。"""
    global _metrics_module
    if _metrics_module is None:
        try:
            from ..observability import metrics as _impl
        except Exception:  # pragma: no cover - prometheus_client 可选
            _impl = None
        _metrics_module = _impl or False
    return _metrics_module or None


def track_agent_task(*args, **kwargs):
    module = _metrics()
    if module is None:
        return None
    return module.track_agent_task(*args, **kwargs)


def track_coordination(*args, **kwargs):
    module = _metrics()
    if module is None:
        return None
    return module.track_coordination(*args, **kwargs)


def _tracing():
    """首次调用时导入追踪模块；不可用则永久降级为 None。"""
    global _tracing_module
    if _tracing_module is None:
        try:
            from ..observability import tracing as _impl
        except Exception:  # pragma: no cover - OpenTelemetry 可选
            _impl = None
        _tracing_module = _impl or False
    return _tracing_module or None


def create_span(name: str, **kwargs):
    module = _tracing()
    if module is None:
        return None
    return module.create_span(name, **kwargs)


def end_span(span_context, error=None):
    module = _tracing()
    if module is None or span_context is None:
        return None
    return module.end_span(span_context, error=error)


def _span_attributes():
    module = _tracing()
    return module.AISpanAttributes if module is not None else None


class AgentStatus(Enum):
    """Agent execution status.

    Lifecycle (MASTER-SPEC Phase 3): create → run → pause → resume → stop → recover.
    """
    IDLE = "idle"              # created, ready to run
    BUSY = "busy"              # employee pool engaged on a goal (run-level)
    RUNNING = "running"        # actively executing a task
    PAUSED = "paused"          # suspended mid-flight, resumable
    STOPPED = "stopped"        # terminal stop, not resumable
    COMPLETED = "completed"    # task finished successfully
    FAILED = "failed"          # task raised an error
    RECOVERING = "recovering"  # restoring state from a checkpoint


class EmployeeTaskStatus(Enum):
    """Task execution status."""
    PENDING = "pending"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


def _correction_rules_block(agent: "Agent") -> str:
    """本 Agent 当前生效的机主纠错规矩段（无规矩/读失败 → 空串）。

    归属键取 ``metadata["bot_key"]``（员工在 ``_create_agents`` 写入、
    构造方在构造时写入）；没有归属键时只取全局规矩——全局规矩
    对所有 Bot 生效，这一点不依赖归属键是否齐全。
    """
    try:
        from .correction_rules import correction_rules_block

        bot_key = ""
        if isinstance(getattr(agent, "metadata", None), dict):
            bot_key = employee_name_or_none(
                agent.metadata.get("bot_key")) or ""
        return correction_rules_block(bot_key)
    except Exception:  # noqa: BLE001 - 规矩注入失败不打断执行（模块内已记日志）
        return ""


@dataclass
class Agent:
    """Represents an AI agent in the employee pool."""
    id: str
    agent_type: str
    name: str
    provider: BaseProvider
    system_prompt: str = ""
    status: AgentStatus = AgentStatus.IDLE
    current_task: Optional[str] = None
    completed_tasks: int = 0
    failed_tasks: int = 0
    total_latency_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    checkpoint_state: Optional[Dict[str, Any]] = None
    #: 执行期按当前配置解析 provider（未显式注入实例时由 Employee 设置）。
    #: 不长期持有构建时的快照，否则控制台改 Key/改默认模型后仍用旧 Key。
    provider_resolver: Optional[Callable[[], BaseProvider]] = None

    def __post_init__(self) -> None:
        # 生命周期形状判定唯一权威 src/common/lifecycle_value.py
        # （lifecycle-check 20261226）：字符串状态归一同枚举，
        # 垃圾状态直构拒绝，计数判定。
        from ..common.count_value import nonneg_int
        from ..common.lifecycle_value import (
            agent_status_value, clean_metadata,
            judged_checkpoint_state, judged_task_text,
            lifecycle_identity_or_none, text_or_empty)
        from ..common.money_amount import finite_nonnegative

        judged = agent_status_value(self.status)
        if not judged:
            raise ValueError("invalid agent status")
        self.status = AgentStatus(judged)
        # lifecycle-check-d: identity fields judged (a secret or
        # container id/type/name never rides results/notifications),
        # metadata cleaned+copied at construction (secret keys
        # dropped, caller alias broken), task/checkpoint judged.
        for field_name in ("id", "agent_type", "name"):
            identity = lifecycle_identity_or_none(
                getattr(self, field_name))
            if identity is None:
                raise ValueError(f"invalid agent {field_name}")
            setattr(self, field_name, identity)
        self.system_prompt = text_or_empty(self.system_prompt)
        self.current_task = judged_task_text(self.current_task)
        self.completed_tasks = nonneg_int(self.completed_tasks)
        self.failed_tasks = nonneg_int(self.failed_tasks)
        self.total_latency_ms = finite_nonnegative(
            self.total_latency_ms) or 0.0
        self.metadata = clean_metadata(self.metadata)
        self.checkpoint_state = (
            judged_checkpoint_state(self.checkpoint_state)
            if self.checkpoint_state is not None else None)

    def _status_value(self) -> str:
        from ..common.lifecycle_value import agent_status_value

        if isinstance(self.status, AgentStatus):
            return self.status.value
        return agent_status_value(self.status) or ""

    def execute(self, task: str, **kwargs) -> Dict[str, Any]:
        """Execute a task using this agent's provider.

        PAUSED 已暂停、STOPPED 终态、RUNNING/RECOVERING 进行中、
        垃圾状态一律拒绝且不调 provider（lifecycle-check
        20261226）；任务非文本同样拒绝不崩；kwargs 敏感键剥离。
        """
        from ..common.lifecycle_value import (
            EXECUTABLE_VALUES,
            clean_provider_kwargs,
            judged_task_text,
            lifecycle_identity_or_none,
        )

        judged = self._status_value()
        # lifecycle-check-d: secret-shaped task text is refused
        # zero-call and never echoed; identity fields judged.
        judged_task = judged_task_text(task)
        if judged not in EXECUTABLE_VALUES or judged_task is None:
            return {
                "agent_id": lifecycle_identity_or_none(self.id) or "",
                "agent_type": lifecycle_identity_or_none(
                    self.agent_type) or "",
                "task": judged_task,
                "result": None,
                "status": "failed",
                "latency_ms": 0.0,
                "error": f"agent not executable: {judged or 'invalid'}"
                if judged not in EXECUTABLE_VALUES
                else "invalid task",
            }
        task = judged_task
        kwargs = clean_provider_kwargs(kwargs)
        # Mutated counters/latency judged before increment; a
        # container system_prompt never reprs into the prompt
        # (lifecycle-check-b 20261227).
        from ..common.count_value import nonneg_int
        from ..common.lifecycle_value import text_or_empty
        from ..common.money_amount import finite_nonnegative
        self.completed_tasks = nonneg_int(self.completed_tasks)
        self.failed_tasks = nonneg_int(self.failed_tasks)
        self.total_latency_ms = finite_nonnegative(
            self.total_latency_ms) or 0.0
        self.system_prompt = text_or_empty(self.system_prompt)
        self.status = AgentStatus.RUNNING
        self.current_task = task
        start_time = time.time()

        # Use tracing if available（属性键同样按需取，避免顶层拉入 OTel SDK）
        span_attrs = _span_attributes()
        span = create_span(
            f"agent.execute.{self.agent_type}",
            attributes={
                span_attrs.AGENT_TYPE: self.agent_type,
                span_attrs.AGENT_TASK: task[:100],
            }
            if span_attrs is not None
            else {"agent_type": self.agent_type, "agent_task": task[:100]},
        )

        try:
            # Build prompt with system prompt
            full_prompt = f"{self.system_prompt}\n\nTask: {task}" if self.system_prompt else task

            # 机主纠错规矩注入（S3-2 纠错回路）：执行时动态读规矩库，
            # 新增/撤销立即生效，不需重建 Agent；读不到规矩段就不加，
            # 绝不因规矩库故障打断任务本身（失败在 correction_rules 里记日志）。
            rules_block = _correction_rules_block(self)
            if rules_block:
                full_prompt = f"{rules_block}\n\n{full_prompt}"

            # Generate response with retry（执行前按当前配置解析：
            # 控制台改 Key / 改默认模型后无需重启即可生效）。
            provider = (
                self.provider_resolver() if self.provider_resolver else self.provider
            )
            response = provider.generate_with_retry(full_prompt, **kwargs)

            latency_ms = (time.time() - start_time) * 1000
            self.total_latency_ms += latency_ms
            self.completed_tasks += 1
            self.status = AgentStatus.COMPLETED
            self.current_task = None

            # Track metrics
            track_agent_task(self.agent_type, "completed", latency_ms / 1000)

            if span:
                end_span(span)

            return {
                "agent_id": lifecycle_identity_or_none(self.id) or "",
                "agent_type": lifecycle_identity_or_none(
                    self.agent_type) or "",
                "task": task,
                # employee-check-b: provider response judged
                # like a result record, never raw secret.
                "result": response_clean(response),
                "status": "completed",
                "latency_ms": latency_ms,
            }

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            self.total_latency_ms += latency_ms
            self.failed_tasks += 1
            self.status = AgentStatus.FAILED
            self.current_task = None

            # Track metrics
            track_agent_task(self.agent_type, "failed", latency_ms / 1000)

            if span:
                end_span(span, error=e)

            # Exception text may carry secrets; only the type name
            # is presented (lifecycle-check-b 20261227).
            return {
                "agent_id": lifecycle_identity_or_none(self.id) or "",
                "agent_type": lifecycle_identity_or_none(
                    self.agent_type) or "",
                "task": task,
                "result": None,
                "status": "failed",
                "latency_ms": latency_ms,
                "error": type(e).__name__,
            }

    def _avatar_agent_id(self) -> str:
        # 员工归属优先 metadata.bot_key（Employee 注入），否则自身 id；
        # lifecycle-check-d: judged identity only, a secret bot_key
        # never rides the notification face.
        from ..common.lifecycle_value import lifecycle_identity_or_none
        meta = self.metadata if type(self.metadata) is dict else {}
        return (lifecycle_identity_or_none(meta.get("bot_key"))
                or lifecycle_identity_or_none(self.id) or "")

    def pause(self) -> bool:
        """Pause the agent if it is idle or running (lifecycle: pause)."""
        if self._status_value() in (
                AgentStatus.IDLE.value, AgentStatus.RUNNING.value):
            self.status = AgentStatus.PAUSED
            from ..avatar_state_adapters import notify_agent_paused
            from ..common.lifecycle_value import judged_task_text

            notify_agent_paused(self._avatar_agent_id(),
                                task_id=judged_task_text(self.current_task))
            return True
        return False

    def resume(self) -> bool:
        """Resume a paused agent (lifecycle: resume)."""
        if self._status_value() == AgentStatus.PAUSED.value:
            self.status = AgentStatus.IDLE
            from ..avatar_state_adapters import notify_agent_resumed
            from ..common.lifecycle_value import judged_task_text

            notify_agent_resumed(self._avatar_agent_id(),
                                 task_id=judged_task_text(self.current_task))
            return True
        return False

    def stop(self) -> bool:
        """Stop the agent (terminal; not resumable — lifecycle: stop)."""
        self.status = AgentStatus.STOPPED
        self.current_task = None
        from ..avatar_state_adapters import notify_process_exit

        notify_process_exit(self._avatar_agent_id())
        return True

    def checkpoint(self) -> Dict[str, Any]:
        """Snapshot current execution state for later recovery."""
        from ..common.lifecycle_value import checkpoint_snapshot

        snapshot = checkpoint_snapshot(
            self._status_value(), self.current_task,
            self.completed_tasks, self.failed_tasks,
            self.total_latency_ms, self.metadata)
        import copy as _copy
        self.checkpoint_state = _copy.deepcopy(snapshot)
        return snapshot

    def recover(self) -> bool:
        """Restore execution state from a checkpoint (lifecycle: recover)."""
        from ..common.lifecycle_value import (
            checkpoint_fields_or_none, checkpoint_snapshot)
        # lifecycle-check-d: shadow field spellings are those
        # fields; exact+shadow conflicts and dict subclasses
        # fail closed instead of a fabricated empty recovery.
        fields = checkpoint_fields_or_none(self.checkpoint_state)
        if fields is None:
            return False
        snap = checkpoint_snapshot(
            "idle", fields.get("current_task"),
            fields.get("completed_tasks", 0),
            fields.get("failed_tasks", 0),
            fields.get("total_latency_ms", 0.0),
            fields.get("metadata"))
        self.status = AgentStatus.RECOVERING
        self.current_task = snap["current_task"]
        self.completed_tasks = snap["completed_tasks"]
        self.failed_tasks = snap["failed_tasks"]
        self.total_latency_ms = snap["total_latency_ms"]
        if snap["metadata"]:
            self.metadata = snap["metadata"]
        self.status = AgentStatus.IDLE
        from ..avatar_state_adapters import notify_connection_restored

        notify_connection_restored(self._avatar_agent_id())
        return True


@dataclass
class EmployeeTask:
    """Represents a task to be executed by agents."""
    id: str
    description: str
    task_type: str = "general"
    priority: int = 0
    depends_on: List[str] = field(default_factory=list)
    status: EmployeeTaskStatus = EmployeeTaskStatus.PENDING
    assigned_agent: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None

    def __post_init__(self) -> None:
        # lifecycle-check-d: string/shadow status is that status
        # (never hidden work beside the KPI count), garbage
        # status refused like Agent; identity/text/count faces
        # judged, secret description/result never rides.
        from ..common.lifecycle_value import (
            judged_task_text, lifecycle_identity_or_none,
            task_status_value)
        judged_id = lifecycle_identity_or_none(self.id)
        if judged_id is None:
            raise ValueError("invalid employee task id")
        self.id = judged_id
        self.description = judged_task_text(self.description) or ""
        self.task_type = lifecycle_identity_or_none(
            self.task_type) or "general"
        self.priority = priority_judged(self.priority)
        self.depends_on = entries_or_empty(self.depends_on)
        judged_status = task_status_value(self.status)
        if not judged_status:
            raise ValueError("invalid employee task status")
        self.status = EmployeeTaskStatus(judged_status)
        self.assigned_agent = lifecycle_identity_or_none(
            self.assigned_agent)
        self.result = clean_record(self.result)
        self.created_at = epoch_judged(self.created_at)
        self.started_at = (epoch_judged(self.started_at)
                           if self.started_at is not None else None)
        self.completed_at = (epoch_judged(self.completed_at)
                             if self.completed_at is not None else None)


class Employee:
    """
    AI Employee - Coordinates multiple agents for complex task execution.

    Features:
    - Agent pool management with different agent types
    - EmployeeTask distribution with dependency resolution
    - Result aggregation
    - KPI reporting
    - Observability integration (metrics, tracing, memory)
    """

    #: ``employment_status`` 的合法取值：在职 / 停用。
    ACTIVE = "active"
    DISABLED = "disabled"

    def __init__(
        self,
        name: str,
        provider: Optional[BaseProvider] = None,
        agent_count: int = 3,
        agent_types: Optional[List[str]] = None,
        system_prompts: Optional[Dict[str, str]] = None,
        enable_observability: bool = True,
        role_description: str = "",
        default_capabilities: Optional[List[str]] = None,
        owner_account_id: str = "",
        employment_status: str = "active",
        employee_id: str = "",
        last_activity: Optional[Dict[str, Any]] = None,
        probation: Optional[Dict[str, Any]] = None,
        model: Optional[str] = None,
        _skip_agent_pool: bool = False,
    ):
        """
        Initialize an Employee.

        Args:
            name: Employee name
            provider: AI provider (defaults to global provider)
            agent_count: Number of agents to create
            agent_types: List of agent types (defaults to ["general"] * agent_count)
            system_prompts: Custom system prompts per agent type
            enable_observability: Enable metrics/tracing/memory integration
            role_description: 职责描述（人可读）
            default_capabilities: 默认能力（已注册执行器的 capability id）
            owner_account_id: 归属账号（决定谁能看到/改/派活）
            employment_status: ``active``（在职）/ ``disabled``（停用）
            employee_id: 稳定员工 id（改名不变，用于记忆归属等跨改名关联）
            last_activity: 最后一次活动的可读快照
                ``{"description", "outcome", "at"}``
            probation: 试用期记录（``src/ai/probation.py`` 的 record dict）；
                None = 无记录，按存量已转正解读（不追溯）。新建员工由
                ``EmployeeStore.create_employee`` 默认写入试用期记录。
            model: 该员工专用的模型配置 id（B11 每 Bot 模型）；None = 未设置，
                聊天时回落全局默认模型。只存 id，不存 Key。
        """
        judged_name = employee_name_or_none(name)
        if judged_name is None:
            raise ValueError("invalid employee name")
        self.name = judged_name
        # 稳定 id 与名字解耦：改名不会让历史记忆/关联断线。老数据没有这个字段，
        # 由 ``stable_id()`` 退回名字（行为与以前一致）。
        self.employee_id = employee_name_or_none(employee_id) or ""
        self.last_activity: Dict[str, Any] = last_activity_clean(last_activity)
        self.provider = provider or get_provider()
        # 未显式注入 provider 时，执行期按当前模型配置重新解析：控制台改 Key /
        # 改默认模型后无需重启，也不会长期持有一个构建时的旧实例。
        self._provider_resolver: Optional[Callable[[], BaseProvider]] = (
            None if provider is not None else get_provider
        )
        self.agent_count = agent_count_judged(agent_count)
        judged_types = entries_or_empty(agent_types)
        self.agent_types = judged_types or ["general"] * self.agent_count
        self.system_prompts = prompts_clean(system_prompts)
        self.enable_observability = enable_observability is True
        # 员工实体字段（不只是"agent 池"）：职责、默认能力、归属账号、在职状态。
        # 这些字段全部持久化，因此重启后仍是同一个"员工"，不是重新生成的编号。
        self.role_description = bounded_text(role_description)
        self.default_capabilities = entries_or_empty(default_capabilities)
        self.owner_account_id = employee_name_or_none(owner_account_id) or ""
        # lifecycle-check-d: shadow/padded disabled is disabled
        # and garbage fails closed disabled, never active by
        # default (missing-field old rows pass ACTIVE explicitly
        # from the store face).
        from ..common.lifecycle_value import employment_status_value
        self.employment_status = (
            employment_status_value(employment_status) or self.DISABLED)
        # 试用期记录随员工本体持久化（见 src/ai/probation.py）；None 表示
        # 存量员工没有这个字段，probation_state() 按 promoted 解读。
        # employee-check: judged copy, secret keys dropped, no
        # nested alias back into the caller's record.
        self.probation: Optional[Dict[str, Any]] = clean_record(probation)
        # 每 Bot 模型（B11）：该员工专用的模型配置 id；None = 用全局默认。
        self.model: Optional[str] = employee_name_or_none(model)

        # Validate agent_types length
        if len(self.agent_types) < self.agent_count:
            # Repeat the last type
            self.agent_types = self.agent_types + [self.agent_types[-1]] * (self.agent_count - len(self.agent_types))

        # Create agents.  ``_skip_agent_pool`` is for store
        # reconstruction only: the caller immediately replaces
        # the pool with the persisted agents, so building (and
        # judging) a throwaway pool per employee doubled the
        # cost of loading/importing a 1000-employee roster.
        self.agents: Dict[str, Agent] = {}
        if not _skip_agent_pool:
            self._create_agents()

        # EmployeeTask management
        self.tasks: Dict[str, EmployeeTask] = {}
        self.task_queue: List[str] = []
        # 已发过 dependency.blocked 的任务（去重：分派轮询不重复刷事件；
        # 依赖满足分派时发同 task_id 的 dependency.resolved 解除锁定）。
        self._avatar_blocked_tasks: set = set()
        self.completed_tasks: List[str] = []
        self.failed_tasks: List[str] = []

        # Metrics
        self.total_tasks_submitted = 0
        self.total_tasks_completed = 0
        self.total_tasks_failed = 0

        # Goal-level metrics (real execution binding): each goal submitted to /
        # completed / failed by this employee. Drives roster / KPI so the
        # "autonomous worker" actually shows up in the numbers, not just tasks.
        self.total_goals_submitted = 0
        self.total_goals_completed = 0
        self.total_goals_failed = 0
        self.goals: List[str] = []

        # Observability（长期记忆只在启用可观测性的员工上按需加载：
        # mem0/openai/qdrant_client 的首次导入成本不应落在名册读取路径上）
        if self.enable_observability:
            from ..knowledge.memory import create_memory_manager

            # 员工名可含空格（"AI 全栈工程师"）；memory user_id 是
            # 无空白身份键，空格折叠为下划线，无空格名保持原键不变
            # （存量记忆归属不断线），超长名截断防越 256 上限。
            memory_user = "employee_" + "_".join(self.name.split())
            self._memory = create_memory_manager(
                user_id=memory_user[:256])
        else:
            self._memory = None

    def _create_agents(self):
        """Create agent pool."""
        for i in range(self.agent_count):
            agent_type = self.agent_types[i]
            # Globally-unique id (prefixed by employee name) so that an agent can
            # be addressed by id across multiple employees without collision --
            # required for by-name pause/resume in AIStateManager. Previously
            # every employee used the same ``agent_0``/``agent_1``/... ids, which
            # made ``pause_agent(agent_id)`` ambiguous once more than one
            # employee existed.
            agent_id = f"{self.name}-a{i}"
            system_prompt = self.system_prompts.get(agent_type, "")

            agent = Agent(
                id=agent_id,
                agent_type=agent_type,
                name=f"{self.name}-{agent_type}-{i}",
                provider=self.provider,
                provider_resolver=self._provider_resolver,
                system_prompt=system_prompt,
                # 纠错规矩的归属键（src/ai/correction_rules.py）：Agent.execute
                # 按此键动态注入本员工的生效规矩；随 metadata 一起落盘。
                metadata={"bot_key": self.name},
            )
            self.agents[agent_id] = agent

    def is_active(self) -> bool:
        """在职员工才接受派活；停用只是"还在名册里，但不再接活"。"""
        from ..common.lifecycle_value import employment_status_value
        return employment_status_value(self.employment_status) == self.ACTIVE

    # ── 可读状态 / 最后一次活动 ──

    #: ``current_status()`` 的取值：空闲 / 执行中 / 出错 / 已完成 / 已停用。
    STATUS_IDLE = "idle"
    STATUS_RUNNING = "running"
    STATUS_ERROR = "error"
    STATUS_COMPLETED = "completed"
    STATUS_DISABLED = "disabled"

    def stable_id(self) -> str:
        """跨改名稳定的员工 id（老数据没有 id 时退回名字）。"""
        return (employee_name_or_none(getattr(self, "employee_id", None))
                or employee_name_or_none(getattr(self, "name", None)) or "")

    def record_activity(
        self, description: str, outcome: str, when: Optional[float] = None
    ) -> None:
        """记录"最后一次做了什么、什么时候、结果如何"（人可读，不含内部 id）。"""
        from ..common.lifecycle_value import judged_task_text
        self.last_activity = {
            "description": (judged_task_text(description) or "")[:500],
            "outcome": outcome_judged(outcome),
            "at": epoch_judged(when) if when is not None else time.time(),
        }

    def current_status(self) -> str:
        """员工当前状态：停用 > 执行中 > 上一次结果（出错/已完成）> 空闲。

        执行中来自 agent 的真实 BUSY/RUNNING 状态；否则用最后一次活动的结果，
        避免"跑完了界面还说空闲"。没有活动记录时就是空闲。
        """
        from ..common.lifecycle_value import (
            agent_status_value, employment_status_value, outcome_value)
        if employment_status_value(self.employment_status) != self.ACTIVE:
            return self.STATUS_DISABLED
        from ..common.lifecycle_value import lifecycle_attr_or_none
        agents = self.agents.values() if type(
            self.agents) is dict else []
        if any(
            agent_status_value(lifecycle_attr_or_none(agent, "status"))
            in (AgentStatus.BUSY.value, AgentStatus.RUNNING.value)
            for agent in agents
        ):
            return self.STATUS_RUNNING
        outcome = outcome_value(self.last_activity)
        if outcome in ("failed", "error"):
            return self.STATUS_ERROR
        if outcome in ("completed", "cancelled"):
            return self.STATUS_COMPLETED
        return self.STATUS_IDLE

    def add_task(self, description: str, task_type: str = "general",
                 priority: int = 0, depends_on: Optional[List[str]] = None) -> str:
        """Add a task to the queue."""
        # employee-check: tampered registries/counters judged;
        # a deleted id is never reused over a live task.
        self.tasks = registry_or_empty(getattr(self, "tasks", None))
        self.task_queue = id_list_or_empty(
            getattr(self, "task_queue", None))
        self.total_tasks_submitted = counter_judged(
            getattr(self, "total_tasks_submitted", None))
        _n = len(self.tasks)
        while f"task_{_n}" in self.tasks:
            _n += 1
        task_id = f"task_{_n}"
        task = EmployeeTask(
            id=task_id,
            description=bounded_text(description),
            task_type=employee_name_or_none(task_type) or "general",
            priority=priority_judged(priority),
            depends_on=entries_or_empty(depends_on),
        )
        self.tasks[task_id] = task
        self.task_queue.append(task_id)
        self.total_tasks_submitted += 1
        return task_id

    # ── Goal-level binding (real autonomous-worker accounting) ──

    def mark_agents_busy(self) -> None:
        """Mark every idle agent BUSY while this employee works a goal.

        Only touches agents that are IDLE/BUSY so it never clobbers a
        paused/resumed agent mid-lifecycle (important for the pause/resume
        endpoint's semantics).
        """
        from ..common.lifecycle_value import (
            agent_status_value, lifecycle_attr_or_none)
        agents = self.agents.values() if type(
            self.agents) is dict else []
        for agent in agents:
            if agent_status_value(
                    lifecycle_attr_or_none(agent, "status")) in (
                    AgentStatus.IDLE.value, AgentStatus.BUSY.value):
                try:
                    agent.status = AgentStatus.BUSY
                except Exception:
                    pass

    def mark_agents_idle(self) -> None:
        """Release the goal-level BUSY flag back to IDLE once the goal ends."""
        from ..common.lifecycle_value import (
            agent_status_value, lifecycle_attr_or_none)
        agents = self.agents.values() if type(
            self.agents) is dict else []
        for agent in agents:
            if agent_status_value(
                    lifecycle_attr_or_none(agent, "status")) \
                    == AgentStatus.BUSY.value:
                try:
                    agent.status = AgentStatus.IDLE
                except Exception:
                    pass

    @staticmethod
    def _canonical_goal_id(goal_id) -> Optional[str]:
        # kpi-check-b: a shadow spelling (fullwidth/homoglyph)
        # is the same goal, never a second submitted/finished
        # count beside the bare id.
        judged = employee_name_or_none(goal_id)
        if not judged:
            return None
        from ..common.principal_names import shadow_fold_text
        return shadow_fold_text(judged) or None

    def record_goal_submitted(self, goal_id: str) -> None:
        """Register a goal as submitted (counted once per goal_id)."""
        judged = self._canonical_goal_id(goal_id)
        # employee-check: bare-string goals is one entry (never
        # substring membership), tampered counter judged.
        # kpi-check-b: stock shadow duplicates collapse to one.
        goals = []
        for entry in entries_or_empty(getattr(self, "goals", None)):
            canonical = self._canonical_goal_id(entry)
            if canonical and canonical not in goals:
                goals.append(canonical)
        self.goals = goals
        self.total_goals_submitted = counter_judged(
            getattr(self, "total_goals_submitted", None))
        if judged and judged not in self.goals:
            self.goals.append(judged)
            self.total_goals_submitted += 1

    def record_goal_finished(self, goal_id: str, state: str) -> None:
        """Account a goal's terminal outcome in the employee KPI.

        ``state`` is the AgentRunState value ("completed" / "failed" /
        "cancelled"). A cancelled goal counts as failed for KPI purposes.
        """
        judged = self._canonical_goal_id(goal_id)
        if judged is None:
            return
        # kpi-check-b: shadow state is that state; garbage or
        # evil-subclass state never creates/burns a submitted
        # goal (exact str only, vocab judged by report_value).
        from ..common.report_value import judged_report_vocab
        state = judged_report_vocab(
            state, ("completed", "failed", "cancelled"))
        if not state:
            return
        finished = getattr(self, "_finished_goals", None)
        if not isinstance(finished, (set, list, tuple)):
            finished = set()
        else:
            finished = {
                canonical for canonical in (
                    self._canonical_goal_id(entry)
                    for entry in entries_or_empty(list(finished)))
                if canonical}
        self._finished_goals = finished
        self.total_goals_completed = counter_judged(
            getattr(self, "total_goals_completed", None))
        self.total_goals_failed = counter_judged(
            getattr(self, "total_goals_failed", None))
        if judged in finished:
            return
        self.record_goal_submitted(judged)
        if state == "completed":
            self.total_goals_completed += 1
            finished.add(judged)
        elif state in ("failed", "cancelled"):
            self.total_goals_failed += 1
            finished.add(judged)

    def add_tasks(self, tasks: List[Dict[str, Any]]) -> List[str]:
        """Add multiple tasks at once."""
        task_ids = []
        # employee-check-b: exact containers, bounded scan;
        # evil subclasses/garbage rows drop, never crash.
        for task_data in judged_task_rows(tasks):
            task_id = self.add_task(
                description=task_data.get("description", ""),
                task_type=task_data.get("type", "general"),
                priority=task_data.get("priority", 0),
                depends_on=task_data.get("depends_on"),
            )
            task_ids.append(task_id)
        return task_ids

    def distribute_tasks(self, tasks: Optional[List[str]] = None) -> Dict[str, str]:
        """
        Distribute tasks to available agents.

        Args:
            tasks: Specific task IDs to distribute (defaults to all pending)

        Returns:
            Mapping of agent_id -> task_id
        """
        self.tasks = registry_or_empty(getattr(self, "tasks", None))
        self.agents = registry_or_empty(getattr(self, "agents", None))
        from ..common.lifecycle_value import (
            lifecycle_attr_or_none, task_status_value)
        if tasks is None:
            tasks = [t for t in id_list_or_empty(
                getattr(self, "task_queue", None))
                if t in self.tasks and task_status_value(
                    lifecycle_attr_or_none(self.tasks[t], "status"))
                == EmployeeTaskStatus.PENDING.value]
        else:
            tasks = task_ids_or_empty(tasks)

        distribution = {}
        # COMPLETED/FAILED 是上一任务的终态、不是不可用：只认 IDLE 时
        # 第一波后全员非 IDLE，第二波分派为空，run_workflow 无进展死循环。
        from ..common.lifecycle_value import agent_status_value
        available_agents = [
            a for a in self.agents.values()
            if agent_status_value(
                lifecycle_attr_or_none(a, "status")) in (
                AgentStatus.IDLE.value, AgentStatus.COMPLETED.value,
                AgentStatus.FAILED.value)
            and employee_name_or_none(
                lifecycle_attr_or_none(a, "id"))
            and callable(lifecycle_attr_or_none(a, "execute"))
        ]

        agent_idx = 0
        for task_id in tasks:
            task = self.tasks.get(task_id)
            if task is None:
                continue

            # Check dependencies：未满足是真实受阻，发带归属的
            # dependency.blocked（原因+等待对象），不再静默跳过
            # （即使暂时没有空闲 agent 也要如实报受阻）；
            # 满足且此前报过受阻，分派时先发 resolved 解除锁定。
            if not self._dependencies_met(task):
                self._notify_task_blocked(task)
                continue
            if agent_idx >= len(available_agents):
                continue  # No more available agents（排队，非受阻）
            agent = available_agents[agent_idx]
            agent_idx += 1
            self._notify_task_unblocked(task)

            task.status = EmployeeTaskStatus.ASSIGNED
            task.assigned_agent = employee_name_or_none(
                lifecycle_attr_or_none(agent, "id"))
            try:
                agent.current_task = task_id
            except Exception:
                pass
            distribution[task.assigned_agent] = task_id

        return distribution

    def _dependencies_met(self, task: EmployeeTask) -> bool:
        """Check if all task dependencies are completed."""
        from ..common.lifecycle_value import (
            lifecycle_attr_or_none, task_status_value)
        tasks = registry_or_empty(getattr(self, "tasks", None))
        for dep_id in entries_or_empty(
                lifecycle_attr_or_none(task, "depends_on")):
            dep = tasks.get(dep_id)
            if dep is None or task_status_value(
                    lifecycle_attr_or_none(dep, "status")) \
                    != EmployeeTaskStatus.COMPLETED.value:
                return False
        return True

    # ── 吉祥物 13 状态真实生产者：依赖受阻 / 解除 ──
    # 归属键与 Agent._avatar_agent_id 一致（bot_key=员工名）；状态面
    # 故障绝不拖垮分派主流程（notify_* 本身已隔离异常，这里再兜一层）。

    def _blocked_set(self) -> set:
        blocked = getattr(self, "_avatar_blocked_tasks", None)
        if blocked is None:
            blocked = set()
            self._avatar_blocked_tasks = blocked
        return blocked

    def _unmet_dependencies(self, task: EmployeeTask) -> List[str]:
        """未满足的前置任务的人话清单（描述优先，缺失/失败写明）。"""
        from ..common.lifecycle_value import (
            lifecycle_attr_or_none, task_status_value)
        unmet = []
        tasks = registry_or_empty(getattr(self, "tasks", None))
        for dep_id in entries_or_empty(
                lifecycle_attr_or_none(task, "depends_on")):
            dep = tasks.get(dep_id)
            if dep is None:
                unmet.append(f"不存在的前置任务 {dep_id}")
            elif task_status_value(
                    lifecycle_attr_or_none(dep, "status")) \
                    == EmployeeTaskStatus.FAILED.value:
                unmet.append(
                    f"已失败的前置任务「{bounded_text(getattr(dep, 'description', None), 200)}」")
            elif task_status_value(
                    lifecycle_attr_or_none(dep, "status")) \
                    != EmployeeTaskStatus.COMPLETED.value:
                unmet.append(
                    f"前置任务「{bounded_text(getattr(dep, 'description', None), 200)}」")
        return unmet

    def _notify_task_blocked(self, task: EmployeeTask) -> None:
        blocked = self._blocked_set()
        if task.id in blocked:
            return
        unmet = self._unmet_dependencies(task)
        if not unmet:
            return
        blocked.add(task.id)
        try:
            from ..avatar_state_adapters import notify_dependency_blocked

            notify_dependency_blocked(
                self.name,
                reason=f"任务「{task.description}」在等前置任务完成",
                waiting_on="、".join(unmet),
                task_id=task.id,
            )
        except Exception:  # noqa: BLE001 - 状态面不拖垮分派
            pass

    def _notify_task_unblocked(self, task: EmployeeTask) -> None:
        blocked = self._blocked_set()
        if task.id not in blocked:
            return
        blocked.discard(task.id)
        try:
            from ..avatar_state_adapters import notify_dependency_resolved

            notify_dependency_resolved(self.name, task_id=task.id)
        except Exception:  # noqa: BLE001
            pass

    def execute_tasks(
        self,
        tasks: Optional[List[str]] = None,
        max_workers: int = None,
        timeout_seconds: Optional[float] = 3600.0,
    ) -> Dict[str, Any]:
        """
        Execute distributed tasks in parallel.

        Args:
            tasks: EmployeeTask IDs to execute (defaults to all assigned)
            max_workers: Maximum parallel workers
            timeout_seconds: 本波墙钟上限（默认 3600s）；超时未归任务按
                failed 收尾（迟到结果丢弃、整波不陪等）。None = 不启用。

        Returns:
            Aggregated results
        """
        # employee-check: bare-string ids one task, garbage
        # timeout reads the default (never crash/fake timeout),
        # tampered registries/counters/lists judged.
        self.tasks = registry_or_empty(getattr(self, "tasks", None))
        self.agents = registry_or_empty(getattr(self, "agents", None))
        self.completed_tasks = id_list_or_empty(
            getattr(self, "completed_tasks", None))
        self.failed_tasks = id_list_or_empty(
            getattr(self, "failed_tasks", None))
        self.total_tasks_completed = counter_judged(
            getattr(self, "total_tasks_completed", None))
        self.total_tasks_failed = counter_judged(
            getattr(self, "total_tasks_failed", None))
        timeout_seconds = timeout_or_default(timeout_seconds, 3600.0)
        from ..common.lifecycle_value import (
            lifecycle_attr_or_none, task_status_value)
        if tasks is None:
            tasks = [t for t in id_list_or_empty(
                getattr(self, "task_queue", None))
                if t in self.tasks and task_status_value(
                    lifecycle_attr_or_none(self.tasks[t], "status"))
                == EmployeeTaskStatus.ASSIGNED.value]
        else:
            tasks = task_ids_or_empty(tasks)

        max_workers = bounded_workers(max_workers, default=len(self.agents) or 1)
        results = {}

        # Track coordination start
        if self.enable_observability:
            track_coordination("distribute", "started")

        executor = ThreadPoolExecutor(max_workers=max_workers)
        try:
            future_to_task = {}

            for task_id in tasks:
                task = self.tasks.get(task_id)
                if task is None or task_status_value(
                        lifecycle_attr_or_none(task, "status")) \
                        != EmployeeTaskStatus.ASSIGNED.value:
                    continue

                agent = self.agents.get(employee_name_or_none(
                    lifecycle_attr_or_none(task, "assigned_agent"))
                    or "")
                if agent is None or not callable(
                        lifecycle_attr_or_none(agent, "execute")):
                    continue

                task.status = EmployeeTaskStatus.RUNNING
                task.started_at = time.time()

                future = executor.submit(
                    agent.execute, bounded_text(
                        getattr(task, "description", None)))
                future_to_task[future] = (
                    task_id, employee_name_or_none(
                        getattr(agent, "id", None)) or "")

            collected = set()
            try:
                wave = as_completed(
                    future_to_task,
                    timeout=timeout_seconds if timeout_seconds else None,
                )
                for future in wave:
                    collected.add(future)
                    task_id, agent_id = future_to_task[future]
                    try:
                        task = self.tasks[task_id]
                        result = result_row_clean(
                            future.result(), agent_id,
                            getattr(task, "description", None))
                        task.result = result
                        task.status = EmployeeTaskStatus.COMPLETED if result["status"] == "completed" else EmployeeTaskStatus.FAILED
                        task.completed_at = time.time()

                        if task.status == EmployeeTaskStatus.COMPLETED:
                            self.completed_tasks.append(task_id)
                            self.total_tasks_completed += 1
                        else:
                            self.failed_tasks.append(task_id)
                            self.total_tasks_failed += 1

                        results[task_id] = result

                        # Persist to memory
                        if self.enable_observability and self._memory:
                            from ..knowledge.memory import KnowledgeMemoryTier

                            self._memory.remember(
                                content=f"Task {task_id}: {bounded_text(getattr(task, 'description', None), 500)}",
                                tier=KnowledgeMemoryTier.EPISODIC,
                                importance=0.7,
                                tags=["task", task.status.value],
                                metadata={"task_id": task_id,
                                          "result": bounded_text(
                                              result.get("result"), 500)}
                            )

                    except Exception as e:
                        task = self.tasks[task_id]
                        task.status = EmployeeTaskStatus.FAILED
                        task.completed_at = time.time()
                        self.failed_tasks.append(task_id)
                        self.total_tasks_failed += 1
                        # Exception text may carry secrets; type
                        # name only (employee-check).
                        results[task_id] = {
                            "agent_id": agent_id,
                            "task": bounded_text(
                                getattr(task, "description", None)),
                            "result": None,
                            "status": "failed",
                            "error": type(e).__name__,
                        }
            except FuturesTimeout:
                for future, (task_id, agent_id) in future_to_task.items():
                    if future in collected:
                        continue
                    future.cancel()
                    task = self.tasks[task_id]
                    task.status = EmployeeTaskStatus.FAILED
                    task.completed_at = time.time()
                    self.failed_tasks.append(task_id)
                    self.total_tasks_failed += 1
                    results[task_id] = {
                        "agent_id": agent_id,
                        "task": bounded_text(
                            getattr(task, "description", None)),
                        "result": f"执行超时（{timeout_seconds} 秒）未返回，已按失败收尾",
                        "status": "failed",
                        "error": f"timeout after {timeout_seconds}s",
                    }
        finally:
            # 超时收尾后不陪等迟到线程（其结果无人收集、不会改写任务终态）；
            # 正常路径 future 已收齐，wait 与否无差别。
            executor.shutdown(wait=False, cancel_futures=True)

        # Track coordination complete
        if self.enable_observability:
            track_coordination("execute", "completed")

        return results

    def aggregate_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Aggregate results from multiple agent executions.

        Args:
            results: Results from execute_tasks()

        Returns:
            Aggregated summary
        """
        # aggregate-check-b: shapes judged by aggregate_value;
        # garbage results/rows never crash, container
        # result/error/name never ride, garbage latency never
        # poisons the average.
        from ..common.aggregate_value import (
            aggregate_latency, aggregate_name, aggregate_registry,
            aggregate_result_rows, aggregate_text,
        )
        rows = aggregate_result_rows(results)
        completed = [r for r in rows if r.get("status") == "completed"]
        failed = [r for r in rows if r.get("status") == "failed"]
        errors = [aggregate_text(r.get("error")) for r in failed]
        return {
            "employee": aggregate_name(getattr(self, "name", None)),
            "total_agents": len(aggregate_registry(
                getattr(self, "agents", None))),
            "total_tasks": len(rows),
            "completed": len(completed),
            "failed": len(failed),
            "success_rate": len(completed) / len(rows) * 100 if rows else 0,
            "results": [aggregate_text(r.get("result", ""))
                        for r in completed],
            "errors": [e for e in errors if e],
            "avg_latency_ms": (
                sum(aggregate_latency(r.get("latency_ms", 0))
                    for r in rows) / len(rows) if rows else 0),
        }

    def generate_kpi_report(self) -> Dict[str, Any]:
        """Generate KPI report for this employee.

        Report shapes are judged by report_value
        (report-check 20261227): tampered counts/names/
        registries never crash the report, ride into it,
        or fake a success rate.
        """
        from ..common.report_value import (
            clean_kpi_report_row, judged_report_identity,
            report_avg_latency,
            report_count, report_mapping, report_rate,
        )

        agent_stats = {}
        for agent_id, agent in report_mapping(
                getattr(self, "agents", None)).items():
            agent_stats[agent_id] = {
                "agent_type": judged_report_identity(
                    getattr(agent, "agent_type", None)),
                "completed": report_count(
                    getattr(agent, "completed_tasks", None)),
                "failed": report_count(
                    getattr(agent, "failed_tasks", None)),
                "success_rate": report_rate(
                    getattr(agent, "completed_tasks", None),
                    getattr(agent, "failed_tasks", None)),
                "avg_latency_ms": report_avg_latency(
                    getattr(agent, "total_latency_ms", None),
                    getattr(agent, "completed_tasks", None),
                    getattr(agent, "failed_tasks", None)),
            }
        tasks = report_mapping(getattr(self, "tasks", None))
        completed = report_count(
            getattr(self, "total_tasks_completed", None))
        failed = report_count(
            getattr(self, "total_tasks_failed", None))

        def _task_status(task) -> str:
            # kpi-check-d: stock cancelled rows read "" from
            # the lifecycle vocab (no cancelled member) and
            # vanished from every KPI bucket; judge cancelled
            # beside the lifecycle values on this face.
            from ..common.lifecycle_value import (
                lifecycle_attr_or_none, task_status_value)
            raw = lifecycle_attr_or_none(task, "status")
            judged = task_status_value(raw)
            if judged:
                return judged
            from ..common.report_value import judged_report_vocab
            return judged_report_vocab(raw, ("cancelled",))

        # kpi-check-b: assigned work counted nowhere and
        # terminal task rows / per-agent sums above the
        # counters rode unreconciled; assigned is pending
        # work, totals reconcile upward with judged rows.
        statuses = [_task_status(t) for t in tasks.values()]
        pending = statuses.count("pending") \
            + statuses.count("assigned")
        running = statuses.count("running")
        completed = min(10 ** 12, max(
            completed, statuses.count("completed"),
            sum(s["completed"] for s in agent_stats.values())))
        # kpi-check-d: cancelled tasks vanished from every
        # bucket (submitted read below the task rows, rate
        # 100); a cancelled task counts failed, like goals.
        failed = min(10 ** 12, max(
            failed, statuses.count("failed")
            + statuses.count("cancelled"),
            sum(s["failed"] for s in agent_stats.values())))
        # kpi-check/report-check-h: counts reconcile with
        # the judged rows beside them; shadow pending/
        # running never hides work, identity fields judge
        # as identity, not generic text. kpi-check-c: the
        # producer row itself judges by the sole authority
        # cleaner, never a second local reconciliation copy.
        return clean_kpi_report_row({
            "employee_name": getattr(self, "name", None),
            "agent_count": len(agent_stats),
            "agent_types": getattr(self, "agent_types", None),
            # kpi-check-d: submitted covers every judged
            # task row beside it, garbage-status rows too.
            "total_tasks_submitted": max(
                report_count(getattr(
                    self, "total_tasks_submitted", None)),
                len(tasks)),
            "completed_tasks": completed,
            "failed_tasks": failed,
            "agent_stats": agent_stats,
            "pending_tasks": pending,
            "running_tasks": running,
        })

    def get_agent_status(self) -> Dict[str, Any]:
        """Get status of all agents (report_value judged)."""
        from ..common.report_value import (
            judged_report_identity,
            report_count, report_mapping, report_text,
        )

        out = {}
        for agent_id, agent in report_mapping(
                getattr(self, "agents", None)).items():
            from ..common.lifecycle_value import (
                agent_status_value, lifecycle_attr_or_none)
            out[agent_id] = {
                "agent_type": judged_report_identity(
                    lifecycle_attr_or_none(agent, "agent_type")),
                "status": agent_status_value(
                    lifecycle_attr_or_none(agent, "status")) or "",
                "current_task": report_text(
                    lifecycle_attr_or_none(agent, "current_task"))
                or None,
                "completed": report_count(
                    lifecycle_attr_or_none(agent, "completed_tasks")),
                "failed": report_count(
                    lifecycle_attr_or_none(agent, "failed_tasks")),
            }
        return out

    def run_workflow(
        self,
        tasks: List[Dict[str, Any]],
        max_workers: int = None,
        timeout_seconds: Optional[float] = 3600.0,
    ) -> Dict[str, Any]:
        """
        Run a complete workflow: add tasks, distribute, execute, aggregate.

        Args:
            tasks: List of task dicts with description, type, priority, depends_on
            max_workers: Maximum parallel workers

        Returns:
            Complete workflow results
        """
        # Add all tasks
        task_ids = self.add_tasks(tasks)

        # Distribute and execute in dependency order
        all_results = {}
        remaining_tasks = set(task_ids)

        while remaining_tasks:
            # Find tasks with met dependencies
            ready_tasks = [
                t for t in remaining_tasks
                if self._dependencies_met(self.tasks[t])
            ]
            # 还在等前置的任务如实报受阻（员工同时在跑别的任务时
            # 引擎聚合抑制员工级 Blocked，blocked_tasks 仍暴露原因）。
            for task_id in sorted(remaining_tasks - set(ready_tasks)):
                self._notify_task_blocked(self.tasks[task_id])

            if not ready_tasks:
                # 循环依赖 / 前置全失败 / 前置不存在：剩余任务真实受阻，
                # 逐个发 dependency.blocked（原因+等待对象）再停，
                # 不静默放弃让吉祥物还显示待命。
                for task_id in sorted(remaining_tasks):
                    self._notify_task_blocked(self.tasks[task_id])
                break

            # Distribute ready tasks
            distribution = self.distribute_tasks(ready_tasks)
            if not distribution:
                # 无可用 agent（全暂停/停止等）：无进展必须停，绝不忙等死循环。
                for task_id in sorted(ready_tasks):
                    self._notify_task_blocked(self.tasks[task_id])
                break

            # Execute
            executed_tasks = list(distribution.values())
            results = self.execute_tasks(executed_tasks, max_workers, timeout_seconds)
            all_results.update(results)

            # Remove completed from remaining
            remaining_tasks -= set(executed_tasks)

        # Aggregate
        aggregated = self.aggregate_results(all_results)
        aggregated["kpi"] = self.generate_kpi_report()
        aggregated["task_details"] = all_results

        return aggregated


class AgentPool:
    """Manages a pool of employees for large-scale coordination."""

    def __init__(self, name: str):
        judged_name = employee_name_or_none(name)
        if judged_name is None:
            raise ValueError("invalid employee name")
        self.name = judged_name
        self.employees: Dict[str, Employee] = {}

    def add_employee(self, employee: Employee) -> None:
        """Add an employee; garbage not added, a duplicate name
        never overwrites the live employee (pool-check-b)."""
        name = pool_employee_name(employee)
        if name is None or type(getattr(self, "employees", None)) is not dict:
            return
        if pool_employee_or_none(self.employees, name) is not None:
            return
        # Bounded registry (pool-check-c): 20000 adds rode
        # unbounded; abuse bound, shadow spellings already one.
        if len(self.employees) >= MAX_POOL_EMPLOYEES:
            return
        self.employees[name] = employee

    def remove_employee(self, name: str) -> bool:
        """Remove an employee from the pool."""
        # Exact dict + canonical key: an evil dict subclass
        # __contains__ crashed remove with its secret, and a
        # shadow spelling could not reach the live row.
        judged = pool_employee_key(name)
        employees = getattr(self, "employees", None)
        if judged is not None and type(employees) is dict \
                and pool_employee_or_none(employees, judged) is not None:
            del employees[judged]
            return True
        return False

    def get_employee(self, name: str) -> Optional[Employee]:
        """Get an employee by name."""
        return pool_employee_or_none(
            getattr(self, "employees", None), name)

    def distribute_workload(self, tasks: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Distribute tasks across employees based on capacity."""
        # Simple round-robin for now. Canonical dedupe, first
        # judged row wins: shadow spellings in a tampered
        # registry are one employee, never two shares.
        rebuilt: Dict[str, Employee] = {}
        # pool-check-d: garbage registry rows filled the
        # registry cap and hid the real employee behind them;
        # scan wide collecting judged matching rows only.
        _registry = getattr(self, "employees", None)
        _items = list(_registry.items())[:100000] \
            if type(_registry) is dict else []
        for name, emp in _items:
            key = pool_employee_key(name)
            if key is None or key in rebuilt \
                    or pool_employee_name(emp) != key:
                continue
            rebuilt[key] = emp
            if len(rebuilt) >= MAX_POOL_EMPLOYEES:
                break
        self.employees = rebuilt
        employee_names = list(self.employees.keys())
        if not employee_names:
            return {}

        distribution = {name: [] for name in employee_names}
        judged_tasks = pool_task_rows(tasks)
        for i, task in enumerate(judged_tasks):
            emp_name = employee_names[i % len(employee_names)]
            distribution[emp_name].append(task)

        return distribution

    def execute_parallel(
        self,
        tasks: List[Dict[str, Any]],
        max_workers: int = None,
        timeout_seconds: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Execute tasks across all employees in parallel."""
        distribution = self.distribute_workload(tasks)
        timeout_seconds = timeout_or_default(timeout_seconds, None)
        all_results = {}

        # 内层每波已有界（execute_tasks 默认 3600s）且任务有限，总时长有限；
        # timeout_seconds 给调用方更紧的总界，超时员工记 error、不陪等迟到线程。
        executor = ThreadPoolExecutor(
            max_workers=bounded_workers(max_workers, default=len(self.employees) or 1))
        try:
            future_to_emp = {}

            for emp_name, emp_tasks in distribution.items():
                employee = pool_employee_or_none(self.employees, emp_name)
                try:
                    run = getattr(employee, "run_workflow", None)
                except Exception:
                    run = None
                if not callable(run):
                    all_results[emp_name] = {"error": "invalid employee"}
                    continue
                future = executor.submit(run, emp_tasks)
                future_to_emp[future] = emp_name

            collected = set()
            try:
                for future in as_completed(
                    future_to_emp,
                    timeout=timeout_seconds if timeout_seconds else None,
                ):
                    collected.add(future)
                    emp_name = future_to_emp[future]
                    try:
                        all_results[emp_name] = pool_result_clean(
                            future.result())
                    except Exception as e:
                        all_results[emp_name] = {
                            "error": type(e).__name__}
            except FuturesTimeout:
                for future, emp_name in future_to_emp.items():
                    if future in collected:
                        continue
                    future.cancel()
                    all_results[emp_name] = {
                        "error": f"timeout after {timeout_seconds}s"
                    }
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

        return all_results

    def aggregate_pool_kpi(self) -> Dict[str, Any]:
        """Aggregate KPIs across all employees."""
        total_submitted = 0
        total_completed = 0
        total_failed = 0
        total_pending = 0
        total_running = 0

        # aggregate-check-b: registry/KPI shapes judged by
        # aggregate_value; tampered counts never crash or fake
        # the rate, container names never ride.
        from ..common.aggregate_value import (
            aggregate_kpi_row, aggregate_name, aggregate_registry,
        )
        employees = aggregate_registry(
            getattr(self, "employees", None))
        employee_kpis = {}
        for name, emp in employees.items():
            report = getattr(emp, "generate_kpi_report", None)
            if not callable(report):
                continue
            try:
                kpi = aggregate_kpi_row(report())
            except Exception:
                continue
            if kpi is None:
                continue
            # kpi-check-b: a blank/garbage row name falls
            # back to the registry employee it is filed
            # under; a judged display name is kept.
            if not kpi["employee_name"]:
                kpi["employee_name"] = name
            employee_kpis[name] = kpi
            total_submitted += kpi["total_tasks_submitted"]
            total_completed += kpi["completed_tasks"]
            total_failed += kpi["failed_tasks"]
            # kpi-check-c: submitted includes pending/running
            # work; the pool totals beside it must show it,
            # never drop it from the aggregate face.
            total_pending += kpi["pending_tasks"]
            total_running += kpi["running_tasks"]

        return {
            "pool_name": aggregate_name(getattr(self, "name", None)),
            # aggregate-check-c: count matches the KPI rows
            # beside it; a tampered registry entry with no
            # judged KPI never inflates the pool.
            "employee_count": len(employee_kpis),
            "total_tasks_submitted": total_submitted,
            "total_completed": total_completed,
            "total_failed": total_failed,
            "total_pending_tasks": total_pending,
            "total_running_tasks": total_running,
            "overall_success_rate": (total_completed / (total_completed + total_failed) * 100)
            if (total_completed + total_failed) > 0 else 0,
            "employee_kpis": employee_kpis,
        }
