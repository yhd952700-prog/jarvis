"""Python calling contract for dual-engine speech value core (339A). Judgement in sidecar/src/speech-value-judgement.ts IPC speech.value; Python adapter probes only, only repr-string facts cross IPC, fail closed. Envelope is the global_legacy bucket itself."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.speech_value import (
    judged_speech_method,
    judged_speech_params,
    judged_speech_space,
    speech_error_parts,
)

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    MissingSpaceError,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"segment", "chunk", "setting", "speakers"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "speech-value-judgement.ts"
)


class SpeechValueContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SpeechValueRefusalError(SpeechValueContractError):
    """The TS speech value core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    speech-check: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode;
    garbage reads the global bucket, never repr.
    """
    return judged_speech_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    speech-check: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode,
    huge space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_speech_method(method, METHODS)
    if judged_method is None:
        raise SpeechValueContractError(
            "unknown speech value method")
    judged_space = judged_speech_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_speech_params(params)
    if judged_params is None:
        raise SpeechValueContractError(
            "speech value params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise SpeechValueContractError(
            "speech value core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = speech_error_parts(response.get("error"), "speech value")
    if parts["name"] == "SpeechValueCoreError" and parts["reason"]:
        raise SpeechValueRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise SpeechValueContractError(
        f"{parts['name']}: {parts['message']}")


class SpeechValueClient:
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
                "speech value sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``speech.value`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # speech-check: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type
        # name, except a typed TS refusal mapped to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "speech value op has no IPC envelope without a Space")
        space_id = judged_speech_space(request.get("space_id"))
        method = judged_speech_method(request.get("method"), METHODS)
        params = judged_speech_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "speech value op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "speech.value",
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
                    "SpeechValueCoreError":
                return {"ok": False, "error": {
                    "name": "SpeechValueCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "speech value sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "speech value sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SpeechValueClient | None = None


def default_client() -> SpeechValueClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SpeechValueClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_SPEECH_VALUE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SpeechValueClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SpeechValueClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: SpeechValueClient | None = None


def resident_test_client() -> SpeechValueClient:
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
        f'import {{ dispatchSpeechValue }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchSpeechValue(req);"
        "    process.stdout.write("
        "JSON.stringify({ ok: true, result }) + '\\n');"
        "  } catch (error) {"
        "    process.stdout.write(JSON.stringify({ ok: false,"
        "      error: { name: error.name, message: error.message,"
        "               reason: error.reason, params: error.params } }) + '\\n');"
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
                    "speech value resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "speech value resident test driver closed")
            return json.loads(line)

    _resident_client = SpeechValueClient(transport)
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
    return default_client().call(
        method, space_id, params)
