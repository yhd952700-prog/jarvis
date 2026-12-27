"""Python calling contract for the dual-engine
multipart-form judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Multipart-form judgement (the fail-closed
  validation gate in ``src/common/multipart_form.py``:
  empty field set, per-field name / value-kind /
  filename / content-type shape checks in legacy
  order, and the top-level Content-Disposition
  filename NUL gate) lives ONLY in the TypeScript
  core ``sidecar/src/multipart-form-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement that rule -- the
  former Python judgement (the _validate checks, the
  empty-set gate, the content-type shape regex and
  the disposition NUL check) in
  ``src/common/multipart_form.py`` was deleted when
  this contract landed; that call site is now a thin
  adapter probing in the old order staged per field
  (attribute access, truthiness, the legacy
  containment scans, the strip() call, then a
  character-class skeleton of the stripped
  content_type) and extracting typed facts only
  (phase, presence/kind facts, skeleton, probe-error
  source). Field names, filenames, values and
  content-type text themselves never cross IPC.
  requests-toolbelt encoding and the disposition
  percent-encoding stay local as the data plane.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  pass verdict is fabricated and no form is encoded
  on a fabricated pass.

Space: multipart-form judgement travels under the
global_legacy envelope (a form shape carries no
Space data); the signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``multipart_form_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``multipart.form``; the default client is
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
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)
from src.common.upload_value import (
    judged_upload_method,
    judged_upload_params,
    judged_upload_space,
    multipart_verdict_or_none,
    upload_error_parts,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"multipart_form_judgement"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "multipart-form-judgement.ts"
)


class MultipartFormContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MultipartFormRefusalError(MultipartFormContractError):
    """The TS multipart form core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    return judged_upload_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged = judged_upload_method(method, METHODS)
    if judged is None:
        raise MultipartFormContractError(
            "unknown multipart form method")
    cleaned = judged_upload_params(params)
    if cleaned is None:
        raise MultipartFormContractError(
            "multipart form params must be a mapping")
    return {
        "method": judged,
        "space_id": require_space_id(
            judged_upload_space(space_id)),
        "params": cleaned,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if type(response) is not dict:
        raise MultipartFormContractError(
            "multipart form core returned a malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = upload_error_parts(response.get("error"), "multipart form")
    if parts["name"] == "MultipartFormCoreError" and parts["reason"]:
        raise MultipartFormRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise MultipartFormContractError(
        f"{parts['name']}: {parts['message']}")


class MultipartFormClient:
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
                "multipart form sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from None
        result = unwrap_response(response)
        verdict = multipart_verdict_or_none(
            request["params"].get("phase"), result)
        if verdict is None:
            raise MultipartFormContractError(
                "multipart form core returned a malformed verdict")
        return verdict


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``multipart.form`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = judged_upload_space(
            request.get("space_id") if type(request) is dict
            else None) or ""
        if not space_id:
            raise SidecarUnavailableError(
                "multipart form op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "multipart.form",
                {
                    "space_id": space_id,
                    "op": judged_upload_method(
                        request.get("method"), METHODS),
                    "payload": judged_upload_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "MultipartFormCoreError":
                return {"ok": False, "error": {
                    "name": "MultipartFormCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "multipart form sidecar unavailable: "
                f"{type(exc).__name__}") from None
        if type(outcome) is not dict or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "multipart form sidecar returned a "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MultipartFormClient | None = None


def default_client() -> MultipartFormClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MultipartFormClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_MULTIPART_FORM_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MultipartFormClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MultipartFormClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: MultipartFormClient | None = None


def resident_test_client() -> MultipartFormClient:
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
        f'import {{ dispatchMultipartForm }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchMultipartForm(req);"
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
                    "multipart form resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "multipart form resident test driver closed")
            return json.loads(line)

    _resident_client = MultipartFormClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    return default_client().call(
        method, GLOBAL_SPACE, params)
