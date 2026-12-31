"""灰度发布晋升门判定（技术20，2026-12-23）。

裁定：Velopack（MIT）E 通道 POC（internal→beta→stable）；
Argo/Flagger K8s G/F（REGISTER 架构补强节）。存量
upgrade/channels 是通道选择权威（stable/testing），本层补
晋升门判定：样本量不足 hold、错误率超限 rollback、达标
promote。晋升绝不绕正式包门与签名（bypasses_release_gate
恒 False），判定只产建议，执行走既有升级权威。

Judgement sole authority (dual-engine 206A): the verdicts
(rollout_pct 0..100 gate, the four decide-field >= 0
gates in legacy order, hold/rollback/promote selection
and bypasses_release_gate) live ONLY in the TS core
``sidecar/src/canary-gate-judgement.ts`` (IPC
``canary.gate``, global_legacy envelope); the former
Python judgement in this module was deleted. This
module is now a thin adapter probing in the old order
(metrics.get staged rollout-first, then all four decide
fields before any validation, isinstance kind,
exact stored numeric value) and extracting typed facts
only (phase, numeric kind/class, exact rational value,
probe-error source); channel names never cross IPC and
pass through locally. Core unavailable fails closed --
no promotion verdict is fabricated locally.
"""
from __future__ import annotations

import math
from typing import Any

_DECIDE_FIELDS = (
    "error_rate", "max_error_rate", "samples", "min_samples")


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.canary_gate_judgement import judge

    # gate-check-c: verdict backfill judged against the
    # staged facts; bypasses_release_gate=True, a container
    # decision/reason, garbage action falling through to a
    # decision, and a non-mapping verdict crash all rode
    # before. Garbage fails closed, never promotes.
    from src.common.gate_value import canary_verdict_or_none

    verdict = canary_verdict_or_none(
        judge("canary_gate_judgement", params), params)
    if verdict is None:
        raise TypeError("canary gate verdict rejected")
    if verdict.get("action") == "raise":
        source = verdict.get("source")
        if source in errors:
            raise errors[source]
        raise TypeError(
            "canary gate probe failed without a captured error")
    return verdict


def _fact(value: Any) -> dict[str, Any]:
    """Typed numeric fact from the exact stored value
    (unbound as_integer_ratio); overridden
    __int__/__float__/rich-comparison on a numeric
    subclass is not honoured -- registered narrowing,
    the legacy comparisons read the stored value
    absent such overrides."""
    if isinstance(value, bool):
        return {"kind": "bool", "cls": None,
                "num": None, "den": None}
    if isinstance(value, int):
        num, den = int.as_integer_ratio(value)
        return {"kind": "int", "cls": "finite",
                "num": str(num), "den": str(den)}
    if isinstance(value, float):
        if math.isnan(value):
            cls = "nan"
        elif math.isinf(value):
            cls = "inf" if value > 0 else "-inf"
        else:
            num, den = float.as_integer_ratio(value)
            return {"kind": "float", "cls": "finite",
                    "num": str(num), "den": str(den)}
        return {"kind": "float", "cls": cls,
                "num": None, "den": None}
    return {"kind": "other", "cls": None,
            "num": None, "den": None}


def decide_canary(metrics: dict) -> dict:
    errors: dict[str, BaseException] = {}

    rollout: Any = None
    params: dict[str, Any] = {"phase": "rollout_gate",
                              "rollout": None,
                              "error_source": None}
    try:
        rollout = metrics.get("rollout_pct")
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["rollout_get"] = exc
        params["error_source"] = "rollout_get"
    else:
        try:
            params["rollout"] = _fact(rollout)
        except BaseException as exc:  # noqa: BLE001
            errors["rollout_probe"] = exc
            params["error_source"] = "rollout_probe"
    verdict = _judge(params, errors)
    if verdict.get("action") == "refuse":
        raise ValueError("rollout_pct must be 0..100")

    # Legacy performed all four gets before validating
    # any field; a get error beats every refusal.
    values: dict[str, Any] = {}
    decide: dict[str, Any] = {"phase": "decide",
                              "get_error_source": None,
                              "probe_error_field": None}
    for field in _DECIDE_FIELDS:
        decide[field] = None
        try:
            values[field] = metrics.get(field)
        except BaseException as exc:  # noqa: BLE001
            source = f"{field}_get"
            errors[source] = exc
            decide["get_error_source"] = source
            break
    if decide["get_error_source"] is None:
        for field in _DECIDE_FIELDS:
            try:
                decide[field] = _fact(values[field])
            except BaseException as exc:  # noqa: BLE001
                errors[f"{field}_probe"] = exc
                decide["probe_error_field"] = field
                break
    verdict = _judge(decide, errors)
    if verdict.get("action") == "refuse":
        raise ValueError(
            f"{verdict['check']} must be number >= 0")
    return {"decision": verdict.get("decision"),
            "reason": verdict.get("reason"),
            "channel_from": metrics.get("channel_from"),
            "channel_to": metrics.get("channel_to"),
            "rollout_pct": rollout,
            "bypasses_release_gate":
                verdict.get("bypasses_release_gate")}


__all__ = ["decide_canary"]
