"""Python calling contract for the dual-engine economy billing core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Economy judgement (BudgetEngine two-phase reservation
  and block freeze, BillingEngine pricing with the
  cache-ratio prefix table, dict/float price forms and
  unknown-price-is-None, usage-report rounding and
  totals, EconomyEngine execute flow) lives ONLY in the
  TypeScript core ``sidecar/src/economy-billing.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in ``src/ai/economy.py``
  was deleted when this contract landed; that module is
  now the adapter over this client (reservation table,
  usage aggregates, price table and model names stay
  Python single truth; only typed facts cross IPC --
  numeric conversion outcomes, cache-prefix hit
  booleans, price-entry numbers, aggregate-row numbers;
  model names, reservation ids and message text refill
  locally). The cache prefix strings mirror the TS
  table for fact extraction, pinned equal by tests.
- If no transport is available the caller must fail
  closed with RuntimeError instead of fabricating a
  cost or a zero-price fallback; no Python fallback
  decision path runs when the core is down.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``economy_billing_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``economy.billing``; the default client is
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

from src.common.billing_value import (
    billing_error_parts,
    billing_exception_name,
    billing_refusal_text,
    judged_billing_method,
    judged_billing_params,
    judged_billing_space,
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

METHODS = frozenset({
    "budget_init", "budget_reserve", "budget_consume",
    "budget_release", "budget_report", "cache_ratios",
    "price", "price_batch", "usage_report", "ledger_report", "execute_plan",
    "execute_outcome",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "economy-billing.ts"
)


class EconomyBillingContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class EconomyBillingRefusalError(EconomyBillingContractError):
    """The TS economy billing core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_billing_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    billing-check-b: a container space stringified (secret
    fields included) into the envelope and a huge space
    rode; garbage now reads the global bucket."""
    return judged_billing_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    billing-check-b: unhashable method crashed, unknown
    method echoed, bare-string params crashed, secret
    params rode. All judged fail-closed, nothing echoes."""
    judged_method = judged_billing_method(method, METHODS)
    if judged_method is None:
        raise EconomyBillingContractError(
            "unknown economy billing method")
    judged_space = judged_billing_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_billing_params(params)
    if judged_params is None:
        raise EconomyBillingContractError(
            "economy billing params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # billing-check-c: evil Mapping get() forged ok/result.
    if type(response) is not dict:
        raise EconomyBillingContractError(
            "economy billing core refused: malformed response")
    if dict.get(response, "ok") is True:
        return dict.get(response, "result")
    parts = billing_error_parts(
        response.get("error"), "economy billing")
    if parts["name"] == "EconomyBillingCoreError" and parts["reason"]:
        raise EconomyBillingRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise EconomyBillingContractError(
        f"{parts['name']}: {parts['message']}")


class EconomyBillingClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "economy billing sidecar unavailable: "
                f"{billing_exception_name(exc)}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``economy.billing`` with op = judgement method (budget/cache/price/report/execute ops).
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # billing-check-b: garbage envelope fields rode IPC
        # (secret included), a non-mapping outcome crashed,
        # sidecar exceptions echoed raw. Garbage raises
        # before the call (zero sidecar touch); exceptions
        # keep only the type name, typed TS refusal maps
        # to envelope.
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "economy billing op has no IPC envelope "
                "without a Space")
        space_id = judged_billing_space(dict.get(request, "space_id"))
        method = judged_billing_method(dict.get(request, "method"), METHODS)
        params = judged_billing_params(dict.get(request, "params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "economy billing op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "economy.billing",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            # billing-check-c: message property/str hooks and
            # secret refusal text rode; stored exact text only.
            stored = exc.args[0] if type(exc.args) is tuple \
                and len(exc.args) == 1 else ""
            message = billing_refusal_text(stored, 4000)
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "EconomyBillingCoreError":
                return {"ok": False, "error": {
                    "name": "EconomyBillingCoreError",
                    "reason": billing_refusal_text(
                        match.group(2), 128) or None,
                    "message": billing_refusal_text(
                        match.group(3)) or "core refused"}}
            raise SidecarUnavailableError(
                "economy billing sidecar unavailable: "
                f"{billing_exception_name(exc)}") from exc
        if type(outcome) is not dict \
                or not dict.__contains__(outcome, "outcome"):
            raise SidecarUnavailableError(
                "economy billing sidecar unavailable: malformed outcome")
        return {"ok": True, "result": dict.get(outcome, "outcome")}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: EconomyBillingClient | None = None


def default_client() -> EconomyBillingClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = EconomyBillingClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_ECONOMY_BILLING_TS_CORE")
        or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> EconomyBillingClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return EconomyBillingClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: EconomyBillingClient | None = None


def resident_test_client() -> EconomyBillingClient:
    """Explicit resident test transport against the in-repo
    TS core: one Node driver process per Python process,
    JSON lines in/out. Ledger-report tests price thousands
    of rows per report; one-shot spawns per call would
    misrepresent the production resident sidecar IPC and
    blow the usage-summary latency bound in tests only.
    Production uses the supervised sidecar transport."""
    global _resident_client
    if _resident_client is not None:
        return _resident_client
    import atexit
    import json
    import subprocess
    import threading

    core_uri = default_ts_core_path().as_uri()
    driver = (
        'import { createInterface } from "node:readline";'
        f'import {{ dispatchEconomyBilling }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchEconomyBilling(req);"
        "    process.stdout.write("
        "JSON.stringify({ ok: true, result }) + '\\n');"
        "  } catch (error) {"
        "    process.stdout.write(JSON.stringify({ ok: false,"
        "      error: { name: error.name, message: error.message,"
        "               reason: error.reason } }) + '\\n');"
        "  }"
        "}"
    )
    node = os.environ.get("JARVIS_NODE_BIN") or "node"
    proc = subprocess.Popen(
        [node, "--input-type=module", "-e", driver],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    atexit.register(proc.terminate)
    lock = threading.Lock()

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        with lock:
            if proc.poll() is not None or proc.stdin is None \
                    or proc.stdout is None:
                raise SidecarUnavailableError(
                    "economy billing resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "economy billing resident test driver closed")
            return json.loads(line)

    _resident_client = EconomyBillingClient(transport)
    return _resident_client
