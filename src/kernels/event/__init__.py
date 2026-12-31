"""Event Kernel — the single Event Bus authority (B-16 convergence).

Stream core ported from OpenMausBot a6a2b8b (Apache-2.0, enterprise/
excluded): server/host/event-stream-cursor.ts (stream-id:seq cursor,
heartbeat bounds), server/sse-fanout.ts (backpressure disconnect,
ephemeral-drop, heartbeat), server/harness/bus.ts (bounded queue,
listener isolation, drop stats). JARVIS layer on top: company/space/
agent/task attribution, space-bound subscriptions fail-closed, and
approval events only to approval-authority subscribers. The former
workflow/event_bus, distribution/msg_bus and ai/collaboration
MessageBus duplicates are deleted; this is the sole event bus.

Unified Event Bus + Correlation IDs

The Event Kernel provides a unified event bus for inter-kernel
communication and cross-cutting concerns. All events carry correlation
IDs for end-to-end traceability.

依据 Definition Lock §112: Event Kernel 必须能够
- Publish events to typed channels
- Subscribe to events with scope filtering
- Maintain correlation IDs across event chains
- Support event replay and dead letter handling
- Provide ordering guarantees per correlation ID
"""
from __future__ import annotations
from src.kernels._base import (
    Kernel,
    KernelLifecycle,
    KernelNotServableError,
    is_servable,
)

from dataclasses import dataclass, field
from datetime import datetime
from src._time import utc_now
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set
from collections import defaultdict
import uuid
import threading

from src.common.ids import new_uuid as create_correlation_id
from src.kernels._crosscutting import kernel_action
__all__ = ["create_correlation_id"]


# --- Ported verbatim-semantics: OpenMausBot event-stream-cursor.ts ---
def stream_cursor_seq(stream_id, raw):
    """Seq in a `<stream id>:<seq>` cursor; None if missing/malformed/foreign.

    Shape judgement delegates to event_value (ASCII digits only;
    ``+5``/Unicode digits are not upstream cursor shapes).
    """
    from src.common.event_value import cursor_seq

    return cursor_seq(stream_id, raw)


def stream_heartbeat_ms(configured):
    """Heartbeat ms within Node's 1..2^31-1 timer range, else 15000.

    Shape judgement delegates to heartbeat_value (bool is not
    1ms, astronomical int does not crash float()).
    """
    from src.common.heartbeat_value import stream_heartbeat_ms_value

    return stream_heartbeat_ms_value(configured)


class EventScope(str, Enum):
    """Event permission scope L0-L7."""
    L0 = "L0"  # Human only
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"
    L5 = "L5"
    L6 = "L6"
    L7 = "L7"  # Full autonomy


