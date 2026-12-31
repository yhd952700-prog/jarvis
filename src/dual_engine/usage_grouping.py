"""Python calling contract for the dual-engine usage grouping core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Usage-summary grouping judgement (task-key derivation
  precedence correlation_task > goal_session > chat_session >
  correlation > unknown, cost rollup with unpriced-model
  collection and round(..., 6) half-even, per-task and
  per-bot grouping with dominant-model tie-break by name
  order, cost-descending order with unpriced groups sinking
  last, workbench-session bot attribution, per-model
  grouping and call counts) lives ONLY in the TypeScript
  core ``sidecar/src/usage-grouping.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared/package.json
  declares MIT, covered by the repository root LICENSE (MIT),
  no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL
  paths). This module deliberately does NOT reimplement any
  of those rules -- the former Python judgement in
  ``src/gateway/usage_summary.py`` (_task_key / _cost_rollup /
  _group_tasks / _group_bots / _event_bot_id) was deleted
  when this contract landed; that module is now a thin
  adapter over the judge helpers below (usage rows stay
  Python single truth; only typed facts -- identity-encoded
  task/bot/model candidate codes with sort ranks,
  classification booleans and numeric value facts -- cross
  IPC, never a task id, bot id, model name,
  session/correlation id or credential).
- If no transport is available the caller must fail closed:
  the call raises and no Python fallback decision path runs
  when the core is down -- no grouping is fabricated.

Space: calls travel under the explicit endpoint Space when
given, else the existing ``global_legacy`` bucket, mirroring
the other judgement cores. The signed envelope and params
space must match, and the TS core refuses a payload
``space_id`` / ``usage_grouping_space_id`` that disagrees.
The bucket grants nothing.

Transport is injected like the other cores: the persistent
sidecar host supplies IPC method ``usage.grouping``; the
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
from src.common.money_amount import decimal_of_int as _decimal_of_int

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

METHODS = frozenset({"group_tasks", "group_bots", "rollup",
                     "bot_ids", "model_calls", "model_group"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "usage-grouping.ts"
)


class UsageGroupingContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class UsageGroupingRefusalError(UsageGroupingContractError):
    """The TS usage grouping core refused; ``reason`` is readable."""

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
        raise UsageGroupingContractError(
            f"unknown usage grouping method: {method}")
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
    message = str(error.get("message") or "usage grouping core refused")
    reason = error.get("reason")
    if name == "UsageGroupingCoreError" and isinstance(reason, str) and reason:
        raise UsageGroupingRefusalError(reason, message)
    raise UsageGroupingContractError(f"{name}: {message}")


class UsageGroupingClient:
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
                f"usage grouping sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``usage.grouping`` with op = analytics method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "usage grouping op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "usage.grouping",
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
            if match and match.group(1) == "UsageGroupingCoreError":
                return {"ok": False, "error": {
                    "name": "UsageGroupingCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"usage grouping sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: UsageGroupingClient | None = None


def default_client() -> UsageGroupingClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated usage grouping."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = UsageGroupingClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_USAGE_GROUPING_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> UsageGroupingClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return UsageGroupingClient(node_oneshot_transport(default_ts_core_path()))


# ---------------------------------------------------------------------------
# Adapter: typed facts only. No grouping formula lives here;
# classification/order/errors are the TS core's verdict.
# Candidate identity strings are extracted locally and
# identity-encoded (code = sort rank); the precedence
# decision between candidates is the TS core's.
# ---------------------------------------------------------------------------


def _fact(value: Any) -> dict[str, Any]:
    """Shape conversion: Python value -> typed fact, no judgement.

    Exact types only, bounded payloads (dashboard/push
    precedent): evil subclass hooks never run, giant
    int/string payloads read "other" for the TS core to
    refuse fail-closed instead of echoing across IPC.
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
        if len(value) > 256:
            return {"kind": "other", "value": None,
                    "truthy": bool(value)}
        return {"kind": "string", "value": value, "truthy": bool(value)}
    if type(value) in (bytes, bytearray):
        if len(value) > 256:
            return {"kind": "other", "value": None, "truthy": True}
        return {"kind": "bytes",
                "value": bytes(value).decode("latin-1"),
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


def _encode_events(
    events: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Extract candidate strings, identity-encode with sort ranks."""
    extracted = []
    names: set[str] = set()
    for event in events:
        from src.common.actor_value import identity_text_or_empty

        correlation = identity_text_or_empty(event.get("correlation_id"))
        seg = ""
        if ":task:" in correlation:
            seg = correlation.split(":task:", 1)[1].split(":", 1)[0].strip()
        session = identity_text_or_empty(event.get("session_id"))
        actor = identity_text_or_empty(event.get("actor"), 128)
        model = identity_text_or_empty(event.get("model"))
        is_workbench = session.startswith("workbench-") and len(session) > 10
        workbench = session[len("workbench-"):] if is_workbench else ""
        row = {
            "seg": seg,
            "session": session,
            "correlation": correlation,
            "workbench": workbench,
            "actor": actor,
            "model": model,
            "is_workbench": is_workbench,
            "event": event,
        }
        extracted.append(row)
        names.update(
            [seg, session, correlation, "unknown", workbench, actor, model])
    ordered = sorted(names)
    code = {name: index for index, name in enumerate(ordered)}
    facts = []
    for row in extracted:
        event = row["event"]
        cost = event.get("cost")
        facts.append({
            "task_seg": code[row["seg"]],
            "task_seg_rank": code[row["seg"]],
            "seg_present": bool(row["seg"]),
            "session": code[row["session"]],
            "session_rank": code[row["session"]],
            "session_goal": row["session"].startswith("goal:"),
            "session_nonempty": bool(row["session"]),
            "correlation": code[row["correlation"]],
            "correlation_rank": code[row["correlation"]],
            "correlation_nonempty": bool(row["correlation"]),
            "unknown": code["unknown"],
            "unknown_rank": code["unknown"],
            "bot_workbench": code[row["workbench"]],
            "bot_workbench_rank": code[row["workbench"]],
            "is_workbench": row["is_workbench"],
            "actor": code[row["actor"]],
            "actor_rank": code[row["actor"]],
            "model": code[row["model"]],
            "model_rank": code[row["model"]],
            "model_nonempty": bool(row["model"]),
            "tokens_in": _fact(event.get("tokens_in")),
            "tokens_out": _fact(event.get("tokens_out")),
            "cost": None if cost is None else _fact(cost),
        })
    return facts, ordered


def _judge(
    method: str,
    events: list[dict[str, Any]],
    space_id: Any = None,
) -> tuple[dict[str, Any], list[str]]:
    facts, ordered = _encode_events(events)
    verdict = default_client().call(
        method, envelope_space_id(space_id), {"events": facts})
    error = verdict.get("error")
    if error:
        raise _ERROR_CLASSES.get(error, ValueError)(
            verdict.get("message") or f"usage grouping failed: {error}")
    return verdict, ordered


def _rollup_out(item: dict[str, Any], ordered: list[str]) -> dict[str, Any]:
    return {
        "cost": (None if item["cost"] is None else float(item["cost"])),
        "cost_known_part": float(item["cost_known_part"]),
        "cost_complete": item["cost_complete"],
        "pricing_status": item["pricing_status"],
        "unknown_models": [ordered[c] for c in item["unknown_models"]],
    }


def judge_group_tasks(
    events: list[dict[str, Any]], *, space_id: Any = None,
) -> list[dict[str, Any]]:
    """Per-task grouping verdict from the TS core. Fail closed."""
    verdict, ordered = _judge("group_tasks", events, space_id)
    return [
        {
            "task_id": ordered[item["task"]],
            "name": ordered[item["task"]],
            "source": item["source"],
            "model": ordered[item["model"]],
            "models": [ordered[c] for c in item["models"]],
            "calls": item["calls"],
            "tokens_in": int(item["tokens_in"]),
            "tokens_out": int(item["tokens_out"]),
            "total_tokens": int(item["total_tokens"]),
            **_rollup_out(item, ordered),
        }
        for item in verdict["items"]
    ]


def judge_group_bots(
    events: list[dict[str, Any]], *, space_id: Any = None,
) -> list[dict[str, Any]]:
    """Per-bot grouping verdict from the TS core. Fail closed."""
    verdict, ordered = _judge("group_bots", events, space_id)
    return [
        {
            "bot_id": ordered[item["bot"]],
            "source": item["source"],
            "calls": item["calls"],
            "tokens_in": int(item["tokens_in"]),
            "tokens_out": int(item["tokens_out"]),
            "total_tokens": int(item["total_tokens"]),
            "models": [ordered[c] for c in item["models"]],
            **_rollup_out(item, ordered),
        }
        for item in verdict["items"]
    ]


def judge_rollup(
    events: list[dict[str, Any]], *, space_id: Any = None,
) -> dict[str, Any]:
    """Cost rollup verdict from the TS core. Fail closed."""
    verdict, ordered = _judge("rollup", events, space_id)
    return _rollup_out(verdict, ordered)


def judge_bot_ids(
    events: list[dict[str, Any]], *, space_id: Any = None,
) -> list[str]:
    """Per-event bot attribution verdict from the TS core."""
    verdict, ordered = _judge("bot_ids", events, space_id)
    return [ordered[c] for c in verdict["bots"]]


def judge_model_calls(
    events: list[dict[str, Any]], *, space_id: Any = None,
) -> dict[str, int]:
    """Per-model call-count verdict from the TS core."""
    verdict, ordered = _judge("model_calls", events, space_id)
    return {ordered[item["model"]]: item["calls"]
            for item in verdict["items"]}


def judge_model_group(
    events: list[dict[str, Any]], *, space_id: Any = None,
) -> dict[str, Any]:
    """Space-branch totals + per-model grouping verdict."""
    verdict, ordered = _judge("model_group", events, space_id)
    return {
        "calls": verdict["calls"],
        "tokens_in": int(verdict["tokens_in"]),
        "tokens_out": int(verdict["tokens_out"]),
        "rollup": _rollup_out(verdict["rollup"], ordered),
        "by_model": [
            {
                "model": ordered[item["model"]],
                "calls": item["calls"],
                "tokens_in": int(item["tokens_in"]),
                "tokens_out": int(item["tokens_out"]),
                **_rollup_out(item, ordered),
            }
            for item in verdict["by_model"]
        ],
    }
