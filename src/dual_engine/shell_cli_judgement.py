"""Python calling contract for the dual-engine
shell CLI judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Shell CLI judgement (execute empty / record /
  unknown / call selection with handler exception
  wrapping, help target selection and category
  grouping with alias dedupe and sorting, history
  limit handling with Python slice semantics, set
  usage gate, agent/memory/health unimplemented
  help vs not_implemented selection, handle
  dispatch and exit-code selection, and the
  status / vars / exit / echo / clear / time /
  info / whoami / version result shapes) lives
  ONLY in the TypeScript core
  ``sidecar/src/shell-cli-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/cli/shell_commands.py`` was deleted when
  this contract landed; that call site is now a
  thin adapter extracting typed facts (probe
  outcomes, counts, equality tokens, sort ranks).
  The command registry data, argparse
  registration, REPL input/output and
  brand/version/clock/id probes stay Python data
  plane; the user's command text, arguments,
  variable values and history originals never
  cross IPC and are refilled locally, and a probe
  exception is re-raised locally from the source
  the TS core selects.
- If no transport is available the caller must
  fail closed: the call raises and no Python
  fallback decision path runs when the core is
  down -- no shell CLI verdict is fabricated.

Space: shell CLI judgement travels under the
global_legacy envelope (the shell surface is
owner-global at this seam). The signed envelope
and params space must match, and the TS core
refuses a payload ``space_id`` /
``shell_cli_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``shell.cli``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.shell_cli_value import (
    judged_shell_cli_method,
    judged_shell_cli_params,
    judged_shell_cli_space,
    shell_cli_error_parts,
    shell_cli_verdict_or_none,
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
    "execute_plan",
    "execute_wrap",
    "help",
    "history",
    "set",
    "unimplemented",
    "assemble",
    "handle_plan",
    "handle_outcome",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "shell-cli-judgement.ts"
)


class ShellCliContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ShellCliRefusalError(ShellCliContractError):
    """The TS shell-cli core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    shell-check-d: container space stringified (secret
    included) into the envelope and huge space rode; garbage
    reads the global bucket, never repr.
    """
    return judged_shell_cli_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    shell-check-d: unhashable method crashed, unknown method
    echoed, bare params crashed, secret params and huge space
    rode. All judged fail-closed, no echo.
    """
    judged_method = judged_shell_cli_method(method, METHODS)
    if judged_method is None:
        raise ShellCliContractError("unknown shell-cli method")
    judged_space = judged_shell_cli_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_shell_cli_params(params)
    if judged_params is None:
        raise ShellCliContractError(
            "shell-cli params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ShellCliContractError(
            "shell-cli core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = shell_cli_error_parts(response.get("error"))
    if parts["name"] == "ShellCliCoreError" and parts["reason"]:
        raise ShellCliRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ShellCliContractError(
        f"{parts['name']}: {parts['message']}")


class ShellCliClient:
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
                "shell-cli sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        verdict = unwrap_response(response)
        # shell-check-e: verdict backfill judged against the
        # staged facts; garbage refuses neutrally.
        if shell_cli_verdict_or_none(
                request["method"], request["params"],
                verdict) is None:
            raise ShellCliContractError(
                "shell-cli core refused: malformed verdict")
        return verdict


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``shell.cli`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "shell-cli op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_shell_cli_space(request.get("space_id"))
        method = judged_shell_cli_method(request.get("method"), METHODS)
        params = judged_shell_cli_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "shell-cli op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "shell.cli",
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
                    "ShellCliCoreError":
                return {"ok": False, "error": {
                    "name": "ShellCliCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "shell-cli sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "shell-cli sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ShellCliClient | None = None


def default_client() -> ShellCliClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ShellCliClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_SHELL_CLI_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ShellCliClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ShellCliClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ShellCliClient | None = None


def resident_test_client() -> ShellCliClient:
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
        f'import {{ dispatchShellCli }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchShellCli(req);"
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
                    "shell-cli resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "shell-cli resident test driver closed")
            return json.loads(line)

    _resident_client = ShellCliClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    judged_params = judged_shell_cli_params(params)
    if judged_params is None:
        raise ShellCliContractError(
            "shell-cli params must be a mapping")
    return default_client().call(
        method, GLOBAL_SPACE, judged_params)