class EventPriority(str, Enum):
    """Event priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Event:
    """Unified event structure with correlation ID."""
    type: str
    source: str
    data: Any = None
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    causation_id: Optional[str] = None  # ID of event that caused this one
    scope: EventScope = EventScope.L0
    priority: EventPriority = EventPriority.NORMAL
    timestamp: datetime = field(default_factory=utc_now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: Set[str] = field(default_factory=set)
    # JARVIS attribution (Space layer): explicit, or lifted from a dict
    # payload/metadata at construction so existing publishers are covered.
    company_id: Optional[str] = None
    space_id: Optional[str] = None
    agent_id: Optional[str] = None
    task_id: Optional[str] = None
    seq: int = 0  # assigned by the bus on publish (stream order)
    stream_id: str = ""

    def __post_init__(self):
        # Shape judgement sole authority event_value: garbage reads
        # unattributed/empty, never container repr as identity.
        from src.common.event_value import (
            attribution_id, event_label, metadata_or_empty,
            priority_or_normal, scope_or_closed, tags_or_empty,
            timestamp_or_none,
        )

        self.type = event_label(self.type) or ""
        self.source = event_label(self.source) or ""
        self.metadata = metadata_or_empty(self.metadata)
        self.tags = tags_or_empty(self.tags)
        self.scope = EventScope(scope_or_closed(self.scope))
        self.priority = EventPriority(priority_or_normal(self.priority))
        stamp = timestamp_or_none(self.timestamp)
        self.timestamp = stamp if stamp is not None else utc_now()
        self.correlation_id = attribution_id(self.correlation_id) \
            or str(uuid.uuid4())
        self.causation_id = attribution_id(self.causation_id) \
            or self.correlation_id
        for name in ("company_id", "space_id", "agent_id", "task_id"):
            judged = attribution_id(getattr(self, name))
            if judged is None:
                for src in (self.data, self.metadata):
                    if isinstance(src, dict):
                        judged = attribution_id(src.get(name))
                        if judged is not None:
                            break
            setattr(self, name, judged)
        self.seq = self.seq if isinstance(self.seq, int) \
            and not isinstance(self.seq, bool) and self.seq >= 0 else 0
        self.stream_id = event_label(self.stream_id, 256) or ""

    @property
    def cursor(self) -> str:
        return f"{self.stream_id}:{self.seq}" if self.stream_id else ""

    @property
    def is_approval(self) -> bool:
        # push.approval.* is the PushHub facade channel on this bus
        # (B22); it must not slip past the approval-authority gate by
        # carrying a channel prefix.
        if not isinstance(self.type, str):
            return False
        return self.type.startswith("approval.") or \
            self.type.startswith("workflow.approval.") or \
            self.type.startswith("push.approval.")

    def with_correlation(self, correlation_id: str) -> "Event":
        """Create a new event with same correlation chain."""
        new_event = Event(
            type=self.type,
            source=self.source,
            data=self.data,
            correlation_id=correlation_id,
            causation_id=self.correlation_id,
            scope=self.scope,
            priority=self.priority,
            metadata=dict(self.metadata) if isinstance(
                self.metadata, dict) else {},
            tags=set(self.tags) if isinstance(
                self.tags, (set, list, tuple)) else set(),
            company_id=self.company_id, space_id=self.space_id,
            agent_id=self.agent_id, task_id=self.task_id,
        )
        return new_event


@dataclass
class Subscription:
    """Event subscription with handler and filters."""
    id: str
    event_type: str
    handler: Callable[[Event], None]
    scope: EventScope = EventScope.L0
    filters: Dict[str, Any] = field(default_factory=dict)
    correlation_filter: Optional[str] = None
    created_at: datetime = field(default_factory=utc_now)
    active: bool = True
    # Space binding: set = tenant view, fail-closed. Unset = system-internal
    # subscriber (kernels/alerts/avatar), the pre-existing trusted plane.
    space_id: Optional[str] = None
    company_id: Optional[str] = None
    approval_authority: bool = False

    def __post_init__(self):
        # event_value sole authority: flags only true True; garbage
        # binding/filter deactivates instead of widening to the
        # trusted system plane (space_id=None semantics).
        from src.common.event_value import (
            attribution_id, event_label, only_true, subscription_scope,
            timestamp_or_none,
        )

        self.id = attribution_id(self.id) or str(uuid.uuid4())
        judged_type = event_label(self.event_type)
        self.event_type = judged_type or ""
        self.scope = EventScope(subscription_scope(self.scope))
        self.active = only_true(self.active)
        self.approval_authority = only_true(self.approval_authority)
        stamp = timestamp_or_none(self.created_at)
        self.created_at = stamp if stamp is not None else utc_now()
        if judged_type is None or not callable(self.handler):
            self.active = False
        if self.filters is None:
            self.filters = {}
        elif not isinstance(self.filters, dict):
            self.filters = {}
            self.active = False
        if self.correlation_filter is not None:
            judged = attribution_id(self.correlation_filter)
            if judged is None:
                self.active = False
            self.correlation_filter = judged
        for name in ("space_id", "company_id"):
            raw = getattr(self, name)
            if raw is not None:
                judged = attribution_id(raw)
                if judged is None:
                    self.active = False
                setattr(self, name, judged)

    def matches(self, event: Event) -> bool:
        """Check if event matches this subscription."""
        if self.active is not True:
            return False
        if not isinstance(event, Event):
            return False
        if self.event_type != "*" and self.event_type != event.type:
            return False
        if self.space_id is not None and event.space_id != self.space_id:
            return False
        if self.company_id is not None and event.company_id != self.company_id:
            return False
        if (self.space_id is not None and event.is_approval
                and self.approval_authority is not True):
            return False

        # Scope check: subscription scope must be >= event scope;
        # tampered garbage scope reads strictest on both sides.
        from src.common.event_value import scope_or_closed, subscription_scope
        scope_order = {s.value: i for i, s in enumerate(EventScope)}
        if scope_order[subscription_scope(self.scope)] < \
                scope_order[scope_or_closed(event.scope)]:
            return False

        # Correlation filter
        if self.correlation_filter and self.correlation_filter != event.correlation_id:
            return False

        # Custom filters
        if not isinstance(self.filters, dict) or \
                not isinstance(event.metadata, dict):
            return False
        for key, value in self.filters.items():
            if key not in event.metadata or event.metadata[key] != value:
                return False

        return True


class DeadLetterEntry:
    """Failed event for retry/analysis."""

    def __init__(
        self,
        event: Event,
        error: Exception,
        subscription_id: str,
        attempt: int = 1
    ):
        # deadletter-check: garbage event never rides the entry
        # (container secret repr); retry refuses a None event.
        self.event = event if isinstance(event, Event) else None
        self.error = error if isinstance(error, BaseException) \
            else RuntimeError("dead letter")
        from src.common.event_value import (
            attribution_id, dead_letter_attempt,
        )
        self.subscription_id = attribution_id(subscription_id) or ""
        self.attempt = dead_letter_attempt(attempt)
        self.timestamp = utc_now()
        self.resolved = False


class EventBus(Kernel):
    """Unified event bus with correlation ID tracking."""
    lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def __init__(self, max_history: int = 10000):
        self.stream_id = uuid.uuid4().hex[:8]
        self._seq = 0
        self._evicted_total = 0
        self._subscriptions: Dict[str, List[Subscription]] = defaultdict(list)
        self._event_history: List[Event] = []
        from src.common.event_value import max_history_or_default
        self._max_history = max_history_or_default(max_history)
        # 长跑实测 RSS +24.5MB/h：`_event_history` 有上限，但它旁边的
        # `_correlation_index` 没有——每条事件都按 correlation_id 再挂一份强引用，
        # 历史被裁掉后旧 Event（含 payload）仍被索引钉住，等于"只增不删"。
        # 这里让索引跟随历史窗口回收，并给死信一个上限（PAUSED 状态下每次发布
        # 都会记一条死信，不设限同样会单调上涨）。
        self._max_dead_letters = 1000
        self._dead_letters: List[DeadLetterEntry] = []
        self._lock = threading.RLock()
        self._correlation_index: Dict[str, List[Event]] = defaultdict(list)
        # Pinned latest-by-key slots (B22): snapshot channels (push
        # overview/team) need "latest per (type, owner)" replay that
        # survives history eviction. The slot lives on the bus -- the
        # single transport -- not in a second hub registry.
        self._pinned: Dict[str, Event] = {}

    def _judged_lock(self):
        # Tampered lock must not crash every bus operation.
        if type(getattr(self, "_lock", None)) is not type(threading.RLock()):
            self._lock = threading.RLock()
        return self._lock

    def _repair_state(self) -> None:
        """Judge tampered bus containers/counters (caller holds lock).

        Garbage entries are dropped, never crash publish/history/stats
        and never leave partial state; counters read bounded ints so
        container repr never rides stats/cursor.
        """
        from src.common.event_value import (
            MAX_PINNED, attribution_id, counter_or_zero, event_label,
            max_dead_letters_or_default, max_history_or_default, pin_key,
            timestamp_or_none,
        )
        if event_label(getattr(self, "stream_id", None), 256) is None:
            self.stream_id = uuid.uuid4().hex[:8]
        self._max_history = max_history_or_default(
            getattr(self, "_max_history", None))
        self._max_dead_letters = max_dead_letters_or_default(
            getattr(self, "_max_dead_letters", None))
        self._evicted_total = counter_or_zero(
            getattr(self, "_evicted_total", None))
        history = getattr(self, "_event_history", None)
        history = [e for e in history if isinstance(e, Event)] \
            if isinstance(history, list) else []
        self._event_history = history[-self._max_history:]
        seq = counter_or_zero(getattr(self, "_seq", None))
        for e in self._event_history:
            e.seq = counter_or_zero(e.seq)
            seq = max(seq, e.seq)
        self._seq = seq
        subs = getattr(self, "_subscriptions", None)
        judged_subs: Dict[str, List[Subscription]] = defaultdict(list)
        if isinstance(subs, dict):
            for key, rows in subs.items():
                label = event_label(key)
                if label is None or not isinstance(rows, list):
                    continue
                judged_subs[label].extend(
                    r for r in rows if isinstance(r, Subscription))
        self._subscriptions = judged_subs
        index = getattr(self, "_correlation_index", None)
        judged_index: Dict[str, List[Event]] = defaultdict(list)
        if isinstance(index, dict):
            for key, rows in index.items():
                label = attribution_id(key)
                if label is None or not isinstance(rows, list):
                    continue
                kept = [r for r in rows if isinstance(r, Event)]
                if kept:
                    judged_index[label] = kept
        self._correlation_index = judged_index
        dead = getattr(self, "_dead_letters", None)
        # deadletter-check: exact entries only (subclass property
        # hooks never run) and every field re-judged, so tampered
        # attempt/subscription/error/timestamp/resolved shapes
        # never ride get_dead_letters/stats or steer retry.
        from src.common.event_value import dead_letter_attempt
        judged_dead = []
        if isinstance(dead, list):
            for entry in dead:
                if type(entry) is not DeadLetterEntry:
                    continue
                if not isinstance(entry.event, Event):
                    entry.event = None
                if not isinstance(entry.error, BaseException):
                    entry.error = RuntimeError("dead letter")
                entry.subscription_id = \
                    attribution_id(entry.subscription_id) or ""
                entry.attempt = dead_letter_attempt(entry.attempt)
                entry.resolved = entry.resolved is True
                stamp = timestamp_or_none(entry.timestamp)
                entry.timestamp = stamp if stamp is not None else utc_now()
                judged_dead.append(entry)
        self._dead_letters = judged_dead[-self._max_dead_letters:]
        pinned = getattr(self, "_pinned", None)
        judged_pinned: Dict[str, Event] = {}
        if isinstance(pinned, dict):
            for key, value in pinned.items():
                judged_key = pin_key(key)
                if judged_key is not None and isinstance(value, Event):
                    judged_pinned[judged_key] = value
        while len(judged_pinned) > MAX_PINNED:
            judged_pinned.pop(next(iter(judged_pinned)))
        self._pinned = judged_pinned

    def _append_dead_letter(self, entry: DeadLetterEntry) -> None:
        """记录死信并保持有界（调用方已持有 ``self._lock``）。"""
        self._dead_letters.append(entry)
        overflow = len(self._dead_letters) - self._max_dead_letters
        if overflow > 0:
            del self._dead_letters[:overflow]

    @kernel_action("event.publish")
    def publish(self, event: Event) -> str:
        """Publish an event to all matching subscribers.

        Lifecycle gate: a PAUSED / STOPPED bus refuses the publish and records
        the event as a dead letter, so the refusal is visible in
        ``stats()["dead_letters_total"]`` instead of vanishing. It previously
        only flipped a flag and kept delivering to subscribers, so "paused" was
        a label rather than a behaviour.
        """
        # Entry judgement (event_value): garbage refused neutrally
        # before any seq/history state moves; tampered fields are
        # re-judged so container repr never rides attribution.
        if not isinstance(event, Event):
            raise ValueError("invalid event")
        event.__post_init__()
        if not event.type:
            raise ValueError("invalid event")
        with self._judged_lock():
            self._repair_state()
            if not is_servable(self):
                self._append_dead_letter(
                    DeadLetterEntry(
                        event,
                        KernelNotServableError(
                            f"event bus is {self.lifecycle.value}"
                        ),
                        "lifecycle-gate",
                    )
                )
                raise KernelNotServableError(
                    f"EventBus.publish refused: event bus is {self.lifecycle.value}"
                )

            self._seq += 1
            event.seq = self._seq
            event.stream_id = self.stream_id
            # Store in history
            self._event_history.append(event)
            if len(self._event_history) > self._max_history:
                evicted = self._event_history[: len(self._event_history) - self._max_history]
                self._evicted_total += len(evicted)
                self._event_history = self._event_history[-self._max_history:]
                # 同步从相关性索引里摘掉被淘汰的事件；否则索引会永远钉住旧
                # Event（payload 全在内存里），RSS 只增不降（长跑 +24.5MB/h）。
                for old in evicted:
                    bucket = self._correlation_index.get(old.correlation_id)
                    if not bucket:
                        continue
                    bucket[:] = [kept for kept in bucket if kept is not old]
                    if not bucket:
                        self._correlation_index.pop(old.correlation_id, None)

            # Index by correlation ID
            self._correlation_index[event.correlation_id].append(event)

            # Find matching subscriptions.
            #
            # ``self._subscriptions`` is a defaultdict(list), so
            # ``.get(event.type, [])`` returns the stored list *itself*.
            # Extending it in place (the old code) appended the wildcard
            # subscriptions to the type's own list on every publish: the list
            # grew without bound and each wildcard handler was invoked once per
            # accumulated copy. Build a fresh, id-de-duplicated list instead.
            subscriptions: List[Subscription] = []
            _seen_ids: set = set()
            for candidate in (
                *self._subscriptions.get(event.type, ()),
                *self._subscriptions.get("*", ()),
            ):
                if candidate.id not in _seen_ids:
                    _seen_ids.add(candidate.id)
                    subscriptions.append(candidate)

            for sub in subscriptions:
                if sub.matches(event):
                    try:
                        sub.handler(event)
                    except Exception as e:
                        # Dead letter handling
                        dl = DeadLetterEntry(event, e, sub.id)
                        self._append_dead_letter(dl)

            return event.correlation_id

    def publish_async(self, event: Event) -> str:
        """Publish event asynchronously (fire and forget)."""
        # In production, this would use a thread pool or async queue
        return self.publish(event)

    @kernel_action("event.subscribe")
    def subscribe(
        self,
        event_type: str,
        handler: Callable[[Event], None],
        scope: EventScope = EventScope.L0,
        filters: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        space_id: Optional[str] = None,
        company_id: Optional[str] = None,
        approval_authority: bool = False,
    ) -> str:
        """Subscribe to events. Returns subscription ID."""
        from src.common.event_value import attribution_id, event_label
        judged_type = event_label(event_type)
        if judged_type is None or not callable(handler):
            raise ValueError("invalid subscription")
        # Garbage binding/filter: never store a fake-success row that
        # can never deliver (prior contract: no crash, no widening).
        if filters is not None and not isinstance(filters, dict):
            return str(uuid.uuid4())
        for raw in (correlation_id, space_id, company_id):
            if raw is not None and attribution_id(raw) is None:
                return str(uuid.uuid4())
        sub = Subscription(
            id=str(uuid.uuid4()),
            event_type=judged_type,
            handler=handler,
            scope=scope,
            filters=filters or {},
            correlation_filter=correlation_id,
            space_id=space_id, company_id=company_id,
            approval_authority=approval_authority,
        )
        with self._judged_lock():
            self._repair_state()
            self._subscriptions[judged_type].append(sub)
        return sub.id

    @kernel_action("event.unsubscribe")
    def unsubscribe(self, subscription_id: str) -> bool:
        """Unsubscribe by ID."""
        from src.common.event_value import attribution_id
        subscription_id = attribution_id(subscription_id)
        if subscription_id is None:
            return False
        with self._judged_lock():
            self._repair_state()
            for event_type, subs in self._subscriptions.items():
                for i, sub in enumerate(subs):
                    if sub.id == subscription_id:
                        subs.pop(i)
                        return True
        return False

    def get_subscriptions(self, event_type: Optional[str] = None) -> List[Subscription]:
        """Get all subscriptions, optionally filtered by event type."""
        from src.common.event_value import event_label
        if event_type is not None:
            event_type = event_label(event_type)
            if event_type is None:
                return []
        with self._judged_lock():
            self._repair_state()
            if event_type:
                return list(self._subscriptions.get(event_type, []))
            result = []
            for subs in self._subscriptions.values():
                result.extend(subs)
            return result

    def get_event_history(
        self,
        correlation_id: Optional[str] = None,
        event_type: Optional[str] = None,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Event]:
        """Get event history with filters."""
        from src.common.event_value import (
            attribution_id, event_label, history_limit, timestamp_or_none,
        )
        limit = history_limit(limit)
        if limit == 0:
            return []
        if correlation_id is not None:
            correlation_id = attribution_id(correlation_id)
            if correlation_id is None:
                return []
        if event_type is not None:
            event_type = event_label(event_type)
            if event_type is None:
                return []
        if since is not None:
            since = timestamp_or_none(since)
            if since is None:
                return []
        with self._judged_lock():
            self._repair_state()
            if correlation_id:
                events = list(self._correlation_index.get(correlation_id, []))
            else:
                events = list(self._event_history)

            if event_type:
                events = [e for e in events if e.type == event_type]
            if since:
                events = [e for e in events
                          if timestamp_or_none(e.timestamp) is not None
                          and timestamp_or_none(e.timestamp) >= since]

            return events[-limit:]

    def get_correlation_chain(self, correlation_id: str) -> List[Event]:
        """Get full event chain for a correlation ID."""
        from src.common.event_value import attribution_id
        correlation_id = attribution_id(correlation_id)
        if correlation_id is None:
            return []
        with self._judged_lock():
            self._repair_state()
            return list(self._correlation_index.get(correlation_id, []))

    def replay_since(self, cursor) -> List[Event]:
        """Retained events after `cursor`; foreign/malformed = resync all."""
        with self._judged_lock():
            self._repair_state()
            seq = stream_cursor_seq(self.stream_id, cursor)
            if seq is None:
                return list(self._event_history)
            return [e for e in self._event_history if e.seq > seq]

    def pin_event(self, key: str, event: Event) -> bool:
        """Pin ``event`` as the latest for ``key`` (snapshot replay).

        Garbage key/event refused (False); pinned slots bounded,
        oldest evicted (event_value MAX_PINNED).
        """
        from src.common.event_value import MAX_PINNED, pin_key
        judged = pin_key(key)
        if judged is None or not isinstance(event, Event):
            return False
        with self._judged_lock():
            self._repair_state()
            self._pinned.pop(judged, None)
            self._pinned[judged] = event
            while len(self._pinned) > MAX_PINNED:
                self._pinned.pop(next(iter(self._pinned)))
        return True

    def pinned_events(self) -> List[Event]:
        """All pinned latest events, oldest pin first."""
        with self._judged_lock():
            self._repair_state()
            return list(self._pinned.values())

    def get_dead_letters(self, unresolved_only: bool = True) -> List[DeadLetterEntry]:
        """Get dead letter events."""
        with self._judged_lock():
            self._repair_state()
            # Only explicit False widens to resolved rows; garbage
            # flags ("false") keep the unresolved-only view.
            if unresolved_only is not False:
                return [dl for dl in self._dead_letters
                        if dl.resolved is not True]
            return list(self._dead_letters)

    @kernel_action("event.retry_dead_letter")
    def retry_dead_letter(self, index: int) -> bool:
        """Re-dispatch a dead-lettered handler, honestly reporting.

        deadletter-check residual fixes:
        - exact-int index only (evil int hooks never run);
        - an already-resolved entry is idempotent True and is
          NEVER re-dispatched (no duplicate side effects);
        - a handler dead letter retries ONLY its own subscription
          (re-publishing repeated every other handler's side
          effect); a gone/inactive/non-matching subscription is
          an honest False, never a broadcast;
        - a lifecycle-gate entry re-publishes only when servable;
          while paused it refuses without appending a duplicate
          dead letter or inflating attempts;
        - re-failure is detected by entry identity, not a list
          slice, so cap eviction cannot fabricate success.
        """
        from src.common.event_value import dead_letter_index
        with self._judged_lock():
            self._repair_state()
            judged = dead_letter_index(index, len(self._dead_letters))
            if judged is None:
                return False
            dl = self._dead_letters[judged]
            if dl.resolved is True:
                return True
            if not isinstance(dl.event, Event):
                return False
            dl.event.__post_init__()
            if not dl.event.type:
                return False
            if dl.subscription_id == "lifecycle-gate":
                if not is_servable(self):
                    return False
                dl.attempt = dl.attempt + 1 \
                    if dl.attempt < 1000000 else dl.attempt
                before_ids = {id(entry) for entry in self._dead_letters}
                try:
                    self.publish(dl.event)
                except Exception:
                    return False
                re_failed = any(
                    id(entry) not in before_ids
                    and entry.event is dl.event
                    for entry in self._dead_letters
                )
                if re_failed:
                    return False
                dl.resolved = True
                return True
            target = None
            for rows in self._subscriptions.values():
                for sub in rows:
                    if sub.id == dl.subscription_id:
                        target = sub
                        break
                if target is not None:
                    break
            if target is None or not target.matches(dl.event):
                return False
            dl.attempt = dl.attempt + 1 \
                if dl.attempt < 1000000 else dl.attempt
            try:
                target.handler(dl.event)
            except Exception as exc:
                self._append_dead_letter(
                    DeadLetterEntry(dl.event, exc, target.id))
                return False
            dl.resolved = True
            return True

    @kernel_action("event.clear_history")
    def clear_history(self) -> None:
        """Clear event history (use with caution)."""
        with self._judged_lock():
            self._repair_state()
            self._event_history.clear()
            self._correlation_index.clear()

    def stats(self) -> Dict[str, Any]:
        """Get bus statistics."""
        with self._judged_lock():
            self._repair_state()
            return {
                "total_subscriptions": sum(len(s) for s in self._subscriptions.values()),
                "subscription_types": len(self._subscriptions),
                "event_history_size": len(self._event_history),
                "dead_letters_total": len(self._dead_letters),
                "dead_letters_unresolved": len([dl for dl in self._dead_letters if dl.resolved is not True]),
                "correlation_chains": len(self._correlation_index),
                "stream_id": self.stream_id,
                "last_seq": self._seq,
                "evicted_total": self._evicted_total,
            }


# Global event bus instance
_global_bus: Optional[EventBus] = None
_global_lock = threading.Lock()


def get_event_bus() -> EventBus:
    """Get or create the global event bus."""
    global _global_bus
    if _global_bus is None:
        with _global_lock:
            if _global_bus is None:
                _global_bus = EventBus()
                _global_bus.initialize()  # 存在即 READY：构造完成即视为就绪
    return _global_bus


# Convenience functions
def publish_event(
    type: str,
    source: str,
    data: Any = None,
    correlation_id: Optional[str] = None,
    causation_id: Optional[str] = None,
    scope: EventScope = EventScope.L0,
    priority: EventPriority = EventPriority.NORMAL,
    metadata: Optional[Dict[str, Any]] = None,
    tags: Optional[Set[str]] = None,
    company_id: Optional[str] = None,
    space_id: Optional[str] = None,
    agent_id: Optional[str] = None,
    task_id: Optional[str] = None,
) -> str:
    """Publish an event with convenience parameters."""
    event = Event(
        type=type,
        source=source,
        data=data,
        correlation_id=correlation_id or str(uuid.uuid4()),
        causation_id=causation_id,
        scope=scope,
        priority=priority,
        metadata=metadata or {},
        tags=tags or set(),
        company_id=company_id, space_id=space_id,
        agent_id=agent_id, task_id=task_id,
    )
    return get_event_bus().publish(event)


def subscribe_event(
    event_type: str,
    handler: Callable[[Event], None],
    scope: EventScope = EventScope.L0,
    filters: Optional[Dict[str, Any]] = None,
    correlation_id: Optional[str] = None
) -> str:
    """Subscribe to events with convenience parameters."""
    return get_event_bus().subscribe(event_type, handler, scope, filters, correlation_id)


def get_event_chain(correlation_id: str) -> List[Event]:
    """Get full event chain for correlation ID."""
    return get_event_bus().get_correlation_chain(correlation_id)
