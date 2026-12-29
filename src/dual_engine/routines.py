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

from src.common.cron_value import (
    cron_error_parts,
    judged_classify_schedule,
    judged_cron_format_text,
    judged_cron_method,
    judged_cron_params,
    judged_cron_space,
    judged_execution_window,
    judged_missed_decision,
    judged_preset_cron,
    judged_epoch_ms,
)

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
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
    """Envelope Space for a routine row: explicit space, else global.

    cron-check-b: a container/huge space_id stringified (secret
    fields included) into the IPC envelope and a non-mapping row
    crashed; garbage reads the global bucket, never repr.
    """
    # cron-check-e: an evil Mapping's get/__getitem__ hook crashed
    # the envelope; only an exact dict row is a routine row.
    if type(routine) is not dict:
        return GLOBAL_SPACE
    return judged_cron_space(dict.get(routine, "space_id")) \
        or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    cron-check-b: unhashable method crashed, unknown method echoed,
    bare-string params crashed, secret params rode, huge space
    rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_cron_method(method, METHODS)
    if judged_method is None:
        raise ComputerContractError("unknown routines schedule method")
    judged_space = judged_cron_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_cron_params(params)
    if judged_params is None:
        raise ComputerContractError(
            "routines schedule params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # cron-check-e: exact dict only; an evil Mapping hook must
    # not crash or fake the envelope.
    if type(response) is not dict:
        raise ComputerContractError(
            "routines schedule core refused: malformed response")
    if dict.get(response, "ok") is True:
        return dict.get(response, "result")
    parts = cron_error_parts(dict.get(response, "error"))
    if parts["name"] == "RoutinesScheduleError" and parts["reason"]:
        raise RoutinesScheduleError(parts["reason"], parts["message"])
    raise ComputerContractError(
        f"{parts['name']}: {parts['message']}")


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt a running sidecar to the envelope: IPC ``routines.schedule``
    with op = schedule method. Transport failure raises; the caller
    fails closed — never a local decision.

    cron-check-b: garbage envelope fields rode IPC (secret
    included), a non-mapping outcome crashed, and sidecar
    exceptions echoed raw. Garbage now raises before the call
    (zero sidecar touch); exceptions keep only the type name.
    """

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "routines schedule op has no IPC envelope "
                "without a Space")
        space_id = judged_cron_space(request.get("space_id"))
        method = judged_cron_method(request.get("method"), METHODS)
        params = judged_cron_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "routines schedule op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "routines.schedule",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:
            raise SidecarUnavailableError(
                "routines schedule sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "routines schedule sidecar unavailable: "
                "malformed outcome")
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
                "routines schedule sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)

    def cron_from_preset(
        self, space_id: str, preset: Mapping[str, Any]
    ) -> str:
        result = self.call(
            "cron_from_preset", space_id, {"preset": preset}
        )
        # cron-check-h: garbage/non-canonical cron verdicts
        # refuse here, not ride to a later store/fire face.
        text = judged_preset_cron(result)
        if text is None:
            raise ComputerContractError(
                "routines schedule core refused: malformed verdict")
        return text

    def format_cron(self, space_id: str, cron: str) -> str:
        result = self.call("format_cron", space_id, {"cron": cron})
        # cron-check-i: exact judged description text only.
        text = judged_cron_format_text(result)
        if not text:
            raise ComputerContractError(
                "routines schedule core refused: malformed verdict")
        return text

    def classify_schedule(
        self, space_id: str, crons: list[str]
    ) -> dict[str, Any]:
        # cron-check-e: exact container/entries and the params
        # item bound -- an evil list iterator fabricated crons
        # and >1000 crons were silently truncated by params
        # judgement into a fake-complete classification.
        if type(crons) not in (list, tuple) or len(crons) > 1000 \
                or not all(type(c) is str for c in crons):
            raise ComputerContractError(
                "routines schedule crons must be a list of text")
        result = self.call(
            "classify_schedule", space_id, {"crons": list(crons)})
        judged = judged_classify_schedule(result, len(crons))
        if judged is None:
            raise ComputerContractError(
                "routines schedule core refused: malformed verdict")
        return judged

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
        (even/calendar schedule: caller uses croniter).

        cron-check-b: garbage anchor/now crashed int(); a tampered
        verdict next_ms bool read 1 (advance to 1970) and inf
        crashed. Garbage verdict raises unavailable so the caller
        does not advance and never falls back to a wrong phase.
        """
        anchor = judged_epoch_ms(anchor_ms)
        now = judged_epoch_ms(now_ms)
        if anchor is None or now is None:
            raise ComputerContractError(
                "routines schedule moment must be epoch milliseconds")
        params: dict[str, Any] = {
            "cron": cron,
            "anchor_ms": anchor,
            "now_ms": now,
            "timezone": timezone_name,
        }
        if routine_space_id_value is not None:
            params["routine_space_id"] = routine_space_id_value
        result = self.call("next_uneven_run", space_id, params)
        if type(result) is not dict \
                or set(result) != {"next_ms", "uneven"} \
                or type(result.get("uneven")) is not bool:
            raise SidecarUnavailableError(
                "routines schedule sidecar unavailable: "
                "malformed verdict")
        next_ms = result.get("next_ms")
        if next_ms is None:
            if result["uneven"]:
                raise SidecarUnavailableError(
                    "routines schedule sidecar unavailable: "
                    "malformed verdict")
            return None
        judged = judged_epoch_ms(next_ms)
        # cron-check-h: next must be after anchor and now (TS
        # contract); a past/equal verdict would advance the
        # routine backwards and refire, uneven flag must agree.
        if judged is None or not result["uneven"] \
                or judged <= max(anchor, now):
            raise SidecarUnavailableError(
                "routines schedule sidecar unavailable: "
                "malformed verdict")
        return judged

    def missed_run(self, space_id: str, *, next_run_ms, now_ms: int,
                   interval_ms) -> str:
        now = judged_epoch_ms(now_ms)
        if now is None:
            raise ComputerContractError(
                "routines schedule moment must be epoch milliseconds")
        result = self.call("missed_run", space_id, {
            "next_run_ms": next_run_ms, "now_ms": now,
            "interval_ms": interval_ms})
        decision = judged_missed_decision(result)
        if decision is None:
            raise ComputerContractError(
                "routines schedule core refused: malformed verdict")
        return decision

    def execution_window(self, space_id: str, *, window_start: str,
                         window_end: str, timezone_name: str,
                         moment_ms: int) -> dict[str, Any]:
        moment = judged_epoch_ms(moment_ms)
        if moment is None:
            raise ComputerContractError(
                "routines schedule moment must be epoch milliseconds")
        result = self.call("execution_window", space_id, {
            "window_start": window_start, "window_end": window_end,
            "timezone": timezone_name, "moment_ms": moment})
        judged = judged_execution_window(result)
        if judged is None:
            raise ComputerContractError(
                "routines schedule core refused: malformed verdict")
        return judged

    def condition_allows(self, space_id: str, *, condition: str,
                         timezone_name: str, moment_ms: int) -> bool:
        moment = judged_epoch_ms(moment_ms)
        if moment is None:
            raise ComputerContractError(
                "routines schedule moment must be epoch milliseconds")
        result = self.call("condition_allows", space_id, {
            "condition": condition, "timezone": timezone_name,
            "moment_ms": moment})
        # cron-check-i: exact verdict only -- an extra error /
        # shadow key beside allowed=True is tampered, fail closed.
        return type(result) is dict \
            and set(result) == {"allowed"} \
            and result["allowed"] is True


def default_client() -> RoutinesScheduleClient:
    """Real oneshot client against the in-repo TS schedule core."""
    return RoutinesScheduleClient(
        node_oneshot_transport(default_ts_core_path())
    )
