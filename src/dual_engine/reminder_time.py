"""Python calling contract for the dual-engine reminder time core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Reminder natural-language time judgement (Chinese reminder
  phrases -> absolute run instant + repeat rule + title, or the
  registered clarification question) lives ONLY in the TypeScript
  core ``sidecar/src/reminder-time.ts``, schedule judgement form
  after Rakazo (Apache-2.0, commit
  1cf4ae3349e602973d8212eb30edb941a26698b3,
  packages/core/src/routines/schedule.ts; root package.json
  license=Apache-2.0, root LICENSE/NOTICE, no
  enterprise/ee/AGPL/BSL/SSPL paths). Wall-clock conversion reuses
  ``wallTime``/``instantOfWallTime`` from
  ``sidecar/src/routines-schedule.ts`` inside the TS core, so
  wall-clock judgement keeps one authority. This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in ``src/tasks/reminder_time.py`` was
  deleted when this contract landed; that module is now the
  adapter over this client (``local_timezone`` environment
  resolution stays there as shape/seam, the adapter passes an
  IANA zone name or a fixed offset, never a judgement).
- If no transport is available the caller must fail closed:
  the adapter raises and ``src.tasks.reminder_time`` maps it to
  a 503 ``ReminderTimeUnavailable`` -- never a fabricated run
  time and no Python fallback decision path when the core is
  down. An ambiguous phrase keeps the historic
  ``NeedsClarification`` refusal semantics (gateway 422).

Space: reminder create passes its validated ``space_id``,
update passes the reminder's current ``space_id``; an
explicitly unbound call (chat tool, teach flow, service call)
uses the existing ``global_legacy`` bucket as its envelope,
mirroring routines. The signed envelope and params space must
match, and the TS core refuses a payload ``space_id`` /
``reminder_space_id`` that disagrees. The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``reminders.parse``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit test
transport only."""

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
    "parse_reminder",
})

CORE_PATH = sidecar_core_path("reminder-time.ts")


class ReminderTimeContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ReminderTimeRefusalError(ReminderTimeContractError, CoreRefusalError):
    """The TS reminder time core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="reminder time",
    ipc_method="reminders.parse",
    ts_error_name="ReminderTimeError",
    methods=METHODS,
    contract_error=ReminderTimeContractError,
    refusal_error=ReminderTimeRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_REMINDER_TIME_TS_CORE",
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


class ReminderTimeClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``reminders.parse``); see contract.sidecar_transport."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: ReminderTimeClient | None = None


def default_client() -> ReminderTimeClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, ReminderTimeClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> ReminderTimeClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, ReminderTimeClient)
