"""Python calling contract for the dual-engine bot patrol core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Bot stall judgement (protected / terminal / ok / stalled with
  reason, progress-snapshot fingerprint) and restart-guardrail
  judgement (window cap, probation stricter cap, escalation window,
  exponential backoff) live ONLY in the TypeScript core
  ``sidecar/src/bot-patrol.ts``, heartbeat watchdog decision form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/db/src/schema/heartbeat_run_watchdog_decisions.ts,
  doc/TASK-WATCHDOG.md; packages/db and packages/shared
  package.json license=MIT, root LICENSE MIT, no upstream root
  NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in ``src/ai/bot_patrol.py`` was deleted
  when this contract landed; that module is now the adapter over
  this client (persisted patrol state, pumps, audit and
  notifications stay Python single truth).
- If no transport is available the caller must fail closed: the
  adapter raises and ``src.ai.bot_patrol`` records a patrol error
  entry and restarts nothing -- never a fabricated verdict and no
  Python fallback decision path when the core is down.

Space: a pump bound to a Space passes its ``space_id`` as the
envelope; an explicitly unbound pump uses the existing
``global_legacy`` bucket, mirroring routines. The signed envelope
and params space must match, and the TS core refuses a payload
``space_id`` / ``bot_space_id`` that disagrees. The bucket grants
nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``bot.patrol``; the default
client is supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test transport
only."""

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

METHODS = frozenset({
    "assess_pump",
    "restart_guard",
    "goal_watch",
})

CORE_PATH = sidecar_core_path("bot-patrol.ts")


class BotPatrolContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BotPatrolRefusalError(BotPatrolContractError, CoreRefusalError):
    """The TS bot patrol core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="bot patrol",
    ipc_method="bot.patrol",
    ts_error_name="BotPatrolError",
    methods=METHODS,
    contract_error=BotPatrolContractError,
    refusal_error=BotPatrolRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_BOT_PATROL_TS_CORE",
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


class BotPatrolClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``bot.patrol``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: BotPatrolClient | None = None


def default_client() -> BotPatrolClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, BotPatrolClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> BotPatrolClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, BotPatrolClient)
