"""Python calling contract for the dual-engine
document limits judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Document generation limit/structure judgement
  (title empty/200 chars, paragraphs 200/5000,
  table 500 rows/32 cols/5000-char cells, sheets
  1..20, sheet name 31 chars and bad-char set with
  the SheetN default plan and duplicate refusal,
  per sheet 5000 rows/64 cols/5000-char text cells
  with number/boolean/null passthrough, slides
  100, per-slide title gate, bullets 50/5000, and
  the validation-versus-engine-check ordering)
  lives ONLY in the TypeScript core
  ``sidecar/src/document-limits.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/documents/generate.py`` was deleted when
  this contract landed; that module is now a thin
  adapter that extracts typed facts (stripped
  lengths, counts, cell kinds reduced to lengths,
  a bad-char boolean, opaque sheet-name codes,
  extraction error markers) and refills document
  text locally. Title, paragraph, table, sheet
  name and bullet text never cross IPC;
  reportlab/openpyxl/python-pptx generation and
  str() conversion extraction stay Python.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  document is fabricated.

Space: document generation has no Space of its own
(the gateway owns account/Space isolation) and
travels under the global_legacy envelope. The
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``document_limits_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``documents.limits``; the default client is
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

from src.common.document_value import (
    document_error_parts,
    document_verdict_or_none,
    judged_document_method,
    judged_document_params,
    judged_document_refusal_params,
    judged_document_refusal_reason,
    judged_document_space,
)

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

METHODS = frozenset({
    "pdf", "xlsx_count", "xlsx_sheets",
    "pptx_head", "pptx_slides",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "document-limits.ts"
)


class DocumentLimitsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DocumentLimitsRefusalError(DocumentLimitsContractError):
    """The TS document limits core refused; ``reason``
    is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = judged_document_refusal_reason(reason)
        self.params = judged_document_refusal_params(
            dict(params) if type(params) is dict else {})
        message = message if type(message) is str else self.reason
        if "index" not in self.params:
            match = re.search(r"\(row (\d+)\)", message or "")
            if match:
                self.params["index"] = int(match.group(1))
        for key in ("sheet", "row"):
            if key not in self.params:
                match = re.search(r"\(" + key + r" (\d+)\)",
                                  message or "")
                if match:
                    self.params[key] = int(match.group(1))
        if "stage" not in self.params:
            match = re.search(r"\(stage=(\w+)\)", message or "")
            if match:
                self.params["stage"] = match.group(1)
        if "use_default" not in self.params:
            match = re.search(r"\(use_default=(true|false)\)",
                              message or "")
            if match:
                self.params["use_default"] = match.group(1) == "true"
        from src.common.redaction import contains_secret
        if contains_secret(message):
            message = "document limits core refused"
        super().__init__(message[:2000] or self.reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    return judged_document_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged = judged_document_method(method, METHODS)
    if judged is None:
        raise DocumentLimitsContractError(
            "unknown document limits method")
    cleaned = judged_document_params(params)
    if cleaned is None:
        raise DocumentLimitsContractError(
            "document limits params must be a mapping")
    return {
        "method": judged,
        "space_id": require_space_id(
            judged_document_space(space_id)),
        "params": cleaned,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if type(response) is not dict:
        raise DocumentLimitsContractError(
            "document limits core returned a malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = document_error_parts(response.get("error"))
    if parts["name"] == "DocumentLimitsCoreError" and parts["reason"]:
        raise DocumentLimitsRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise DocumentLimitsContractError(
        f"{parts['name']}: {parts['message']}")


class DocumentLimitsClient:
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
                "document limits sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from None
        result = unwrap_response(response)
        verdict = document_verdict_or_none(
            request["method"], result, facts=request["params"])
        if verdict is None:
            raise DocumentLimitsContractError(
                "document limits core returned a malformed verdict")
        return verdict


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``documents.limits`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = judged_document_space(
            request.get("space_id") if type(request) is dict
            else None) or ""
        if not space_id:
            raise SidecarUnavailableError(
                "document limits op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "documents.limits",
                {
                    "space_id": space_id,
                    "op": judged_document_method(
                        request.get("method"), METHODS),
                    "payload": judged_document_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "DocumentLimitsCoreError":
                return {"ok": False, "error": {
                    "name": "DocumentLimitsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "document limits sidecar unavailable: "
                f"{type(exc).__name__}") from None
        if type(outcome) is not dict or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "document limits sidecar returned a "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DocumentLimitsClient | None = None


def default_client() -> DocumentLimitsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DocumentLimitsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_DOCUMENT_LIMITS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DocumentLimitsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DocumentLimitsClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: DocumentLimitsClient | None = None


def resident_test_client() -> DocumentLimitsClient:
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
        f'import {{ dispatchDocumentLimits }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchDocumentLimits(req);"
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
                    "document limits resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "document limits resident test driver closed")
            return json.loads(line)

    _resident_client = DocumentLimitsClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    cleaned = judged_document_params(params)
    if cleaned is None:
        raise DocumentLimitsContractError(
            "document limits params must be a mapping")
    # Explicitly unbound (None/"") rides the legacy global
    # bucket; a garbage Space must fail closed, never silently
    # downgrade to global (document-check d).
    if space_id is not None \
            and not (type(space_id) is str and space_id == "") \
            and judged_document_space(space_id) is None:
        raise DocumentLimitsContractError(
            "document limits space is invalid")
    return default_client().call(
        method, envelope_space_id(space_id), cleaned)
