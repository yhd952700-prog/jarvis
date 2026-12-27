"""容量规划预算硬闸（技术20，2026-12-23）。

裁定：A 性能预算+硬闸；Locust（MIT）B 开发期压测；k6 AGPL
G+H（REGISTER 架构补强节）。存量 sre/scaling 只有阈值扩缩
决策（单机无扩缩对象），缺预算账本判定：用量对预算逐项比对，
任一超预算即 block（fail-closed），接近预算（>=90%）throttle
预警。磁盘用户配额是本机真实约束（Errno 122 教训），
disk_quota_pct 与其余指标同闸。坏输入拒绝，不猜用量。

Judgement sole authority (dual-engine 207A): the verdicts
(every budget a non-bool positive number, uncollected
usage skipped, collected usage a non-bool number >= 0,
usage above budget breaches, usage at or above
budget * 0.9 warns, any breach blocks, else any warning
throttles, else allow) live ONLY in the TS core
``sidecar/src/capacity-budget-judgement.ts`` (IPC
``capacity.budget``, global_legacy envelope); the former
Python judgement in this module was deleted. This
module is now a thin adapter probing in the old order
(budgets.items iteration staged per entry -- a budget
refusal still beats the usage.get call exactly as
legacy -- then usage.get, isinstance kind, exact
stored numeric value) and extracting typed facts only
(phase, numeric kind/class, exact rational value,
probe-error source, breach/warning counts); metric
names never cross IPC and are sorted locally. Core
unavailable fails closed -- no allow verdict is
fabricated locally.
"""
from __future__ import annotations

import math
from typing import Any


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.capacity_budget_judgement import judge

    verdict = judge("capacity_budget_judgement", params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source == "threshold_overflow":
            # Legacy budget * 0.9 on a huge int budget.
            raise OverflowError(
                "int too large to convert to float")
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"capacity budget probe {source} failed "
            "without a captured error")
    return verdict


def _fact(value: Any) -> dict[str, Any]:
    """Typed numeric fact from the exact stored value
    (unbound as_integer_ratio); overridden
    __int__/__float__/rich-comparison on a numeric
    subclass is not honoured -- registered narrowing,
    the legacy comparisons read the stored value
    absent such overrides."""
    if value is None:
        return {"kind": "none", "cls": None,
                "num": None, "den": None}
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


def assess_capacity(*, usage: dict, budgets: dict) -> dict:
    # Shape gate (budget check 2026-12-27): non-dict
    # budgets/usage crashed AttributeError, a tuple
    # metric key repr-ified into the refusal, and mixed
    # breach keys crashed sorted().  Metric names are
    # judged text; refusals never echo the raw key.
    if not isinstance(budgets, dict) or \
            not isinstance(usage, dict):
        raise ValueError("usage and budgets must be objects")
    for name in budgets:
        if not isinstance(name, str) or not name.strip() or \
                len(name) > 128 or \
                any(ord(ch) < 32 for ch in name):
            raise ValueError("budget metric name must be text")
    breaches: list[str] = []
    warnings: list[str] = []
    for name, budget in budgets.items():
        errors: dict[str, BaseException] = {}
        params: dict[str, Any] = {"phase": "budget_gate",
                                  "budget": None,
                                  "error_source": None}
        try:
            params["budget"] = _fact(budget)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["budget_probe"] = exc
            params["error_source"] = "budget_probe"
        verdict = _judge(params, errors)
        if verdict.get("action") == "refuse":
            raise ValueError(
                f"budget {name} must be positive number")
        value = usage.get(name)
        entry: dict[str, Any] = {"phase": "entry",
                                 "budget": params["budget"],
                                 "usage": None,
                                 "error_source": None}
        try:
            entry["usage"] = _fact(value)
        except BaseException as exc:  # noqa: BLE001
            errors["usage_probe"] = exc
            entry["error_source"] = "usage_probe"
        verdict = _judge(entry, errors)
        action = verdict.get("action")
        if action == "refuse":
            raise ValueError(
                f"usage {name} must be number >= 0")
        if action == "breach":
            breaches.append(name)
        elif action == "warning":
            warnings.append(name)
    verdict = _judge(
        {"phase": "decide", "breaches": len(breaches),
         "warnings": len(warnings)}, {})
    return {"decision": verdict.get("decision"),
            "breaches": sorted(breaches),
            "warnings": sorted(warnings)}


__all__ = ["assess_capacity"]
