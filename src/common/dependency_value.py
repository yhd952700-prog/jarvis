"""Dependency shape judgement sole authority
(dependency-check 2026-12-27).

Residual dependency surfaces took tampered shapes straight
through: the skill dependency adapter stringified a container
space (secret fields included) into the IPC envelope, a huge
space rode, an unhashable method crashed ``build_request``,
an unknown method echoed, bare-string params crashed,
secret-named params rode into the request, non-mapping
responses/errors crashed ``unwrap_response`` while container
error name/message rode repr into the raised error, refusal
params carried secrets, transport/sidecar exceptions echoed
their raw text, a garbage envelope touched the sidecar, a
non-mapping sidecar outcome crashed, and ``judge`` bare
``dict(params)`` crashed; the common dependency probe crashed
on a non-mapping verdict and echoed container action/source
reprs. Judgement delegates to ``failure_value``; garbage
fails closed, nothing echoes. Probe contract adapters
(probe-check) and TS cores are not redone.
"""
from __future__ import annotations

from collections.abc import Mapping

__all__ = [
    "dependency_error_parts",
    "dependency_verdict_action",
    "judged_dependency_method",
    "judged_dependency_params",
    "judged_dependency_space",
]


def judged_dependency_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_dependency_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_dependency_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def dependency_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


def dependency_verdict_action(verdict):
    """Bounded action label from a judged verdict; else empty.

    A non-mapping verdict or container action reads empty,
    never repr, so callers fail closed on the unknown action.
    """
    from src.common.failure_value import failure_verdict_text
    if not isinstance(verdict, Mapping):
        return ""
    return failure_verdict_text(verdict, "action")
