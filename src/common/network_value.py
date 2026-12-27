"""Network bus shape judgement — sole authority (network-check).

Tampered bus internals (routes/adapters/history/handlers) must fail
closed: garbage rows are skipped, never crash routing/stats/history,
and bare strings are never iterated character by character.
"""
from __future__ import annotations

MAX_HISTORY = 10_000
MAX_PAYLOAD = 1_048_576


def judged_limit(value, cap=MAX_HISTORY):
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, min(value, cap))


def judged_max_history(value):
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 1 <= value <= MAX_HISTORY:
        return MAX_HISTORY
    return value


def judged_history_path(value):
    if not isinstance(value, str) or not value or len(value) > 4096 \
            or "\x00" in value:
        return None
    return value


def clean_errors(value):
    if not isinstance(value, list):
        return []
    return [e[:200] for e in value[-100:] if isinstance(e, str)]


def _valid_route(route, route_cls, protocol_cls):
    return isinstance(route, route_cls) \
        and isinstance(route.id, str) and bool(route.id) \
        and isinstance(route.pattern, str) and bool(route.pattern) \
        and isinstance(route.adapter, str) and bool(route.adapter) \
        and isinstance(route.protocol, protocol_cls) \
        and isinstance(route.priority, int) \
        and not isinstance(route.priority, bool) \
        and isinstance(route.scope, str) \
        and route.scope in {f"L{i}" for i in range(8)}


def clean_routes(value, route_cls, protocol_cls):
    if not isinstance(value, list):
        return []
    return [r for r in value if _valid_route(r, route_cls, protocol_cls)]


def clean_adapters(value, protocol_cls):
    if not isinstance(value, dict):
        return {}
    return {k: v for k, v in value.items()
            if isinstance(k, protocol_cls)
            and callable(getattr(v, "send", None))}


def _valid_message(msg, message_cls, protocol_cls, status_cls):
    return isinstance(msg, message_cls) \
        and isinstance(msg.protocol, protocol_cls) \
        and isinstance(msg.status, status_cls) \
        and isinstance(msg.source, str) \
        and isinstance(msg.destination, str) \
        and isinstance(msg.correlation_id, str)


def clean_history(value, message_cls, protocol_cls, status_cls):
    if not isinstance(value, list):
        return []
    return [m for m in value
            if _valid_message(m, message_cls, protocol_cls, status_cls)]


def clean_handlers(value):
    if not isinstance(value, dict):
        return {}
    return {k: v for k, v in value.items()
            if isinstance(k, str) and k and callable(v)}


def judged_filter(value):
    """History filter: None means unfiltered, garbage matches nothing."""
    if value is None:
        return None
    if isinstance(value, str) and value:
        return value
    return ""
