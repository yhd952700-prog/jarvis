"""Python calling contract for the dual-engine
chat navigation judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Chat navigation judgement (explicit open/show
  intent required, then the first page in
  catalogue order whose trigger phrases hit
  wins; Operations precedes Overview so the
  enterprise overview is never swallowed by the
  plain overview; no intent, no text or no hit
  never navigates) lives ONLY in the TypeScript
  core ``sidecar/src/chat-nav.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/gateway/chat_nav.py`` was deleted when
  this contract landed; that module is now a thin
  adapter that extracts typed facts (has_text /
  open_hint booleans, per-page phrase-hit
  booleans) and refills page_id/hash/title
  locally. The user's chat text, the phrase
  catalogue and titles never cross IPC.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  navigation verdict is fabricated.

Space: chat navigation is owner-global (the
gateway owns the owner gate) and travels under
the global_legacy envelope. The signed envelope
and params space must match, and the TS core
refuses a payload ``space_id`` /
``chat_nav_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``chat.nav``; the default client is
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

from src.common.chat_value import (
    chat_nav_envelope_space,
    chat_nav_error_parts,
    chat_nav_method_or_none,
    chat_nav_params_or_none,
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

METHODS = frozenset({"resolve"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "chat-nav.ts"
)


class ChatNavContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ChatNavMissingSpaceError(
        ChatNavContractError, MissingSpaceError):
    """Explicit garbage Space refused (chat check c)."""


class ChatNavRefusalError(ChatNavContractError):
    """The TS chat nav core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Garbage (container/overlong/whitespace-bearing) reads the
    global bucket, never a stringified repr (chat check c).
    """
    return chat_nav_envelope_space(space_id)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    Method/space/params are judged (chat_value sole
    authority): garbage refuses neutrally, secret-named
    params drop, nothing echoes.
    """
    judged_method = chat_nav_method_or_none(method, METHODS)
    if judged_method is None:
        raise ChatNavContractError("unknown chat nav method")
    judged_space = chat_nav_envelope_space(space_id)
    if judged_space == GLOBAL_SPACE and not (
            space_id is None or space_id == ""
            or (type(space_id) is str
                and space_id.strip() == GLOBAL_SPACE)):
        # An explicit garbage space is refused, not silently
        # rebucketed; only blank/global reads the bucket.
        # (Client/judge envelope-judge first, so their garbage
        # space arrives here already as the global bucket.)
        raise ChatNavMissingSpaceError("space_id is required")
    judged_params = chat_nav_params_or_none(params)
    if judged_params is None:
        raise ChatNavContractError("chat nav params malformed")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Any) -> Any:
    if type(response) is not dict:
        raise ChatNavContractError("chat nav response malformed")
    ok = dict.get(response, "ok")
    if ok is True:
        return dict.get(response, "result")
    if ok is not False:
        raise ChatNavContractError("chat nav response malformed")
    parts = chat_nav_error_parts(dict.get(response, "error"))
    if parts["name"] == "ChatNavCoreError" and parts["reason"]:
        raise ChatNavRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ChatNavContractError("chat nav core refused")


class ChatNavClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(
            method, envelope_space_id(space_id), params)
        try:
            response = self._transport(request)
        except Exception as exc:
            # Transport boundary: fail closed, typed, and only
            # the exception type name rides -- never raw text.
            raise SidecarUnavailableError(
                "chat nav sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``chat.nav`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # Garbage request shapes never reach the sidecar.
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "chat nav request malformed")
        raw_space = dict.get(request, "space_id")
        space_id = chat_nav_envelope_space(raw_space)
        if space_id == GLOBAL_SPACE and not (
                type(raw_space) is str
                and raw_space.strip() == GLOBAL_SPACE):
            raise SidecarUnavailableError(
                "chat nav op has no IPC envelope "
                "without a Space"
            )
        method = chat_nav_method_or_none(
            dict.get(request, "method"), METHODS)
        params = chat_nav_params_or_none(
            dict.get(request, "params"))
        if method is None or params is None:
            raise SidecarUnavailableError(
                "chat nav request malformed")
        try:
            outcome = sidecar.call(
                "chat.nav",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            try:
                message = getattr(exc, "message", None)
                if type(message) is not str:
                    message = str(exc)
            except Exception:
                message = ""
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "ChatNavCoreError":
                parts = chat_nav_error_parts({
                    "name": "ChatNavCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})
                if parts["reason"]:
                    return {"ok": False, "error": {
                        "name": "ChatNavCoreError",
                        "reason": parts["reason"],
                        "message": parts["message"]}}
            raise SidecarUnavailableError(
                "chat nav sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if type(outcome) is not dict \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "chat nav sidecar outcome malformed")
        return {"ok": True,
                "result": dict.get(outcome, "outcome")}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ChatNavClient | None = None


def default_client() -> ChatNavClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ChatNavClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_CHAT_NAV_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ChatNavClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ChatNavClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ChatNavClient | None = None


def resident_test_client() -> ChatNavClient:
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
        f'import {{ dispatchChatNav }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchChatNav(req);"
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
                    "chat nav resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "chat nav resident test driver closed")
            return json.loads(line)

    _resident_client = ChatNavClient(transport)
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
