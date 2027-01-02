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
``node_oneshot_transport`` remains an explicit test transport only."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import Transport
from .contract import (
    CoreClient,
    CoreContract,
    CoreContractError,
    CoreRefusalError,
    GLOBAL_SPACE,
    envelope_space_id,
    build_request as _build_request,
    default_ts_core_path as _default_ts_core_path,
    make_default_client,
    oneshot_client as _oneshot_client,
    sidecar_core_path,
    sidecar_transport as _sidecar_transport,
    supervisor_transport,
    unwrap_response as _unwrap_response,
)

# 公开再导出面：调用方/测试经本模块导入这两个名字（见 src/ai、
# src/intel、tests/test_dual_engine_*）；显式登记防误删。
_PUBLIC_RE_EXPORTS = (GLOBAL_SPACE, envelope_space_id)

METHODS = frozenset({"load_message_page", "to_thread_message"})

CORE_PATH = sidecar_core_path("message-pages.ts")


class MessagePagesContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MessagePagesRefusalError(MessagePagesContractError, CoreRefusalError):
    """The TS message pages core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="message pages",
    ipc_method="message.pages",
    ts_error_name="MessagePagesError",
    methods=METHODS,
    contract_error=MessagePagesContractError,
    refusal_error=MessagePagesRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_MESSAGE_PAGES_TS_CORE",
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


class MessagePagesClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``message.pages``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any],
                          _judged: bool = False) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request, _judged=_judged)


# CoreClient.call may hand this transport its already-judged
# request (see contract.CoreClient.call); direct callers keep
# the default re-judging path.
_supervisor_transport._jarvis_judged_transport = True  # type: ignore[attr-defined]


_default_client: MessagePagesClient | None = None


def default_client() -> MessagePagesClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, MessagePagesClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> MessagePagesClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, MessagePagesClient)
