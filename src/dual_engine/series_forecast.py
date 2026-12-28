"""Python calling contract for the dual-engine series forecast core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Series forecast judgement (sample/step validation with exact
  Chinese refusal texts, least-squares fit over x = 0..n-1,
  non-negative projection, trend classification from the slope
  relative to the mean, confidence from R-squared scaled by
  sample size, empty/single-sample zero-confidence contract)
  lives ONLY in the TypeScript core
  ``sidecar/src/series-forecast.ts``, validator judgement form
  after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT), no
  upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL paths).
  This module deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/common/forecast.py`` (numpy least squares) was deleted
  when this contract landed; that module is now the adapter
  over this client (the series sources -- cost ledger, usage
  summary, opportunity radar, CLI -- stay Python single truth;
  only numeric samples and the step count cross the IPC
  boundary, never user content or a credential).
- If no transport is available the caller must fail closed: the
  adapter raises and the forecast fails loudly -- no projection
  is fabricated and no Python fallback decision path runs when
  the core is down.

Space: forecast callers are global reports with no Space of
their own, so calls travel under the existing ``global_legacy``
bucket, mirroring license assessment, version change and vendor
preset. The signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``forecast_space_id`` that disagrees. The bucket grants
nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``forecast.series``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit test
transport only.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.forecast_value import (
    forecast_envelope_or_none,
    forecast_error_parts,
    forecast_exception_name,
    forecast_outcome_or_none,
    forecast_refusal_parts_or_none,
    judged_forecast_method,
    judged_forecast_params,
    judged_forecast_space,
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

METHODS = frozenset({"forecast"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "series-forecast.ts"
)


class SeriesForecastContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SeriesForecastRefusalError(SeriesForecastContractError):
    """The TS series forecast core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    forecast-check 2026-12-27: container space stringified
    (secret included); garbage reads global.
    """
    return judged_forecast_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    forecast-check 2026-12-27: unhashable method crashed,
    unknown echoed, bare params crashed, secret params rode,
    100k space accepted. All judged.
    """
    judged_method = judged_forecast_method(method, METHODS)
    if judged_method is None:
        raise SeriesForecastContractError(
            "unknown series forecast method")
    judged_space = judged_forecast_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_forecast_params(params)
    if judged_params is None:
        raise SeriesForecastContractError(
            "series forecast params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # forecast-check-c: evil mapping hooks forged ok/result.
    envelope = forecast_envelope_or_none(response)
    if envelope is None:
        raise SeriesForecastContractError(
            "series forecast core refused: malformed response")
    if envelope["ok"] is True:
        return envelope["result"]
    parts = forecast_error_parts(envelope["error"])
    if parts["name"] == "ForecastCoreError" and parts["reason"]:
        raise SeriesForecastRefusalError(
            parts["reason"], parts["message"])
    raise SeriesForecastContractError(
        f"{parts['name']}: {parts['message']}")


class SeriesForecastClient:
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
                "series forecast sidecar unavailable: "
                f"{forecast_exception_name(exc)}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``forecast.series`` with op = forecast method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # forecast-check 2026-12-27: garbage envelope rode IPC
        # and touched the sidecar; judge first.
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "series forecast op has no IPC envelope without a Space")
        space_id = judged_forecast_space(dict.get(request, "space_id"))
        method = judged_forecast_method(
            dict.get(request, "method"), METHODS)
        params = judged_forecast_params(dict.get(request, "params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "series forecast op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "forecast.series",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            # forecast-check-c: message property hooks and
            # secret/unbounded refusal text never cross.
            parts = forecast_refusal_parts_or_none(exc)
            if parts is not None:
                return {"ok": False, "error": {
                    "name": "ForecastCoreError",
                    "reason": parts["reason"],
                    "message": parts["message"]}}
            raise SidecarUnavailableError(
                "series forecast sidecar unavailable: "
                f"{forecast_exception_name(exc)}") from exc
        judged = forecast_outcome_or_none(outcome)
        if judged is None:
            raise SidecarUnavailableError(
                "series forecast sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": judged["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SeriesForecastClient | None = None


def default_client() -> SeriesForecastClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the forecast
    fails loudly -- never a fabricated projection."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SeriesForecastClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_SERIES_FORECAST_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SeriesForecastClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SeriesForecastClient(node_oneshot_transport(default_ts_core_path()))
