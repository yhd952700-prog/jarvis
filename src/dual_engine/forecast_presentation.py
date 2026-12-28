"""Python calling contract for the dual-engine forecast
presentation core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Forecast presentation judgement (insufficient-sample
  honesty, forecaster-unavailable honesty, residual-sigma
  prediction interval, rounding) lives ONLY in the
  TypeScript core ``sidecar/src/forecast-presentation.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/common/metrics_registry.py`` forecast_presentation
  was deleted when this contract landed; that function is
  now a thin adapter over ``judge_presentation`` below.
  The least-squares forecast stays in the series-forecast
  core; the presentation core composes its dispatch
  instead of copying it. An injected forecaster still
  runs in Python after the core's gate verdict, and its
  result is captured as typed facts. Series rows stay
  Python single truth; only typed facts cross IPC --
  numeric series facts and result facts. The label and
  trend objects refill locally; no user content, task id
  or credential crosses.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  presentation is fabricated.

Space: presentation rows arrive already scope-filtered
and the metrics endpoint carries no Space binding, so
calls travel under the ``global_legacy`` bucket. The
signed envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``forecast_presentation_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``forecast.presentation``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import math
import numbers
import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.metrics_value import (
    judged_presentation_method,
    judged_presentation_params,
    judged_presentation_space,
    presentation_error_parts,
    presentation_gate_or_none,
    presentation_name_or,
    presentation_refill_text,
    presentation_verdict_or_none,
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

METHODS = frozenset({"present", "gate", "present_result", "unavailable"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "forecast-presentation.ts"
)


class ForecastPresentationContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ForecastPresentationRefusalError(
        ForecastPresentationContractError):
    """The TS forecast presentation core refused; ``reason``
    is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    presentation-check 2026-12-27: container space
    stringified (secret included); garbage reads global.
    """
    return judged_presentation_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    presentation-check 2026-12-27: unhashable method
    crashed, unknown echoed, bare params crashed, secret
    params rode, 100k space accepted. All judged.
    """
    judged_method = judged_presentation_method(method, METHODS)
    if judged_method is None:
        raise ForecastPresentationContractError(
            "unknown forecast presentation method")
    judged_space = judged_presentation_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_presentation_params(params)
    if judged_params is None:
        raise ForecastPresentationContractError(
            "forecast presentation params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # presentation-check-b: evil Mapping get() hooks forged
    # ok/result; only an exact dict envelope counts.
    if type(response) is not dict:
        raise ForecastPresentationContractError(
            "forecast presentation core refused: malformed response")
    if dict.get(response, "ok") is True:
        return dict.get(response, "result")
    parts = presentation_error_parts(dict.get(response, "error"))
    if parts["name"] == "ForecastPresentationCoreError" \
            and parts["reason"]:
        raise ForecastPresentationRefusalError(
            parts["reason"], parts["message"])
    raise ForecastPresentationContractError(
        f"{parts['name']}: {parts['message']}")


class ForecastPresentationClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "forecast presentation sidecar unavailable: "
                f"{presentation_name_or(type(exc).__name__, 'Exception')}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``forecast.presentation`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # presentation-check 2026-12-27: garbage envelope
        # rode IPC and touched the sidecar; judge first.
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "forecast presentation op has no IPC envelope "
                "without a Space")
        space_id = judged_presentation_space(
            dict.get(request, "space_id"))
        method = judged_presentation_method(
            dict.get(request, "method"), METHODS)
        params = judged_presentation_params(
            dict.get(request, "params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "forecast presentation op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "forecast.presentation",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw = getattr(exc, "message", None)
            message = raw if type(raw) is str \
                and len(raw) <= 4096 else str(exc)[:4096]
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "ForecastPresentationCoreError":
                parts = presentation_error_parts({
                    "name": "ForecastPresentationCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})
                return {"ok": False, "error": {
                    "name": parts["name"],
                    "reason": parts["reason"],
                    "message": parts["message"]}}
            raise SidecarUnavailableError(
                "forecast presentation sidecar unavailable: "
                f"{presentation_name_or(type(exc).__name__, 'Exception')}"
            ) from exc
        if type(outcome) is not dict \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "forecast presentation sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": dict.get(outcome, "outcome")}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ForecastPresentationClient | None = None


def default_client() -> ForecastPresentationClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ForecastPresentationClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_FORECAST_PRESENTATION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ForecastPresentationClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ForecastPresentationClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ForecastPresentationClient | None = None


def resident_test_client() -> ForecastPresentationClient:
    """Explicit resident test transport against the in-repo
    TS core: one Node driver process per Python process,
    JSON lines in/out. Metrics tests present two forecasts
    per report; one-shot spawns per call would misrepresent
    the production resident sidecar IPC. Production uses
    the supervised sidecar transport."""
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
        f'import {{ dispatchForecastPresentation }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchForecastPresentation(req);"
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
                    "forecast presentation resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "forecast presentation resident test driver closed")
            return json.loads(line)

    _resident_client = ForecastPresentationClient(transport)
    return _resident_client


_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "AttributeError": AttributeError,
    "ZeroDivisionError": ZeroDivisionError,
    "IndexError": IndexError,
    "KeyError": KeyError,
}


def _error_fact(exc: Exception) -> dict[str, Any]:
    # presentation-check 2026-12-27: raw exception text
    # (secret series values included) rode IPC facts and
    # the raised error; only the type name crosses.
    name = presentation_name_or(type(exc).__name__, "Exception")
    return {"t": "error", "error": name, "message": name}


def _float_fact(value: Any) -> tuple[dict[str, Any], float | None]:
    """Fact capture: float(value) result or its exact error."""
    try:
        converted = float(value)
    except Exception as exc:
        return _error_fact(exc), None
    if math.isfinite(converted):
        return {"t": "float", "v": converted}, converted
    repr_text = "nan" if math.isnan(converted) else (
        "inf" if converted > 0 else "-inf")
    return {"t": "nonfinite", "repr": repr_text}, converted


def _series_facts(values: Any) -> tuple[list[dict[str, Any]], list[float]]:
    """Fact capture in old order: iterate and float-convert
    each element, stopping at the first error (the deleted
    list comprehension did the same)."""
    facts: list[dict[str, Any]] = []
    series: list[float] = []
    try:
        iterator = iter(values)
    except Exception as exc:
        return [_error_fact(exc)], series
    while True:
        if len(facts) >= 1_000_000:
            # forecast-check-b: unbounded series walk hung
            # on an infinite generator; cap with an error
            # fact the core refuses on.
            facts.append({"t": "error", "error": "ValueError",
                          "message": "ValueError"})
            break
        try:
            value = next(iterator)
        except StopIteration:
            break
        except Exception as exc:
            facts.append(_error_fact(exc))
            break
        fact, converted = _float_fact(value)
        facts.append(fact)
        if converted is None:
            break
        series.append(converted)
    return facts, series


def _steps_fact(steps: Any) -> dict[str, Any]:
    """Steps fact: forecast_value sole authority
    (forecast-check-b deleted the duplicate encoding,
    which had no step cap and str()-rode huge ints)."""
    from src.common.forecast_value import forecast_steps_fact

    return forecast_steps_fact(steps)


def _type_name(value: Any) -> str:
    # presentation-check-b: secret-shaped module/class names
    # rode IPC facts; judged identifier names only.
    cls = type(value)
    if cls.__module__ in ("builtins", "__main__"):
        return presentation_name_or(cls.__name__, "object")
    return presentation_name_or(
        f"{cls.__module__}.{cls.__qualname__}", "object")


def _element_fact(element: Any) -> dict[str, Any]:
    """Fact capture for one projected element: rounding
    conversion fact plus arithmetic operand fact."""
    if element is None:
        round_fact: dict[str, Any] = {"t": "none"}
    else:
        round_fact, _ = _float_fact(element)
    if isinstance(element, (bool, numbers.Real)):
        fact, converted = _float_fact(element)
        if converted is None:
            arith = fact
        elif math.isfinite(converted):
            arith = {"t": "number", "v": converted}
        else:
            arith = {"t": "number", "repr": fact["repr"]}
    else:
        arith = {"t": "other", "type_name": _type_name(element)}
    return {"round": round_fact, "arith": arith}


def _attr_float_fact(result: Any, name: str) -> dict[str, Any]:
    try:
        value = getattr(result, name)
    except Exception as exc:
        return _error_fact(exc)
    fact, _ = _float_fact(value)
    return fact


def _result_facts(result: Any) -> tuple[dict[str, Any], Any]:
    """Fact capture in old access order: slope,
    historical_avg, projected materialization, trend,
    confidence. Trend object refills locally."""
    slope = _attr_float_fact(result, "slope")
    historical = _attr_float_fact(result, "historical_avg")
    try:
        # presentation-check-b: unbounded projected walk hung
        # on an infinite/huge injected sequence; cap aligns
        # the forecast projected authority (1_000_000).
        projected_items = []
        for item in result.projected:
            if len(projected_items) >= 1_000_000:
                raise ValueError("projected too large")
            projected_items.append(_element_fact(item))
        projected: dict[str, Any] = {"t": "items",
                                     "items": projected_items}
    except Exception as exc:
        projected = _error_fact(exc)
    trend_obj: Any = None
    try:
        trend_obj = result.trend
        trend: dict[str, Any] = {"t": "present"}
    except Exception as exc:
        trend = _error_fact(exc)
    try:
        confidence_value = result.confidence
    except Exception as exc:
        confidence = _error_fact(exc)
    else:
        if confidence_value is None:
            confidence = {"t": "none"}
        else:
            confidence, _ = _float_fact(confidence_value)
    return {
        "slope": slope,
        "historical_avg": historical,
        "projected": projected,
        "trend": trend,
        "confidence": confidence,
    }, trend_obj


def _raise_verdict_error(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        raise _ERROR_CLASSES.get(error, ValueError)(
            verdict.get("message")
            or f"forecast presentation failed: {error}")


def _judged_verdict(value: Any) -> dict[str, Any]:
    verdict = presentation_verdict_or_none(value)
    if verdict is None:
        raise ForecastPresentationContractError(
            "forecast presentation core refused: malformed verdict")
    return verdict


def judge_presentation(
    values: Any,
    *,
    steps: Any = 7,
    label: Any = "",
    forecaster: Any = None,
) -> dict[str, Any]:
    """Forecast-presentation verdict from the TS core.
    Fail closed. Fact extraction only; label/steps/trend
    refill locally from the verdict."""
    facts, series = _series_facts(values)
    trend_obj: Any = None
    if forecaster is None:
        verdict = _judged_verdict(default_client().call(
            "present", GLOBAL_SPACE,
            {"values": facts, "steps": _steps_fact(steps)}))
    else:
        gate = presentation_gate_or_none(default_client().call(
            "gate", GLOBAL_SPACE, {"values": facts}))
        if gate is None:
            raise ForecastPresentationContractError(
                "forecast presentation core refused: "
                "malformed verdict")
        _raise_verdict_error(gate)
        if not gate.get("proceed"):
            verdict = gate
        else:
            try:
                result = forecaster(series, steps=steps)
            except Exception as exc:
                verdict = _judged_verdict(default_client().call(
                    "unavailable", GLOBAL_SPACE,
                    {"values": facts,
                     "error_type": presentation_name_or(
                         type(exc).__name__, "Exception")}))
            else:
                result_facts, trend_obj = _result_facts(result)
                verdict = _judged_verdict(default_client().call(
                    "present_result", GLOBAL_SPACE,
                    {"values": facts, "result": result_facts}))
    _raise_verdict_error(verdict)
    # presentation-check 2026-12-27: container label/steps
    # rode the result; only bounded text / true int refill.
    judged_label = presentation_refill_text(label)
    judged_steps = steps if type(steps) is int else None
    base = {"label": judged_label, "sample": verdict["sample"],
            "steps": judged_steps}
    status = verdict["status"]
    if status == "insufficient_sample":
        return {**base, "status": status,
                "required_sample": verdict["required_sample"],
                "projected": None, "interval": None,
                "note": verdict["note"]}
    if status == "unavailable":
        return {**base, "status": status, "projected": None,
                "interval": None, "note": verdict["note"]}
    trend = verdict["trend"] if forecaster is None else (
        presentation_refill_text(trend_obj, cap=128)
        or ("" if type(trend_obj) is str and not trend_obj
            else None))
    return {
        **base,
        "status": status,
        "trend": trend,
        "confidence": verdict["confidence"],
        "historical_avg": verdict["historical_avg"],
        "projected": verdict["projected"],
        "interval": verdict["interval"],
        "basis": verdict["basis"],
    }
