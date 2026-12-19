"""Python calling contract for the dual-engine message pages core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Thread message-page judgement (exclusive ``before`` cursor with
  the page_size+1 probe, around half-window + coveredThroughSeq,
  olderCursor, role mapping, ThreadMessage skeleton shape) lives
  ONLY in the TypeScript core ``sidecar/src/message-pages.ts``,
  ported from Rakazo (Apache-2.0, commit
  1cf4ae3349e602973d8212eb30edb941a26698b3,
  apps/api/src/threads/thread-message-pages.ts loadMessagePage;
  directory licence apps/api/package.json Apache-2.0 + root
  LICENSE/NOTICE). This module deliberately does NOT reimplement
  any of those rules -- the former Python judgement in
  ``src/integrations/rakazo/message_pages.py`` was deleted when
  this contract landed; that module is now the adapter over this
  client.
- Python owns the transcript store, principal isolation and SQL
  pre-limiting; it passes a row skeleton (seq/id/role/created_at,
  never message content) in and fills the text block by seq from
  its own rows -- a mechanical join, not a judgement.
- If no transport is available the caller must fail closed: the
  adapter raises ``MessagePageError`` -- never a fabricated empty
  page and no Python fallback decision path when the core is down.

Space: the chat-history caller is principal-isolated in SQL and
carries no real ``space_id``; an explicitly unbound call uses the
existing ``global_legacy`` bucket (src/ai/runtime_scope.py
GLOBAL_SPACE) as its envelope, mirroring account-email. A caller
with a real Space passes it. The signed envelope and params space
must match, and the TS core refuses a payload space that disagrees
with the envelope. The bucket grants nothing: row visibility was
decided by the caller before this core is invoked.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``message.pages``; the default client is
supervisor-backed (the one supervised sidecar, shared with the
computer/security/budget/account-email/member-policy cores).
``node_oneshot_transport`` remains an explicit test transport only.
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

METHODS = frozenset({"load_message_page", "to_thread_message"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "message-pages.ts"
)


class MessagePagesContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MessagePagesRefusalError(MessagePagesContractError):
    """The TS message pages core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    space = str(space_id or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise MessagePagesContractError(
            f"unknown message pages method: {method}")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(error.get("message") or "message pages core refused")
    reason = error.get("reason")
    if name == "MessagePagesError" and isinstance(reason, str) and reason:
        raise MessagePagesRefusalError(reason, message)
    raise MessagePagesContractError(f"{name}: {message}")


class MessagePagesClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                f"message pages sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``message.pages`` with op = message pages method. A TS
    refusal is mapped back to the envelope; transport failure
    raises and the caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "message pages op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "message.pages",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "MessagePagesError":
                return {"ok": False, "error": {
                    "name": "MessagePagesError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"message pages sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MessagePagesClient | None = None


def default_client() -> MessagePagesClient:
    """Default client on the one supervised sidecar (shared with the
    computer/security/budget/account-email/member-policy cores; no second supervisor, no
    one-shot default). Node missing / sidecar down raises and the
    caller reports the check as unknown — never a fabricated
    verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MessagePagesClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_MESSAGE_PAGES_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MessagePagesClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MessagePagesClient(node_oneshot_transport(default_ts_core_path()))
