"""Python calling contract for the dual-engine account email core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Account email judgement (email-domain typo suggestion,
  allowed-domain normalization, whole-domain allowlist matching,
  and the member-email / allowed-domain check aggregation) lives
  ONLY in the TypeScript core ``sidecar/src/account-email.ts``,
  ported from Rakazo (Apache-2.0, commit
  1cf4ae3349e602973d8212eb30edb941a26698b3,
  packages/core/src/account/email-typo.ts +
  organization-domains.ts + signup-policy.ts
  MESSAGING_EMAIL_SUFFIX). This module deliberately does NOT
  reimplement any of those rules — the former Python judgement in
  ``src/integrations/rakazo/email_typo.py``,
  ``organization_domains.py`` and
  ``src/company_space/email_policy.py`` was deleted when this
  contract landed; those modules are now adapter/shapes over this
  client.
- Python owns company/Space membership and persistence; it passes
  an email + allowlist snapshot in and reports the verdict. The
  check is advisory: a typo is a suggestion and a domain mismatch
  is reported, never enforced here.
- If no transport is available the caller must fail closed in the
  honest-unknown sense: ``checked=False`` / ``matches=None``, with
  no Python fallback decision path and no fabricated verdict (in
  particular never a silent match) when the core is down.

Space: company endpoints pass the company's real ``space_id``; an
explicitly unbound service call (``space_id`` "") uses the existing
``global_legacy`` bucket (src/ai/runtime_scope.py GLOBAL_SPACE) as
its envelope, mirroring budget/routines. The signed envelope and
params space must match, and the TS core refuses a payload space
that disagrees with the envelope.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``account.email``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security/budget cores). ``node_oneshot_transport`` remains
an explicit test transport only.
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

METHODS = frozenset(
    {
        "suggest_correction",
        "normalize_allowed_domain",
        "email_matches_allowed_domains",
        "validate_allowed_domains",
        "check_member_email",
    }
)

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "account-email.ts"
)


class AccountEmailContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class AccountEmailRefusalError(AccountEmailContractError):
    """The TS account email core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    space = str(space_id or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise AccountEmailContractError(
            f"unknown account email method: {method}")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(error.get("message") or "account email core refused")
    reason = error.get("reason")
    if name == "AccountEmailError" and isinstance(reason, str) and reason:
        raise AccountEmailRefusalError(reason, message)
    raise AccountEmailContractError(f"{name}: {message}")


class AccountEmailClient:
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
                f"account email sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``account.email`` with op = account email method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "account email op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "account.email",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "AccountEmailError":
                return {"ok": False, "error": {
                    "name": "AccountEmailError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"account email sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: AccountEmailClient | None = None


def default_client() -> AccountEmailClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget cores; no second supervisor, no
    one-shot default). Node missing / sidecar down raises and the
    caller reports the check as unknown — never a fabricated
    verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = AccountEmailClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_ACCOUNT_EMAIL_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> AccountEmailClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return AccountEmailClient(node_oneshot_transport(default_ts_core_path()))
