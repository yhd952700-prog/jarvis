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
