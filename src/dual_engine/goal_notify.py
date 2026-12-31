"""Python calling contract for the dual-engine goal notify core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Goal outcome notification judgement (failed-subtask
  counting, real-artifact counting, state normalisation and
  the five-outcome branch selection) lives ONLY in the
  TypeScript core ``sidecar/src/goal-notify.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/tasks/goal_notify.py`` was deleted when this contract
  landed; that module is now the adapter over this client
  (goal text, artifact paths, the needs-artifact text scan,
  notification wording and delivery stay Python single
  truth; only typed facts -- value kinds, numeric values,
  the system state/status enum strings and presence
  booleans -- cross IPC, never a goal id, goal text,
  artifact path or credential; wording is refilled locally
  from the outcome kind).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no notification verdict is
  fabricated (the notify face then sends nothing).

Space: the notification is for the local owner with no
Space of its own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``goal_notify_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``goal.notify``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"classify"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "goal-notify.ts"
)


class GoalNotifyContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class GoalNotifyRefusalError(GoalNotifyContractError):
    """The TS goal notify core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged single token, else global bucket.

    Container/huge space never str()-ifies (secret repr) into IPC.
    """
    from src.common.goal_value import goal_space_or_none
    return goal_space_or_none(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.goal_value import (
        goal_method_or_none, goal_params_or_none,
        goal_space_or_none)
    judged_method = goal_method_or_none(method, METHODS)
    if judged_method is None:
        raise GoalNotifyContractError("unknown goal notify method")
    judged_params = goal_params_or_none(params)
    if judged_params is None:
        raise GoalNotifyContractError("goal notify params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(goal_space_or_none(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Any) -> Any:
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    from src.common.goal_value import goal_error_parts
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = goal_error_parts(error)
    if parts["name"] == "GoalNotifyCoreError" and parts["reason"]:
        raise GoalNotifyRefusalError(parts["reason"], parts["message"])
    raise GoalNotifyContractError(f"{parts['name']}: {parts['message']}")


class GoalNotifyClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "goal notify sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``goal.notify`` with op = classify method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.goal_value import (
            goal_method_or_none, goal_params_or_none, goal_space_or_none)
        space_id = goal_space_or_none(request.get("space_id")) or ""
        method = goal_method_or_none(request.get("method"), METHODS)
        params = goal_params_or_none(request.get("params"))
        if method is None or params is None:
            raise SidecarUnavailableError(
                "goal notify op has no judged method/params")
        if not space_id:
            raise SidecarUnavailableError(
                "goal notify op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "goal.notify",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "GoalNotifyCoreError":
                return {"ok": False, "error": {
                    "name": "GoalNotifyCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "goal notify sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "goal notify sidecar unavailable: bad outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: GoalNotifyClient | None = None


def default_client() -> GoalNotifyClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    classify call fails loudly -- never a fabricated notification verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = GoalNotifyClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_GOAL_NOTIFY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> GoalNotifyClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return GoalNotifyClient(node_oneshot_transport(default_ts_core_path()))
