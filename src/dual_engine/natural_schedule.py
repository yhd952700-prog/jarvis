"""Python calling contract for the dual-engine natural schedule core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Natural-language schedule judgement (Chinese/English routine
  time phrases -> 5-field cron + description, refusal hints)
  lives ONLY in the TypeScript core
  ``sidecar/src/natural-schedule.ts``, schedule judgement form
  after Rakazo (Apache-2.0, commit
  1cf4ae3349e602973d8212eb30edb941a26698b3,
  packages/core/src/routines/schedule.ts; packages/core
  package.json license=Apache-2.0, root LICENSE/NOTICE, no
  enterprise/ee/AGPL/BSL/SSPL paths). Preset -> cron
  construction reuses ``cronFromPreset`` from
  ``sidecar/src/routines-schedule.ts`` inside the TS core, so
  cron construction keeps one authority. This module
  deliberately does NOT reimplement any of those rules -- the
  former Python judgement in ``src/tasks/natural_schedule.py``
  (including the ``_fields_cron`` bypass that constructed cron
  for weekend/monthly/weekday-list/hourly-minute shapes
  outside the TS core) was deleted when this contract landed;
  that module is now the adapter over this client.
- If no transport is available the caller must fail closed:
  the adapter raises and ``src.tasks.natural_schedule`` maps
  it to a 503 ``NaturalScheduleUnavailable`` -- never a
  fabricated cron and no Python fallback decision path when
  the core is down. An unrecognised phrase keeps the historic
  ``ValueError`` refusal semantics (gateway 422).

Space: routine create passes its validated ``space_id``,
update passes the routine's current ``space_id``; an
explicitly unbound call (staged creation draft, service
call) uses the existing ``global_legacy`` bucket as its
envelope, mirroring routines. The signed envelope and params
space must match, and the TS core refuses a payload
``space_id`` / ``routine_space_id`` that disagrees. The
bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``routines.natural``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit test
transport only."""

from __future__ import annotations

from collections.abc import Mapping
import re
from pathlib import Path
from typing import Any

from .computer import (
    SidecarUnavailableError,
    Transport,
    require_space_id,
)
from .contract import (
    GLOBAL_SPACE,
    CoreClient,
    CoreContract,
    CoreContractError,
    CoreRefusalError,
    default_ts_core_path as _default_ts_core_path,
    make_default_client,
    oneshot_client as _oneshot_client,
    sidecar_core_path,
)

# 公开再导出面：调用方/测试经本模块导入这两个名字（见 src/ai、
# src/intel、tests/test_dual_engine_*）；显式登记防误删。
_PUBLIC_RE_EXPORTS = (GLOBAL_SPACE,)

METHODS = frozenset({
    "parse_natural_schedule",
})

CORE_PATH = sidecar_core_path("natural-schedule.ts")


class NaturalScheduleContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class NaturalScheduleRefusalError(NaturalScheduleContractError, CoreRefusalError):
    """The TS natural schedule core refused; ``reason`` is machine-readable."""


_SPEC = CoreContract(
    label="natural schedule",
    ipc_method="routines.natural",
    ts_error_name="NaturalScheduleError",
    methods=METHODS,
    contract_error=NaturalScheduleContractError,
    refusal_error=NaturalScheduleRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_NATURAL_SCHEDULE_TS_CORE",
)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged explicit space, else global bucket."""
    from src.common.scheduler_value import judged_schedule_space
    return judged_schedule_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.scheduler_value import (
        judged_schedule_method, judged_schedule_params,
        judged_schedule_space)
    judged_method = judged_schedule_method(method, METHODS)
    if judged_method is None:
        raise NaturalScheduleContractError(
            "unknown natural schedule method")
    judged_params = judged_schedule_params(params)
    if judged_params is None:
        raise NaturalScheduleContractError(
            "natural schedule params must be a mapping")
    judged_space = judged_schedule_space(space_id)
    if judged_space is None:
        raise NaturalScheduleContractError(
            "natural schedule space_id is required")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_space),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.scheduler_value import schedule_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") \
        if isinstance(response, Mapping) else None
    parts = schedule_error_parts(error, "natural schedule core refused")
    if parts["name"] == "NaturalScheduleError" and parts["reason"]:
        raise NaturalScheduleRefusalError(parts["reason"], parts["message"])
    raise NaturalScheduleContractError(
        f"{parts['name']}: {parts['message']}")


class NaturalScheduleClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC

    def call(self, method: str, space_id: str,
             params: Mapping[str, Any] | None = None) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except Exception as exc:
            from .computer import ComputerContractError
            if isinstance(exc, ComputerContractError):
                raise
            raise SidecarUnavailableError(
                "natural schedule sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope
    (IPC ``routines.natural``); garbage never reaches the sidecar."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.scheduler_value import (
            judged_schedule_method, judged_schedule_params,
            judged_schedule_space, schedule_error_parts)
        space_id = judged_schedule_space(request.get("space_id")) \
            if isinstance(request, Mapping) else None
        if not space_id:
            raise SidecarUnavailableError(
                "natural schedule op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "routines.natural",
                {"space_id": space_id,
                 "op": judged_schedule_method(
                     request.get("method"), METHODS) or "",
                 "payload": judged_schedule_params(
                     request.get("params")) or {}},
                space_id=space_id)
        except Exception as exc:
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == "NaturalScheduleError":
                return {"ok": False, "error": schedule_error_parts({
                    "name": "NaturalScheduleError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "natural schedule core refused")}
            raise SidecarUnavailableError(
                "natural schedule sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "natural schedule sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from .computer import ensure_default_supervisor
    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: NaturalScheduleClient | None = None


def default_client() -> NaturalScheduleClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, NaturalScheduleClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> NaturalScheduleClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, NaturalScheduleClient)
