"""Broker shape judgement (broker check 2026-12-26).

Single authority for what a broker may trust from its injected
collaborators (policy / approvals / executor) and for the
local-proof broker wait.  Generic shape judgement delegates to
``shell_value`` (tokens/reasons/sandbox) and ``duration_value``
(wait timeout); this module owns only the broker verdict shapes.

Before this, ``approvals.consume()`` returning the string
``"false"`` read truthy and executed a deferred host command, a
list granted id crashed ``submit``, a garbage policy decision
crashed ``submit``, a policy could swap in a different request so
audit showed another command than the one executed, executor
``exit_code`` containers rode into the audit sink, and the
local-proof ``wait_until_ready(inf)`` hung forever while a string
timeout crashed.  Garbage reads fail-closed: no grant, no allow,
no fabricated exit code, no unbounded wait.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from .shell_value import (
    optional_token_or_none, reason_or_none, sandbox_fields_or_none,
    token_or_none)

_SENSITIVE_RESULT_KEYS = frozenset({
    "approval_id", "token", "access_token", "secret", "password",
})


def granted_id_or_none(value: Any) -> Optional[str]:
    """A granted approval id is one bounded token, never a container."""
    if value is None or value == "":
        return None
    return token_or_none(value)


def consume_granted(value: Any) -> bool:
    """Only a real True consumed the one-shot grant."""
    return value is True


def approval_request_id_or_none(request_result: Any) -> Optional[str]:
    """Approval id off a request result; garbage reads None."""
    return optional_token_or_none(
        getattr(request_result, "approval_id", None))


def policy_decision_or_none(decision: Any, req: Any) -> Optional[Any]:
    """A policy verdict the broker may act on, or None (fail-closed).

    The decision must be a real HostCommandDecision about THIS
    request (identity): a swapped request would make audit show a
    different command than the one executed.  Mutated garbage
    outcome/reason/sandbox/ids never ride.
    """
    from src.ai.host_command.models import (
        DecisionOutcome, HostCommandDecision, SandboxSpec)

    if not isinstance(decision, HostCommandDecision):
        return None
    if decision.request is not req:
        return None
    if not isinstance(decision.outcome, DecisionOutcome):
        return None
    if reason_or_none(decision.reason) is None:
        return None
    sandbox = decision.sandbox
    if sandbox is not None:
        if not isinstance(sandbox, SandboxSpec):
            return None
        if sandbox_fields_or_none(
                sandbox.cwd, sandbox.network, sandbox.max_cpu_seconds,
                sandbox.max_memory_bytes, sandbox.allowed_binaries,
                sandbox.readonly_fs) is None:
            return None
    for name in ("correlation_id", "approval_id"):
        value = getattr(decision, name)
        if value not in (None, "") and token_or_none(value) is None:
            return None
    return decision


def exit_code_or_none(value: Any) -> Optional[int]:
    """A real process exit code; bool/container/text reads None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < -255 or value > 65535:
        return None
    return value


def executor_result_or_none(result: Any) -> Optional[dict]:
    """Executor result the broker may record, or None.

    Non-dict results are an executor failure, never a success.
    Dict results keep scalar fields only: exit/return codes are
    judged, sensitive keys and containers never ride into audit.
    """
    if not isinstance(result, dict):
        return None
    cleaned: dict = {}
    for key, value in result.items():
        if not isinstance(key, str) or key.casefold() in _SENSITIVE_RESULT_KEYS:
            continue
        if key in ("exit_code", "returncode"):
            cleaned[key] = exit_code_or_none(value)
        elif isinstance(value, bool) or value is None:
            cleaned[key] = value
        elif isinstance(value, int):
            cleaned[key] = value
        elif isinstance(value, float):
            cleaned[key] = value if math.isfinite(value) else None
        elif isinstance(value, str):
            cleaned[key] = value[:100_000]
        # containers/objects never ride into audit/IPC
    if "exit_code" not in cleaned:
        cleaned["exit_code"] = exit_code_or_none(result.get("returncode"))
    return cleaned


def wait_timeout_seconds(value: Any, default: float = 2.0) -> float:
    """Local-proof wait bound: garbage/inf reads the safe default.

    Delegates the finite/range judgement to ``duration_value``;
    a wait is capped at 60s so no caller can hang the broker.
    """
    from .duration_value import clamped_duration

    return clamped_duration(value, default=default, low=0.0, high=60.0)
