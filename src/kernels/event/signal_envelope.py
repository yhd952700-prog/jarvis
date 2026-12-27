"""Cross-process signal envelope — Rakazo no-poll semantics, JARVIS bus.

Adapted from Rakazo (Apache-2.0) packages/adapters notifications/
realtime.ts: single channel, topic envelope, 7900-byte payload cap,
exponential reconnect backoff with jitter. JARVIS keeps its sole
in-process EventBus (no Postgres LISTEN, no second bus): sidecar /
child processes hand an envelope dict to ``ingest_signal`` and the
event lands on the kernel bus with Space attribution host-checked.
"""
from __future__ import annotations

import json
import math
import re
import random
from typing import Any, Dict, Optional

from src.kernels.event import Event, EventPriority

MAX_PAYLOAD_BYTES = 7900
_TOPIC_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
_PRIORITIES = {p.value: p for p in EventPriority}


class SignalRejected(ValueError):
    """Envelope refused fail-closed; reason is a stable code."""


def reconnect_backoff_ms(attempt: int, *, base_ms: int = 500,
                         cap_ms: int = 30000, jitter: float = None) -> int:
    """Exponential backoff with full jitter (Rakazo reconnect shape)."""
    if isinstance(attempt, bool) or not isinstance(attempt, int) \
            or attempt < 0:
        raise SignalRejected("bad_attempt")
    for _value in (base_ms, cap_ms):
        if isinstance(_value, bool) \
                or not isinstance(_value, (int, float)) \
                or not math.isfinite(_value) or _value < 0:
            raise SignalRejected("bad_backoff")
    if jitter is not None and (isinstance(jitter, bool)
                               or not isinstance(jitter, (int, float))
                               or not math.isfinite(jitter)):
        raise SignalRejected("bad_jitter")
    ceiling = min(cap_ms, base_ms * (2 ** min(attempt, 16)))
    frac = random.random() if jitter is None else min(1.0, max(0.0, jitter))
    return int(ceiling * frac)


def validate_envelope(raw: Any) -> Dict[str, Any]:
    from src.common.event_value import attribution_id, event_label

    if not isinstance(raw, dict):
        raise SignalRejected("not_object")
    topic = event_label(raw.get("topic"), 256)
    if topic is None or not _TOPIC_RE.match(topic):
        raise SignalRejected("bad_topic")
    if topic.startswith(("approval.", "workflow.approval.", "push.approval.")):
        # Approval events are minted server-side only; a child process
        # must never inject one past the approval-authority gate.
        raise SignalRejected("approval_topic_forbidden")
    payload = raw.get("payload", {})
    if not isinstance(payload, dict) or not all(
            isinstance(k, str) for k in payload):
        raise SignalRejected("payload_not_object")
    try:
        encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False,
                             separators=(",", ":")).encode("utf-8")
    except (TypeError, ValueError):
        raise SignalRejected("payload_not_json")
    if len(encoded) > MAX_PAYLOAD_BYTES:
        raise SignalRejected("payload_too_large")
    source = event_label(raw.get("source"), 256)
    if source is None:
        raise SignalRejected("bad_source")
    priority = raw.get("priority", "normal")
    if not isinstance(priority, str) or priority not in _PRIORITIES:
        raise SignalRejected("bad_priority")
    correlation_id = raw.get("correlation_id")
    if correlation_id is not None:
        correlation_id = attribution_id(correlation_id)
        if correlation_id is None:
            raise SignalRejected("bad_correlation")
    return {"topic": topic, "payload": payload, "source": source,
            "priority": priority,
            "correlation_id": correlation_id}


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
