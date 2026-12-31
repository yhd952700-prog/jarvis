"""Python calling contract for the dual-engine
registry field judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Workbench registry field validation (mascot
  avatar_id whitelist with the chief-only
  jarvis-family-00 gate, and memory_scope
  whitelist with the private default) lives ONLY
  in the TypeScript core
  ``sidecar/src/registry-field-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/workbench/store.py``
  (validate_avatar_id and validate_memory_scope)
  was deleted when this contract landed; those
  call sites are now thin adapters that extract
  typed facts (empty/custom/mascot/chief and
  empty/known-scope equality probes, the
  allow_chief boolean, conversion and probe error
  steps). The avatar_id and memory_scope values
  themselves never cross IPC; the cleaned value
  and the error message are refilled locally.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  registry verdict is fabricated and no Bot is
  created or patched.

Space: registry field validation is owner-global
at this seam (the Bot row carries its own
company/space ids; this judgement does not) and
travels under the global_legacy envelope. The
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``registry_fields_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``registry.fields``; the default client is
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

from src.common.registry_value import (
    judged_registry_method,
    judged_registry_params,
    judged_registry_space,
    registry_error_parts,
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

METHODS = frozenset({
    "avatar_id", "memory_scope",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "registry-field-judgement.ts"
)


class RegistryFieldsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RegistryFieldsRefusalError(RegistryFieldsContractError):
    """The TS registry field core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    registry-check-e: container/huge space rode IPC; garbage
    now reads the global bucket."""
    return judged_registry_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    registry-check-e: unhashable/unknown method, bare-string
    params, secret params, container/huge space all judged
    fail-closed, nothing echoes; typed facts survive."""
    judged_method = judged_registry_method(method, METHODS)
    if judged_method is None:
        raise RegistryFieldsContractError(
            "unknown registry field method")
    judged_space = judged_registry_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_registry_params(params)
    if judged_params is None:
        raise RegistryFieldsContractError(
            "registry field params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise RegistryFieldsContractError(
            "registry field core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = registry_error_parts(response.get("error"))
    if parts["name"] == "RegistryFieldsCoreError" and parts["reason"]:
        raise RegistryFieldsRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise RegistryFieldsContractError(
        f"{parts['name']}: {parts['message']}")


class RegistryFieldsClient:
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
                "registry field sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``registry.fields`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # registry-check-e: garbage envelope rode IPC, non-mapping
        # outcome crashed, exceptions echoed raw. Garbage raises
        # before the call (zero sidecar touch); typed TS refusal
        # maps to envelope, other exceptions keep type name only.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "registry field op has no IPC envelope "
                "without a Space")
        space_id = judged_registry_space(request.get("space_id"))
        method = judged_registry_method(request.get("method"), METHODS)
        params = judged_registry_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "registry field op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "registry.fields",
                {"space_id": space_id, "op": method,
                 "payload": params},
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "RegistryFieldsCoreError":
                return {"ok": False, "error": {
                    "name": "RegistryFieldsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "registry field sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "registry field sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: RegistryFieldsClient | None = None


def default_client() -> RegistryFieldsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = RegistryFieldsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_REGISTRY_FIELDS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> RegistryFieldsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return RegistryFieldsClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: RegistryFieldsClient | None = None


def resident_test_client() -> RegistryFieldsClient:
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
        f'import {{ dispatchRegistryFields }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchRegistryFields(req);"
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
                    "registry field resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "registry field resident test driver closed")
            return json.loads(line)

    _resident_client = RegistryFieldsClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    judged_params = judged_registry_params(params)
    if judged_params is None:
        raise RegistryFieldsContractError(
            "registry field params must be a mapping")
    verdict = default_client().call(
        method, envelope_space_id(space_id), judged_params)
    if not isinstance(verdict, Mapping):
        raise RegistryFieldsContractError(
            "registry field core refused: malformed verdict")
    return dict(verdict)
