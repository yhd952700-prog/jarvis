"""realtime — 十源 packages 层 facade.

实时事件总线唯一权威 src.kernels.event（OpenMausBot 移植）。旧
collaboration.MessageBus 第二总线已于 2026-12-19 后端融合第六批 B
删除，本 facade 改指唯一权威，不再双写。
"""

from src.kernels.event import (
    Event,
    EventBus,
    EventScope,
    get_event_bus,
    publish_event,
    subscribe_event,
)

__all__ = [
    "Event",
    "EventBus",
    "EventScope",
    "get_event_bus",
    "publish_event",
    "subscribe_event",
]
