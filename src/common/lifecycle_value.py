"""Agent lifecycle shape judgement sole authority (lifecycle-check 20261226).

Agent lifecycle surfaces read mutated or caller shapes: a stored
``"paused"`` string must close the same execute gate the enum closes,
garbage status must never execute, and checkpoint metadata must not
ride sensitive keys.  checkpoint->stop->recover is the established
offline-restore path and stays; STOPPED only refuses execute/resume.  Generic cleaning delegates to memory_value /
count_value / money_amount; this module only judges lifecycle shapes.
"""
from __future__ import annotations

import copy
from typing import Any, Optional

from .count_value import nonneg_int
from .memory_value import clean_context
from .money_amount import finite_nonnegative

#: Agent status values (mirrors AgentStatus; plain strings so this
#: module never imports the ai layer).
AGENT_STATUS_VALUES = (
    "idle", "busy", "running", "paused",
    "stopped", "completed", "failed", "recovering",
)

#: Statuses from which execute() may run.  PAUSED is suspended,
#: STOPPED is terminal, RUNNING/RECOVERING are mid-flight, garbage
#: fails closed.
EXECUTABLE_VALUES = ("idle", "busy", "completed", "failed")


def agent_status_value(value: Any) -> Optional[str]:
    """Judged status value, ``None`` absent, ``""`` garbage.

    Enum members judged by identity in the caller first; strings
    normalize strip/lower so ``" PAUSED "`` is paused.
    """
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip().lower()
        return text if text in AGENT_STATUS_VALUES else ""
    try:
        inner = getattr(value, "value", None)
    except Exception:
        return ""
    if isinstance(inner, str):
        text = inner.strip().lower()
        return text if text in AGENT_STATUS_VALUES else ""
    return ""


def clean_metadata(value: Any) -> dict:
    """Deep-copied metadata with sensitive keys stripped; non-dict {}."""
    if not isinstance(value, dict):
        return {}
    return copy.deepcopy(clean_context(value))


def checkpoint_snapshot(status_value: Any, current_task: Any,
                        completed: Any, failed: Any,
                        latency_ms: Any, metadata: Any) -> dict:
    """Judged checkpoint snapshot; counts/latency finite, task text
    or None, metadata cleaned and deep-copied (no aliasing)."""
    task = current_task if isinstance(current_task, str) \
        and current_task.strip() else None
    return {
        "status": agent_status_value(status_value) or "idle",
        "current_task": task,
        "completed_tasks": nonneg_int(completed),
        "failed_tasks": nonneg_int(failed),
        "total_latency_ms": finite_nonnegative(latency_ms) or 0.0,
        "metadata": clean_metadata(metadata),
    }


def employment_status_value(value: Any) -> str:
    """Judged employment status: ``active``/``disabled``/``""`` garbage.

    Mutated ``" disabled "`` is disabled; garbage reads ``""`` so
    callers fail closed (not active), never idle/active by default
    (lifecycle-check-b 20261227).
    """
    if isinstance(value, str):
        text = value.strip().lower()
        return text if text in ("active", "disabled") else ""
    return ""


def text_or_empty(value: Any) -> str:
    """Real text or empty; containers never repr into prompts."""
    return value if isinstance(value, str) else ""


def outcome_value(value: Any) -> str:
    """Judged last-activity outcome from a possibly mutated record."""
    if isinstance(value, dict):
        outcome = value.get("outcome")
        if isinstance(outcome, str):
            return outcome.strip().lower()
    return ""


def clean_provider_kwargs(kwargs: Any) -> dict:
    """Provider kwargs with sensitive/reserved keys stripped."""
    if not isinstance(kwargs, dict):
        return {}
    return clean_context(kwargs)


# --- kernels lifecycle dual adapter + verdict refill (lifecycle-check-c) ---

def judged_kernels_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_kernels_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_kernels_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def kernels_error_parts(error) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "kernels lifecycle core refused"
    return parts


def kernels_verdict_or_none(phase, action, facts, verdict):
    """Only the TS kernels-lifecycle core's real verdict shape.

    Exact keys/values consistent with the probed facts and
    action; tampered verdicts (non-mapping, container/unknown
    outcome, garbage status/error, reason_code wrapping or
    disagreeing with the action, container done_key) read
    None and the caller fails closed neutral.
    """
    if type(verdict) is not dict or action not in ("pause", "resume"):
        return None
    facts = facts if type(facts) is dict else {}
    expected = None
    if phase == "entry" and type(facts.get("entry_present")) is bool:
        expected = {"outcome": "probe_reason"} \
            if facts["entry_present"] else {
                "outcome": "unknown_kernel", "status_code": 404,
                "error": "unknown_kernel"}
    elif phase == "reason" and type(facts.get("reason_present")) is bool:
        expected = {
            "outcome": "factory_only", "status_code": 409,
            "error": "factory_only_no_canonical_instance"} \
            if facts["reason_present"] else {"outcome": "probe_instance"}
    elif phase == "instance" \
            and type(facts.get("instance_present")) is bool:
        expected = {"outcome": "proceed", "action": action} \
            if facts["instance_present"] else {
                "outcome": "no_instance", "status_code": 409,
                "error": "no_instance_present",
                "reason_code": 0 if action == "pause" else 1}
    elif phase == "outcome" and facts.get("kind") == "illegal":
        expected = {"outcome": "illegal_state_transition",
                    "status_code": 409,
                    "error": "illegal_state_transition"}
    elif phase == "outcome" and facts.get("kind") == "success":
        expected = {"outcome": "done",
                    "done_key": "paused" if action == "pause"
                    else "resumed"}
    if expected is None or verdict != expected \
            or any(type(v) is bool for v in verdict.values()):
        return None
    return dict(verdict)
