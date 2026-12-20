"""Python calling contract for the dual-engine routines schedule core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Schedule judgement (preset <-> cron, schedule description,
  one-shot/mixed classification, interval amounts, uneven-interval
  phase anchoring, dispatch-delay, and dispatch judgement:
  missed-run / execution-window / weekday-condition) lives ONLY in
  the TypeScript core
  ``sidecar/src/routines-schedule.ts``, ported from Rakazo
  (Apache-2.0, commit 1cf4ae3349e602973d8212eb30edb941a26698b3).
  The former Python cron construction in
  ``src/tasks/natural_schedule.py`` was deleted when this contract
  landed; natural-language parsing itself moved to the TS core
  ``sidecar/src/natural-schedule.ts`` in the twelfth dual-engine
  batch (IPC ``routines.natural``, adapter
  ``src/dual_engine/natural_schedule.py``), which reuses this
  core's ``cronFromPreset`` -- the ``_fields_cron`` bypass that
  constructed cron outside the TS core is deleted, so
  natural-language -> cron has one authority.
- Calendar cron matching stays on croniter (MIT) in
  ``src/tasks/routines.py``: upstream delegates it to the croner
  package and the sidecar is zero-third-party-dependency, so that
  piece was deliberately not ported (registered in the TS header
  and compliance/DUAL-ENGINE-SBOM.json). ``next_uneven_run`` returns
  ``None`` for even/calendar schedules; the caller then uses
  croniter. That is a responsibility split, not a second copy: no
  Python preset/format/phase judgement remains.
- If no transport is available the caller must fail closed; there
  is no Python fallback decision path here.

Space: a routine with an explicit ``space_id`` is judged under that
Space; a global routine (``space_id`` NULL) uses the existing
``global_legacy`` bucket (src/ai/runtime_scope.py GLOBAL_SPACE) as
its envelope. The signed envelope and params space must match, and
the TS core refuses a payload ``routine_space_id`` that disagrees.

Transport is injected like the other cores: the persistent sidecar
host supplies IPC method ``routines.schedule``; the default is the
real Node one-shot transport to the TS file (no mock).
"""

from __future__ import annotations

import os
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

#: Envelope bucket for global (space_id NULL) routines; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset(
    {
        "cron_from_preset",
        "preset_from_cron",
        "format_cron",
        "describe_preset",
        "classify_schedule",
        "interval_amounts",
        "clamp_interval",
        "next_day_interval",
        "next_uneven_run",
        "schedule_delayed",
        "localized_clock",
        "missed_run",
        "execution_window",
        "condition_allows",
    }
)

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "routines-schedule.ts"
)


class RoutinesScheduleError(ComputerContractError):
    """The TS schedule core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message)


def routine_space_id(routine: Mapping[str, Any]) -> str:
    """Envelope Space for a routine row: explicit space, else global."""
    space = str(routine.get("space_id") or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise ComputerContractError(f"unknown routines schedule method: {method}")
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
    message = str(error.get("message") or "routines schedule core refused")
    reason = error.get("reason")
    if name == "RoutinesScheduleError" and isinstance(reason, str) and reason:
        raise RoutinesScheduleError(reason, message)
    raise ComputerContractError(f"{name}: {message}")


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt a running sidecar to the envelope: IPC ``routines.schedule``
    with op = schedule method. Transport failure raises; the caller
    fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "routines schedule op has no IPC envelope without a Space"
            )
        outcome = sidecar.call(
            "routines.schedule",
            {
                "space_id": space_id,
                "op": request["method"],
                "payload": dict(request.get("params") or {}),
            },
            space_id=space_id,
        )
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def default_ts_core_path() -> Path:
    override = (os.environ.get("JARVIS_DUAL_ENGINE_ROUTINES_TS_CORE") or "").strip()
    if override:
        return Path(override)
    return CORE_PATH


class RoutinesScheduleClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport):
        self._transport = transport

    def call(
        self,
        method: str,
        space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                f"routines schedule sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)

    def cron_from_preset(
        self, space_id: str, preset: Mapping[str, Any]
    ) -> str:
        result = self.call(
            "cron_from_preset", space_id, {"preset": dict(preset)}
        )
        return str(result["cron"])

    def format_cron(self, space_id: str, cron: str) -> str:
        result = self.call("format_cron", space_id, {"cron": cron})
        return str(result["text"])

    def classify_schedule(
        self, space_id: str, crons: list[str]
    ) -> dict[str, Any]:
        return self.call("classify_schedule", space_id, {"crons": list(crons)})

    def next_uneven_run_ms(
        self,
        space_id: str,
        cron: str,
        anchor_ms: int,
        now_ms: int,
        timezone_name: str,
        routine_space_id_value: str | None = None,
    ) -> int | None:
        """Next phase-anchored fire for an uneven interval, else None
        (even/calendar schedule: caller uses croniter)."""
        params: dict[str, Any] = {
            "cron": cron,
            "anchor_ms": int(anchor_ms),
            "now_ms": int(now_ms),
            "timezone": timezone_name,
        }
        if routine_space_id_value is not None:
            params["routine_space_id"] = routine_space_id_value
        result = self.call("next_uneven_run", space_id, params)
        next_ms = result.get("next_ms")
        return int(next_ms) if isinstance(next_ms, (int, float)) else None


    def missed_run(self, space_id: str, *, next_run_ms, now_ms: int,
                   interval_ms) -> str:
        result = self.call("missed_run", space_id, {
            "next_run_ms": next_run_ms, "now_ms": int(now_ms),
            "interval_ms": interval_ms})
        return str(result["decision"])

    def execution_window(self, space_id: str, *, window_start: str,
                         window_end: str, timezone_name: str,
                         moment_ms: int) -> dict[str, Any]:
        return self.call("execution_window", space_id, {
            "window_start": window_start, "window_end": window_end,
            "timezone": timezone_name, "moment_ms": int(moment_ms)})

    def condition_allows(self, space_id: str, *, condition: str,
                         timezone_name: str, moment_ms: int) -> bool:
        result = self.call("condition_allows", space_id, {
            "condition": condition, "timezone": timezone_name,
            "moment_ms": int(moment_ms)})
        return bool(result["allowed"])


def default_client() -> RoutinesScheduleClient:
    """Real oneshot client against the in-repo TS schedule core."""
    return RoutinesScheduleClient(
        node_oneshot_transport(default_ts_core_path())
    )
