"""Python calling contract for the dual-engine
kernels lifecycle judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The kernels pause/resume drive verdicts (formerly
  in ``src/gateway/kernels.py``
  _drive_kernel_lifecycle: unknown kernel 404,
  factory-only 409, no instance 409 with per-action
  reason selection, illegal state transition 409,
  success done-key selection) live ONLY in the
  TypeScript core
  ``sidecar/src/kernels-lifecycle-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement in
  ``src/gateway/kernels.py`` was deleted when this
  contract landed; that call site is now a thin
  adapter probing the kernel registry in the old
  order (phased, so the accessor is never called
  for an unknown/factory-only kernel and the action
  runs only after a proceed verdict) and extracting
  typed facts only (entry/reason/instance presence
  booleans, pause/resume action literal). Kernel
  name, reason text, lifecycle value and exception
  text never cross IPC; values are refilled locally,
  and registry probes, the action call and HTTP
  shaping stay in Python as the data plane.
- If no transport is available the caller must fail
  closed: the call raises before any action runs
  and no Python fallback decision path runs when
  the core is down -- no kernels verdict is
  fabricated and success is never faked.

Space: whole-machine kernels have no Space owner,
so calls travel under the ``global_legacy``
envelope; the TS core refuses a payload
``space_id`` / ``kernels_lifecycle_space_id`` that
disagrees with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``ops.kernels_lifecycle``; the default client is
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

from src.common.lifecycle_value import (
    judged_kernels_method,
    judged_kernels_params,
    judged_kernels_space,
    kernels_error_parts,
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

METHODS = frozenset({"drive"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "kernels-lifecycle-judgement.ts"
)


class KernelsLifecycleContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class KernelsLifecycleRefusalError(KernelsLifecycleContractError):
    """The TS kernels lifecycle core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_kernels_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket.

    lifecycle-check-c: a container space stringified (secret
    fields included) into the envelope and a huge space rode;
    garbage now reads the global bucket."""
    return judged_kernels_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    lifecycle-check-c: unhashable method crashed, unknown
    method echoed, bare-string params crashed, secret params
    rode. All judged fail-closed, nothing echoes."""
    judged_method = judged_kernels_method(method, METHODS)
    if judged_method is None:
        raise KernelsLifecycleContractError(
            "unknown kernels lifecycle method")
    judged_space = judged_kernels_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_kernels_params(params)
    if judged_params is None:
        raise KernelsLifecycleContractError(
            "kernels lifecycle params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise KernelsLifecycleContractError(
            "kernels lifecycle core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = kernels_error_parts(response.get("error"))
    if parts["name"] == "KernelsLifecycleCoreError" and parts["reason"]:
        raise KernelsLifecycleRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise KernelsLifecycleContractError(
        f"{parts['name']}: {parts['message']}")


class KernelsLifecycleClient:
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
                "kernels lifecycle sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``ops.kernels_lifecycle`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # lifecycle-check-c: garbage envelope fields rode IPC
        # (secret included), a non-mapping outcome crashed,
        # sidecar exceptions echoed raw. Garbage raises before
        # the call (zero sidecar touch); exceptions keep only
        # the type name, typed TS refusal maps to envelope.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "kernels lifecycle op has no IPC envelope "
                "without a Space")
        space_id = judged_kernels_space(request.get("space_id"))
        method = judged_kernels_method(request.get("method"), METHODS)
        params = judged_kernels_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "kernels lifecycle op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "ops.kernels_lifecycle",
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
                    "KernelsLifecycleCoreError":
                return {"ok": False, "error": {
                    "name": "KernelsLifecycleCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "kernels lifecycle sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "kernels lifecycle sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: KernelsLifecycleClient | None = None


def default_client() -> KernelsLifecycleClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = KernelsLifecycleClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_KERNELS_LIFECYCLE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> KernelsLifecycleClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return KernelsLifecycleClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: KernelsLifecycleClient | None = None


def resident_test_client() -> KernelsLifecycleClient:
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
        f'import {{ dispatchKernelsLifecycle }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchKernelsLifecycle(req);"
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
                    "kernels lifecycle resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "kernels lifecycle resident test driver closed")
            return json.loads(line)

    _resident_client = KernelsLifecycleClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    given envelope Space. Fail closed; no verdict
    is fabricated locally."""
    judged_params = judged_kernels_params(params)
    if judged_params is None:
        raise KernelsLifecycleContractError(
            "kernels lifecycle params must be a mapping")
    return default_client().call(method, space_id, judged_params)
