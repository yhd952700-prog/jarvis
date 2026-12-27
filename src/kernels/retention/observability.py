"""HD-06 — observability hooks for retention actions.

Retention actions are observable but observability must never break control flow.
The default sink routes structured events to the Audit Kernel (reusing existing
event types, so ``src/kernels/audit/__init__.py`` is not modified), wrapped so a
backend failure degrades to "evidence=missing" rather than crashing the
retention operation. Tests inject a fake sink to avoid touching the audit DB.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict

from src.common.retention_value import count_or_none, text_or_none

#: event-name -> details. Sinks are callables with this signature.
RetentionEventSink = Callable[[str, Dict[str, Any]], None]


@dataclass
class RetentionMetrics:
    """Cumulative counters for retention operations (observability only)."""

    evaluations: int = 0
    keeps: int = 0
    archives: int = 0
    deletes_derivative: int = 0
    blocked_by_hold: int = 0
    immutable_protected: int = 0  # attempts to delete an original that were blocked
    errors: int = 0

    def snapshot(self) -> Dict[str, int]:
        # Read-face cleaning: a mutated/garbage counter reads 0,
        # never rides into a summary as a negative/NaN count.
        return {
            name: count_or_none(getattr(self, name)) or 0
            for name in (
                "evaluations", "keeps", "archives", "deletes_derivative",
                "blocked_by_hold", "immutable_protected", "errors")
        }


def default_event_sink(event: str, details: Dict[str, Any]) -> None:
    """Route a retention event to the Audit Kernel (fail-soft)."""
    try:
        from src.kernels.audit import (
            AuditEventType,
            AuditScope,
            log_event,
        )

        if not isinstance(details, dict):
            return
        outcome = text_or_none(details.get("outcome", "ok"), 128) or "ok"
        principal = text_or_none(
            details.get("principal", "retention-manager"), 256) \
            or "retention-manager"
        safe = {
            key: value for key, value in details.items()
            if isinstance(key, str)
            and isinstance(value, (str, int, float, bool, type(None)))
        }
        log_event(
            AuditEventType.STATE_CHANGE,
            principal,
            AuditScope.L5,
            outcome,
            {**safe, "retention_event": text_or_none(event, 128) or ""},
        )
    except Exception:
        # Observability must not fail the retention control path. The audit
        # kernel itself records write failures via its own counter.
        pass
