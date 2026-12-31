"""Python calling contract for the dual-engine separation audit core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Program/data separation judgement (data dir equal to the
  program dir or containing it is invalid; data inside the
  program dir is portable only when protected_paths covers
  it, otherwise invalid; data outside is separated; state
  dir / backup root inside the program dir likewise need
  protected coverage, outside is fine, absent is skipped;
  layout comes from the data check only, ok is every check)
  lives ONLY in the TypeScript core
  ``sidecar/src/separation-audit.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/upgrade/separation.py`` was deleted when this
  contract landed; that module is now the adapter over
  this client (path resolution, relative-path and
  protected-glob facts via the wcmatch sole authority, and
  the detail texts stay Python single truth; only typed
  facts -- equality / containment / presence / protected
  booleans -- cross IPC, never a path, a relative path or
  a protected pattern; verdicts return layout and check
  codes mapped back locally).
- If no transport is available the caller must fail
  closed: the audit reports not-ok / invalid instead of
  fabricating a separated verdict; no Python fallback
  decision path runs when the core is down.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``separation_audit_space_id``
that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``upgrade.separation``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.audit_value import (
    message_or_none,
    separation_facts_or_none,
    token_or_none,
)
from src.common.redaction import redact_text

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

METHODS = frozenset({"audit"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "separation-audit.ts"
)


class SeparationAuditContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SeparationAuditRefusalError(SeparationAuditContractError):
    """The TS separation audit core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: judged token, else global bucket.

    Audit-check-b: a container space_id repr (secret included)
    rode the envelope; garbage reads the global bucket, which
    grants nothing.
    """
    return token_or_none(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if not isinstance(method, str) or method not in METHODS:
        raise SeparationAuditContractError(
            "unknown separation audit method")
    facts = separation_facts_or_none(params)
    if facts is None:
        raise SeparationAuditContractError(
            "separation audit facts are garbage")
    return {
        "method": method,
        "space_id": require_space_id(token_or_none(space_id)),
        "params": facts,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, dict):
        raise SeparationAuditContractError(
            "separation audit core response is garbage")
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error")
    if not isinstance(error, dict):
        error = {}
    name = token_or_none(error.get("name")) or "Error"
    raw_message = message_or_none(error.get("message"))
    message = redact_text(raw_message)[:512] if raw_message \
        else "separation audit core refused"
    reason = token_or_none(error.get("reason"))
    if name == "SeparationAuditCoreError" and reason:
        raise SeparationAuditRefusalError(reason, message)
    raise SeparationAuditContractError(f"{name}: {message}")


class SeparationAuditClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        if not callable(self._transport):
            raise SidecarUnavailableError(
                "separation audit sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # fail closed; type name only
            raise SidecarUnavailableError(
                "separation audit sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``upgrade.separation`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, dict):
            raise SidecarUnavailableError(
                "separation audit request is garbage")
        space_id = token_or_none(request.get("space_id"))
        method = request.get("method")
        facts = separation_facts_or_none(request.get("params"))
        if not space_id or method not in METHODS or facts is None:
            raise SidecarUnavailableError(
                "separation audit op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "upgrade.separation",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": facts,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw = getattr(exc, "message", None)
            message = raw if isinstance(raw, str) else ""
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "SeparationAuditCoreError":
                return {"ok": False, "error": {
                    "name": "SeparationAuditCoreError",
                    "reason": token_or_none(match.group(2)),
                    "message": redact_text(match.group(3))[:512]}}
            raise SidecarUnavailableError(
                "separation audit sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, dict) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "separation audit sidecar outcome is garbage")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SeparationAuditClient | None = None


def default_client() -> SeparationAuditClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SeparationAuditClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_SEPARATION_AUDIT_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SeparationAuditClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SeparationAuditClient(
        node_oneshot_transport(default_ts_core_path()))
