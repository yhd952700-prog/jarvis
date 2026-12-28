"""Python calling contract for the dual-engine
artifacts-CLI judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The artifacts-CLI verdicts (formerly
  ``src/artifacts/cli.py``: byte-size dash fallback,
  workspace existence gate, by-key lookup/output
  selection, file/usage/cleanup output branches,
  row field shapes, main missing-db/open-error/
  dispatch/handler-outcome selection, in old
  short-circuit order) live ONLY in the TypeScript
  core ``sidecar/src/artifacts-cli-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: truthiness/equality booleans, counts
  and probe error sources. Paths, ids, row text,
  exception text/reprs and display strings never
  cross IPC and are refilled locally; argparse,
  SQLite index access, report aggregation, table
  rendering and printing stay Python probe work.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: artifacts-CLI calls carry no Space claim
(the legacy API has none), so they travel under
the ``global_legacy`` envelope; the TS core
refuses a payload ``space_id`` /
``artifacts_cli_space_id`` that disagrees with
the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``artifacts.cli``; the default client is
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

from src.common.report_value import (
    judged_report_method,
    judged_report_params,
    judged_report_space,
    report_error_parts,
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

METHODS = frozenset({"cli"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "artifacts-cli-judgement.ts"
)


class ArtifactsCliContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ArtifactsCliRefusalError(ArtifactsCliContractError):
    """The TS artifacts_cli core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    Judged (artifact-check): container space previously
    str()-ified its repr (secrets included) into the envelope.
    """
    return judged_report_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    Judged (artifact-check): unhashable/unknown method echoed,
    bare/secret params and container space rode IPC.
    """
    judged_method = judged_report_method(method, METHODS)
    if judged_method is None:
        raise ArtifactsCliContractError(
            "unknown artifacts_cli method")
    judged_params = judged_report_params(params)
    if judged_params is None:
        raise ArtifactsCliContractError(
            "artifacts_cli params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_report_space(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # Judged (artifact-check): non-mapping response/error crashed,
    # container error name/message/reason rode repr into the raise.
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) \
        else None
    parts = report_error_parts(error, "artifacts_cli core refused")
    if parts["name"] == "ArtifactsCliCoreError" and parts["reason"]:
        raise ArtifactsCliRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ArtifactsCliContractError(
        f"{parts['name']}: {parts['message']}")


class ArtifactsCliClient:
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
                "artifacts_cli sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed
            raise SidecarUnavailableError(
                "artifacts_cli sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``artifacts.cli`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # Judged (artifact-check): garbage envelope never reaches
        # the sidecar; malformed outcome crashed KeyError.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "artifacts_cli op has no IPC envelope without a Space")
        space_id = judged_report_space(request.get("space_id"))
        method = judged_report_method(request.get("method"), METHODS)
        params = judged_report_params(request.get("params"))
        if not space_id or method is None or params is None:
            raise SidecarUnavailableError(
                "artifacts_cli op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "artifacts.cli",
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
                    "ArtifactsCliCoreError":
                return {"ok": False, "error": {
                    "name": "ArtifactsCliCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "artifacts_cli sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "artifacts_cli sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ArtifactsCliClient | None = None


def default_client() -> ArtifactsCliClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ArtifactsCliClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_ARTIFACTS_CLI_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ArtifactsCliClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ArtifactsCliClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ArtifactsCliClient | None = None


def resident_test_client() -> ArtifactsCliClient:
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
        f'import {{ dispatchArtifactsCli }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchArtifactsCli(req);"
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
                    "artifacts_cli resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "artifacts_cli resident test driver closed")
            return json.loads(line)

    _resident_client = ArtifactsCliClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    given envelope Space. Fail closed; no verdict
    is fabricated locally."""
    judged_params = judged_report_params(params)
    if judged_params is None:
        raise ArtifactsCliContractError(
            "artifacts_cli params must be a mapping")
    return default_client().call(method, space_id, judged_params)
