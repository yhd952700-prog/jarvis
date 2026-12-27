"""Python calling contract for the dual-engine
canary-gate judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Canary-gate judgement (the grey-release promotion
  gate in ``src/common/canary_gate.py``: rollout_pct
  non-bool number in 0..100, then error_rate /
  max_error_rate / samples / min_samples each a
  non-bool number >= 0 in legacy order, then
  insufficient samples holds, error rate above the
  gate rolls back, everything else promotes, and
  bypasses_release_gate always false) lives ONLY in
  the TypeScript core
  ``sidecar/src/canary-gate-judgement.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement that rule -- the
  former Python judgement in
  ``src/common/canary_gate.py`` was deleted when
  this contract landed; that call site is now a thin
  adapter probing in the old order (metrics.get
  calls staged rollout-first then all four decide
  fields, isinstance kind, exact stored numeric value)
  and extracting typed facts only (phase, numeric
  kind/class, exact rational value, probe-error
  source). Channel names never cross IPC and pass
  through locally. The verdict only advises;
  execution stays with the existing upgrade
  authority and never bypasses the formal-package
  gate or signing.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  promote verdict is fabricated.

Space: canary-gate judgement travels under the
global_legacy envelope (a canary gate carries no
Space data); the signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``canary_gate_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``canary.gate``; the default client is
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

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)
from src.common.gate_value import (
    gate_error_parts,
    judged_gate_method,
    judged_gate_params,
    judged_gate_space,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"canary_gate_judgement"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "canary-gate-judgement.ts"
)


class CanaryGateContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class CanaryGateRefusalError(CanaryGateContractError):
    """The TS canary gate core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    gate-check-c: a container space must never repr-ride
    into the IPC envelope and a huge space never rides;
    garbage reads the global bucket.
    """
    return judged_gate_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    gate-check-c: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes;
    missing/garbage Space still MissingSpaceError.
    """
    judged_method = judged_gate_method(method, METHODS)
    if judged_method is None:
        raise CanaryGateContractError(
            "unknown canary gate method")
    judged_space = judged_gate_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_gate_params(params)
    if judged_params is None:
        raise CanaryGateContractError(
            "canary gate params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # gate-check-c: non-mapping response/error crashed and
    # container error reprs (secret included) rode the raised
    # error; judged parts, true TS refusal stays typed.
    if not isinstance(response, Mapping):
        raise CanaryGateContractError(
            "canary gate core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = gate_error_parts(response.get("error"), "canary gate")
    if parts["name"] == "CanaryGateCoreError" and parts["reason"]:
        raise CanaryGateRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise CanaryGateContractError(
        f"{parts['name']}: {parts['message']}")


class CanaryGateClient:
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
                "canary gate sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``canary.gate`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # gate-check-c: garbage envelope fields rode IPC
        # (secret included), a non-mapping outcome crashed,
        # and sidecar exceptions echoed raw. Garbage raises
        # before the call (zero sidecar touch); exceptions
        # keep only the type name, except a typed TS refusal
        # mapped to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "canary gate op has no IPC envelope "
                "without a Space")
        space_id = judged_gate_space(request.get("space_id"))
        method = judged_gate_method(request.get("method"), METHODS)
        params = judged_gate_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "canary gate op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "canary.gate",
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
            if match and match.group(1) == \
                    "CanaryGateCoreError":
                return {"ok": False, "error": {
                    "name": "CanaryGateCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "canary gate sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "canary gate sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: CanaryGateClient | None = None


def default_client() -> CanaryGateClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = CanaryGateClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CANARY_GATE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> CanaryGateClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return CanaryGateClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: CanaryGateClient | None = None


def resident_test_client() -> CanaryGateClient:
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
        f'import {{ dispatchCanaryGate }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchCanaryGate(req);"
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
                    "canary gate resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "canary gate resident test driver closed")
            return json.loads(line)

    _resident_client = CanaryGateClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    # gate-check-c: bare dict(params) crashed on garbage;
    # build_request judges params fail-closed.
    return default_client().call(method, GLOBAL_SPACE, params)
