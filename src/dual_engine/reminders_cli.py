"""Python calling contract for the dual-engine
reminders CLI judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Reminders CLI judgement (list collection ordering
  sort-then-reverse, status labels with the
  missed-vs-completed delivery-count distinction,
  repeat labels, active gate, counts aggregate,
  failures failed+unknown merge ordering by
  delivery id descending with limit slice and
  status/title-source labels, dead-letter job/user
  filtering, title fallback and ordering by
  dead-lettered time descending with limit slice,
  history ordering by id descending with limit
  slice and status/ack labels, --limit
  positive-int gate) lives ONLY in the TypeScript
  core ``sidecar/src/reminders-cli-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/tasks/reminders_cli.py`` was deleted when
  this contract landed; that call site is now a
  thin adapter extracting typed facts
  (equality/truthiness/lookup probe outcomes,
  sort-key ranks and numeric facts, int conversion
  outcomes, limit index probes). Argparse
  registration/dispatch, SQLite store queries,
  local timezone formatting and text/JSON
  rendering stay Python data plane; reminder
  titles, user ids and error text never cross IPC
  and are refilled locally.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  reminder verdict is fabricated.

Space: reminders CLI judgement travels under the
global_legacy envelope (the reminders CLI is
owner-global at this seam). The signed envelope
and params space must match, and the TS core
refuses a payload ``space_id`` /
``reminders_cli_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``reminders.cli``; the default client is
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
    "list", "failures", "dead", "history", "limit",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "reminders-cli-judgement.ts"
)


class RemindersCliContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RemindersCliRefusalError(RemindersCliContractError):
    """The TS reminders cli core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: only bounded single-token honoured,
    container/unbounded reads global bucket (no repr riding)."""
    from src.common.reminder_value import (
        judged_reminder_contract_space)
    return judged_reminder_contract_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.reminder_value import (
        judged_reminder_contract_space, judged_reminder_method,
        judged_reminder_params)
    judged_method = judged_reminder_method(method, METHODS)
    if judged_method is None:
        raise RemindersCliContractError(
            "unknown reminders cli method")
    judged_params = judged_reminder_params(params)
    if judged_params is None:
        raise RemindersCliContractError(
            "reminders cli params malformed")
    return {
        "method": judged_method,
        "space_id": require_space_id(
            judged_reminder_contract_space(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.reminder_value import reminder_cli_error_parts
    if not isinstance(response, Mapping):
        raise RemindersCliContractError(
            "reminders cli response malformed")
    if response.get("ok") is True:
        return response.get("result")
    parts = reminder_cli_error_parts(response.get("error"))
    if parts["name"] == "RemindersCliCoreError" and parts["reason"]:
        raise RemindersCliRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise RemindersCliContractError(
        f"{parts['name']}: {parts['message']}")


class RemindersCliClient:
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
                "reminders cli sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``reminders.cli`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.reminder_value import (
            judged_reminder_contract_space, judged_reminder_method,
            judged_reminder_params, reminder_cli_error_parts)
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "reminders cli envelope malformed")
        space_id = judged_reminder_contract_space(
            request.get("space_id"))
        method = judged_reminder_method(request.get("method"), METHODS)
        params = judged_reminder_params(request.get("params"))
        if not space_id or method is None or params is None:
            raise SidecarUnavailableError(
                "reminders cli envelope malformed")
        try:
            outcome = sidecar.call(
                "reminders.cli",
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
                    "RemindersCliCoreError":
                parts = reminder_cli_error_parts({
                    "name": "RemindersCliCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})
                return {"ok": False, "error": {
                    "name": "RemindersCliCoreError",
                    "reason": parts["reason"],
                    "message": parts["message"]}}
            raise SidecarUnavailableError(
                "reminders cli sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "reminders cli sidecar outcome malformed")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: RemindersCliClient | None = None


def default_client() -> RemindersCliClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = RemindersCliClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_REMINDERS_CLI_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> RemindersCliClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return RemindersCliClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: RemindersCliClient | None = None


def resident_test_client() -> RemindersCliClient:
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
        f'import {{ dispatchRemindersCli }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchRemindersCli(req);"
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
                    "reminders cli resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "reminders cli resident test driver closed")
            return json.loads(line)

    _resident_client = RemindersCliClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    from src.common.reminder_value import judged_reminder_params
    judged = judged_reminder_params(params)
    if judged is None:
        raise RemindersCliContractError(
            "reminders cli params malformed")
    return default_client().call(
        method, envelope_space_id(space_id), judged)
