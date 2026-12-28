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

from src.common import dashboard_value as _dv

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
    """Envelope Space for a call: explicit space, else global bucket.

    dashboard-check 20261227: only an exact judged token is a
    Space; container/evil shapes read the global bucket, never
    a repr.
    """
    return _dv.token_or_none(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    # dashboard-check-c: shadow method spelling is the method.
    method = _dv.vocab_or_none(method, METHODS)
    if method is None:
        raise DashboardAnalyticsContractError(
            "unknown dashboard analytics method")
    # dashboard-check-b: params are a bounded judged copy --
    # nested secret/unbounded/evil shapes never ride raw.
    judged = _dv.params_or_none(
        params if params is not None else {})
    if judged is None:
        raise DashboardAnalyticsContractError(
            "dashboard analytics params refused")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": judged,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # dashboard-check: exact judged shapes only; container /
    # secret error shapes never echo.
    # dashboard-check-c: shadow envelope/error fields read
    # true values; exact+shadow conflicts refuse neutrally.
    fields = _dv.fields_or_none(response, ("ok", "result", "error"))
    if fields is None:
        raise DashboardAnalyticsContractError(
            "dashboard analytics core refused")
    if fields.get("ok") is True:
        return fields.get("result")
    error = _dv.fields_or_none(
        fields.get("error"), ("name", "message", "reason")) or {}
    name = _dv.token_or_none(error.get("name"), 64) or "Error"
    message = _dv.text_or_none(error.get("message")) \
        or "dashboard analytics core refused"
    reason = _dv.token_or_none(error.get("reason"), 64)
    if name == "DashboardAnalyticsCoreError" and reason:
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
                "dashboard analytics sidecar unavailable: "
                + (_dv.name_or_none(type(exc).__name__)
                   or "Error")) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``dashboard.analytics`` with op = analytics method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "dashboard analytics op has no IPC envelope without a Space"
            )
        request_fields = _dv.fields_or_none(
            request, ("method", "space_id", "params")) or {}
        space_id = _dv.token_or_none(
            request_fields.get("space_id")) or ""
        if not space_id:
            raise SidecarUnavailableError(
                "dashboard analytics op has no IPC envelope without a Space"
            )
        # dashboard-check-b: only a known exact method and a
        # bounded judged params copy cross; a missing/evil
        # method never KeyError-crashes or rides raw.
        method = _dv.vocab_or_none(
            request_fields.get("method"), METHODS)
        params = _dv.params_or_none(
            request_fields.get("params")
            if request_fields.get("params") is not None else {})
        if method is None or params is None:
            raise SidecarUnavailableError(
                "dashboard analytics sidecar unavailable: "
                "malformed envelope")
        try:
            outcome = sidecar.call(
                "dashboard.analytics",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            # Stored field only: an exc.message property hook
            # never runs (dashboard-check-b).
            stored = vars(exc) if type(vars(exc)) is dict else {}
            raw = stored.get("message")
            message = raw if type(raw) is str and len(raw) <= 4096 \
                else (_dv.name_or_none(type(exc).__name__)
                      or "Error")
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "DashboardAnalyticsCoreError":
                return {"ok": False, "error": {
                    "name": "DashboardAnalyticsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "dashboard analytics sidecar unavailable: "
                + (_dv.name_or_none(type(exc).__name__)
                   or "Error")) from exc
        if type(outcome) is not dict or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "dashboard analytics sidecar unavailable: "
                "malformed outcome")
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
    override = os.environ.get(
        "JARVIS_DUAL_ENGINE_DASHBOARD_ANALYTICS_TS_CORE") or ""
    if type(override) is str:
        override = override.strip()
        if override and len(override) <= 4096 \
                and "\x00" not in override:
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
    """Shape conversion: Python value -> typed fact, no judgement.

    dashboard-check: exact types only (evil subclass hooks
    never run), string/bytes/int payloads bounded -- an
    overlong payload reads "other" and the TS core refuses
    conversion fail-closed instead of echoing it.
    """
    if value is None:
        return {"kind": "null", "value": None, "truthy": False}
    if type(value) is bool:
        return {"kind": "bool", "value": value, "truthy": value}
    if type(value) is int:
        if abs(value) > 10 ** 40:
            return {"kind": "other", "value": None, "truthy": True}
        return {"kind": "int", "value": _decimal_of_int(value),
                "truthy": value != 0}
    if type(value) is float:
        if math.isfinite(value):
            payload: Any = value
        else:
            payload = "nan" if math.isnan(value) else (
                "inf" if value > 0 else "-inf")
        return {"kind": "float", "value": payload,
                "truthy": value != 0.0}
    if type(value) is str:
        # dashboard-check-b: a secret-shaped string fact reads
        # "other" -- credentials never cross IPC as facts.
        if len(value) > 256 or _dv.secret_shaped(value):
            return {"kind": "other", "value": None,
                    "truthy": bool(value)}
        return {"kind": "string", "value": value, "truthy": bool(value)}
    if type(value) in (bytes, bytearray):
        if len(value) > 256:
            return {"kind": "other", "value": None, "truthy": True}
        decoded = bytes(value).decode("latin-1")
        if _dv.secret_shaped(decoded):
            return {"kind": "other", "value": None,
                    "truthy": bool(value)}
        return {"kind": "bytes",
                "value": decoded,
                "truthy": bool(value)}
    if type(value) in (list, tuple, dict, set, frozenset):
        return {"kind": "other", "value": None,
                "truthy": len(value) > 0}
    return {"kind": "other", "value": None, "truthy": True}


_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "ZeroDivisionError": ZeroDivisionError,
}


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    verdict = default_client().call(method, envelope_space_id(None), params)
    # dashboard-check: a garbage verdict refuses neutrally;
    # error/message shapes never echo container/secret reprs.
    verdict_fields = _dv.fields_or_none(
        verdict, ("error", "message"))
    if verdict_fields is None:
        raise ValueError("dashboard analytics verdict refused")
    error = verdict_fields.get("error")
    if error is not None:
        error_name = error if type(error) is str \
            and error in _ERROR_CLASSES else "ValueError"
        message = _dv.text_or_none(verdict_fields.get("message")) \
            or "dashboard analytics failed"
        raise _ERROR_CLASSES[error_name](message)
    return verdict


