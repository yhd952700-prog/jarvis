"""Python calling contract for the dual-engine usage report core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Usage-report assembly judgement (previous-window filter,
  daily/monthly bucketing and order, per-bucket/current/
  previous aggregates, compare deltas, active-days daily
  average, 30-day forecast rounding, by-bot/by-model
  allocation shares, saving-tip conditions) lives ONLY in
  the TypeScript core ``sidecar/src/usage-report.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/gateway/usage_summary.py`` get_report was deleted
  when this contract landed; that endpoint is now a thin
  adapter over ``judge_report`` below. Cost rollup,
  per-bot grouping and token conversion stay in the
  usage-grouping core and the forecast stays in the
  series-forecast core; the report core composes their
  dispatches in the old call order instead of copying
  them. Usage rows stay Python single truth; only typed
  facts cross IPC -- the usage-grouping event facts
  (identity-encoded task/bot/model codes with sort
  ranks, numeric value facts) plus day/month codes with
  sort ranks and the previous-window created-at rank
  against the since rank. Bot ids, model names, dates
  and tip text refill locally; no task id, session id
  or credential crosses.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no report
  is fabricated.

Space: report rows arrive already scope-filtered and
the endpoint carries no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``usage_report_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``usage.report``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.report_value import (
    judged_report_method,
    judged_report_params,
    judged_report_space,
    report_error_parts,
)

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)
from .usage_grouping import _encode_events

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"report"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "usage-report.ts"
)


class UsageReportContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class UsageReportRefusalError(UsageReportContractError):
    """The TS usage report core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    Judged (report-check-b): a container/huge space previously
    str()-ified its repr (secrets included) into the envelope;
    garbage now reads the global bucket.
    """
    return judged_report_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    Judged (report-check-b): unhashable/unknown method, bare or
    secret-named params and container space fail closed without
    echoing the garbage.
    """
    judged_method = judged_report_method(method, METHODS)
    if judged_method is None:
        raise UsageReportContractError("unknown usage report method")
    judged_params = judged_report_params(params)
    if judged_params is None:
        raise UsageReportContractError("usage report params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_report_space(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # Judged (report-check-b): non-mapping response/error crashed,
    # container error name/message/params rode repr into the raise.
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = report_error_parts(error, "usage report core refused")
    if parts["name"] == "UsageReportCoreError" and parts["reason"]:
        raise UsageReportRefusalError(parts["reason"], parts["message"])
    raise UsageReportContractError(f"{parts['name']}: {parts['message']}")


class UsageReportClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        if not callable(self._transport):
            raise SidecarUnavailableError(
                "usage report sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "usage report sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``usage.report`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # Judged (report-check-b): garbage envelope never reaches
        # the sidecar; container space/method/params previously
        # rode str() reprs into IPC.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "usage report op has no IPC envelope without a Space")
        space_id = judged_report_space(request.get("space_id"))
        method = judged_report_method(request.get("method"), METHODS)
        params = judged_report_params(request.get("params"))
        if not space_id or method is None or params is None:
            raise SidecarUnavailableError(
                "usage report op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "usage.report",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == "UsageReportCoreError":
                return {"ok": False, "error": {
                    "name": "UsageReportCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "usage report sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "usage report sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: UsageReportClient | None = None


def default_client() -> UsageReportClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = UsageReportClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_USAGE_REPORT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> UsageReportClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return UsageReportClient(
        node_oneshot_transport(default_ts_core_path()))


_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "ZeroDivisionError": ZeroDivisionError,
}


def _agg_out(item: dict[str, Any], ordered: list[str]) -> dict[str, Any]:
    # Item is the judged verdict agg (usage-check-b): counts,
    # tokens and money already real numbers, indices in range.
    return {
        "calls": item["calls"],
        "total_tokens": item["total_tokens"],
        "cost": item["cost"],
        "cost_known_part": item["cost_known_part"],
        "cost_complete": item["cost_complete"],
        "pricing_status": item["pricing_status"],
        "unknown_models": [ordered[c] for c in item["unknown_models"]],
    }


def _capture_token_types(facts, rows) -> None:
    """Fact capture: type name for unconvertible token values,
    so the core can spell the old int() TypeError exactly."""
    for fact, row in zip(facts, rows, strict=True):
        for key in ("tokens_in", "tokens_out"):
            if fact[key]["kind"] == "other":
                fact[key]["type_name"] = type(row.get(key)).__name__


def judge_report(
    events: list[dict[str, Any]],
    prev_all: list[dict[str, Any]],
    *,
    since: Any,
    days: Any,
) -> dict[str, Any]:
    """Usage-report verdict from the TS core. Fail closed.

    Fact extraction only: grouping facts via the
    usage-grouping encoder, day/month strings coded with
    sort ranks, previous-window created-at coded against
    the since rank. Names, dates and tip text refill
    locally from the verdict codes.
    """
    # Judged inputs (usage-check-b): bare-string events crashed
    # or char-split, container created_at/since str()-ified
    # (secret included), container days rode into the report.
    from src.common.usage_value import (
        usage_report_days_or_none, usage_report_error_or_none,
        usage_report_rows_or_none, usage_report_text_or_none,
        usage_report_verdict_or_none)
    judged_days = usage_report_days_or_none(days)
    events = usage_report_rows_or_none(events)
    prev_all = usage_report_rows_or_none(prev_all)
    since_text = usage_report_text_or_none(since) \
        if since is not None else ""
    if judged_days is None or events is None or prev_all is None \
            or since_text is None:
        raise ValueError("usage report inputs are not judged rows")
    days = judged_days
    for row in (*events, *prev_all):
        created = row.get("created_at")
        if created is not None \
                and usage_report_text_or_none(created) is None:
            raise ValueError("usage report inputs are not judged rows")
    facts, ordered = _encode_events(events)
    _capture_token_types(facts, events)
    days_of = [(e.get("created_at") or "")[:10] for e in events]
    day_ordered = sorted({day for day in days_of if day})
    day_code = {day: index for index, day in enumerate(day_ordered)}
    month_ordered = sorted({day[:7] for day in day_ordered})
    month_code = {month: index
                  for index, month in enumerate(month_ordered)}
    for fact, day in zip(facts, days_of, strict=True):
        fact["day_present"] = bool(day)
        fact["day_code"] = day_code.get(day, -1)
        fact["day_rank"] = day_code.get(day, -1)
        fact["month_code"] = month_code.get(day[:7], -1)
        fact["month_rank"] = month_code.get(day[:7], -1)

    prev_facts, prev_ordered = _encode_events(prev_all)
    _capture_token_types(prev_facts, prev_all)
    created_of = [(e.get("created_at") or "") for e in prev_all]
    rank_ordered = sorted(set(created_of) | {since_text})
    rank_of = {text: index for index, text in enumerate(rank_ordered)}
    for fact, created in zip(prev_facts, created_of, strict=True):
        fact["created_rank"] = rank_of[created]

    raw_verdict = default_client().call(
        "report", GLOBAL_SPACE,
        {"events": facts, "prev": prev_facts,
         "since_rank": rank_of[since_text]})
    error_parts = usage_report_error_or_none(raw_verdict)
    if error_parts is None:
        raise UsageReportContractError(
            "usage report verdict is not a judged shape")
    error, message = error_parts
    if error:
        if error == "ForecastError":
            from src.common.forecast import ForecastError

            raise ForecastError(message or error)
        raise _ERROR_CLASSES.get(error, ValueError)(
            message or f"usage report failed: {error}")
    verdict = usage_report_verdict_or_none(
        raw_verdict, names=len(ordered),
        prev_names=len(prev_ordered), days=len(day_ordered),
        months=len(month_ordered), empty=not events)
    if verdict is None:
        raise UsageReportContractError(
            "usage report verdict is not a judged shape")

    current = _agg_out(verdict["current"], ordered)
    daily = [{"date": day_ordered[item["day_code"]],
              **_agg_out(item, ordered)}
             for item in verdict["daily"]]
    monthly = [{"month": month_ordered[item["month_code"]],
                **_agg_out(item, ordered)}
               for item in verdict["monthly"]]
    allocation = {
        "by_bot": [
            {"bot_id": ordered[item["bot"]],
             "cost_known_part": item["cost_known_part"],
             "share_pct": item["share_pct"]}
            for item in verdict["allocation_by_bot"]],
        "by_model": [
            {"model": ordered[item["model"]],
             "cost_known_part": item["cost_known_part"],
             "share_pct": item["share_pct"]}
            for item in verdict["allocation_by_model"]],
    }
    tips = []
    if verdict["tip_unknown"]:
        tips.append("未定价模型费用记未知价："
                    + "、".join(current["unknown_models"])
                    + "，先定价才能控成本。")
    if verdict["tip_top_model"] is not None:
        tips.append(
            f"模型 {ordered[verdict['tip_top_model']]} 占已知费用 "
            f"{float(verdict['tip_top_share_pct'])}%，"
            "可评估换更便宜模型。")
    if verdict["tip_empty"]:
        tips.append("窗口内暂无用量，先用起来再谈省钱。")
    trend = verdict["forecast_trend"]
    confidence = verdict["forecast_confidence"]
    return {
        "days": days,
        "current": current,
        "previous": _agg_out(verdict["previous"], prev_ordered),
        "compare": {
            "calls_delta": verdict["compare"]["calls_delta"],
            "tokens_delta": verdict["compare"]["tokens_delta"],
            "cost_known_delta":
                verdict["compare"]["cost_known_delta"],
        },
        "daily": daily,
        "monthly_billing": monthly,
        "forecast": {
            "daily_avg_cost_known": verdict["forecast_daily_avg"],
            "next_30d_cost_known": verdict["forecast_next_30d"],
            "basis": (f"窗口内 {verdict['active_days']} 个有量日"
                      "已知费用最小二乘趋势投影"
                      f"（趋势 {trend}，置信 {confidence}）"),
            "trend": trend,
            "confidence": confidence,
        },
        "allocation": allocation,
        "saving_tips": tips,
        "free_quota": None,
        "free_quota_note": "未配置免费额度，不编数字；上限见成本上限设置。",
        "recharge": None,
        "recharge_note": "未接入支付/充值通道；模型密钥与账单在各渠道后台处理。",
        "invoice_note": ("发票数据即 monthly_billing（按月汇总）；"
                         "正式发票需渠道后台开具，未接入。"),
    }
