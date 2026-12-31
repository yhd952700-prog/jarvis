"""Python calling contract for the dual-engine
inbox triage core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- External-message triage judgement (rule category
  weights with title/sender hits outweighing text
  hits, tie order spam/system/supplier/inquiry,
  other fallback, reason needle selection, priority
  from instruction-like / inquiry / high hints /
  spam, points plan, draft/todo variant and subject
  truncation plan) lives ONLY in the TypeScript core
  ``sidecar/src/inbox-triage.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/ai/inbox_triage.py`` was deleted when this
  contract landed; that module is now a thin adapter
  that extracts typed facts (per-needle hit location
  codes, high-hint hit booleans, the
  instruction-like outcome, sentence count, title
  presence) and refills reasons, points, draft and
  todo text locally by index/variant. Sender, title,
  text, channel and needle text never cross IPC;
  credential scrubbing, injection inspection and
  sentence splitting stay Python.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  triage verdict is fabricated.

Space: classification has no Space of its own (the
gateway owns Space/owner isolation) and travels
under the global_legacy envelope. The signed
envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``inbox_triage_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``inbox.triage``; the default client is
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

from src.common.failure_value import (
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
    failure_text_or_empty,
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

METHODS = frozenset({"classify"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "inbox-triage.ts"
)


class InboxTriageContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class InboxTriageRefusalError(InboxTriageContractError):
    """The TS inbox triage core refused; ``reason``
    is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = failure_text_or_empty(reason, 128) or "refused"
        self.params = failure_params_or_none(params) or {}
        super().__init__(
            failure_text_or_empty(message) or self.reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    return failure_space_or_none(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged_method = failure_method_or_none(method, METHODS)
    if judged_method is None:
        raise InboxTriageContractError(
            "unknown inbox triage method")
    judged_params = failure_params_or_none(params)
    if judged_params is None:
        raise InboxTriageContractError(
            "inbox triage params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(
            failure_space_or_none(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise InboxTriageContractError(
            "inbox triage core returned a malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = failure_error_parts(response.get("error"))
    if parts["name"] == "InboxTriageCoreError" and parts["reason"]:
        raise InboxTriageRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise InboxTriageContractError(
        f"{parts['name']}: {parts['message']}")


class InboxTriageClient:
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
                "inbox triage sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "inbox triage sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``inbox.triage`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "inbox triage op has no IPC envelope "
                "without a Space"
            )
        space_id = failure_space_or_none(request.get("space_id"))
        if not space_id:
            raise SidecarUnavailableError(
                "inbox triage op has no IPC envelope "
                "without a Space"
            )
        judged_method = failure_method_or_none(
            request.get("method"), METHODS)
        judged_params = failure_params_or_none(request.get("params"))
        if judged_method is None or judged_params is None:
            raise SidecarUnavailableError(
                "inbox triage op is malformed")
        try:
            outcome = sidecar.call(
                "inbox.triage",
                {
                    "space_id": space_id,
                    "op": judged_method,
                    "payload": judged_params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw_message = getattr(exc, "message", exc)
            message = raw_message if isinstance(raw_message, str) \
                else type(exc).__name__
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "InboxTriageCoreError":
                return {"ok": False, "error": {
                    "name": "InboxTriageCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "inbox triage sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "inbox triage sidecar returned a malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: InboxTriageClient | None = None


def default_client() -> InboxTriageClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = InboxTriageClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_INBOX_TRIAGE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> InboxTriageClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return InboxTriageClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: InboxTriageClient | None = None


def resident_test_client() -> InboxTriageClient:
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
        f'import {{ dispatchInboxTriage }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchInboxTriage(req);"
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
                    "inbox triage resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "inbox triage resident test driver closed")
            return json.loads(line)

    _resident_client = InboxTriageClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    return default_client().call(
        method, envelope_space_id(space_id), params)
