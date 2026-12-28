"""13 状态吉祥物状态核心引擎（E 线，规格见 jarvis-e-avatar-spec/SPEC.md §3）。

纯标准库、无外部依赖。设计要点：

- 每位员工（agent_id）一个独立状态机；状态按「作用域」存放：无 task_id 的
  事件作用于员工级作用域，带 task_id 的事件作用于该任务作用域。员工对外
  状态 = 全部作用域按优先级聚合的最高者（多任务并发取最高优先级）。
- awaiting_approval / error / paused 为锁定状态：锁定作用域只由各自的解除
  事件退出，其余事件被拦截（blocked_locked），不改变状态、也不推进该员工
  的 seq 高水位，以便乱序到达的解除事件仍可生效。agent 级 paused 额外
  拦截该员工全部作用域的事件（执行已暂停），只 agent.resumed 可解除。
  解除事件须与锁定事件同作用域（task_id 一致）。
- 幂等与乱序：event_id 全局去重（重复投递直接丢弃）；每员工 seq 高水位，
  seq <= 高水位的事件视为过期/乱序丢弃（stale）。可选 event_ttl_seconds
  按服务端时间戳再做一层过期丢弃（expired）。
- completed 为瞬态：进入时按可注入逻辑时钟记截止时刻，tick()（或下一次
  apply/snapshot）到期自动回 idle 并通知订阅者。idle.timeout 事件也可
  立即回 idle。
- 输出快照含 state + 中文标签 label_zh + locked 锁定标志，可 to_dict()
  序列化供 API/前端订阅流使用。状态只由真实事件驱动，无事件不表演。

事件映射（EVENT_STATE_MAP）与 SPEC §3 一致；两个上下文相关映射：
- tool.end -> working（仍有任务）或 idle（payload has_active_task=False，
  或员工级作用域且已无活跃任务）；
- approval.rejected -> idle，或 payload task_failed=True 时 -> error。
connection.restored -> idle，不复活旧锁定：员工级 awaiting_approval 时
connection.* 被锁定拦截，审批未决须由审批队列重发 approval.requested。

13 状态增量（2026-12-16 E 线，增量不推倒）：
- 新增 waiting_for_input（等待用户输入，detail.prompt 显示等待内容）与
  blocked（受阻，detail.reason + detail.waiting_on 显示原因与等待对象），
  均为锁定态，只由各自解除事件 user_input.received / dependency.resolved
  退出（user.cancel 亦不退出）。事件名双写：规范点分小写，大写
  USER_INPUT_REQUIRED / USER_INPUT_RECEIVED / DEPENDENCY_BLOCKED /
  DEPENDENCY_RESOLVED 作为别名归一（EVENT_ALIASES）。
- Blocked 聚合：员工有其他可执行作用域（listening/thinking/planning/
  working/tool_running）或排队/运行中任务时，单任务受阻不标员工 Blocked；
  受阻任务仍在 snapshot.blocked_tasks 暴露原因。无其他可执行任务时员工
  才显示 blocked。
- Waiting 聚合（mascot-waiting）：员工有其他作用域真在执行
  （listening/thinking/planning/working/tool_running）时，单处等输入不标
  员工 Waiting for Input（不误报停工），等待仍在 snapshot.waiting_tasks
  暴露所等信息（employee_id/task_id/run_id/session_id/seq/prompt）；
  仅有排队任务不抑制 waiting——等 Hughes 输入本身是瓶颈，须显形
  （与 blocked 的 queued 抑制区分）。无其他执行作用域时才显示 waiting。
  等输入（user_input.*，等 Hughes 回复/补信息）与等依赖
  （dependency.*，等材料/依赖满足）是两条锁定通道，互不解除。
- 持久化（mascot-persist）：可选 event_sink 在每次 apply（生效或被拒）
  后于锁内同步回调 (event, result)，供事件日志落盘；sink 异常隔离记入
  sink_errors，不拖垮状态面。completed 截止与 updated_at 以事件时间戳
  为准（emit 时即服务端 now），使日志重放确定性复现。重启恢复策略见
  expire_transient_on_restore：锁定态保留，瞬时执行态过期回 idle。
- 任务状态独立层 AvatarTaskStatus（queued/running/blocked/completed/failed/
  cancelled）：queued 不是员工状态，task.queued 不改变员工状态。
- Collaborating 是 Working 的活动类型（snapshot.activity），不是第 14
  状态：collaboration.started/step/ended 维护协作员工/任务/步骤。
- AvatarEvent 带 employee_id（agent_id 别名）/task_id/run_id/时间/seq；
  乱序/重复/过期处理与原 11 状态一致。export_state/restore 支持恢复。
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from types import MappingProxyType
from typing import Callable, Dict, List, Mapping, Optional, Tuple

from src.common.clock_value import wall_reading
from src.common.duration_value import bounded_duration
from src.common.mascot_value import (
    activity_or_none,
    collaborators_or_empty,
    detail_or_empty,
    detail_text,
    epoch_or_none,
    mascot_event_type_or_none,
    mascot_id_or_none,
    next_seq_or_none,
    past_epoch_or_none,
    payload_or_none,
    seen_ids_or_empty,
    seq_or_none,
)

_MAX_SEQ = 2**63 - 1  # exhausted sentinel, never assignable

__all__ = [
    "AvatarState",
    "AvatarTaskStatus",
    "TaskSnapshot",
    "EVENT_ALIASES",
    "USER_INPUT_REQUIRED",
    "USER_INPUT_RECEIVED",
    "DEPENDENCY_BLOCKED",
    "DEPENDENCY_RESOLVED",
    "EXECUTABLE_STATES",
    "STATE_LABELS_ZH",
    "PRIORITY_ORDER",
    "STATE_PRIORITY",
    "LOCKED_STATES",
    "UNLOCK_EVENTS",
    "EVENT_STATE_MAP",
    "AvatarEvent",
    "ApplyReason",
    "AvatarApplyResult",
    "Snapshot",
    "AvatarStateEngine",
]


class AvatarState(str, Enum):
    """13 状态枚举（值即对外字符串）。原 11 + waiting_for_input/blocked。"""

    IDLE = "idle"
    LISTENING = "listening"
    THINKING = "thinking"
    PLANNING = "planning"
    WORKING = "working"
    TOOL_RUNNING = "tool_running"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    ERROR = "error"
    PAUSED = "paused"
    OFFLINE = "offline"
    WAITING_FOR_INPUT = "waiting_for_input"
    BLOCKED = "blocked"


STATE_LABELS_ZH: Dict[AvatarState, str] = {
    AvatarState.IDLE: "待命",
    AvatarState.LISTENING: "聆听",
    AvatarState.THINKING: "思考",
    AvatarState.PLANNING: "规划",
    AvatarState.WORKING: "工作中",
    AvatarState.TOOL_RUNNING: "工具运行",
    AvatarState.AWAITING_APPROVAL: "等待审批",
    AvatarState.COMPLETED: "已完成",
    AvatarState.ERROR: "异常",
    AvatarState.PAUSED: "已暂停",
    AvatarState.OFFLINE: "离线",
    AvatarState.WAITING_FOR_INPUT: "等待输入",
    AvatarState.BLOCKED: "受阻",
}

# 优先级从高到低（SPEC §3 定版顺序）。
PRIORITY_ORDER: Tuple[AvatarState, ...] = (
    AvatarState.AWAITING_APPROVAL,
    AvatarState.WAITING_FOR_INPUT,
    AvatarState.ERROR,
    AvatarState.PAUSED,
    AvatarState.OFFLINE,
    AvatarState.BLOCKED,
    AvatarState.TOOL_RUNNING,
    AvatarState.WORKING,
    AvatarState.PLANNING,
    AvatarState.THINKING,
    AvatarState.LISTENING,
    AvatarState.COMPLETED,
    AvatarState.IDLE,
)

STATE_PRIORITY: Dict[AvatarState, int] = {
    state: len(PRIORITY_ORDER) - index
    for index, state in enumerate(PRIORITY_ORDER)
}

LOCKED_STATES = frozenset(
    {
        AvatarState.AWAITING_APPROVAL,
        AvatarState.ERROR,
        AvatarState.PAUSED,
        AvatarState.WAITING_FOR_INPUT,
        AvatarState.BLOCKED,
    }
)

#: 可执行作用域：存在时单任务 blocked 不标员工 Blocked（聚合抑制）。
EXECUTABLE_STATES = frozenset(
    {
        AvatarState.LISTENING,
        AvatarState.THINKING,
        AvatarState.PLANNING,
        AvatarState.WORKING,
        AvatarState.TOOL_RUNNING,
    }
)

# 锁定状态各自的解除事件（SPEC §3；paused 只由 agent.resumed 解除）。
UNLOCK_EVENTS: Dict[AvatarState, frozenset] = {
    AvatarState.AWAITING_APPROVAL: frozenset(
        {"approval.granted", "approval.rejected", "user.cancel"}
    ),
    AvatarState.ERROR: frozenset({"user.ack", "user.retry", "user.cancel"}),
    AvatarState.PAUSED: frozenset({"agent.resumed"}),
    # 只由解除事件退出（user.cancel 亦不退出，严守锁定语义）。
    AvatarState.WAITING_FOR_INPUT: frozenset({"user_input.received"}),
    AvatarState.BLOCKED: frozenset({"dependency.resolved"}),
}

#: 13 状态增量事件（规范名；大写名为别名，见 EVENT_ALIASES）。
USER_INPUT_REQUIRED = "user_input.required"
USER_INPUT_RECEIVED = "user_input.received"
DEPENDENCY_BLOCKED = "dependency.blocked"
DEPENDENCY_RESOLVED = "dependency.resolved"

EVENT_ALIASES: Dict[str, str] = {
    "USER_INPUT_REQUIRED": USER_INPUT_REQUIRED,
    "USER_INPUT_RECEIVED": USER_INPUT_RECEIVED,
    "DEPENDENCY_BLOCKED": DEPENDENCY_BLOCKED,
    "DEPENDENCY_RESOLVED": DEPENDENCY_RESOLVED,
    "TASK_QUEUED": "task.queued",
    "COLLABORATION_STARTED": "collaboration.started",
    "COLLABORATION_ENDED": "collaboration.ended",
}


class AvatarTaskStatus(str, Enum):
    """任务状态独立层（与员工 13 状态正交；queued 不是员工状态）。"""

    QUEUED = "queued"
    RUNNING = "running"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


EVENT_STATE_MAP: Dict[str, AvatarState] = {
    "session.open": AvatarState.LISTENING,
    "user.activity": AvatarState.LISTENING,
    "msg.sent": AvatarState.THINKING,
    "task.accepted": AvatarState.THINKING,
    "plan.started": AvatarState.PLANNING,
    "plan.done": AvatarState.WORKING,
    "tool.start": AvatarState.TOOL_RUNNING,
    "tool.end": AvatarState.WORKING,  # 或 idle，见模块 docstring
    "approval.requested": AvatarState.AWAITING_APPROVAL,
    "approval.granted": AvatarState.WORKING,
    "approval.rejected": AvatarState.IDLE,  # 或 error（task_failed）
    "task.done": AvatarState.COMPLETED,
    "idle.timeout": AvatarState.IDLE,
    "task.failed": AvatarState.ERROR,
    "tool.error": AvatarState.ERROR,
    "agent.paused": AvatarState.PAUSED,
    "agent.resumed": AvatarState.IDLE,
    "connection.lost": AvatarState.OFFLINE,
    "process.exit": AvatarState.OFFLINE,
    "connection.restored": AvatarState.IDLE,
    "user.ack": AvatarState.IDLE,
    "user.cancel": AvatarState.IDLE,
    "user.retry": AvatarState.THINKING,
    # 13 状态增量
    "user_input.required": AvatarState.WAITING_FOR_INPUT,
    "user_input.received": AvatarState.WORKING,  # 或 idle（无活跃任务）
    "dependency.blocked": AvatarState.BLOCKED,
    "dependency.resolved": AvatarState.WORKING,  # 或 idle（无活跃任务）
    "task.queued": AvatarState.IDLE,  # 占位：实际不改变员工状态
    "task.started": AvatarState.THINKING,
    "task.cancelled": AvatarState.IDLE,
    "collaboration.started": AvatarState.WORKING,
    "collaboration.step": AvatarState.WORKING,
    "collaboration.ended": AvatarState.WORKING,  # 或 idle（无活跃任务）
}

#: 不改变员工头像状态、只动任务层/活动层的事件。
_NO_AVATAR_CHANGE = frozenset({"task.queued"})

#: 资源上限（E13 验收）：去重窗与异常留痕均有界，长跑不无限增长。
MAX_SEEN_EVENT_IDS = 10000
MAX_RETAINED_ERRORS = 100
#: import_state 存量行上限（mascot-check-b）：坏快照不无界物化。
MAX_IMPORT_AGENTS = 20000
MAX_IMPORT_SCOPES = 1000
MAX_IMPORT_TASKS = 1000

#: 事件 -> 任务层状态（带 task_id 时生效；未列出者不改变任务层）。
_TASK_STATUS_BY_EVENT: Dict[str, AvatarTaskStatus] = {
    "task.queued": AvatarTaskStatus.QUEUED,
    "task.accepted": AvatarTaskStatus.RUNNING,
    "task.started": AvatarTaskStatus.RUNNING,
    "msg.sent": AvatarTaskStatus.RUNNING,
    "plan.started": AvatarTaskStatus.RUNNING,
    "plan.done": AvatarTaskStatus.RUNNING,
    "tool.start": AvatarTaskStatus.RUNNING,
    "tool.end": AvatarTaskStatus.RUNNING,
    "approval.requested": AvatarTaskStatus.RUNNING,
    "approval.granted": AvatarTaskStatus.RUNNING,
    "user_input.required": AvatarTaskStatus.RUNNING,  # 等待输入，任务未终结
    "user_input.received": AvatarTaskStatus.RUNNING,
    "dependency.blocked": AvatarTaskStatus.BLOCKED,
    "dependency.resolved": AvatarTaskStatus.RUNNING,
    "collaboration.started": AvatarTaskStatus.RUNNING,
    "task.done": AvatarTaskStatus.COMPLETED,
    "task.failed": AvatarTaskStatus.FAILED,
    "tool.error": AvatarTaskStatus.FAILED,
    "task.cancelled": AvatarTaskStatus.CANCELLED,
    "user.cancel": AvatarTaskStatus.CANCELLED,
    "user.retry": AvatarTaskStatus.RUNNING,
}


@dataclass(frozen=True)
class AvatarEvent:
    """状态事件实体。

    event_id 为 UUID 字符串（缺省自动生成）；seq 为全局单调序号，0 表示
    未分配、由引擎在 apply 时分配；timestamp 为服务端时间戳（秒），None
    表示由引擎时钟在 apply 时填写。task_id/session_id 可选；payload 为
    只读映射副本。
    """

    agent_id: str
    type: str
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    seq: int = 0
    task_id: Optional[str] = None
    session_id: Optional[str] = None
    run_id: Optional[str] = None
    timestamp: Optional[float] = None
    payload: Mapping = field(default_factory=dict)

    def __post_init__(self) -> None:
        # 判定唯一权威 mascot_value（mascot-check 2026-12-26）：
        # id/类型单行有界、seq 真整数界内、时间戳有限界内、
        # payload 须 JSON 原生有界映射（日志必能落盘）。
        agent_id = mascot_id_or_none(self.agent_id)
        if agent_id is None:
            raise ValueError("agent_id must be a bounded single-line string")
        object.__setattr__(self, "agent_id", agent_id)
        event_type = mascot_event_type_or_none(self.type)
        if event_type is None:
            raise ValueError("type must be a bounded single-line string")
        object.__setattr__(self, "type", event_type)
        # 校验并规范化 UUID（非法值抛 ValueError；非字符串不 str 化）。
        if type(self.event_id) is not str:
            raise ValueError("event_id must be a UUID string")
        object.__setattr__(self, "event_id", str(uuid.UUID(self.event_id)))
        if seq_or_none(self.seq) is None:
            raise ValueError("seq must be an int in range")
        for name in ("task_id", "session_id", "run_id"):
            value = getattr(self, name)
            if value is not None:
                judged = mascot_id_or_none(value)
                if judged is None:
                    raise ValueError(
                        "%s must be None or a bounded single-line string"
                        % name)
                object.__setattr__(self, name, judged)
        if self.timestamp is not None:
            judged_ts = epoch_or_none(self.timestamp)
            if judged_ts is None:
                raise ValueError("timestamp must be a finite epoch")
            object.__setattr__(self, "timestamp", judged_ts)
        payload = payload_or_none(self.payload)
        if payload is None:
            raise ValueError("payload must be a bounded JSON mapping")
        object.__setattr__(self, "payload", MappingProxyType(payload))

    @property
    def employee_id(self) -> str:
        """employee_id 即 agent_id（13 状态契约用名，同一标识）。"""
        return self.agent_id

    @property
    def timestamp_iso(self) -> Optional[str]:
        if self.timestamp is None:
            return None
        return datetime.fromtimestamp(self.timestamp, tz=timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "seq": self.seq,
            "agent_id": self.agent_id,
            "employee_id": self.agent_id,
            "type": self.type,
            "task_id": self.task_id,
            "session_id": self.session_id,
            "run_id": self.run_id,
            "timestamp": self.timestamp,
            "timestamp_iso": self.timestamp_iso,
            "payload": dict(self.payload),
        }


class ApplyReason(str, Enum):
    APPLIED = "applied"
    DUPLICATE = "duplicate"
    STALE = "stale"
    EXPIRED = "expired"
    BLOCKED_LOCKED = "blocked_locked"
    UNKNOWN_TYPE = "unknown_type"


@dataclass(frozen=True)
class TaskSnapshot:
    """任务层快照（独立于员工状态）。"""

    task_id: str
    employee_id: str
    status: AvatarTaskStatus
    run_id: Optional[str] = None
    detail: Mapping = field(default_factory=dict)
    last_seq: int = -1
    updated_at: Optional[float] = None

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "employee_id": self.employee_id,
            "status": self.status.value,
            "run_id": self.run_id,
            "detail": dict(self.detail),
            "last_seq": self.last_seq,
            "updated_at": self.updated_at,
        }


@dataclass(frozen=True)
class Snapshot:
    """单员工状态快照：state + 中文标签 + 锁定标志 + 各任务状态。"""

    agent_id: str
    state: AvatarState
    label_zh: str
    locked: bool
    base_state: AvatarState
    tasks: Mapping
    last_seq: int
    last_event_id: Optional[str]
    updated_at: Optional[float]
    # 13 状态增量：聚合作用域详情（等待内容/受阻原因+等待对象）、
    # Working 活动（Collaborating）、任务层、受阻/等待任务清单。
    detail: Mapping = field(default_factory=dict)
    activity: Optional[Mapping] = None
    task_states: Mapping = field(default_factory=dict)
    blocked_tasks: Tuple[Mapping, ...] = ()
    waiting_tasks: Tuple[Mapping, ...] = ()

    @property
    def employee_id(self) -> str:
        return self.agent_id

    @property
    def label(self) -> str:
        return self.label_zh

    @property
    def updated_at_iso(self) -> Optional[str]:
        # 变异后垃圾（inf/巨值/bool/串）读 None 不崩 to_dict；
        # 判定归 timestamp_value 唯一权威。
        from src.common.timestamp_value import epoch_utc_iso_or_none

        return epoch_utc_iso_or_none(self.updated_at)

    def to_dict(self) -> dict:
        return {
            "agent_id": self.agent_id,
            "state": self.state.value,
            "label_zh": self.label_zh,
            "label": self.label_zh,
            "locked": self.locked,
            "base_state": self.base_state.value,
            "tasks": {k: v.value for k, v in self.tasks.items()},
            "last_seq": self.last_seq,
            "last_event_id": self.last_event_id,
            "updated_at": self.updated_at,
            "updated_at_iso": self.updated_at_iso,
            "employee_id": self.agent_id,
            "detail": dict(self.detail),
            "activity": dict(self.activity) if self.activity else None,
            "task_states": {
                k: v.to_dict() for k, v in self.task_states.items()
            },
            "blocked_tasks": [dict(item) for item in self.blocked_tasks],
            "waiting_tasks": [dict(item) for item in self.waiting_tasks],
        }


@dataclass(frozen=True)
class AvatarApplyResult:
    """apply/emit 的结果：是否生效、原因、（补全 seq/时间戳的）事件、快照。"""

    applied: bool
    reason: ApplyReason
    event: AvatarEvent
    snapshot: Snapshot

    @property
    def state(self) -> AvatarState:
        return self.snapshot.state


@dataclass
class _Scope:
    state: AvatarState = AvatarState.IDLE
    completed_deadline: Optional[float] = None
    detail: Dict[str, object] = field(default_factory=dict)
    activity: Optional[Dict[str, object]] = None


@dataclass
class _Task:
    status: AvatarTaskStatus = AvatarTaskStatus.QUEUED
    run_id: Optional[str] = None
    detail: Dict[str, object] = field(default_factory=dict)
    last_seq: int = -1
    updated_at: Optional[float] = None


@dataclass
class _Agent:
    # key: None = 员工级作用域；str = task_id 作用域。
    scopes: Dict[Optional[str], _Scope] = field(
        default_factory=lambda: {None: _Scope()}
    )
    last_seq: int = -1
    last_event_id: Optional[str] = None
    updated_at: Optional[float] = None
    tasks: Dict[str, _Task] = field(default_factory=dict)


# 订阅回调签名：callback(snapshot, event)；tick 到期通知时 event 为 None。
Subscriber = Callable[[Snapshot, Optional[AvatarEvent]], None]
_Notification = Tuple[Snapshot, Optional[AvatarEvent]]


class AvatarStateEngine:
    """13 状态事件核心引擎（线程安全，纯标准库）。

    clock: 可注入逻辑时钟，返回秒（float）；缺省 time.time。
    completed_ttl_seconds: completed 瞬态存续秒数，到期回 idle。
    event_ttl_seconds: 可选；外部事件时间戳早于 now-ttl 视为过期丢弃。
    event_sink: 可选；每次 apply 后锁内同步回调 (event, result)
        （event 已补全 seq/时间戳），供持久化事件日志落盘。回调在
        引擎锁内执行以保证落盘顺序与 seq 一致，须快且不得反调引擎
        写方法；异常隔离记入 sink_errors。
    """

    def __init__(
        self,
        clock: Optional[Callable[[], float]] = None,
        completed_ttl_seconds: float = 3.0,
        event_ttl_seconds: Optional[float] = None,
        event_sink: Callable[[AvatarEvent, AvatarApplyResult], None] | None = None,
    ) -> None:
        completed_ttl = bounded_duration(completed_ttl_seconds, low=0.0)
        if completed_ttl is None:
            raise ValueError(
                "completed_ttl_seconds must be finite and >= 0")
        event_ttl = None
        if event_ttl_seconds is not None:
            event_ttl = bounded_duration(event_ttl_seconds, low=0.0)
            if event_ttl is None:
                raise ValueError(
                    "event_ttl_seconds must be finite and >= 0 or None")
        self._clock = clock or time.time
        # ttl-check: store judged numbers (numeric-string TTL
        # previously crashed the expiry comparison).
        self._completed_ttl = completed_ttl
        self._event_ttl = event_ttl
        self._event_sink = event_sink
        self._lock = threading.RLock()
        self._agents: Dict[str, _Agent] = {}
        # 去重窗有界（插入序 dict）：长跑不无限增长；窗外旧事件由
        # 每员工 seq 高水位 stale 拦截（与持久层 dedup 窗同口径）。
        self._seen_event_ids: Dict[str, None] = {}
        self._next_seq = 1
        self._subscribers: Dict[int, Tuple[Optional[str], Subscriber]] = {}
        self._next_subscriber_id = 1
        self.callback_errors: List[Exception] = []
        self.sink_errors: list[Exception] = []

    def remember_event_id(self, event_id: str) -> None:
        """记入去重窗（有界，超窗淘汰最旧）；持久层重放亦走此路。

        非字符串/超界 id 不入窗（存量坏行不崩恢复）。"""
        judged = mascot_id_or_none(event_id)
        if judged is None:
            return
        self._seen_event_ids[judged] = None
        while len(self._seen_event_ids) > MAX_SEEN_EVENT_IDS:
            self._seen_event_ids.pop(next(iter(self._seen_event_ids)))

    @staticmethod
    def _retain_error(errors: List[Exception], exc: Exception) -> None:
        errors.append(exc)
        del errors[:-MAX_RETAINED_ERRORS]

    def set_event_sink(
        self, sink: Callable[[AvatarEvent, AvatarApplyResult], None] | None
    ) -> None:
        """挂/摘事件日志 sink（持久化层重放完成后再挂，避免重放重记）。"""
        with self._lock:
            self._event_sink = sink

    # ------------------------------------------------------------------ #
    # 写入
    # ------------------------------------------------------------------ #
    def emit(
        self,
        agent_id: Optional[str] = None,
        type: str = "",
        task_id: Optional[str] = None,
        session_id: Optional[str] = None,
        payload: Optional[Mapping] = None,
        event_id: Optional[str] = None,
        employee_id: Optional[str] = None,
        run_id: Optional[str] = None,
    ) -> AvatarApplyResult:
        """服务端发事件：引擎分配 event_id（可指定）/全局 seq/时间戳并应用。

        agent_id 与 employee_id 同一标识，二选一（都给须一致）。
        """
        if employee_id is not None:
            # NFD/NFC and NBSP spellings are one identity
            # (mascot-check-c); raw != reported them different.
            judged_agent = mascot_id_or_none(agent_id)
            judged_employee = mascot_id_or_none(employee_id)
            if agent_id is not None and (
                    judged_agent != judged_employee
                    if judged_agent is not None
                    and judged_employee is not None
                    else agent_id != employee_id):
                raise ValueError("agent_id and employee_id differ")
            agent_id = employee_id
        if not agent_id:
            raise ValueError("agent_id/employee_id is required")
        event = AvatarEvent(
            agent_id=agent_id,
            type=type,
            event_id=event_id or str(uuid.uuid4()),
            task_id=task_id,
            session_id=session_id,
            run_id=run_id,
            payload=payload or {},
        )
        return self.apply(event)

    def apply(self, event: AvatarEvent) -> AvatarApplyResult:
        """应用一个事件实体（外部投递/重放亦走此路，含幂等/乱序判定）。"""
        if not isinstance(event, AvatarEvent):
            raise TypeError("event must be an AvatarEvent")
        with self._lock:
            now = wall_reading(self._clock)
            notifications: List[_Notification] = []
            self._expire_all_locked(now, notifications)
            result = self._apply_locked(event, now, notifications)
            if self._event_sink is not None:
                # 锁内同步落盘：顺序与 seq 一致，进程被杀也不丢已
                # 生效事件；失败隔离计数，不拖垮状态面/业务。
                try:
                    self._event_sink(result.event, result)
                except Exception as exc:  # noqa: BLE001
                    self._retain_error(self.sink_errors, exc)
        self._dispatch(notifications)
        return result

    ingest = apply

    def _apply_locked(
        self, event: AvatarEvent, now: float, notifications: List[_Notification]
    ) -> AvatarApplyResult:
        # 大写事件名别名归一（USER_INPUT_REQUIRED 等 -> 点分规范名）。
        canonical = EVENT_ALIASES.get(event.type)
        if canonical is not None:
            event = replace(event, type=canonical)
        # 补全 seq（全局单调）与服务端时间戳。
        if event.seq == 0:
            if self._next_seq > _MAX_SEQ - 1:
                raise ValueError("avatar event seq exhausted")
            event = replace(event, seq=self._next_seq)
            self._next_seq += 1
        else:
            self._next_seq = max(
                self._next_seq, min(event.seq + 1, _MAX_SEQ))
        if event.timestamp is None:
            event = replace(event, timestamp=now)

        agent = self._agents.get(event.agent_id)

        def reject(reason: ApplyReason) -> AvatarApplyResult:
            snapshot = (
                self._snapshot_locked(event.agent_id, agent)
                if agent is not None
                else self._idle_snapshot(event.agent_id)
            )
            return AvatarApplyResult(False, reason, event, snapshot)

        if event.event_id in self._seen_event_ids:
            return reject(ApplyReason.DUPLICATE)
        self.remember_event_id(event.event_id)

        if event.type not in EVENT_STATE_MAP:
            return reject(ApplyReason.UNKNOWN_TYPE)
        if (
            self._event_ttl is not None
            and now - event.timestamp > self._event_ttl
        ):
            return reject(ApplyReason.EXPIRED)
        # Far-future timestamps pinned completed/updated_at and
        # defeated prune; skew tolerance only (mascot-check-c).
        if past_epoch_or_none(event.timestamp, now) is None:
            return reject(ApplyReason.EXPIRED)

        if agent is None:
            agent = _Agent()
            self._agents[event.agent_id] = agent

        if event.seq <= agent.last_seq:
            return reject(ApplyReason.STALE)

        scope_key = event.task_id
        scope = agent.scopes.setdefault(scope_key, _Scope())
        base_state = agent.scopes[None].state
        # 员工级 paused 暂停全部执行：只 agent.resumed 可解除。
        if base_state is AvatarState.PAUSED and event.type != "agent.resumed":
            return reject(ApplyReason.BLOCKED_LOCKED)
        if (
            scope.state in LOCKED_STATES
            and event.type not in UNLOCK_EVENTS[scope.state]
        ):
            return reject(ApplyReason.BLOCKED_LOCKED)

        before = self._signature_locked(agent)
        if event.type in _NO_AVATAR_CHANGE:
            target = scope.state  # queued 非员工状态，不改变头像状态
        else:
            target = self._resolve_target(event, agent, scope_key)
            scope.state = target
            # 截止以事件时间戳为准（emit 时即 now）：日志重放时
            # 复现同一截止，不因重启时刻漂移（mascot-persist）。
            scope.completed_deadline = (
                event.timestamp + self._completed_ttl
                if target is AvatarState.COMPLETED
                else None
            )
            self._update_scope_detail(scope, event, target)
        self._update_task_layer(agent, event, event.timestamp)
        agent.last_seq = event.seq
        agent.last_event_id = event.event_id
        agent.updated_at = event.timestamp
        snapshot = self._snapshot_locked(event.agent_id, agent)
        if self._signature_locked(agent) != before:
            notifications.append((snapshot, event))
        return AvatarApplyResult(True, ApplyReason.APPLIED, event, snapshot)

    @staticmethod
    def _detail_from_payload(event: AvatarEvent, target: AvatarState) -> dict:
        payload = event.payload
        detail: Dict[str, object] = {}

        def _first_text(*keys: str) -> str:
            for key in keys:
                text = detail_text(payload.get(key))
                if text:
                    return text
            return ""

        if target is AvatarState.WAITING_FOR_INPUT:
            prompt = _first_text(
                "prompt", "question", "waiting_for", "content")
            detail = {"prompt": prompt, "waiting_for": prompt}
        elif target is AvatarState.BLOCKED:
            detail = {
                "reason": _first_text("reason", "blocked_reason"),
                "waiting_on": _first_text(
                    "waiting_on", "waiting_for", "dependency",
                    "blocked_on"),
            }
        # 明细带全归属：employee_id/task_id/run_id/session_id/序号 seq，
        # 前端与解除方按此对位，不靠猜（mascot-waiting）。
        detail.setdefault("employee_id", event.agent_id)
        detail.setdefault("seq", event.seq)
        if event.task_id:
            detail.setdefault("task_id", event.task_id)
        if event.run_id:
            detail.setdefault("run_id", event.run_id)
        if event.session_id:
            detail.setdefault("session_id", event.session_id)
        return detail

    def _update_scope_detail(
        self, scope: _Scope, event: AvatarEvent, target: AvatarState
    ) -> None:
        if target in (AvatarState.WAITING_FOR_INPUT, AvatarState.BLOCKED):
            scope.detail = self._detail_from_payload(event, target)
        elif event.type in (
            "user_input.received",
            "dependency.resolved",
            "approval.granted",
            "approval.rejected",
            "user.ack",
            "user.cancel",
            "user.retry",
            "agent.resumed",
            "connection.restored",
        ):
            scope.detail = {}
        # Collaborating：Working 活动类型，非独立状态。
        payload = event.payload
        if event.type in ("collaboration.started", "collaboration.step"):
            collaborators = []
            for key in ("collaborators", "collaborating_with",
                        "employee_ids"):
                collaborators = collaborators_or_empty(payload.get(key))
                if collaborators:
                    break
            scope.activity = {
                "type": "collaborating",
                "collaborators": collaborators,
                "task_id": event.task_id,
                "step": detail_text(payload.get("step"), cap=500),
            }
        elif event.type == "collaboration.ended":
            scope.activity = None
        elif payload.get("activity") == "collaborating" and target in (
            AvatarState.WORKING,
            AvatarState.TOOL_RUNNING,
        ):
            scope.activity = {
                "type": "collaborating",
                "collaborators": collaborators_or_empty(
                    payload.get("collaborators")),
                "task_id": event.task_id,
                "step": detail_text(payload.get("step"), cap=500),
            }
        elif target not in (AvatarState.WORKING, AvatarState.TOOL_RUNNING):
            scope.activity = None

    def _update_task_layer(
        self, agent: _Agent, event: AvatarEvent, now: float
    ) -> None:
        if not event.task_id:
            return
        status = _TASK_STATUS_BY_EVENT.get(event.type)
        if (
            event.type == "user_input.received"
            and event.payload.get("task_completed") is True
        ):
            # 聊天澄清轮：输入收到即该轮关闭，任务层 completed，
            # 不留 running 僵尸任务误抑制其他受阻/等待聚合。
            status = AvatarTaskStatus.COMPLETED
        if status is None:
            # approval.rejected 带 task_failed -> failed，否则回 running 池外
            if event.type == "approval.rejected":
                status = (
                    AvatarTaskStatus.FAILED
                    if event.payload.get("task_failed") is True
                    else AvatarTaskStatus.RUNNING
                )
            else:
                return
        task = agent.tasks.setdefault(event.task_id, _Task())
        task.status = status
        if event.run_id:
            task.run_id = event.run_id
        if status is AvatarTaskStatus.BLOCKED:
            task.detail = self._detail_from_payload(
                event, AvatarState.BLOCKED
            )
        elif event.type == "user_input.required":
            task.detail = self._detail_from_payload(
                event, AvatarState.WAITING_FOR_INPUT
            )
        elif status in (
            AvatarTaskStatus.RUNNING,
            AvatarTaskStatus.COMPLETED,
            AvatarTaskStatus.FAILED,
            AvatarTaskStatus.CANCELLED,
        ) and event.type not in ("user_input.required",):
            if event.type in (
                "dependency.resolved",
                "user_input.received",
                "task.done",
                "task.failed",
                "tool.error",
                "task.cancelled",
                "user.cancel",
            ):
                task.detail = {}
        task.last_seq = event.seq
        task.updated_at = now

    def _resolve_target(
        self, event: AvatarEvent, agent: _Agent, scope_key: Optional[str]
    ) -> AvatarState:
        if event.type == "tool.end":
            for key in ("has_active_task", "task_active", "still_working"):
                if event.payload.get(key) is False:
                    return AvatarState.IDLE
            if scope_key is None and not any(
                scope.state
                not in (AvatarState.IDLE, AvatarState.COMPLETED)
                for key, scope in agent.scopes.items()
                if key is not None
            ):
                return AvatarState.IDLE
            return AvatarState.WORKING
        if event.type in (
            "user_input.received",
            "dependency.resolved",
            "collaboration.ended",
        ):
            if (
                event.type == "user_input.received"
                and event.payload.get("task_completed") is True
            ):
                return AvatarState.COMPLETED
            if event.payload.get("has_active_task") is False:
                return AvatarState.IDLE
            return AvatarState.WORKING
        if event.type == "approval.rejected" and (
            event.payload.get("task_failed") is True
            or event.payload.get("failed") is True
        ):
            return AvatarState.ERROR
        return EVENT_STATE_MAP[event.type]

    # ------------------------------------------------------------------ #
    # completed 瞬态到期
    # ------------------------------------------------------------------ #
    def tick(self, now: Optional[float] = None) -> List[Snapshot]:
        """推进逻辑时钟：到期 completed 回 idle，返回发生变化的快照。"""
        moment = wall_reading(self._clock) if now is None else epoch_or_none(now)
        if moment is None:
            raise ValueError("now must be a finite epoch")
        with self._lock:
            notifications: List[_Notification] = []
            changed = self._expire_all_locked(moment, notifications)
        self._dispatch(notifications)
        return changed

    def _expire_all_locked(
        self, now: float, notifications: List[_Notification]
    ) -> List[Snapshot]:
        changed = []
        for agent_id, agent in self._agents.items():
            snapshot = self._expire_agent_locked(agent_id, agent, now)
            if snapshot is not None:
                changed.append(snapshot)
                notifications.append((snapshot, None))
        return changed

    def _expire_agent_locked(
        self, agent_id: str, agent: _Agent, now: float
    ) -> Optional[Snapshot]:
        before = self._signature_locked(agent)
        expired = False
        for scope in agent.scopes.values():
            if (
                scope.state is AvatarState.COMPLETED
                and (scope.completed_deadline is None
                     or scope.completed_deadline <= now)
            ):
                scope.state = AvatarState.IDLE
                scope.completed_deadline = None
                expired = True
        if not expired:
            return None
        agent.updated_at = now
        if self._signature_locked(agent) == before:
            return None
        return self._snapshot_locked(agent_id, agent)

    # ------------------------------------------------------------------ #
    # 快照
    # ------------------------------------------------------------------ #
    def register_agent(self, agent_id: str) -> Snapshot:
        judged = mascot_id_or_none(agent_id)
        if judged is None:
            raise ValueError("agent_id must be a bounded single-line string")
        with self._lock:
            agent = self._agents.setdefault(judged, _Agent())
            return self._snapshot_locked(judged, agent)

    def snapshot(self, agent_id: str) -> Snapshot:
        """单员工快照；未知员工返回 idle 快照且不登记。"""
        judged = mascot_id_or_none(agent_id)
        if judged is None:
            raise ValueError("agent_id must be a bounded single-line string")
        agent_id = judged
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent is None:
                return self._idle_snapshot(agent_id)
            notifications: List[_Notification] = []
            changed = self._expire_agent_locked(
                agent_id, agent, wall_reading(self._clock)
            )
            if changed is not None:
                notifications.append((changed, None))
            snapshot = self._snapshot_locked(agent_id, agent)
        self._dispatch(notifications)
        return snapshot

    get_snapshot = snapshot

    def snapshot_all(self) -> Dict[str, Snapshot]:
        """全员工快照（断线重连对齐用），key 为 agent_id。"""
        with self._lock:
            notifications: List[_Notification] = []
            self._expire_all_locked(wall_reading(self._clock), notifications)
            result = {
                agent_id: self._snapshot_locked(agent_id, agent)
                for agent_id, agent in self._agents.items()
            }
        self._dispatch(notifications)
        return result

    def snapshots(self) -> List[Snapshot]:
        return list(self.snapshot_all().values())

    def state(self, agent_id: str) -> AvatarState:
        return self.snapshot(agent_id).state

    def _snapshot_locked(self, agent_id: str, agent: _Agent) -> Snapshot:
        # Blocked 聚合抑制：有其他可执行作用域或排队/运行中任务时，
        # 单任务受阻不标员工 Blocked（blocked_tasks 仍暴露）。
        has_executable = any(
            scope.state in EXECUTABLE_STATES
            for scope in agent.scopes.values()
        ) or any(
            task.status in (AvatarTaskStatus.QUEUED, AvatarTaskStatus.RUNNING)
            and not (
                task.status is AvatarTaskStatus.RUNNING
                and agent.scopes.get(task_id) is not None
                and agent.scopes[task_id].state
                in (AvatarState.WAITING_FOR_INPUT, AvatarState.BLOCKED)
            )
            for task_id, task in agent.tasks.items()
        )
        # Waiting 聚合抑制（mascot-waiting）：其他作用域真在执行时
        # 不把员工标成等输入（waiting_tasks 仍暴露）；仅排队任务
        # 不抑制——等 Hughes 输入是瓶颈须显形。has_executable 含
        # 排队口径只用于 blocked，故 waiting 单独按执行作用域判。
        # 员工级作用域（本轮聊天 msg.sent 的 thinking）不算「其他
        # 可执行任务」：它正是发出澄清问题的这一轮，算进去会把
        # waiting 永远抑制掉（live 实跑抓到）。只看任务作用域。
        has_executing_scope = any(
            scope.state in EXECUTABLE_STATES
            for key, scope in agent.scopes.items()
            if key is not None
        )
        candidates = [
            (key, scope)
            for key, scope in agent.scopes.items()
            if not (
                has_executable and scope.state is AvatarState.BLOCKED
            )
            and not (
                has_executing_scope
                and scope.state is AvatarState.WAITING_FOR_INPUT
            )
        ] or list(agent.scopes.items())
        aggregate_key, aggregate_scope = max(
            candidates,
            key=lambda item: STATE_PRIORITY[item[1].state],
        )
        aggregate = aggregate_scope.state
        tasks = MappingProxyType(
            {
                key: scope.state
                for key, scope in agent.scopes.items()
                if key is not None
            }
        )

        def _detail_seq(scope, agent):
            judged = seq_or_none(scope.detail.get("seq"))
            if judged is None or judged > max(agent.last_seq, 0):
                return None
            return judged

        blocked_tasks = tuple(
            MappingProxyType(
                {
                    "employee_id": agent_id,
                    "task_id": key,
                    "reason": detail_text(scope.detail.get("reason")),
                    "waiting_on": detail_text(scope.detail.get("waiting_on")),
                    "run_id": mascot_id_or_none(
                        scope.detail.get("run_id")),
                    "session_id": mascot_id_or_none(
                        scope.detail.get("session_id")),
                    "seq": _detail_seq(scope, agent),
                }
            )
            for key, scope in agent.scopes.items()
            if scope.state is AvatarState.BLOCKED
        )
        waiting_tasks = tuple(
            MappingProxyType(
                {
                    "employee_id": agent_id,
                    "task_id": key,
                    "prompt": detail_text(scope.detail.get("prompt")),
                    "waiting_for": detail_text(
                        scope.detail.get("waiting_for"))
                    or detail_text(scope.detail.get("prompt")),
                    "run_id": mascot_id_or_none(
                        scope.detail.get("run_id")),
                    "session_id": mascot_id_or_none(
                        scope.detail.get("session_id")),
                    "seq": _detail_seq(scope, agent),
                }
            )
            for key, scope in agent.scopes.items()
            if scope.state is AvatarState.WAITING_FOR_INPUT
        )
        # 活动取聚合作用域，聚合无活动时取任一 Working 作用域活动。
        activity = aggregate_scope.activity
        if activity is None:
            for scope in agent.scopes.values():
                if scope.activity:
                    activity = scope.activity
                    break
        return Snapshot(
            agent_id=agent_id,
            state=aggregate,
            label_zh=STATE_LABELS_ZH[aggregate],
            locked=aggregate in LOCKED_STATES,
            base_state=agent.scopes[None].state,
            tasks=tasks,
            last_seq=agent.last_seq,
            last_event_id=agent.last_event_id,
            updated_at=agent.updated_at,
            detail=MappingProxyType(dict(aggregate_scope.detail)),
            activity=(
                MappingProxyType(dict(activity)) if activity else None
            ),
            task_states=MappingProxyType(
                {
                    task_id: TaskSnapshot(
                        task_id=task_id,
                        employee_id=agent_id,
                        status=task.status,
                        run_id=task.run_id,
                        detail=MappingProxyType(dict(task.detail)),
                        last_seq=task.last_seq,
                        updated_at=task.updated_at,
                    )
                    for task_id, task in agent.tasks.items()
                }
            ),
            blocked_tasks=blocked_tasks,
            waiting_tasks=waiting_tasks,
        )

    @staticmethod
    def _idle_snapshot(agent_id: str) -> Snapshot:
        return Snapshot(
            agent_id=agent_id,
            state=AvatarState.IDLE,
            label_zh=STATE_LABELS_ZH[AvatarState.IDLE],
            locked=False,
            base_state=AvatarState.IDLE,
            tasks=MappingProxyType({}),
            last_seq=-1,
            last_event_id=None,
            updated_at=None,
        )

    @staticmethod
    def _signature_locked(agent: _Agent) -> tuple:
        scopes_sig = tuple(
            sorted(
                (
                    str(key),
                    scope.state.value,
                    tuple(sorted(scope.detail.items())),
                    tuple(sorted(scope.activity.items()))
                    if scope.activity
                    else (),
                )
                for key, scope in agent.scopes.items()
            )
        )
        tasks_sig = tuple(
            sorted(
                (task_id, task.status.value)
                for task_id, task in agent.tasks.items()
            )
        )
        return (scopes_sig, tasks_sig)

    # ------------------------------------------------------------------ #
    # 恢复：导出/导入全量状态（进程重启、断线重连对齐）
    # ------------------------------------------------------------------ #
    def export_state(self) -> dict:
        """导出全量状态；读面判定与 import_state 同一权威
        （export-check-f）：篡改行跳过/清洗，detail 敏感键
        剥离且深拷贝，垃圾形状读空绝不崩、绝不 repr 骑行。"""
        from src.common.export_value import clean_export_value

        def _detail(value: object) -> dict:
            return clean_export_value(detail_or_empty(value))

        def _enum_value(value: object, enum_cls) -> Optional[str]:
            if isinstance(value, enum_cls):
                return value.value
            if isinstance(value, str):
                try:
                    return enum_cls(value).value
                except ValueError:
                    return None
            return None

        with self._lock:
            next_seq = next_seq_or_none(self._next_seq)
            seen_raw = self._seen_event_ids
            seen = seen_ids_or_empty(
                list(seen_raw)[:MAX_SEEN_EVENT_IDS]
                if isinstance(seen_raw, dict) else [])
            agents_raw = self._agents
            agents: Dict[str, dict] = {}
            if isinstance(agents_raw, dict):
                for agent_id, agent in list(
                        agents_raw.items())[:100000]:
                    judged_id = mascot_id_or_none(agent_id)
                    if (judged_id is None or judged_id in agents
                            or type(agent) is not _Agent):
                        continue
                    last_seq = seq_or_none(agent.last_seq)
                    scopes = []
                    seen_scope_keys = set()
                    if isinstance(agent.scopes, dict):
                        for key, scope in list(
                                agent.scopes.items())[:100000]:
                            if type(scope) is not _Scope:
                                continue
                            state = _enum_value(scope.state, AvatarState)
                            if state is None:
                                continue
                            task_id = None
                            if key is not None:
                                task_id = mascot_id_or_none(key)
                                if task_id is None:
                                    continue
                            if task_id in seen_scope_keys:
                                continue
                            seen_scope_keys.add(task_id)
                            scopes.append({
                                "task_id": task_id,
                                "state": state,
                                "completed_deadline": epoch_or_none(
                                    scope.completed_deadline),
                                "detail": _detail(scope.detail),
                                "activity": activity_or_none(
                                    scope.activity),
                            })
                    tasks = []
                    seen_task_ids = set()
                    if isinstance(agent.tasks, dict):
                        for task_id_raw, task in list(
                                agent.tasks.items())[:100000]:
                            if type(task) is not _Task:
                                continue
                            task_id = mascot_id_or_none(task_id_raw)
                            status = _enum_value(
                                task.status, AvatarTaskStatus)
                            if (task_id is None or status is None
                                    or task_id in seen_task_ids):
                                continue
                            seen_task_ids.add(task_id)
                            task_seq = seq_or_none(task.last_seq)
                            tasks.append({
                                "task_id": task_id,
                                "status": status,
                                "run_id": mascot_id_or_none(task.run_id),
                                "detail": _detail(task.detail),
                                "last_seq": task_seq
                                if task_seq is not None else -1,
                                "updated_at": epoch_or_none(
                                    task.updated_at),
                            })
                    agents[judged_id] = {
                        "last_seq": last_seq
                        if last_seq is not None else -1,
                        "last_event_id": mascot_id_or_none(
                            agent.last_event_id),
                        "updated_at": epoch_or_none(agent.updated_at),
                        "scopes": scopes,
                        "tasks": tasks,
                    }
            return {
                "version": 2,
                "next_seq": next_seq
                if next_seq is not None and next_seq >= 1 else 1,
                "seen_event_ids": sorted(seen),
                "agents": agents,
            }

    @classmethod
    def restore(cls, data: Mapping, **kwargs) -> "AvatarStateEngine":
        engine = cls(**kwargs)
        engine.import_state(data)
        return engine

    def import_state(self, data: Mapping) -> None:
        """导入 export_state 快照；存量坏行逐行跳过不拖垮恢复。

        判定唯一权威 mascot_value：next_seq/seen/agent/scope/task
        形状逐项判定，坏状态/坏截止/坏 detail 只丢该行，好行保留
        （mascot-check 2026-12-26）。顶层非映射读空。
        """
        if type(data) not in (dict, MappingProxyType):
            data = {}
        with self._lock:
            next_seq = next_seq_or_none(data.get("next_seq"))
            self._next_seq = next_seq if next_seq is not None else 1
            import_now = wall_reading(getattr(self, "_clock", None) or time.time)
            self._seen_event_ids = {}
            seen = data.get("seen_event_ids")
            if type(seen) in (list, tuple):
                for seen_id in seen[-MAX_SEEN_EVENT_IDS:]:
                    judged = mascot_id_or_none(seen_id)
                    if judged is not None:
                        self._seen_event_ids[judged] = None
            self._agents = {}
            agents = data.get("agents")
            if type(agents) not in (dict, MappingProxyType):
                return
            max_last_seq = 0
            for agent_id, raw in list(agents.items())[:MAX_IMPORT_AGENTS]:
                judged_id = mascot_id_or_none(agent_id)
                if (judged_id is None or judged_id in self._agents
                        or type(raw) not in (dict, MappingProxyType)):
                    continue
                last_seq = seq_or_none(raw.get("last_seq"))
                agent = _Agent(
                    last_seq=last_seq if last_seq is not None else -1,
                    last_event_id=mascot_id_or_none(
                        raw.get("last_event_id")),
                    updated_at=past_epoch_or_none(
                        raw.get("updated_at"), import_now),
                )
                max_last_seq = max(max_last_seq, agent.last_seq)
                agent.scopes = {}
                scopes = raw.get("scopes")
                if type(scopes) in (list, tuple):
                    for scope_raw in scopes[:MAX_IMPORT_SCOPES]:
                        if type(scope_raw) not in (
                                dict, MappingProxyType):
                            continue
                        state_raw = scope_raw.get("state")
                        if type(state_raw) is not str:
                            continue
                        try:
                            state = AvatarState(state_raw)
                        except ValueError:
                            continue
                        task_id = scope_raw.get("task_id")
                        if task_id is not None:
                            task_id = mascot_id_or_none(task_id)
                            if task_id is None:
                                continue
                        if task_id in agent.scopes:
                            continue
                        deadline = epoch_or_none(
                            scope_raw.get("completed_deadline"))
                        if state is not AvatarState.COMPLETED:
                            deadline = None
                        elif (deadline is None or deadline
                              > import_now + 300.0
                              + self._completed_ttl):
                            # Missing/far-future deadline pinned
                            # completed forever; read idle.
                            state = AvatarState.IDLE
                            deadline = None
                        agent.scopes[task_id] = _Scope(
                            state=state,
                            completed_deadline=deadline,
                            detail=detail_or_empty(scope_raw.get("detail")),
                            activity=activity_or_none(
                                scope_raw.get("activity")),
                        )
                agent.scopes.setdefault(None, _Scope())
                agent.tasks = {}
                tasks = raw.get("tasks")
                if type(tasks) in (list, tuple):
                    for item in tasks[:MAX_IMPORT_TASKS]:
                        if type(item) not in (dict, MappingProxyType):
                            continue
                        task_id = mascot_id_or_none(item.get("task_id"))
                        if task_id is None or task_id in agent.tasks:
                            continue
                        status_raw = item.get("status")
                        if type(status_raw) is not str:
                            continue
                        try:
                            status = AvatarTaskStatus(status_raw)
                        except ValueError:
                            continue
                        task_seq = seq_or_none(item.get("last_seq"))
                        agent.tasks[task_id] = _Task(
                            status=status,
                            run_id=mascot_id_or_none(item.get("run_id")),
                            detail=detail_or_empty(item.get("detail")),
                            last_seq=task_seq if task_seq is not None else -1,
                            updated_at=past_epoch_or_none(
                                item.get("updated_at"), import_now),
                        )
                self._agents[judged_id] = agent
            # next_seq 永不回退到已用 seq 之下（序号不重复）。
            if max_last_seq >= self._next_seq:
                self._next_seq = min(max_last_seq + 1, _MAX_SEQ)

    def expire_transient_on_restore(
        self, now: float | None = None
    ) -> dict[str, int]:
        """网关重启恢复策略（mascot-persist）：真状态不冒充。

        - 锁定态（waiting_for_input/blocked/awaiting_approval/error/
          paused）原样保留，只由各自解除事件退出，重启不丢；
        - 瞬时执行态（listening/thinking/planning/working/
          tool_running）随旧进程消亡，过期回 idle——执行上下文已
          不在，继续显示「工作中」即假状态；真恢复的任务由生产者
          重新发事件；
        - completed 按绝对截止过期（未到期保留至到期）；
        - 任务层 queued/running 且作用域未锁定的条目丢弃（否则
          陈旧 running 会永久抑制 blocked 聚合）；blocked 任务与
          锁定作用域的任务保留。offline/idle 保留。
        幂等：重复调用结果一致。返回各类计数供日志/证据。
        """
        judged_now = wall_reading(self._clock) if now is None else epoch_or_none(now)
        moment = judged_now if judged_now is not None else 0.0
        counts = {
            "locked_kept": 0,
            "executing_expired": 0,
            "completed_expired": 0,
            "stale_tasks_dropped": 0,
        }
        with self._lock:
            for agent in self._agents.values():
                for scope in agent.scopes.values():
                    if scope.state in LOCKED_STATES:
                        counts["locked_kept"] += 1
                    elif scope.state in EXECUTABLE_STATES:
                        scope.state = AvatarState.IDLE
                        scope.completed_deadline = None
                        scope.detail = {}
                        scope.activity = None
                        counts["executing_expired"] += 1
                    elif (
                        scope.state is AvatarState.COMPLETED
                        and (scope.completed_deadline is None
                             or scope.completed_deadline <= moment)
                    ):
                        scope.state = AvatarState.IDLE
                        scope.completed_deadline = None
                        counts["completed_expired"] += 1
                stale = [
                    task_id
                    for task_id, task in agent.tasks.items()
                    if task.status in (AvatarTaskStatus.QUEUED, AvatarTaskStatus.RUNNING)
                    and not (
                        agent.scopes.get(task_id) is not None
                        and agent.scopes[task_id].state in LOCKED_STATES
                    )
                ]
                for task_id in stale:
                    del agent.tasks[task_id]
                    counts["stale_tasks_dropped"] += 1
        return counts

    def prune_terminal(self, before_ts: float) -> int:
        """过期清理：删 before_ts 前已终态的任务作用域+任务层条目。

        只清作用域为 idle/completed 且任务 completed/failed/
        cancelled 的条目；锁定态、执行态、员工级作用域、员工本身
        （含 seq 高水位）永不清。返回清理的任务数。
        """
        judged_before = epoch_or_none(before_ts)
        if judged_before is None:
            raise ValueError("before_ts must be a finite epoch")
        before_ts = judged_before
        terminal = (
            AvatarTaskStatus.COMPLETED,
            AvatarTaskStatus.FAILED,
            AvatarTaskStatus.CANCELLED,
        )
        removed = 0
        with self._lock:
            for agent in self._agents.values():
                doomed = []
                for task_id, task in agent.tasks.items():
                    if task.status not in terminal:
                        continue
                    if task.updated_at is None or task.updated_at >= before_ts:
                        continue
                    scope = agent.scopes.get(task_id)
                    if scope is not None and scope.state not in (
                        AvatarState.IDLE,
                        AvatarState.COMPLETED,
                    ):
                        continue
                    doomed.append(task_id)
                for task_id in doomed:
                    del agent.tasks[task_id]
                    agent.scopes.pop(task_id, None)
                    removed += 1
        return removed

    # ------------------------------------------------------------------ #
    # 订阅
    # ------------------------------------------------------------------ #
    def subscribe(
        self,
        callback: Subscriber,
        agent_id: Optional[str] = None,
    ) -> Callable[[], None]:
        """订阅状态变化（快照签名变化时回调）；返回退订函数。

        agent_id 为 None 时订阅全部员工。回调异常被隔离并记入
        callback_errors，不影响引擎与其他订阅者。
        """
        if not callable(callback):
            raise TypeError("callback must be callable")
        if agent_id is not None:
            judged_agent = mascot_id_or_none(agent_id)
            if judged_agent is None:
                raise ValueError(
                    "agent_id must be None or a bounded single-line string")
            agent_id = judged_agent
        with self._lock:
            subscriber_id = self._next_subscriber_id
            self._next_subscriber_id += 1
            self._subscribers[subscriber_id] = (agent_id, callback)

        def unsubscribe() -> None:
            with self._lock:
                self._subscribers.pop(subscriber_id, None)

        return unsubscribe

    def _dispatch(self, notifications: List[_Notification]) -> None:
        if not notifications:
            return
        with self._lock:
            subscribers = list(self._subscribers.values())
        for snapshot, event in notifications:
            for agent_filter, callback in subscribers:
                if agent_filter is not None and agent_filter != snapshot.agent_id:
                    continue
                try:
                    callback(snapshot, event)
                except Exception as exc:  # 隔离订阅者异常
                    self._retain_error(self.callback_errors, exc)
