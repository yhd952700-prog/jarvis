"""Models & errors for desktop_control. Record-hook event contract (frozen for TEACH line):
event = {kind: mouse_click|mouse_move|key_press|key_text|scroll|browser_navigate|
         browser_click|browser_type|wait, params: {...}, ts: float}  -- field names MUST NOT change.
"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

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
        super().__init__(f"blocked: {reason} {detail}".strip())
        self.reason = reason
        self.detail = detail


@dataclass
class ActionResult:
    kind: str
    ok: bool
    verified: bool = False
    detail: Dict[str, Any] = field(default_factory=dict)
    ts: float = field(default_factory=time.time)


@dataclass
class AuditEntry:
    kind: str
    params: Dict[str, Any]
    ok: bool
    verified: bool
    error: Optional[str] = None
    actor: str = ""
    ts: float = field(default_factory=time.time)


def make_record_event(kind: str, params: Dict[str, Any]) -> Dict[str, Any]:
    assert kind in RECORD_KINDS, kind
    return {"kind": kind, "params": dict(params), "ts": time.time()}
