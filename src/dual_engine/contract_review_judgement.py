"""Python calling contract for the dual-engine
contract review judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The contract review verdicts (formerly in
  ``src/ai/contract_review.py``: the too-short
  text gate, the twelve-category CUAD-subset
  checklist with first-matching-needle selection
  per category, evidence window offsets,
  high-risk grading, not-found categories with
  the high-risk count, and the title truncation
  length) live ONLY in the TypeScript core
  ``sidecar/src/contract-review-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: the stripped-text length, per-needle
  hit offsets with needle lengths, and the title
  length. Contract text, title text and evidence
  excerpts never cross IPC and are refilled
  locally; sha256 and needle search stay Python
  probe work. Output stays review assistance,
  not legal advice.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: the legacy API carries no Space claim, so
calls travel under the ``global_legacy`` envelope.
The TS core refuses a payload ``space_id`` /
``contract_review_space_id`` that disagrees with
the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``contract.review``; the default client is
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

#: Envelope bucket for the unbound legacy API; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"contract_review"})


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    contract-check c: container space stringified (secret
    included); garbage reads global."""
    return judged_contract_space(space_id) or GLOBAL_SPACE


CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "contract-review-judgement.ts"
)


class ContractReviewContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ContractReviewRefusalError(ContractReviewContractError):
    """The TS contract review core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_contract_params(params) or {}
        super().__init__(message or reason)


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
        raise ContractReviewContractError("unknown contract review method")
    judged_space = judged_contract_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_contract_params(params)
    if judged_params is None:
        raise ContractReviewContractError("contract review params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ContractReviewContractError(
            "contract review core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = contract_error_parts(
        response.get("error"), "contract review core refused")
    if parts["name"] == "ContractReviewCoreError" and parts["reason"]:
        raise ContractReviewRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ContractReviewContractError(
        f"{parts['name']}: {parts['message']}")


class ContractReviewClient:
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
                "contract review sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``contract.review`` with op = judgement method. A TS refusal is
    mapped back to the envelope; transport failure raises and
    the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # contract-check c: garbage envelope touched sidecar.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "contract review op has no IPC envelope without a Space")
        space_id = judged_contract_space(request.get("space_id"))
        method = judged_contract_method(request.get("method"), METHODS)
        params = judged_contract_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "contract review op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "contract.review",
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
            if match and match.group(1) == "ContractReviewCoreError":
                return {"ok": False, "error": {
                    "name": "ContractReviewCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "contract review sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "contract review sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ContractReviewClient | None = None


def default_client() -> ContractReviewClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ContractReviewClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CONTRACT_REVIEW_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ContractReviewClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ContractReviewClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ContractReviewClient | None = None


def resident_test_client() -> ContractReviewClient:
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
        f'import {{ dispatchContractReview }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchContractReview(req);"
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
                    "contract review resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "contract review resident test driver closed")
            return json.loads(line)

    _resident_client = ContractReviewClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    given envelope Space. Fail closed; no verdict
    is fabricated locally."""
    return default_client().call(
        method, space_id, params)
