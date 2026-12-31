"""Python calling contract for the dual-engine alert rule core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Metric alert-rule judgement (threshold operator truth
  table gt/gte/lt/lte/eq/ne with unknown operator -> null,
  the enabled gate, and the batch transition judgement --
  missing metric skips with no auto-resolve, a new breach
  dispatches and enters history, a sustained breach only
  refreshes, a recovered / disabled / unknown-operator
  rule auto-resolves only when a store is present and the
  alert was firing) lives ONLY in the TypeScript core
  ``sidecar/src/alert-rule.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/observability/alerts/models.py`` was deleted when
  this contract landed; that module is now the adapter
  over this client (the rule registry, alert construction
  with name/metric/message/tags, the alert store and
  notification dispatch stay Python single truth; only
  typed facts -- operator enum string, numeric
  threshold/current facts, enabled / metric-present /
  already-firing / store-present booleans -- cross IPC,
  never a rule id, name, metric name, message text, tag,
  receiver or credential).
- If no transport is available the caller must fail
  closed: no alert is fabricated and no recovery is
  fabricated -- the batch returns empty and firing state
  is left untouched; no Python fallback decision path
  runs when the core is down.

Space: alert judgement is process-global judgement over
already-read facts with no Space of its own, so calls
travel under the ``global_legacy`` envelope bucket. The
signed envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``alert_rule_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``alert.rule``; the default client is supervisor-backed
(the one supervised sidecar). ``node_oneshot_transport``
remains an explicit test transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.rule_value import (
    judged_rule_method,
    judged_rule_params,
    judged_rule_space,
    rule_error_parts,
)

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"check", "evaluate", "evaluate_batch"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "alert-rule.ts"
)


class AlertRuleContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class AlertRuleRefusalError(AlertRuleContractError):
    """The TS alert rule core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    rule-check: a container space stringified (secret fields
    included) into the envelope and a huge space rode;
    garbage now reads the global bucket."""
    return judged_rule_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    rule-check: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes."""
    judged_method = judged_rule_method(method, METHODS)
    if judged_method is None:
        raise AlertRuleContractError("unknown alert rule method")
    judged_space = judged_rule_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_rule_params(params)
    if judged_params is None:
        raise AlertRuleContractError(
            "alert rule params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise AlertRuleContractError(
            "alert rule core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = rule_error_parts(response.get("error"), "alert rule")
    if parts["name"] == "AlertRuleCoreError" and parts["reason"]:
        raise AlertRuleRefusalError(parts["reason"], parts["message"])
    raise AlertRuleContractError(
        f"{parts['name']}: {parts['message']}")


class AlertRuleClient:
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
                "alert rule sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``alert.rule`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # rule-check: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type
        # name, typed TS refusal maps to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "alert rule op has no IPC envelope without a Space")
        space_id = judged_rule_space(request.get("space_id"))
        method = judged_rule_method(request.get("method"), METHODS)
        params = judged_rule_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "alert rule op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "alert.rule",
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
            if match and match.group(1) == "AlertRuleCoreError":
                return {"ok": False, "error": {
                    "name": "AlertRuleCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "alert rule sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "alert rule sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: AlertRuleClient | None = None


def default_client() -> AlertRuleClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = AlertRuleClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_ALERT_RULE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> AlertRuleClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return AlertRuleClient(node_oneshot_transport(default_ts_core_path()))
