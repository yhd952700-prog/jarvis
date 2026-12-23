"""自我评估裁决 / 任务规划校验 / 主动澄清 / 冲突扫描（智能20 之 5/6/14/15）。

存量权威保留：eval_report+evaluation/（观测底座）、goal_task_graph+
planner_contract（任务八状态唯一权威）、evidence_chain 冲突并列、
DECISIONS 冲突清单制度。成熟开源触发位：promptfoo MIT / Ragas
Apache-2.0（评估集 E POC）、NetworkX BSD-3 / OR-Tools Apache-2.0
（规划原语 E）、OPA Apache-2.0（策略冲突候选）。本切片零新依赖：
确定性检查压过 LLM judge、计划结构校验、澄清策略、冲突只并列不自动改。
"""
from __future__ import annotations

from typing import Any

from ._common import IntelError, finite_number, require_space, same_space_items

SENSITIVE_STEPS = {"send", "payment", "delete", "contract", "publish"}


def eval_verdict(space_id: str, *, deterministic_checks: Any,
                 judge_score: Any = None) -> dict:
    space = require_space(space_id)
    kept, dropped = same_space_items(space, deterministic_checks, "checks")
    judge = None
    if judge_score is not None:
        judge = finite_number(judge_score, "judge_score")
        if not 0.0 <= judge <= 1.0:
            raise IntelError("judge_score out of range")
    if not kept:
        verdict = "insufficient_no_deterministic_checks"
    elif all(c.get("passed") is True for c in kept):
        verdict = "pass"
    elif any(c.get("passed") is not True for c in kept):
        verdict = "fail"
    else:
        verdict = "insufficient_no_deterministic_checks"
    failed = [c.get("name") for c in kept if c.get("passed") is not True]
    return {"space_id": space, "verdict": verdict, "failed_checks": failed,
            "judge_score": judge, "judge_is_signal_only": True,
            "dropped_cross_space": dropped}


def plan_validate(space_id: str, *, steps: Any, resource_caps: Any = None) -> dict:
    space = require_space(space_id)
    kept, dropped = same_space_items(space, steps, "steps")
    if not kept:
        raise IntelError("steps required")
    ids: list[str] = []
    deps: dict[str, list[str]] = {}
    problems: list[str] = []
    usage: dict[str, float] = {}
    for step in kept:
        sid = step.get("id")
        if not isinstance(sid, str) or not sid.strip() or sid in deps:
            raise IntelError("step id required and unique")
        ids.append(sid)
        raw_deps = step.get("deps") or []
        if not isinstance(raw_deps, list) or not all(
                isinstance(d, str) for d in raw_deps):
            raise IntelError("deps must be string list")
        deps[sid] = list(raw_deps)
        kind = step.get("kind")
        if kind in SENSITIVE_STEPS and step.get("approval_required") is not True:
            problems.append(f"sensitive_step_without_approval:{sid}")
        resources = step.get("resources") or {}
        if not isinstance(resources, dict):
            raise IntelError("resources must be object")
        for res, amt in resources.items():
            usage[res] = usage.get(res, 0.0) + finite_number(amt, f"resource[{res}]")
    for sid, ds in deps.items():
        for d in ds:
            if d not in deps:
                problems.append(f"unknown_dependency:{sid}->{d}")
    caps = resource_caps or {}
    if not isinstance(caps, dict):
        raise IntelError("resource_caps must be object")
    for res, cap in caps.items():
        if usage.get(res, 0.0) > finite_number(cap, f"cap[{res}]"):
            problems.append(f"resource_over_cap:{res}")
    # Kahn topological order; leftover nodes imply a cycle
    order, ready = [], [s for s in ids if not [d for d in deps[s] if d in deps]]
    remaining = {s: [d for d in deps[s] if d in deps] for s in ids}
    while ready:
        node = ready.pop(0)
        order.append(node)
        for s in ids:
            if node in remaining[s]:
                remaining[s].remove(node)
                if not remaining[s] and s not in order and s not in ready:
                    ready.append(s)
    if len(order) != len(ids):
        problems.append("dependency_cycle")
        order = []
    return {"space_id": space, "valid": not problems, "problems": problems,
            "topological_order": order, "resource_usage": usage,
            "dropped_cross_space": dropped, "executed": False}


def clarification_policy(space_id: str, *, missing_params: Any, risk: str,
                         reversible: Any, ambiguity: Any = False) -> dict:
    space = require_space(space_id)
    if not isinstance(missing_params, list) or not all(
            isinstance(p, str) for p in missing_params):
        raise IntelError("missing_params must be string list")
    if risk not in ("low", "medium", "high"):
        raise IntelError("risk must be low|medium|high")
    if risk == "high" or (missing_params and risk == "medium"):
        action = "ask_with_options_and_recommendation"
    elif missing_params and reversible is True and risk == "low":
        action = "proceed_with_stated_assumption"
    elif missing_params or ambiguity:
        action = "ask_with_options_and_recommendation"
    else:
        action = "proceed"
    return {"space_id": space, "action": action,
            "missing_params": list(missing_params), "risk": risk}


def conflict_scan(space_id: str, *, records: Any) -> dict:
    """Same key, different values -> side-by-side conflict, never auto-fix."""
    space = require_space(space_id)
    kept, dropped = same_space_items(space, records, "records")
    by_key: dict[str, list[dict]] = {}
    for rec in kept:
        key = rec.get("key")
        if not isinstance(key, str) or not key.strip() or "value" not in rec:
            raise IntelError("record key and value required")
        by_key.setdefault(key, []).append(rec)
    conflicts = []
    for key, rows in sorted(by_key.items()):
        values = {repr(r["value"]) for r in rows}
        if len(values) > 1:
            newest = max(rows, key=lambda r: str(r.get("updated_at") or ""))
            conflicts.append({
                "key": key,
                "entries": [{"value": r["value"], "source": r.get("source"),
                             "updated_at": r.get("updated_at")} for r in rows],
                "suggested_newest_source": newest.get("source"),
                "auto_resolved": False})
    return {"space_id": space, "conflicts": conflicts,
            "dropped_cross_space": dropped}
