"""Python calling contract for the dual-engine
text decode judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The text decode verdicts (formerly
  ``src/common/text_decode.py``: empty input,
  UTF-16 BOM strict decode, utf-8-sig priority,
  the 32-byte / chaos-0.1 detection trust gate,
  GB18030 legacy fallback and fail-closed
  refusal) live ONLY in the TypeScript core
  ``sidecar/src/text-decode-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: truthiness/startswith booleans,
  decode success/error-kind facts, sample length
  and the chaos comparison boolean. Raw bytes,
  decoded text and the detected encoding name
  never cross IPC and are refilled locally;
  charset-normalizer detection and codec decodes
  stay Python probe/executor work.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: text decode calls carry no Space of their
own and travel under the ``global_legacy``
envelope. The TS core refuses a payload
``space_id`` / ``text_decode_space_id`` that
disagrees with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``text.decode``; the default client is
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

from src.common.codec_value import (
    codec_envelope_space,
    codec_error_parts,
    codec_method_or_none,
    codec_params_or_none,
    codec_space_or_none,
    codec_verdict_or_none,
)

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"text_decode"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "text-decode-judgement.ts"
)


class TextDecodeContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class TextDecodeRefusalError(TextDecodeContractError):
    """The TS text decode core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any = None) -> str:
    """Envelope Space: bounded single token, else global bucket."""
    return codec_envelope_space(space_id)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged_method = codec_method_or_none(method, METHODS)
    if judged_method is None:
        raise TextDecodeContractError("unknown text decode method")
    judged_space = GLOBAL_SPACE if space_id is None \
        else codec_space_or_none(space_id)
    if judged_space is None:
        raise TextDecodeContractError("text decode space is invalid")
    judged_params = codec_params_or_none(params)
    if judged_params is None:
        raise TextDecodeContractError("text decode params are invalid")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if type(response) is dict and dict.get(response, "ok") is True:
        return dict.get(response, "result")
    error = dict.get(response, "error") \
        if type(response) is dict else None
    parts = codec_error_parts(error)
    if parts["name"] == "TextDecodeCoreError" and parts["reason"]:
        raise TextDecodeRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise TextDecodeContractError(parts["message"])


class TextDecodeClient:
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
        except Exception as exc:  # transport boundary: fail closed
            raise SidecarUnavailableError(
                "text decode sidecar unavailable: "
                f"{type(exc).__name__}") from None
        verdict = unwrap_response(response)
        judged = codec_verdict_or_none(request["params"], verdict)
        if judged is None:
            raise TextDecodeContractError(
                "text decode verdict is invalid")
        return judged


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``text.decode`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        judged = build_request(
            request.get("method") if type(request) is dict else None,
            request.get("space_id") if type(request) is dict else None,
            request.get("params") if type(request) is dict else None)
        space_id = judged["space_id"]
        try:
            outcome = sidecar.call(
                "text.decode",
                {
                    "space_id": space_id,
                    "op": judged["method"],
                    "payload": judged["params"],
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw = getattr(exc, "message", exc)
            message = raw if type(raw) is str else ""
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "TextDecodeCoreError":
                return {"ok": False, "error": {
                    "name": "TextDecodeCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "text decode sidecar unavailable: "
                f"{type(exc).__name__}") from None
        result = dict.get(outcome, "outcome") \
            if type(outcome) is dict else None
        if codec_verdict_or_none(judged["params"], result) is None:
            raise SidecarUnavailableError(
                "text decode sidecar outcome is invalid")
        return {"ok": True, "result": result}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: TextDecodeClient | None = None


def default_client() -> TextDecodeClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = TextDecodeClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_TEXT_DECODE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> TextDecodeClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return TextDecodeClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: TextDecodeClient | None = None


def resident_test_client() -> TextDecodeClient:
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
        f'import {{ dispatchTextDecode }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchTextDecode(req);"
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
                    "text decode resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "text decode resident test driver closed")
            return json.loads(line)

    _resident_client = TextDecodeClient(transport)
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
        method, space_id, dict(params or {}))
