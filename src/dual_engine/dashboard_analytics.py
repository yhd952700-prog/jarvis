"""Python calling contract for the dual-engine dashboard analytics core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Cockpit chart aggregation judgement (analytics window clamp
  1..90 days after int() conversion, per-day audit-event
  buckets total/allowed/denied with state_change counted only
  as noise, sampled<actual truncation flag; event breakdown
  partition of "type:outcome" keys, noise exclusion,
  int(count or 0) conversion quirks, stable count-descending
  order, total_events int(or 0)) lives ONLY in the TypeScript
  core ``sidecar/src/dashboard-analytics.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/gateway/dashboard.py`` (event_timeseries /
  event_breakdown) was deleted when this contract landed;
  that module is now a thin adapter over the judge helpers
  below (audit rows, dates and principals stay Python single
  truth; only typed facts -- bucket index per event, system
  event_type/outcome strings, breakdown key strings and
  numeric value facts -- cross IPC, never an audit payload,
  principal id or credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no chart aggregation is fabricated.

Space: dashboard analytics has no bound Space, so calls travel
under the existing ``global_legacy`` bucket, mirroring the
other judgement cores. The signed envelope and params space
must match, and the TS core refuses a payload ``space_id`` /
``dashboard_analytics_space_id`` that disagrees. The bucket
grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``dashboard.analytics``; the
default client is supervisor-backed (the one supervised
sidecar). ``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import math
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

METHODS = frozenset({"clamp_days", "timeseries", "breakdown"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "dashboard-analytics.ts"
)


class DashboardAnalyticsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DashboardAnalyticsRefusalError(DashboardAnalyticsContractError):
    """The TS dashboard analytics core refused; ``reason`` is readable."""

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
        raise DashboardAnalyticsContractError(
            f"unknown dashboard analytics method: {method}")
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
    message = str(error.get("message") or "dashboard analytics core refused")
    reason = error.get("reason")
    if name == "DashboardAnalyticsCoreError" and isinstance(reason, str) and reason:
        raise DashboardAnalyticsRefusalError(reason, message)
    raise DashboardAnalyticsContractError(f"{name}: {message}")


class DashboardAnalyticsClient:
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
                f"dashboard analytics sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``dashboard.analytics`` with op = analytics method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "dashboard analytics op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "dashboard.analytics",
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
            if match and match.group(1) == "DashboardAnalyticsCoreError":
                return {"ok": False, "error": {
                    "name": "DashboardAnalyticsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"dashboard analytics sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DashboardAnalyticsClient | None = None


def default_client() -> DashboardAnalyticsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated chart aggregation."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DashboardAnalyticsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_DASHBOARD_ANALYTICS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DashboardAnalyticsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DashboardAnalyticsClient(node_oneshot_transport(default_ts_core_path()))


# ---------------------------------------------------------------------------
# Adapter: typed facts only. No aggregation formula lives here;
# buckets/order/errors are the TS core's verdict.
# ---------------------------------------------------------------------------

def _decimal_of_int(value: int) -> str:
    if value == 0:
        return "0"
    sign = "-" if value < 0 else ""
    rest = abs(value)
    chunks = []
    while rest:
        rest, chunk = divmod(rest, 10 ** 9)
        chunks.append(chunk)
    head = str(chunks.pop())
    return sign + head + "".join(f"{c:09d}" for c in reversed(chunks))


def _fact(value: Any) -> dict[str, Any]:
    """Shape conversion: Python value -> typed fact, no judgement."""
    if value is None:
        return {"kind": "null", "value": None, "truthy": False}
    if isinstance(value, bool):
        return {"kind": "bool", "value": value, "truthy": value}
    if isinstance(value, int):
        return {"kind": "int", "value": _decimal_of_int(value),
                "truthy": value != 0}
    if isinstance(value, float):
        if math.isfinite(value):
            payload: Any = value
        else:
            payload = "nan" if math.isnan(value) else (
                "inf" if value > 0 else "-inf")
        return {"kind": "float", "value": payload,
                "truthy": value != 0.0}
    if isinstance(value, str):
        return {"kind": "string", "value": value, "truthy": bool(value)}
    if isinstance(value, (bytes, bytearray)):
        return {"kind": "bytes",
                "value": bytes(value).decode("latin-1"),
                "truthy": bool(value)}
    return {"kind": "other", "value": None, "truthy": bool(value)}


_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "ZeroDivisionError": ZeroDivisionError,
}


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    verdict = default_client().call(method, envelope_space_id(None), params)
    error = verdict.get("error")
    if error:
        raise _ERROR_CLASSES.get(error, ValueError)(
            verdict.get("message") or f"dashboard analytics failed: {error}")
    return verdict


def judge_clamp_days(days: Any) -> int:
    """Window clamp verdict from the TS core. Fail closed."""
    return int(_judge("clamp_days", {"days": _fact(days)})["days"])


def judge_timeseries(
    bucket_count: int,
    events: list[dict[str, Any]],
    sampled: int,
    actual: int,
) -> dict[str, Any]:
    """Bucket aggregation verdict from the TS core. Fail closed.

    ``events`` are typed facts: bucket index (-1 outside the
    axis), system event_type string or None, outcome string.
    """
    verdict = _judge("timeseries", {
        "bucket_count": bucket_count,
        "events": events,
        "sampled": sampled,
        "actual": actual,
    })
    verdict["truncated"] = verdict.pop("sampled_lt_actual")
    return verdict


def judge_breakdown(
    rows: list[tuple[Any, Any]], total_events: Any
) -> dict[str, Any]:
    """Breakdown verdict from the TS core. Fail closed.

    ``rows`` are (key, count) pairs in stats order; keys are
    system "type:outcome" strings, counts typed facts.
    """
    verdict = _judge("breakdown", {
        "rows": [{"key": str(key), "count": _fact(count)}
                 for key, count in rows],
        "total_events": _fact(total_events),
    })
    return {
        "items": [
            {"type": item["type"], "outcome": item["outcome"],
             "count": int(item["count"])}
            for item in verdict["items"]
        ],
        "excluded_noise_events": int(verdict["excluded_noise_events"]),
        "total_events": int(verdict["total_events"]),
    }
