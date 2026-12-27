"""Python calling contract for the dual-engine
perception judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Perception judgement (text entity/state, OCR
  entity/state and mean line confidence, audio
  entity/state/confidence, video frame-text dedupe
  and first-seen timeline order, multi-source
  combine part selection and overall state,
  modality availability derivation, perceiver kind
  selection, stub verdict, video frame clamp)
  lives ONLY in the TypeScript core
  ``sidecar/src/perception-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/perception.py`` was deleted when this
  contract landed; that module is now a thin
  adapter that extracts typed facts (word counts,
  keyword hit counts, text presence, line
  confidence values, frame times with opaque
  text-group indices, state/modality equality
  probes, engine availability booleans). Raw
  content, keywords, engine names and file names
  never cross IPC.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  observation verdict is fabricated.

Space: perception judgement is owner-global and
travels under the global_legacy envelope. The
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``perception_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``perception.judgement``; the default client is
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

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({
    "text", "ocr", "audio", "video", "combine", "status",
    "perceiver", "stub", "video_clamp",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "perception-judgement.ts"
)


class PerceptionContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class PerceptionRefusalError(PerceptionContractError):
    """The TS perception core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Non-string space ids never repr-ride into the envelope."""
    if not isinstance(space_id, str):
        return GLOBAL_SPACE
    return space_id.strip() or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if not isinstance(method, str) or method not in METHODS:
        raise PerceptionContractError("unknown perception method")
    if params is not None and not isinstance(params, Mapping):
        raise PerceptionContractError("perception params not an object")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.perception_value import error_text

    if not isinstance(response, Mapping):
        raise PerceptionContractError("perception response not an object")
    if response.get("ok") is True:
        result = response.get("result")
        if not isinstance(result, Mapping):
            raise PerceptionContractError(
                "perception result not an object")
        return dict(result)
    error = response.get("error")
    if not isinstance(error, Mapping):
        raise PerceptionContractError("perception core refused")
    name = error_text(error.get("name"), 64) or "Error"
    message = error_text(error.get("message")) \
        or "perception core refused"
    reason = error.get("reason")
    if name == "PerceptionCoreError" \
            and isinstance(reason, str) and reason:
        params = error.get("params")
        raise PerceptionRefusalError(
            error_text(reason, 64), message,
            params if isinstance(params, Mapping) else None)
    raise PerceptionContractError(f"{name}: {message}")


class PerceptionClient:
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
                f"perception sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``perception.judgement`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "perception op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "perception.judgement",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "PerceptionCoreError":
                return {"ok": False, "error": {
                    "name": "PerceptionCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "perception sidecar unavailable: "
                f"{message}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "perception sidecar outcome malformed")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: PerceptionClient | None = None


def default_client() -> PerceptionClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = PerceptionClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_DIFFICULTY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> PerceptionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return PerceptionClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: PerceptionClient | None = None


def resident_test_client() -> PerceptionClient:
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
        f'import {{ dispatchPerception }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchPerception(req);"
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
                    "perception resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "perception resident test driver closed")
            return json.loads(line)

    _resident_client = PerceptionClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    return default_client().call(
        method, envelope_space_id(space_id), dict(params or {}))
