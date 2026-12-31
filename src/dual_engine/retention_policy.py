"""Python calling contract for the dual-engine retention policy core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Retention policy judgement (the three HD-06 policies:
  no-delete, archive-only, configurable dispatch on the
  configured mode; legal hold first, immutable originals
  never deleted, derivative copies purged only past a
  configured horizon) lives ONLY in the TypeScript core
  ``sidecar/src/retention-policy.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/kernels/retention/policy.py`` was deleted when this
  contract landed; that module is now the adapter over this
  client (record registry, legal-hold registry, archival
  target, metrics and the manager hard guard stay Python
  single truth; only policy kind, under-hold boolean,
  lifecycle state, configured mode, record class, record age
  in days and the delete horizon cross IPC, never a record
  id, never a hold id, never a timestamp, never a path).
- If no transport is available the caller must fail closed:
  keep with reason core_unavailable, and no Python fallback
  decision path runs when the core is down -- nothing is
  archived or deleted on a fabricated verdict.

Space: retention callers are global judgements with no Space
of their own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``retention_policy_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``retention.policy``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit test
transport only.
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
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"decide"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "retention-policy.ts"
)


class RetentionPolicyContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RetentionPolicyRefusalError(RetentionPolicyContractError):
    """The TS retention policy core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Judged shapes only (policy-check-d): a container/oversized
    space reads the global bucket, never a repr bucket name."""
    from src.common.policy_value import judged_policy_space
    return judged_policy_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    Shapes judged by policy_value (policy-check-d): garbage
    method/params refuse before IPC without echo, secret-named
    params drop, garbage space reads the global bucket."""
    from src.common.policy_value import (
        judged_policy_method, judged_policy_params)
    judged_method = judged_policy_method(method, METHODS)
    if judged_method is None:
        raise RetentionPolicyContractError(
            "unknown retention policy method")
    judged_params = judged_policy_params(params)
    if judged_params is None:
        raise RetentionPolicyContractError(
            "retention policy params must be a mapping")
    return {
        "method": judged_method,
        "space_id": envelope_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.policy_value import policy_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = policy_error_parts(error)
    if parts["name"] == "RetentionPolicyCoreError" and parts["reason"]:
        raise RetentionPolicyRefusalError(parts["reason"], parts["message"])
    raise RetentionPolicyContractError(
        f"{parts['name']}: {parts['message']}")


class RetentionPolicyClient:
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
                "retention policy sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``retention.policy`` with op = decide method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.policy_value import (
            judged_policy_method, judged_policy_params,
            policy_error_parts)
        req = request if isinstance(request, Mapping) else {}
        space_id = envelope_space_id(req.get("space_id"))
        method = judged_policy_method(req.get("method"), METHODS)
        params = judged_policy_params(req.get("params"))
        if method is None or params is None:
            raise SidecarUnavailableError(
                "retention policy op has no IPC envelope for a garbage request")
        try:
            outcome = sidecar.call(
                "retention.policy",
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
            if match and match.group(1) == "RetentionPolicyCoreError":
                return {"ok": False, "error": policy_error_parts({
                    "name": "RetentionPolicyCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})}
            raise SidecarUnavailableError(
                "retention policy sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "retention policy sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: RetentionPolicyClient | None = None


def default_client() -> RetentionPolicyClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    validate call fails loudly -- never a fabricated archive or delete verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = RetentionPolicyClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_RETENTION_POLICY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> RetentionPolicyClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return RetentionPolicyClient(node_oneshot_transport(default_ts_core_path()))
