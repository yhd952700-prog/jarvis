"""11 状态吉祥物状态核心引擎（E 线，规格见 jarvis-e-avatar-spec/SPEC.md §3）。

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

__all__ = [
    "AvatarState",
    "STATE_LABELS_ZH",
    "PRIORITY_ORDER",
    "STATE_PRIORITY",
    "LOCKED_STATES",
    "UNLOCK_EVENTS",
    "EVENT_STATE_MAP",
    "Event",
    "ApplyReason",
    "ApplyResult",
    "Snapshot",
    "AvatarStateEngine",
]


class AvatarState(str, Enum):
    """11 状态枚举（值即对外字符串）。"""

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
}

# 优先级从高到低（SPEC §3 定版顺序）。
PRIORITY_ORDER: Tuple[AvatarState, ...] = (
    AvatarState.AWAITING_APPROVAL,
    AvatarState.ERROR,
    AvatarState.PAUSED,
    AvatarState.OFFLINE,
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
    {AvatarState.AWAITING_APPROVAL, AvatarState.ERROR, AvatarState.PAUSED}
)

# 锁定状态各自的解除事件（SPEC §3；paused 只由 agent.resumed 解除）。
UNLOCK_EVENTS: Dict[AvatarState, frozenset] = {
    AvatarState.AWAITING_APPROVAL: frozenset(
        {"approval.granted", "approval.rejected", "user.cancel"}
    ),
    AvatarState.ERROR: frozenset({"user.ack", "user.retry", "user.cancel"}),
    AvatarState.PAUSED: frozenset({"agent.resumed"}),
}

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
}


@dataclass(frozen=True)
class Event:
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
    timestamp: Optional[float] = None
    payload: Mapping = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.agent_id, str) or not self.agent_id.strip():
            raise ValueError("agent_id must be a non-empty string")
        if not isinstance(self.type, str) or not self.type.strip():
            raise ValueError("type must be a non-empty string")
        # 校验并规范化 UUID（非法值抛 ValueError）。
        object.__setattr__(self, "event_id", str(uuid.UUID(str(self.event_id))))
        if isinstance(self.seq, bool) or not isinstance(self.seq, int):
            raise ValueError("seq must be an int")
        if self.seq < 0:
            raise ValueError("seq must be >= 0")
        for name in ("task_id", "session_id"):
            value = getattr(self, name)
            if value is not None and (
                not isinstance(value, str) or not value.strip()
            ):
                raise ValueError("%s must be None or a non-empty string" % name)
        if self.timestamp is not None:
            object.__setattr__(self, "timestamp", float(self.timestamp))
        object.__setattr__(
            self, "payload", MappingProxyType(dict(self.payload or {}))
        )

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
            "type": self.type,
            "task_id": self.task_id,
            "session_id": self.session_id,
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

    @property
    def label(self) -> str:
        return self.label_zh

    @property
    def updated_at_iso(self) -> Optional[str]:
        if self.updated_at is None:
            return None
        return datetime.fromtimestamp(
            self.updated_at, tz=timezone.utc
        ).isoformat()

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
        }


@dataclass(frozen=True)
class ApplyResult:
    """apply/emit 的结果：是否生效、原因、（补全 seq/时间戳的）事件、快照。"""

    applied: bool
    reason: ApplyReason
    event: Event
    snapshot: Snapshot

    @property
    def state(self) -> AvatarState:
        return self.snapshot.state


@dataclass
class _Scope:
    state: AvatarState = AvatarState.IDLE
    completed_deadline: Optional[float] = None


@dataclass
class _Agent:
    # key: None = 员工级作用域；str = task_id 作用域。
    scopes: Dict[Optional[str], _Scope] = field(
        default_factory=lambda: {None: _Scope()}
    )
    last_seq: int = -1
    last_event_id: Optional[str] = None
    updated_at: Optional[float] = None


# 订阅回调签名：callback(snapshot, event)；tick 到期通知时 event 为 None。
Subscriber = Callable[[Snapshot, Optional[Event]], None]
_Notification = Tuple[Snapshot, Optional[Event]]


class AvatarStateEngine:
    """11 状态事件核心引擎（线程安全，纯标准库）。

    clock: 可注入逻辑时钟，返回秒（float）；缺省 time.time。
    completed_ttl_seconds: completed 瞬态存续秒数，到期回 idle。
    event_ttl_seconds: 可选；外部事件时间戳早于 now-ttl 视为过期丢弃。
    """

    def __init__(
        self,
        clock: Optional[Callable[[], float]] = None,
        completed_ttl_seconds: float = 3.0,
        event_ttl_seconds: Optional[float] = None,
    ) -> None:
        if completed_ttl_seconds < 0:
            raise ValueError("completed_ttl_seconds must be >= 0")
        if event_ttl_seconds is not None and event_ttl_seconds < 0:
            raise ValueError("event_ttl_seconds must be >= 0 or None")
        self._clock = clock or time.time
        self._completed_ttl = float(completed_ttl_seconds)
        self._event_ttl = event_ttl_seconds
        self._lock = threading.RLock()
        self._agents: Dict[str, _Agent] = {}
        self._seen_event_ids = set()
        self._next_seq = 1
        self._subscribers: Dict[int, Tuple[Optional[str], Subscriber]] = {}
        self._next_subscriber_id = 1
        self.callback_errors: List[Exception] = []

    # ------------------------------------------------------------------ #
    # 写入
    # ------------------------------------------------------------------ #
    def emit(
        self,
        agent_id: str,
        type: str,
        task_id: Optional[str] = None,
        session_id: Optional[str] = None,
        payload: Optional[Mapping] = None,
        event_id: Optional[str] = None,
    ) -> ApplyResult:
        """服务端发事件：引擎分配 event_id（可指定）/全局 seq/时间戳并应用。"""
        event = Event(
            agent_id=agent_id,
            type=type,
            event_id=event_id or str(uuid.uuid4()),
            task_id=task_id,
            session_id=session_id,
            payload=payload or {},
        )
        return self.apply(event)

    def apply(self, event: Event) -> ApplyResult:
        """应用一个事件实体（外部投递/重放亦走此路，含幂等/乱序判定）。"""
        if not isinstance(event, Event):
            raise TypeError("event must be an Event")
        with self._lock:
            now = float(self._clock())
            notifications: List[_Notification] = []
            self._expire_all_locked(now, notifications)
            result = self._apply_locked(event, now, notifications)
        self._dispatch(notifications)
        return result

    ingest = apply

    def _apply_locked(
        self, event: Event, now: float, notifications: List[_Notification]
    ) -> ApplyResult:
        # 补全 seq（全局单调）与服务端时间戳。
        if event.seq == 0:
            event = replace(event, seq=self._next_seq)
            self._next_seq += 1
        else:
            self._next_seq = max(self._next_seq, event.seq + 1)
        if event.timestamp is None:
            event = replace(event, timestamp=now)

        agent = self._agents.get(event.agent_id)

        def reject(reason: ApplyReason) -> ApplyResult:
            snapshot = (
                self._snapshot_locked(event.agent_id, agent)
                if agent is not None
                else self._idle_snapshot(event.agent_id)
            )
            return ApplyResult(False, reason, event, snapshot)

        if event.event_id in self._seen_event_ids:
            return reject(ApplyReason.DUPLICATE)
        self._seen_event_ids.add(event.event_id)

        if event.type not in EVENT_STATE_MAP:
            return reject(ApplyReason.UNKNOWN_TYPE)
        if (
            self._event_ttl is not None
            and now - event.timestamp > self._event_ttl
        ):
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
        target = self._resolve_target(event, agent, scope_key)
        scope.state = target
        scope.completed_deadline = (
            now + self._completed_ttl
            if target is AvatarState.COMPLETED
            else None
        )
        agent.last_seq = event.seq
        agent.last_event_id = event.event_id
        agent.updated_at = now
        snapshot = self._snapshot_locked(event.agent_id, agent)
        if self._signature_locked(agent) != before:
            notifications.append((snapshot, event))
        return ApplyResult(True, ApplyReason.APPLIED, event, snapshot)

    def _resolve_target(
        self, event: Event, agent: _Agent, scope_key: Optional[str]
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
        with self._lock:
            moment = float(self._clock()) if now is None else float(now)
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
                and scope.completed_deadline is not None
                and scope.completed_deadline <= now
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
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("agent_id must be a non-empty string")
        with self._lock:
            agent = self._agents.setdefault(agent_id, _Agent())
            return self._snapshot_locked(agent_id, agent)

    def snapshot(self, agent_id: str) -> Snapshot:
        """单员工快照；未知员工返回 idle 快照且不登记。"""
        with self._lock:
            agent = self._agents.get(agent_id)
            if agent is None:
                return self._idle_snapshot(agent_id)
            notifications: List[_Notification] = []
            changed = self._expire_agent_locked(
                agent_id, agent, float(self._clock())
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
            self._expire_all_locked(float(self._clock()), notifications)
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
        aggregate = max(
            (scope.state for scope in agent.scopes.values()),
            key=lambda state: STATE_PRIORITY[state],
        )
        tasks = MappingProxyType(
            {
                key: scope.state
                for key, scope in agent.scopes.items()
                if key is not None
            }
        )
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
        return tuple(
            sorted(
                (str(key), scope.state.value)
                for key, scope in agent.scopes.items()
            )
        )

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
                    self.callback_errors.append(exc)
