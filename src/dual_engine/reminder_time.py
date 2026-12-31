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

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.reminder_value import (
    judged_reminder_contract_space,
    judged_reminder_method,
    judged_reminder_params,
    reminder_error_parts,
)

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)
from .contract import (
    CoreClient,
    CoreContract,
    CoreContractError,
    CoreRefusalError,
    GLOBAL_SPACE,
    default_ts_core_path as _default_ts_core_path,
    make_default_client,
    sidecar_core_path,
)

# 公开再导出面：调用方/测试经本模块导入这两个名字（见 src/ai、
# src/intel、tests/test_dual_engine_*）；显式登记防误删。
_PUBLIC_RE_EXPORTS = (GLOBAL_SPACE,)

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


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit judged space, else global bucket.

    reminder-check-b: a container space stringified (secret
    included) into the IPC envelope; garbage reads the bucket.
    """
    return judged_reminder_contract_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    reminder-check-b: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode, huge
    space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_reminder_method(method, METHODS)
    if judged_method is None:
        raise ReminderTimeContractError("unknown reminder time method")
    judged_space = judged_reminder_contract_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_reminder_params(params)
    if judged_params is None:
        raise ReminderTimeContractError(
            "reminder time params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ReminderTimeContractError(
            "reminder time core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = reminder_error_parts(response.get("error"))
    if parts["name"] == "ReminderTimeError" and parts["reason"]:
        raise ReminderTimeRefusalError(parts["reason"], parts["message"])
    raise ReminderTimeContractError(f"{parts['name']}: {parts['message']}")


class ReminderTimeClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(self, method: str, space_id: str,
             params: Mapping[str, Any] | None = None) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # fail closed, type name only
            raise SidecarUnavailableError(
                "reminder time sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``reminders.parse``). Garbage envelope raises before the
    call (zero sidecar touch); exceptions keep only the type
    name, except a typed TS refusal mapped back."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "reminder time op has no IPC envelope without a Space")
        space_id = judged_reminder_contract_space(request.get("space_id"))
        method = judged_reminder_method(request.get("method"), METHODS)
        params = judged_reminder_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "reminder time op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "reminders.parse",
                {"space_id": space_id, "op": method, "payload": params},
                space_id=space_id,
            )
        except Exception as exc:
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == "ReminderTimeError":
                return {"ok": False, "error": {
                    "name": "ReminderTimeError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "reminder time sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "reminder time sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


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
    return ReminderTimeClient(
        node_oneshot_transport(default_ts_core_path()))
