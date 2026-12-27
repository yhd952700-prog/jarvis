"""Python calling contract for the dual-engine
model registry judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The model registry query / merge verdicts
  (formerly in ``src/model_gateway/model_registry.py``
  get_by_provider, get_by_status and the list_*
  wrappers, find_by_capability, and
  _merge_disk_models) live ONLY in the TypeScript
  core ``sidecar/src/model-registry-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement was deleted when this
  contract landed; the call site is now a thin
  adapter probing only (index-set order, presence
  and equality, capability truthiness, numeric
  context facts, dict access and truthiness) and
  extracting typed facts only. Model ids, provider,
  status and owner text never cross IPC; the
  adapter refills the exact old values locally per
  verdict. Registration, unregistration, status
  mutation, persistence IO and clocks stay Python
  state surfaces and are not part of this core.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: the model registry is not bound to a Space,
so calls travel under the ``global_legacy``
envelope; the TS core refuses a payload
``space_id`` / ``model_registry_space_id`` that
disagrees with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``model.registry``; the default client is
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
    judged_model_registry_params,
    judged_registry_space,
    registry_error_parts,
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

METHODS = frozenset({
    "select_index", "find_capability", "merge",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "model-registry-judgement.ts"
)


class ModelRegistryContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ModelRegistryRefusalError(ModelRegistryContractError):
    """The TS model registry core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        parts = registry_error_parts({
            "name": "ModelRegistryCoreError", "reason": reason,
            "message": message, "params": params})
        self.reason = parts["reason"] or "refused"
        self.params = parts["params"]
        super().__init__(parts["message"])


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    return judged_registry_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    registry-check-g: method/space/params judged (registry_value
    sole authority, secret-named params dropped); garbage fails
    closed neutrally, never unhashable crash or secret echo. Typed
    fact lists may hold a whole registry, hence the wider item cap.
    """
    judged_method = judged_registry_method(method, METHODS)
    judged_space = judged_registry_space(space_id)
    judged_params = judged_model_registry_params(judged_method, params)
    if judged_method is None or judged_space is None \
            or judged_params is None:
        raise ModelRegistryContractError(
            "model registry request shape invalid")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if type(response) is dict and response.get("ok") is True:
        result = response.get("result")
        if type(result) is not dict:
            raise ModelRegistryContractError(
                "model registry core refused")
        return result
    error = response.get("error") if type(response) is dict else None
    parts = registry_error_parts(error)
    if parts["name"] == "ModelRegistryCoreError" and parts["reason"]:
        raise ModelRegistryRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ModelRegistryContractError(
        "model registry core refused")


class ModelRegistryClient:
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
                "model registry sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from None
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``model.registry`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "model registry op has no IPC envelope")
        space_id = judged_registry_space(request.get("space_id"))
        method = judged_registry_method(request.get("method"), METHODS)
        params = judged_model_registry_params(
            method, request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "model registry op has no IPC envelope")
        try:
            outcome = sidecar.call(
                "model.registry",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", "")) \
                if type(getattr(exc, "message", None)) is str else ""
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "ModelRegistryCoreError":
                parts = registry_error_parts({
                    "name": "ModelRegistryCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})
                return {"ok": False, "error": parts}
            raise SidecarUnavailableError(
                "model registry sidecar unavailable: "
                f"{type(exc).__name__}") from None
        if type(outcome) is not dict \
                or type(outcome.get("outcome")) is not dict:
            raise SidecarUnavailableError(
                "model registry sidecar unavailable: "
                "invalid outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ModelRegistryClient | None = None


def default_client() -> ModelRegistryClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ModelRegistryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_MODEL_REGISTRY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ModelRegistryClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ModelRegistryClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ModelRegistryClient | None = None


def resident_test_client() -> ModelRegistryClient:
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
        f'import {{ dispatchModelRegistry }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchModelRegistry(req);"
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
                    "model registry resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "model registry resident test driver closed")
            return json.loads(line)

    _resident_client = ModelRegistryClient(transport)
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
