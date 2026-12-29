"""Cross-process signal envelope — Rakazo no-poll semantics, JARVIS bus.

Adapted from Rakazo (Apache-2.0) packages/adapters notifications/
realtime.ts: single channel, topic envelope, 7900-byte payload cap,
exponential reconnect backoff with jitter. JARVIS keeps its sole
in-process EventBus (no Postgres LISTEN, no second bus): sidecar /
child processes hand an envelope dict to ``ingest_signal`` and the
event lands on the kernel bus with Space attribution host-checked.

Shape judgement is the event_value sole authority
(``judged_signal_envelope``, envelope-check-b); backoff judgement
is the backoff_value sole authority.  This module only adapts
reasons to ``SignalRejected`` and publishes.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from src.common.event_value import MAX_SIGNAL_PAYLOAD_BYTES
from src.kernels.event import Event, EventPriority

MAX_PAYLOAD_BYTES = MAX_SIGNAL_PAYLOAD_BYTES
_PRIORITIES = {p.value: p for p in EventPriority}


class SignalRejected(ValueError):
    """Envelope refused fail-closed; reason is a stable code."""


def reconnect_backoff_ms(attempt: int, *, base_ms: int = 500,
                         cap_ms: int = 30000, jitter: float = None) -> int:
    """Exponential backoff with full jitter (Rakazo reconnect shape)."""
    from src.common.backoff_value import judged_reconnect_backoff_ms

    value, reason = judged_reconnect_backoff_ms(
        attempt, base_ms=base_ms, cap_ms=cap_ms, jitter=jitter)
    if reason is not None:
        raise SignalRejected(reason)
    return value


def validate_envelope(raw: Any) -> Dict[str, Any]:
    from src.common.event_value import judged_signal_envelope

    env, reason = judged_signal_envelope(raw)
    if reason is not None:
        raise SignalRejected(reason)
    return env


def ingest_signal(bus, raw: Any, *, expected_space_id: Optional[str] = None) -> str:
    """Validate a cross-process envelope and publish on the kernel bus.

    Space attribution: when the host knows the child's Space, the
    envelope payload's space_id must match it (host value wins,
    child value never trusted to widen scope).
    """
    from src.common.event_value import attribution_id

    if not callable(getattr(bus, "publish", None)):
        raise SignalRejected("bad_bus")
    env = validate_envelope(raw)
    payload = dict(env["payload"])
    host_space = None
    if expected_space_id is not None:
        expected_space_id = attribution_id(expected_space_id)
        if expected_space_id is None:
            raise SignalRejected("bad_space")
        claimed = payload.get("space_id")
        if claimed is not None and attribution_id(claimed) != expected_space_id:
            raise SignalRejected("space_mismatch")
        payload["space_id"] = expected_space_id
        host_space = expected_space_id
    for _key in ("company_id", "agent_id", "task_id"):
        payload.pop(_key, None)
    if host_space is None:
        payload.pop("space_id", None)
    event = Event(type=env["topic"], source=env["source"], data=payload,
                  priority=_PRIORITIES[env["priority"]])
    # Attribution is host-minted only: claimed agent/company/task
    # (or unhosted space) keys are stripped before construction so
    # publish re-judgement cannot lift them into identity fields.
    event.space_id = host_space
    event.company_id = None
    event.agent_id = None
    event.task_id = None
    if env["correlation_id"]:
        event.correlation_id = env["correlation_id"]
        event.causation_id = event.correlation_id
    return bus.publish(event)
