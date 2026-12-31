"""Python calling contract for the dual-engine
cost metering judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Cost metering judgement (mock metering env gate,
  mock usage record gate with enabled before
  negative-token before mock: prefix precedence,
  token int conversion precedence, savings
  comparison unknown-price selection and mock
  flag short-circuit with Python round-half-even
  6-place costs, cap fuse bool coercion order /
  unknown-models fallback / unpriced note
  selection) lives ONLY in the TypeScript core
  ``sidecar/src/cost-metering-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/cost/metering.py`` was deleted when this
  contract landed; that call site is now a thin
  adapter extracting typed facts (env flag raw
  value, comparison / conversion / truthiness
  probe outcomes, float reprs). Price table
  lookup and BillingEngine estimate, bot_cap_status,
  the usage ledger write, uuid and Space
  resolution stay Python data plane; model names /
  bot ids / passthrough status values never cross
  IPC and are refilled locally, and a probe
  exception is re-raised locally from the source
  the TS core selects.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  metering verdict is fabricated.

Space: cost metering judgement travels under the
global_legacy envelope (the cost metering surface
is owner-global at this seam). The signed envelope
and params space must match, and the TS core
refuses a payload ``space_id`` /
``cost_metering_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``cost.metering``; the default client is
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
    "mock_enabled",
    "record_gate",
    "record_tokens",
    "savings",
    "cap_fuse",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "cost-metering-judgement.ts"
)


class CostMeteringContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class CostMeteringRefusalError(CostMeteringContractError):
    """The TS cost metering core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_billing_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    billing-check: a container space stringified (secret
    fields included) into the envelope and a huge space
    rode; garbage now reads the global bucket."""
    return judged_billing_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    billing-check: unhashable method crashed, unknown
    method echoed, bare-string params crashed, secret
    params rode, huge space rode. All judged fail-closed,
    nothing echoes."""
    judged_method = judged_billing_method(method, METHODS)
    if judged_method is None:
        raise CostMeteringContractError(
            "unknown cost metering method")
    judged_space = judged_billing_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_billing_params(params)
    if judged_params is None:
        raise CostMeteringContractError(
            "cost metering params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # billing-check-c: evil Mapping get() forged ok/result.
    if type(response) is not dict:
        raise CostMeteringContractError(
            "cost metering core refused: malformed response")
    if dict.get(response, "ok") is True:
        return dict.get(response, "result")
    parts = billing_error_parts(dict.get(response, "error"), "cost metering")
    if parts["name"] == "CostMeteringCoreError" and parts["reason"]:
        raise CostMeteringRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise CostMeteringContractError(
        f"{parts['name']}: {parts['message']}")


class CostMeteringClient:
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
                "cost metering sidecar unavailable: "
                f"{billing_exception_name(exc)}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``cost.metering`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # billing-check: garbage envelope fields rode IPC
        # (secret included), a non-mapping outcome crashed,
        # sidecar exceptions echoed raw. Garbage raises
        # before the call (zero sidecar touch); exceptions
        # keep only the type name, typed TS refusal maps
        # to envelope.
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "cost metering op has no IPC envelope "
                "without a Space")
        space_id = judged_billing_space(dict.get(request, "space_id"))
        method = judged_billing_method(dict.get(request, "method"), METHODS)
        params = judged_billing_params(dict.get(request, "params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "cost metering op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "cost.metering",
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
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "CostMeteringCoreError":
                return {"ok": False, "error": {
                    "name": "CostMeteringCoreError",
                    "reason": billing_refusal_text(
                        match.group(2), 128) or None,
                    "message": billing_refusal_text(
                        match.group(3)) or "core refused"}}
            raise SidecarUnavailableError(
                "cost metering sidecar unavailable: "
                f"{billing_exception_name(exc)}") from exc
        if type(outcome) is not dict \
                or not dict.__contains__(outcome, "outcome"):
            raise SidecarUnavailableError(
                "cost metering sidecar unavailable: malformed outcome")
        return {"ok": True, "result": dict.get(outcome, "outcome")}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: CostMeteringClient | None = None


def default_client() -> CostMeteringClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = CostMeteringClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_COST_METERING_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> CostMeteringClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return CostMeteringClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: CostMeteringClient | None = None


def resident_test_client() -> CostMeteringClient:
    """Explicit resident test transport against the in-repo
    TS core: one Node driver process per Python process,
    JSON lines in/out. Production uses the supervised
    sidecar transport."""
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
        f'import {{ dispatchCostMetering }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchCostMetering(req);"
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
                    "cost metering resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "cost metering resident test driver closed")
            return json.loads(line)

    _resident_client = CostMeteringClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    judged_params = judged_billing_params(params)
    if judged_params is None:
        raise CostMeteringContractError(
            "cost metering params must be a mapping")
    return default_client().call(
        method, GLOBAL_SPACE, judged_params)
