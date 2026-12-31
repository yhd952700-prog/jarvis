"""Interrupt judgement sole authority (interrupt-check 2026-12-27).

Cancel mode / cancelled flag delegate to failover_value; this module
adds closer/reason judgement for turn interruption surfaces.
"""
from typing import Any

from src.common.failover_value import cancel_mode, is_cancelled

MAX_CLOSERS = 64
MAX_REASON = 500


def is_interrupted(token: Any) -> bool:
    return is_cancelled(token)


def interrupt_mode(value: Any) -> str:
    return cancel_mode(value)


def closer_or_none(value: Any):
    return value if callable(value) else None


def interrupt_reason(value: Any, default: str = "") -> str:
    if isinstance(value, str):
        text = " ".join(value.split())[:MAX_REASON].strip()
        if text:
            return text
    return default if isinstance(default, str) else ""


# CopilotKit audit (20261229, MIT, design learned, no code taken):
# human-in-the-loop interrupts pause the agent for a human
# confirm/edit/reject before a consequential step.  The resume
# must answer the SAME interrupt the human saw, and a timeout
# must never read as approval for a consequential step -- only
# an explicit human decision resumes.  Rejection always aborts.
_INTERRUPT_DECISIONS = ("approve", "edit", "reject")
MAX_INTERRUPT_ID = 128


def judged_interrupt_resume(decision, *, interrupt_id, resume_id,
                            consequential, timed_out):
    if type(decision) is not str or decision not in _INTERRUPT_DECISIONS:
        return None
    if type(consequential) is not bool or type(timed_out) is not bool:
        return None
    for value in (interrupt_id, resume_id):
        if type(value) is not str or not value.strip() \
                or len(value) > MAX_INTERRUPT_ID:
            return None
    if interrupt_id != resume_id:
        return "refuse_id_mismatch"
    if decision == "reject":
        return "abort_rejected"
    if timed_out and consequential:
        return "refuse_timeout_auto_approve"
    return "resume_approved" if decision == "approve" else "resume_edited"


def interrupt_may_resume(decision, **kwargs) -> bool:
    return judged_interrupt_resume(decision, **kwargs) in (
        "resume_approved", "resume_edited")
