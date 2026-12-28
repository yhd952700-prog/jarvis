"""Python calling contract for dual-engine office esign core (312A). Judgement in sidecar/src/office-esign-judgement.ts IPC office.esign; Python adapter probes only, text/amounts never cross IPC, fail closed. Space envelope real, invalid claim global_legacy."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.failure_value import (
    failure_error_parts, failure_method_or_none,
    failure_params_or_none, failure_space_or_none,
    failure_text_or_empty)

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

METHODS = frozenset({"create", "request_approval", "record_approval", "record_external_send", "record_signature", "get", "list"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "office-esign-judgement.ts"
)


class OfficeEsignContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class OfficeEsignRefusalError(OfficeEsignContractError):
    """The TS office esign core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        parts = failure_error_parts(
            {"reason": reason, "message": message,
             "params": params})
        self.reason = parts["reason"] or "unknown_method"
        self.params = parts["params"]
        super().__init__(parts["message"])


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.office_value import space_id_or_none

    return space_id_or_none(space_id) or GLOBAL_SPACE


def _judged_params(params):
    """Exact params or None; cleaning that drops/truncates
    staged facts (secret keys, huge text) refuses whole.

    ci34: esign params are staged facts (phase/ids/digests),
    never content payloads, so strings stay bounded at 8192
    even though the shared params cleaner now preserves long
    content strings for content-carrying cores (ci33)."""
    def _bounded(value, depth=0):
        if depth > 6:
            return False
        if type(value) is str:
            return len(value) <= 8192
        if type(value) is dict:
            return all(_bounded(k, depth + 1)
                       and _bounded(v, depth + 1)
                       for k, v in dict.items(value))
        if type(value) in (list, tuple):
            return all(_bounded(v, depth + 1) for v in value)
        return True

    if params is not None and not _bounded(params):
        return None
    judged = failure_params_or_none(params)
    if judged is None:
        return None
    if params:
        try:
            plain = dict(dict.items(params)) \
                if isinstance(params, dict) else dict(params)
        except Exception:
            return None
        if judged != plain:
            return None
    return judged


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged_method = failure_method_or_none(method, METHODS)
    if judged_method is None:
        raise OfficeEsignContractError(
            "unknown office esign method")
    judged_params = _judged_params(params)
    if judged_params is None:
        raise OfficeEsignContractError(
            "office esign params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(
            failure_space_or_none(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise OfficeEsignContractError(
            "office esign core returned a malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = failure_error_parts(response.get("error"))
    if parts["name"] == "OfficeEsignCoreError" and parts["reason"]:
        raise OfficeEsignRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise OfficeEsignContractError(
        f"{parts['name']}: {parts['message']}")


class OfficeEsignClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        if not callable(self._transport):
            raise SidecarUnavailableError(
                "office esign sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "office esign sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``office.esign`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "office esign op has no IPC envelope "
                "without a Space")
        space_id = failure_space_or_none(request.get("space_id"))
        if not space_id:
            raise SidecarUnavailableError(
                "office esign op has no IPC envelope "
                "without a Space")
        judged_method = failure_method_or_none(
            request.get("method"), METHODS)
        judged_params = _judged_params(request.get("params"))
        if judged_method is None or judged_params is None:
            raise SidecarUnavailableError(
                "office esign op is malformed")
        try:
            outcome = sidecar.call(
                "office.esign",
                {
                    "space_id": space_id,
                    "op": judged_method,
                    "payload": judged_params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw_message = getattr(exc, "message", exc)
            message = raw_message if type(raw_message) is str \
                else type(exc).__name__
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "OfficeEsignCoreError":
                return {"ok": False, "error": {
                    "name": "OfficeEsignCoreError",
                    "reason": failure_text_or_empty(
                        match.group(2), 128) or None,
                    "message": failure_text_or_empty(
                        match.group(3)) or "office esign core refused"}}
            raise SidecarUnavailableError(
                "office esign sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "office esign sidecar returned a malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: OfficeEsignClient | None = None


def default_client() -> OfficeEsignClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = OfficeEsignClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_OFFICE_ESIGN_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> OfficeEsignClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return OfficeEsignClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: OfficeEsignClient | None = None


def resident_test_client() -> OfficeEsignClient:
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
        f'import {{ dispatchOfficeEsign }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchOfficeEsign(req);"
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
                    "office esign resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "office esign resident test driver closed")
            return json.loads(line)

    _resident_client = OfficeEsignClient(transport)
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