def judge_clamp_days(days: Any) -> int:
    """Window clamp verdict from the TS core. Fail closed."""
    return _dv.clamp_days_verdict(
        _judge("clamp_days", {"days": _fact(days)}))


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
    # dashboard-check-b: inputs are judged before IPC --
    # garbage counts/rows never cross, sampled is the row
    # count, actual never below sampled.
    judged_events = _dv.fact_events_or_none(events, bucket_count)
    if judged_events is None \
            or _dv.count_or_none(sampled) is None \
            or _dv.count_or_none(actual) is None \
            or sampled != len(judged_events) or actual < sampled:
        raise ValueError("dashboard analytics verdict refused")
    verdict = _judge("timeseries", {
        "bucket_count": bucket_count,
        "events": judged_events,
        "sampled": sampled,
        "actual": actual,
    })
    return _dv.timeseries_verdict(verdict, bucket_count,
                                  sampled, actual)


def judge_breakdown(
    rows: list[tuple[Any, Any]], total_events: Any
) -> dict[str, Any]:
    """Breakdown verdict from the TS core. Fail closed.

    ``rows`` are (key, count) pairs in stats order; keys are
    system "type:outcome" strings, counts typed facts.
    """
    if type(rows) not in (list, tuple) or len(rows) > 100_000:
        raise ValueError("dashboard analytics verdict refused")
    judged_rows = []
    for row in rows:
        # dashboard-check-b: secret/unsafe keys never cross IPC.
        key = _dv.text_or_none(row[0], 512) \
            if type(row) in (list, tuple) and len(row) == 2 \
            else None
        if key is None:
            raise ValueError("dashboard analytics verdict refused")
        judged_rows.append({"key": key,
                            "count": _fact(row[1])})
    verdict = _judge("breakdown", {
        "rows": judged_rows,
        "total_events": _fact(total_events),
    })
    return _dv.breakdown_verdict(verdict, len(judged_rows))
