"""Python calling contract for the dual-engine
intel decision judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The decision verdicts (formerly in
  ``src/intelligence/decision.py``:
  forecast_decision_gate sample/confidence/basis
  reasons and sensitive-action flag, score_options
  explicit-weight MCDA scoring and ranking,
  risk_signals threshold direction and sample
  probability notes, opportunity_cards dedupe
  outcome, staleness and relevance order;
  approval_required always True, executed and
  contacted_anyone always False) live ONLY in the
  TypeScript core
  ``sidecar/src/intel-decision-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement in
  ``src/intelligence/decision.py`` was deleted when
  this contract landed; that call site is now a
  thin adapter probing in the old order and
  extracting typed facts only (outcome enums,
  numeric values, comparison/truthiness booleans,
  probe error stages, codepoints, indices). Space,
  action, option id, criterion, signal name, title
  and source text and exception text never cross
  IPC; values and error text are rendered locally,
  and _common coercions, datetime parsing and
  arithmetic and equality/ordering comparisons stay
  in Python as the data plane.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  decision verdict is fabricated either way.

Space: calls travel under the caller's real Space
envelope (the judgement is Space-scoped; the
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``intel_decision_space_id`` that disagrees). An
invalid Space claim travels under the
``global_legacy`` bucket so the TS core, not a
local copy, refuses it with the legacy error.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``intel.decision``; the default client is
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

from types import MappingProxyType

from ..common.decision_value import (
    intel_decision_error_parts,
    judged_decision_method,
    judged_intel_decision_params,
    judged_decision_space,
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

METHODS = frozenset({"forecast_decision_gate", "score_options",
                     "risk_signals", "opportunity_cards"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "intel-decision-judgement.ts"
)


class IntelDecisionContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class IntelDecisionRefusalError(IntelDecisionContractError):
    """The TS intel decision core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    decision-check-b 2026-12-27: evil/container/huge space
    repr-ified into an envelope identity; garbage fails closed.
    """
    judged = judged_decision_space(space_id)
    if judged is None:
        raise IntelDecisionContractError("space_id shape is invalid")
    return judged


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    decision-check-b 2026-12-27: secret params rode IPC, evil
    params hooks ran, unknown method echoed unbounded. Judged.
    """
    judged_method = judged_decision_method(method, METHODS)
    if judged_method is None:
        raise IntelDecisionContractError(
            "unknown intel decision method")
    judged_space = judged_decision_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_intel_decision_params(params)
    if judged_params is None:
        raise IntelDecisionContractError(
            "intel decision params must be an object")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # Plain dict only: an evil Mapping subclass never runs hooks;
    # container error parts / secret params never echo.
    if type(response) not in (dict, MappingProxyType):
        raise IntelDecisionContractError(
            "intel decision response shape is invalid")
    if response.get("ok") is True:
        return response.get("result")
    parts = intel_decision_error_parts(response.get("error"))
    if parts["name"] == "IntelDecisionCoreError" and parts["reason"]:
        raise IntelDecisionRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise IntelDecisionContractError(
        f"{parts['name']}: {parts['message']}")


class IntelDecisionClient:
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
                "intel decision sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``intel.decision`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # decision-check-b 2026-12-27: garbage envelope touched
        # the sidecar, secret params rode, exception text echoed,
        # malformed outcome crashed. Judge first, echo nothing.
        if type(request) not in (dict, MappingProxyType):
            raise SidecarUnavailableError(
                "intel decision op has no IPC envelope "
                "without a Space")
        space_id = judged_decision_space(request.get("space_id"))
        method = judged_decision_method(request.get("method"),
                                         METHODS)
        params = judged_intel_decision_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "intel decision op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "intel.decision",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back
            try:
                raw = getattr(exc, "message", None)
            except Exception:
                raw = None
            message = raw[:256] if type(raw) is str else ""
            match = re.match(
                r"^(\w+)(?:\[([a-z_]{1,64})\])?: ", message)
            if match and match.group(1) == \
                    "IntelDecisionCoreError":
                return {"ok": False, "error": {
                    "name": "IntelDecisionCoreError",
                    "reason": match.group(2),
                    "message": "intel decision core refused"}}
            raise SidecarUnavailableError(
                "intel decision sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if type(outcome) not in (dict, MappingProxyType) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "intel decision sidecar outcome shape is invalid")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: IntelDecisionClient | None = None


def default_client() -> IntelDecisionClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = IntelDecisionClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_INTEL_DECISION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> IntelDecisionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return IntelDecisionClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: IntelDecisionClient | None = None


def resident_test_client() -> IntelDecisionClient:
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
        f'import {{ dispatchIntelDecision }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchIntelDecision(req);"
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
                    "intel decision resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "intel decision resident test driver closed")
            return json.loads(line)

    _resident_client = IntelDecisionClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    caller's Space envelope (``global_legacy`` only
    for an invalid Space claim the core must
    refuse). Fail closed; no verdict is fabricated
    locally."""
    return default_client().call(method, space_id, params)
