"""remote value judgement calling contract (network-check-b).

Judgement lives ONLY in the TS core ``sidecar/src/remote-value-judgement.ts``
(IPC ``remote.value``); this module is a shape/adapter layer over
the shared dual-engine contract sole authority
(``contract.py``). The former copied adapter took container
spaces (repr, secret included) into the envelope, crashed
on unhashable methods and bare-string params, echoed
unknown methods and transport errors, rode secret-named
params into IPC and crashed/repr-rode on garbage
responses (network-check-b probes); the caller also
trusted tampered verdicts (port 99999, timeout nan). Garbage now fails
closed neutrally; no verdict is fabricated locally.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.remote_value import remote_verdict_or_none

from .computer import SidecarUnavailableError, Transport
from .contract import (
    CoreClient,
    CoreContract,
    CoreContractError,
    CoreRefusalError,
    GLOBAL_SPACE,
    build_request as _build_request,
    default_ts_core_path as _default_ts_core_path,
    envelope_space_id,
    make_default_client,
    oneshot_client as _oneshot_client,
    sidecar_core_path,
    sidecar_transport as _sidecar_transport,
    supervisor_transport,
    unwrap_response as _unwrap_response,
)

_PUBLIC_RE_EXPORTS = (GLOBAL_SPACE, envelope_space_id,
                      SidecarUnavailableError)

METHODS = frozenset({"listen_port", "probe_timeout"})

CORE_PATH = sidecar_core_path("remote-value-judgement.ts")


class RemoteValueContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RemoteValueRefusalError(RemoteValueContractError, CoreRefusalError):
    """The TS core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.params = {}
        super().__init__(reason, message)


_SPEC = CoreContract(
    label="remote value",
    ipc_method="remote.value",
    ts_error_name="RemoteValueCoreError",
    methods=METHODS,
    contract_error=RemoteValueContractError,
    refusal_error=RemoteValueRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_REMOTE_VALUE_TS_CORE",
)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    return _build_request(_SPEC, method, space_id, params)


def unwrap_response(response: Mapping[str, Any]) -> Any:
    return _unwrap_response(_SPEC, response)


class RemoteValueClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: RemoteValueClient | None = None


def default_client() -> RemoteValueClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, RemoteValueClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> RemoteValueClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, RemoteValueClient)


_resident_client: RemoteValueClient | None = None


def resident_test_client() -> RemoteValueClient:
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
        f'import {{ dispatchRemoteValue }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchRemoteValue(req);"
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
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace")
    atexit.register(proc.terminate)
    lock = threading.Lock()

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        with lock:
            if proc.poll() is not None or proc.stdin is None \
                    or proc.stdout is None:
                raise SidecarUnavailableError(
                    "remote value resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "remote value resident test driver closed")
            return json.loads(line)

    _resident_client = RemoteValueClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    verdict = remote_verdict_or_none(
        method, default_client().call(method, space_id, params),
        params if isinstance(params, dict) else None)
    if verdict is None:
        raise RemoteValueContractError(
            "remote value core malformed verdict")
    return verdict
