"""Python calling contract for the dual-engine balance alerts core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Balance / quota low-water alert judgement (usage-row
  spend aggregation by provider, provider union ordering,
  used-ratio rounding, alert threshold, pricing status
  and the alerting count; auto top-up is a flag only,
  never executed) lives ONLY in the TypeScript core
  ``sidecar/src/balance-alerts.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/ai/ops_console.py`` was deleted when this contract
  landed; that module is now the adapter over this client
  (ops state store, usage rows and provider names stay
  Python single truth; only typed facts -- identity-encoded
  provider codes with sort ranks, numeric value facts for
  cost / spend cap / alert ratio, a cost-complete
  truthiness boolean and the auto-recharge flag -- cross
  IPC, never a provider name or credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no alert verdict is fabricated.

Space: the ops console is for the local owner with no Space
of its own, so calls travel under the existing
``global_legacy`` bucket, mirroring the other judgement
cores. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``balance_alerts_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``ops.balance_alerts``; the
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
    MissingSpaceError,
)
from src.common.alert_value import (
    alert_error_parts,
    judged_alert_method,
    judged_alert_params,
    judged_alert_space,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"judge"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "balance-alerts.ts"
)


class BalanceAlertsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BalanceAlertsRefusalError(BalanceAlertsContractError):
    """The TS balance alerts core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket."""
    return judged_alert_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    alert-check-d: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes."""
    judged_method = judged_alert_method(method, METHODS)
    if judged_method is None:
        raise BalanceAlertsContractError("unknown balance alerts method")
    judged_space = judged_alert_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_alert_params(params)
    if judged_params is None:
        raise BalanceAlertsContractError(
            "balance alerts params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise BalanceAlertsContractError(
            "balance alerts core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = alert_error_parts(
        response.get("error"), "balance alerts core refused")
    if parts["name"] == "BalanceAlertsCoreError" and parts["reason"]:
        raise BalanceAlertsRefusalError(parts["reason"], parts["message"])
    raise BalanceAlertsContractError(
        f"{parts['name']}: {parts['message']}")


class BalanceAlertsClient:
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
                "balance alerts sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``ops.balance_alerts`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # alert-check-d: garbage envelope fields rode IPC
        # construction (secret included), a non-mapping
        # outcome crashed, sidecar exceptions echoed raw.
        # Garbage raises before the call (zero sidecar
        # touch); exceptions keep only the type name, typed
        # TS refusal maps to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "balance alerts op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_alert_space(request.get("space_id"))
        method = judged_alert_method(request.get("method"), METHODS)
        params = judged_alert_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "balance alerts op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "ops.balance_alerts",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == "BalanceAlertsCoreError":
                return {"ok": False, "error": {
                    "name": "BalanceAlertsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "balance alerts sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "balance alerts sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: BalanceAlertsClient | None = None


def default_client() -> BalanceAlertsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated alert verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = BalanceAlertsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_BALANCE_ALERTS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> BalanceAlertsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return BalanceAlertsClient(node_oneshot_transport(default_ts_core_path()))
