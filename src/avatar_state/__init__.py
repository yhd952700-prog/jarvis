"""吉祥物 11 状态事件核心引擎（E 线）。规格见 jarvis-e-avatar-spec/SPEC.md §3。"""

from .engine import (
    EVENT_STATE_MAP,
    LOCKED_STATES,
    PRIORITY_ORDER,
    STATE_LABELS_ZH,
    STATE_PRIORITY,
    UNLOCK_EVENTS,
    ApplyReason,
    ApplyResult,
    AvatarState,
    AvatarStateEngine,
    Event,
    Snapshot,
)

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
