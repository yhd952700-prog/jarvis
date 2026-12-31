"""Models & errors for desktop_control. Record-hook event contract (frozen for TEACH line):
event = {kind: mouse_click|mouse_move|key_press|key_text|scroll|browser_navigate|
         browser_click|browser_type|wait, params: {...}, ts: float}  -- field names MUST NOT change.
"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from src.common.action_value import (
    action_label_or_none, detail_or_none, error_reason, error_text,
    finite_time_or_none,
    optional_text_or_none, params_or_none, strict_flag_or_none,
)

RECORD_KINDS = frozenset({"mouse_click", "mouse_move", "key_press", "key_text", "scroll",
                          "browser_navigate", "browser_click", "browser_type", "wait"})


class DesktopControlError(RuntimeError):
    pass


class LockBusyError(DesktopControlError):
    """Another task holds the shared desktop."""


class DesktopPausedError(DesktopControlError):
    """Paused; never auto-resumes, explicit resume() required."""


class VerificationFailedError(DesktopControlError):
    """Post-step read-back did not match expectation."""


class BlockedError(DesktopControlError):
    """Captcha / login wall / forbidden target: stop and report to owner. No bypass is implemented."""

    def __init__(self, reason: str, detail: str = ""):
        self.reason = error_reason(reason)
        self.detail = error_text(detail, "")
        super().__init__(
            f"blocked: {self.reason} {self.detail}".strip())


@dataclass
class DesktopActionResult:
    kind: str
    ok: bool
    verified: bool = False
    detail: Dict[str, Any] = field(default_factory=dict)
    ts: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        # Only true True is ok/verified (action-check): "false"
        # must never bool()-read as a successful desktop action.
        kind = action_label_or_none(self.kind)
        ok = strict_flag_or_none(self.ok)
        verified = strict_flag_or_none(self.verified)
        detail = detail_or_none(self.detail)
        ts = finite_time_or_none(self.ts)
        if not kind or ok is None or verified is None \
                or detail is None or ts is None:
            raise ValueError("invalid_desktop_action_result_shape")
        self.kind, self.ok, self.verified = kind, ok, verified
        self.detail, self.ts = detail, ts


@dataclass
class DesktopAuditEntry:
    kind: str
    params: Dict[str, Any]
    ok: bool
    verified: bool
    error: Optional[str] = None
    actor: str = ""
    ts: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        kind = action_label_or_none(self.kind)
        params = params_or_none(self.params)
        ok = strict_flag_or_none(self.ok)
        verified = strict_flag_or_none(self.verified)
        error = optional_text_or_none(self.error)
        actor = action_label_or_none(self.actor, 512)
        ts = finite_time_or_none(self.ts)
        if not kind or params is None or ok is None \
                or verified is None or actor is None or ts is None \
                or (self.error is not None and error is None):
            raise ValueError("invalid_desktop_audit_entry_shape")
        self.kind, self.params = kind, params
        self.ok, self.verified = ok, verified
        self.error, self.actor, self.ts = error, actor, ts


def make_record_event(kind: str, params: Dict[str, Any]) -> Dict[str, Any]:
    # Judged params, deep-copied: a list-of-pairs must not become
    # params and later mutation must not rewrite the recording.
    judged = params_or_none(params)
    if type(kind) is not str or kind not in RECORD_KINDS or judged is None:
        raise ValueError("invalid_record_event_shape")
    return {"kind": kind, "params": judged, "ts": time.time()}
