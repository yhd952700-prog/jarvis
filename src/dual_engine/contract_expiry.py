"""Python calling contract for the dual-engine
contract expiry core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Contract expiry judgement (register validation
  order space -> title -> expiry date -> lead days
  and the title/counterparty truncation plan; get/list
  Space isolation with expiry ordering; due window
  days_left <= lead_days with days_left ordering;
  patrol poll due / notify-once-per-expiry decision;
  renew validation order space -> date -> existence,
  including which malformed ledger row surfaces
  first) lives ONLY in the TypeScript core
  ``sidecar/src/contract-expiry.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules
  -- the former Python judgement in
  ``src/ai/contract_expiry.py`` was deleted when this
  contract landed; that module is now a thin adapter
  that extracts typed facts (presence/match booleans,
  date ordinals, lead-day integers, row indices and
  expiry sort ranks) and refills titles,
  counterparties, contract ids, Space values and date
  text locally by index. None of those values cross
  IPC; ledger storage, date parsing and notification
  stay Python.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  due/notify verdict is fabricated. The patrol caller
  already treats a poll failure as best-effort.

Space: ledger ops travel under the request's real
Space envelope (stripped); the patrol poll, which
scans every Space, travels under the global_legacy
envelope. The signed envelope and params space must
match, and the TS core refuses a payload ``space_id``
/ ``contract_expiry_space_id`` that disagrees. The
per-row Space comparison is an extraction outcome
computed against the exact requested Space in Python.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``contract.expiry``; the default client is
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

from src.common.contract_value import (
    contract_error_parts,
    judged_contract_method,
    judged_contract_params,
    judged_contract_space,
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

METHODS = frozenset(
    {"register", "get", "list", "due", "poll", "renew"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "contract-expiry.ts"
)


class ContractExpiryContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ContractExpiryRefusalError(ContractExpiryContractError):
    """The TS contract expiry core refused; ``reason``
    is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_contract_params(params) or {}
        if "index" not in self.params:
            match = re.search(r"\(row (\d+)\)", message or "")
            if match:
                self.params["index"] = int(match.group(1))
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    contract-check c: container space stringified (secret
    included); garbage reads global."""
    return judged_contract_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    contract-check c: unhashable/unknown method, bare/secret
    params, container/100k space all judged."""
    judged_method = judged_contract_method(method, METHODS)
    if judged_method is None:
        raise ContractExpiryContractError("unknown contract expiry method")
    judged_space = judged_contract_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_contract_params(params)
    if judged_params is None:
        raise ContractExpiryContractError("contract expiry params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ContractExpiryContractError(
            "contract expiry core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = contract_error_parts(
        response.get("error"), "contract expiry core refused")
    if parts["name"] == "ContractExpiryCoreError" and parts["reason"]:
        raise ContractExpiryRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ContractExpiryContractError(
        f"{parts['name']}: {parts['message']}")


class ContractExpiryClient:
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
                "contract expiry sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``contract.expiry`` with op = judgement method. A TS refusal is
    mapped back to the envelope; transport failure raises and
    the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # contract-check c: garbage envelope touched sidecar.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "contract expiry op has no IPC envelope without a Space")
        space_id = judged_contract_space(request.get("space_id"))
        method = judged_contract_method(request.get("method"), METHODS)
        params = judged_contract_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "contract expiry op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "contract.expiry",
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
            if match and match.group(1) == "ContractExpiryCoreError":
                return {"ok": False, "error": {
                    "name": "ContractExpiryCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "contract expiry sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "contract expiry sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ContractExpiryClient | None = None


def default_client() -> ContractExpiryClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ContractExpiryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CONTRACT_EXPIRY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ContractExpiryClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ContractExpiryClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ContractExpiryClient | None = None


def resident_test_client() -> ContractExpiryClient:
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
        f'import {{ dispatchContractExpiry }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchContractExpiry(req);"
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
                    "contract expiry resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "contract expiry resident test driver closed")
            return json.loads(line)

    _resident_client = ContractExpiryClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    return default_client().call(
        method, envelope_space_id(space_id), params)
