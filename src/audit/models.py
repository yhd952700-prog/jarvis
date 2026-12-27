"""
Audit Event Models for Jarvis AI OS

Defines the data model for audit events with:
- Event type enumeration
- Standardized event structure
- Provenance tracking
- Severity classification
"""

import time
import uuid
from typing import Dict, Any, Optional

from src.common.audit_value import (
    MAX_ID,
    details_copy_or_none,
    event_kwargs_or_none,
    message_or_none,
    optional_token_or_none,
    token_or_none,
    vocab_or_none,
)
from src.common.retention_value import epoch_or_none

_SEVERITIES = ("low", "medium", "high", "critical")
_STATUSES = ("success", "failure", "blocked")


class EventType:
    """Enumeration of event types."""
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    MODEL_INVOKE = "model_invoke"
    PLUGIN_EXECUTE = "plugin_execute"
    SYSTEM_ACTION = "system_action"
    DATA_ACCESS = "data_access"
    SECURITY_VIOLATION = "security_violation"
    USER_SESSION = "user_session"
    CONFIG_CHANGE = "config_change"
    ERROR = "error"


class EventStatus:
    """Event status values."""
    SUCCESS = "success"
    FAILURE = "failure"
    BLOCKED = "blocked"


class Severity:
    """Severity levels for audit events."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AuditLogEvent:
    """Standard audit event data model."""

    def __init__(self, event_id: str, event_type: str, timestamp: float,
                 source: str, user_id: Optional[str] = None,
                 session_id: Optional[str] = None, severity: str = "medium",
                 status: str = "success", message: str = "",
                 details: Optional[Dict[str, Any]] = None,
                 request_id: Optional[str] = None,
                 trace_id: Optional[str] = None,
                 extra: Optional[Dict[str, Any]] = None):
        # Shape judgement (audit-check-b): garbage identities,
        # timestamps, vocabularies or details are refused, never
        # stored/repr-ified.  Previously a list event_id crashed
        # the store unhashable and NaN/str timestamps rode along.
        judged_id = token_or_none(event_id, MAX_ID)
        judged_type = token_or_none(event_type)
        judged_ts = epoch_or_none(timestamp)
        judged_source = token_or_none(source)
        judged_severity = vocab_or_none(severity, _SEVERITIES)
        judged_status = vocab_or_none(status, _STATUSES)
        judged_message = message_or_none(message)
        judged_details = details_copy_or_none(details)
        judged_extra = details_copy_or_none(extra)
        optionals = {}
        ok = True
        for name, value in (("user_id", user_id),
                            ("session_id", session_id),
                            ("request_id", request_id),
                            ("trace_id", trace_id)):
            good, judged = optional_token_or_none(value, MAX_ID)
            ok = ok and good
            optionals[name] = judged
        if judged_id is None or judged_type is None or judged_ts is None \
                or judged_source is None or judged_severity is None \
                or judged_status is None or judged_message is None \
                or judged_details is None or judged_extra is None or not ok:
            raise ValueError("audit event shape invalid")
        self.event_id = judged_id
        self.event_type = judged_type
        self.timestamp = judged_ts
        self.source = judged_source
        self.user_id = optionals["user_id"]
        self.session_id = optionals["session_id"]
        self.severity = judged_severity
        self.status = judged_status
        self.message = judged_message
        self.details = judged_details
        self.request_id = optionals["request_id"]
        self.trace_id = optionals["trace_id"]
        self.extra = judged_extra

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary; mutated garbage never rides."""
        judged = AuditLogEvent(
            event_id=self.event_id, event_type=self.event_type,
            timestamp=self.timestamp, source=self.source,
            user_id=self.user_id, session_id=self.session_id,
            severity=self.severity, status=self.status,
            message=self.message, details=self.details,
            request_id=self.request_id, trace_id=self.trace_id,
            extra=self.extra)
        return {
            "event_id": judged.event_id,
            "event_type": judged.event_type,
            "timestamp": judged.timestamp,
            "source": judged.source,
            "user_id": judged.user_id,
            "session_id": judged.session_id,
            "severity": judged.severity,
            "status": judged.status,
            "message": judged.message,
            "details": judged.details,
            "request_id": judged.request_id,
            "trace_id": judged.trace_id,
            "extra": judged.extra,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditLogEvent":
        """Create from dictionary; garbage shapes raise ValueError."""
        known = {"event_id", "event_type", "timestamp", "source",
                 "user_id", "session_id", "severity", "status",
                 "message", "details", "request_id", "trace_id",
                 "extra"}
        if not isinstance(data, dict) or set(data) - known or \
                not {"event_id", "event_type", "timestamp",
                     "source"} <= set(data):
            # Never invent identity/time for a tampered row.
            raise ValueError("audit event shape invalid")
        return cls(
            event_id=data.get("event_id"),
            event_type=data.get("event_type", ""),
            timestamp=data.get("timestamp"),
            source=data.get("source", ""),
            user_id=data.get("user_id"),
            session_id=data.get("session_id"),
            severity=data.get("severity", "medium"),
            status=data.get("status", "success"),
            message=data.get("message", ""),
            details=data.get("details"),
            request_id=data.get("request_id"),
            trace_id=data.get("trace_id"),
            extra=data.get("extra", {}),
        )


# Convenience functions
def auth_event(
    event_type: str, user_id: str, success: bool, source: str = "auth_module", **kwargs
) -> AuditLogEvent:
    """Create an authentication/authorization event."""
    kwargs = event_kwargs_or_none(kwargs, (
        "message", "details", "request_id", "trace_id",
        "session_id", "extra"))
    if kwargs is None:
        raise ValueError("audit event shape invalid: unknown kwarg")
    if not isinstance(success, bool):
        # success="false" previously read as a successful
        # low-severity event.
        raise ValueError("audit event shape invalid: success must be bool")
    return AuditLogEvent(
        event_id=str(uuid.uuid4()),
        event_type=event_type,
        timestamp=time.time(),
        source=source,
        user_id=user_id,
        severity=Severity.HIGH if not success else Severity.LOW,
        status=EventStatus.SUCCESS if success else EventStatus.FAILURE,
        message=kwargs.get("message", ""),
        details=kwargs.get("details", {}),
        request_id=kwargs.get("request_id"),
        trace_id=kwargs.get("trace_id"),
        session_id=kwargs.get("session_id"),
        extra=kwargs.get("extra", {}),
    )


def system_event(event_type: str, source: str, severity: str = "medium",
                 status: str = "success", **kwargs) -> AuditLogEvent:
    """Create a system-level event."""
    kwargs = event_kwargs_or_none(kwargs, (
        "message", "details", "request_id", "trace_id",
        "user_id", "session_id", "extra"))
    if kwargs is None:
        raise ValueError("audit event shape invalid: unknown kwarg")
    return AuditLogEvent(
        event_id=str(uuid.uuid4()),
        event_type=event_type,
        timestamp=time.time(),
        source=source,
        severity=severity,
        status=status,
        message=kwargs.get("message", ""),
        details=kwargs.get("details", {}),
        request_id=kwargs.get("request_id"),
        trace_id=kwargs.get("trace_id"),
        user_id=kwargs.get("user_id"),
        session_id=kwargs.get("session_id"),
        extra=kwargs.get("extra", {}),
    )


def security_violation_event(event_type: str, user_id: str, detail: str,
                             **kwargs) -> AuditLogEvent:
    """Create a security violation event."""
    kwargs = event_kwargs_or_none(kwargs, (
        "source", "details", "request_id", "trace_id",
        "session_id", "extra"))
    if kwargs is None:
        raise ValueError("audit event shape invalid: unknown kwarg")
    return AuditLogEvent(
        event_id=str(uuid.uuid4()),
        event_type=event_type,
        timestamp=time.time(),
        source=kwargs.get("source", "auth_module"),
        user_id=user_id,
        severity=Severity.CRITICAL,
        status=EventStatus.FAILURE,
        message=detail,
        details=kwargs.get("details", {}),
        request_id=kwargs.get("request_id"),
        trace_id=kwargs.get("trace_id"),
        session_id=kwargs.get("session_id"),
        extra=kwargs.get("extra", {}),
    )
