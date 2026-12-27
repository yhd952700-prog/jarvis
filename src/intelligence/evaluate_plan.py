"""自我评估裁决 / 任务规划校验 / 主动澄清 / 冲突扫描（智能20 之 5/6/14/15）。

存量权威保留：eval_report+evaluation/（观测底座）、goal_task_graph+
planner_contract（任务八状态唯一权威）、evidence_chain 冲突并列、
DECISIONS 冲突清单制度。成熟开源触发位：promptfoo MIT / Ragas
Apache-2.0（评估集 E POC）、NetworkX BSD-3 / OR-Tools Apache-2.0
（规划原语 E）、OPA Apache-2.0（策略冲突候选）。本切片零新依赖：
确定性检查压过 LLM judge、计划结构校验、澄清策略、冲突只并列不自动改。

判定唯一权威是 TS 核心
``sidecar/src/intel-evaluate-plan-judgement.ts``
（双引擎 269A 真移植，判定形态 Paperclip MIT
validators，IPC ``intel.evaluate_plan``）：
eval_verdict 确定性检查裁决与失败检查选择（judge
分数只作信号）、plan_validate 敏感步骤/未知依赖/
资源超限/依赖环问题旧序累积与拓扑序、valid 标记
（executed 恒 False）、clarification_policy 动作
选择、conflict_scan 冲突组排序与最新来源建议
（auto_resolved 恒 False）。此前 Python 判定已删，
本模块只做旧序探针适配：探针按旧序执行并在首个
潜在拒绝/探针错误处停探，typed facts 进 IPC
（outcome 枚举、数值、比较/真值布尔、探针错误
源、码点、序号），space/check/step/record 原文、
资源名与异常原文不进 IPC 本地回填，_common 强制
转换、repr/分组、算术与等值/排序比较留 Python
数据面。信封为调用方真 Space；无效 Space 主张
走 global_legacy 信封由 TS 核心裁定旧错误。
核心不可用上抛 fail-closed，绝不本地编造判定。
生产调用方 gateway/intelligence_api 评估计划端点。

怪癖保：确定性检查决定 eval 裁决、judge 分数永不
压过；plan 问题按旧序累积（敏感步骤在步骤循环内、
其后未知依赖、再资源上限、依赖环最后），有环时
拓扑序清空；clarification 高风险或中风险带缺参
必问、低风险可逆缺参才带假设推进、其余缺参或
歧义必问；conflict 组按 key 码点排序、仅多于
一种 value repr 才冲突、最新建议为首个达到
updated_at 文本最大值的行。收窄登记：evil 强制/
等值/hash/repr/真值钩子留 Python 探针按旧序
执行，str 子类排序与集合/字典成员钩子不超出
适配器精确字符串探针复现；重复 evil get/repr
钩子按暂存事实探一次，不按旧版每次重读复现。
"""
from __future__ import annotations

import math
from typing import Any

from ._common import IntelError

SENSITIVE_STEPS = {"send", "payment", "delete", "contract", "publish"}

_MISSING = object()


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException],
           refusals: dict[str, str]) -> dict[str, Any]:
    from src.dual_engine.intel_evaluate_plan_judgement import judge

    verdict = judge(method, envelope, params)
    action = verdict.get("action")
    if action == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"intel evaluate-plan probe {source} failed "
            "without a captured error")
    if isinstance(action, str) and action in refusals:
        raise IntelError(refusals[action])
    return verdict


def _space_gate(method: str, space_id: Any) -> str:
    """Probe require_space in legacy order; the TS
    core decides the refusal. An invalid claim
    travels under global_legacy."""
    from src.dual_engine.intel_evaluate_plan_judgement import (
        GLOBAL_SPACE,
    )

    errors: dict[str, BaseException] = {}
    if not isinstance(space_id, str):
        envelope, kind = GLOBAL_SPACE, "not_str"
    else:
        try:
            truthy = bool(space_id.strip())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            envelope, kind = GLOBAL_SPACE, "ok"
            errors["space_probe"] = exc
        else:
            if truthy:
                envelope, kind = str.__str__(space_id), "ok"
            else:
                envelope, kind = GLOBAL_SPACE, "blank"
    verdict = _judge(
        method, envelope,
        {"phase": "space", "space_kind": kind,
         "stop": "error" if errors else None,
         "error_source": "space_probe" if errors else None},
        errors, {"refuse_space": "space_id required"})
    if verdict.get("action") != "continue":
        raise TypeError(
            f"intel evaluate-plan space verdict unexpected: "
            f"{verdict.get('action')!r}")
    return envelope


class _EvaluatePlanProbe:
    """Legacy-order probe state: facts for the TS
    core, captured errors and refusal messages
    rendered locally. Probing stops at the first
    potential refusal or probe error, exactly
    where legacy would have raised."""

    def __init__(self, method_kind: str) -> None:
        self.facts: dict[str, Any] = {
            "phase": "body", "method_kind": method_kind,
            "stop": None, "error_source": None}
        self.errors: dict[str, BaseException] = {}
        self.refusals: dict[str, str] = {}

    @property
    def stopped(self) -> bool:
        return self.facts["stop"] is not None

    def refuse(self, action: str, message: str) -> None:
        self.facts["stop"] = action
        self.refusals[action] = message

    def error(self, source: str, exc: BaseException) -> None:
        self.facts["stop"] = "error"
        self.facts["error_source"] = source
        self.errors[source] = exc

    def judge(self, method: str, envelope: str) -> dict[str, Any]:
        return _judge(method, envelope, self.facts,
                      self.errors, self.refusals)


def _finite(probe: _EvaluatePlanProbe, value: Any, name: str,
            action: str) -> float | None:
    """Probe finite_number in legacy order."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        probe.refuse(action, f"{name} must be a number")
        return None
    try:
        out = float(value)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("finite_probe", exc)
        return None
    if not math.isfinite(out):
        probe.refuse(action, f"{name} must be finite")
        return None
    return out


def _get(probe: _EvaluatePlanProbe, obj: Any, key: str,
         default: Any = _MISSING) -> Any:
    try:
        if default is _MISSING:
            return obj.get(key)
        return obj.get(key, default)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("get_probe", exc)
        return None


def _same_space(probe: _EvaluatePlanProbe, space: Any, items: Any,
                name: str) -> tuple[list[Any], int]:
    """Probe same_space_items in legacy order."""
    if not isinstance(items, list):
        probe.refuse("refuse_items_list", f"{name} must be a list")
        return [], 0
    kept: list[Any] = []
    dropped = 0
    try:
        iterator = iter(items)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("item_probe", exc)
        return [], 0
    while True:
        try:
            item = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("item_probe", exc)
            break
        if not isinstance(item, dict):
            probe.refuse("refuse_items_entry",
                         f"{name} entries must be objects")
            break
        tag = _get(probe, item, "space_id")
        if probe.stopped:
            break
        if tag is not None:
            try:
                neq = bool(tag != space)
            except BaseException as exc:  # noqa: BLE001
                probe.error("item_probe", exc)
                break
            if neq:
                dropped += 1
                continue
        kept.append(item)
    return kept, dropped


def _text_ok(probe: _EvaluatePlanProbe, value: Any, source: str) -> bool:
    """Probe ``isinstance(value, str) and value.strip()``."""
    if not isinstance(value, str):
        return False
    try:
        return bool(value.strip())
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error(source, exc)
        return False


def _codepoints(value: str) -> list[int]:
    return [ord(ch) for ch in str.__str__(value)]


def eval_verdict(space_id: str, *, deterministic_checks: Any,
                 judge_score: Any = None) -> dict:
    envelope = _space_gate("eval_verdict", space_id)
    probe = _EvaluatePlanProbe("eval")
    kept, dropped = _same_space(
        probe, space_id, deterministic_checks, "checks")
    judge: float | None = None
    if not probe.stopped:
        probe.facts["dropped"] = dropped
        probe.facts["judge_state"] = "none"
        probe.facts["judge_score"] = None
        if judge_score is not None:
            judge = _finite(probe, judge_score, "judge_score",
                            "refuse_judge")
            if not probe.stopped:
                if not 0.0 <= judge <= 1.0:
                    probe.refuse("refuse_judge_range",
                                 "judge_score out of range")
                else:
                    probe.facts["judge_state"] = "value"
                    probe.facts["judge_score"] = judge
    passed: list[bool] = []
    names: list[Any] = []
    if not probe.stopped:
        for check in kept:
            raw = _get(probe, check, "passed")
            if probe.stopped:
                break
            is_true = raw is True
            passed.append(is_true)
            if not is_true:
                names.append(_get(probe, check, "name"))
                if probe.stopped:
                    break
            else:
                names.append(None)
    probe.facts["passed_is_true"] = passed
    verdict = probe.judge("eval_verdict", envelope)
    if verdict.get("action") != "eval":
        raise TypeError(
            f"intel evaluate-plan eval verdict unexpected: "
            f"{verdict.get('action')!r}")
    return {
        "space_id": space_id,
        "verdict": verdict["verdict"],
        "failed_checks": [names[i]
                          for i in verdict["failed_indices"]],
        "judge_score": judge,
        "judge_is_signal_only": verdict["judge_is_signal_only"],
        "dropped_cross_space": verdict["dropped_cross_space"],
    }


def plan_validate(space_id: str, *, steps: Any,
                  resource_caps: Any = None) -> dict:
    envelope = _space_gate("plan_validate", space_id)
    probe = _EvaluatePlanProbe("plan")
    kept, dropped = _same_space(probe, space_id, steps, "steps")
    if not probe.stopped and not kept:
        probe.refuse("refuse_steps", "steps required")
    ids: list[Any] = []
    deps_by_id: dict[Any, list[Any]] = {}
    step_deps: list[list[Any]] = []
    sensitive: list[bool] = []
    usage: dict[Any, float] = {}
    for step in kept:
        if probe.stopped:
            break
        sid = _get(probe, step, "id")
        if probe.stopped:
            break
        sid_ok = _text_ok(probe, sid, "text_probe")
        if probe.stopped:
            break
        duplicate = False
        if sid_ok:
            try:
                duplicate = bool(sid in deps_by_id)
            except BaseException as exc:  # noqa: BLE001
                probe.error("seen_probe", exc)
                break
        if not sid_ok or duplicate:
            probe.refuse("refuse_step_id",
                         "step id required and unique")
            break
        ids.append(sid)
        raw_deps = _get(probe, step, "deps")
        if probe.stopped:
            break
        try:
            deps_value = raw_deps or []
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("deps_probe", exc)
            break
        deps_ok = isinstance(deps_value, list)
        dep_list: list[Any] = []
        if deps_ok:
            try:
                iterator = iter(deps_value)
            except BaseException as exc:  # noqa: BLE001
                probe.error("deps_probe", exc)
                break
            while True:
                try:
                    dep = next(iterator)
                except StopIteration:
                    break
                except BaseException as exc:  # noqa: BLE001
                    probe.error("deps_probe", exc)
                    break
                dep_list.append(dep)
                if not isinstance(dep, str):
                    deps_ok = False
                    # Legacy all() stops at the first
                    # non-string; probing stops there too.
                    break
            if probe.stopped:
                break
        if not deps_ok:
            probe.refuse("refuse_deps",
                         "deps must be string list")
            break
        try:
            deps_by_id[sid] = list(dep_list)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("seen_probe", exc)
            break
        step_deps.append(dep_list)
        kind = _get(probe, step, "kind")
        if probe.stopped:
            break
        flag = False
        try:
            is_sensitive = bool(kind in SENSITIVE_STEPS)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("kind_probe", exc)
            break
        if is_sensitive:
            approval = _get(probe, step, "approval_required")
            if probe.stopped:
                break
            flag = approval is not True
        sensitive.append(flag)
        resources = _get(probe, step, "resources")
        if probe.stopped:
            break
        try:
            resources_value = resources or {}
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("resources_probe", exc)
            break
        if not isinstance(resources_value, dict):
            probe.refuse("refuse_resources",
                         "resources must be object")
            break
        try:
            res_items = iter(resources_value.items())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("resources_probe", exc)
            break
        while not probe.stopped:
            try:
                res, amt = next(res_items)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001
                probe.error("resources_probe", exc)
                break
            try:
                current = usage.get(res, 0.0)
                name = f"resource[{res}]"
            except BaseException as exc:  # noqa: BLE001
                probe.error("resources_probe", exc)
                break
            amount = _finite(probe, amt, name, "refuse_resource")
            if probe.stopped:
                break
            try:
                usage[res] = current + amount
            except BaseException as exc:  # noqa: BLE001
                probe.error("resources_probe", exc)
                break
    dep_known: list[list[bool]] = []
    dep_indices: list[list[int]] = []
    if not probe.stopped:
        index_by_id: dict[Any, int] = {}
        for i, sid in enumerate(ids):
            try:
                index_by_id[sid] = i
            except BaseException as exc:  # noqa: BLE001
                probe.error("seen_probe", exc)
                break
        if not probe.stopped:
            for dep_list in step_deps:
                known_row: list[bool] = []
                index_row: list[int] = []
                for dep in dep_list:
                    try:
                        known = bool(dep in deps_by_id)
                        index = index_by_id[dep] if known else -1
                    except BaseException as exc:  # noqa: BLE001
                        probe.error("deps_probe", exc)
                        break
                    known_row.append(known)
                    index_row.append(index)
                dep_known.append(known_row)
                dep_indices.append(index_row)
                if probe.stopped:
                    break
    cap_names: list[Any] = []
    cap_usage: list[float] = []
    cap_values: list[float] = []
    if not probe.stopped:
        try:
            caps = resource_caps or {}
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("caps_probe", exc)
            caps = {}
        if not probe.stopped and not isinstance(caps, dict):
            probe.refuse("refuse_caps",
                         "resource_caps must be object")
        if not probe.stopped:
            try:
                cap_items = iter(caps.items())
            except BaseException as exc:  # noqa: BLE001
                probe.error("caps_probe", exc)
                cap_items = iter(())
            while not probe.stopped:
                try:
                    res, cap = next(cap_items)
                except StopIteration:
                    break
                except BaseException as exc:  # noqa: BLE001
                    probe.error("caps_probe", exc)
                    break
                try:
                    current = usage.get(res, 0.0)
                    name = f"cap[{res}]"
                except BaseException as exc:  # noqa: BLE001
                    probe.error("caps_probe", exc)
                    break
                value = _finite(probe, cap, name, "refuse_cap")
                if probe.stopped:
                    break
                cap_names.append(res)
                cap_usage.append(current)
                cap_values.append(value)
    probe.facts["sensitive_without_approval"] = sensitive
    probe.facts["dep_known"] = dep_known
    probe.facts["dep_indices"] = dep_indices
    probe.facts["cap_usage"] = cap_usage
    probe.facts["cap_values"] = cap_values
    probe.facts["dropped"] = dropped
    verdict = probe.judge("plan_validate", envelope)
    if verdict.get("action") != "plan":
        raise TypeError(
            f"intel evaluate-plan plan verdict unexpected: "
            f"{verdict.get('action')!r}")
    problems: list[str] = []
    for problem in verdict["problems"]:
        kind = problem["kind"]
        if kind == "sensitive":
            problems.append(
                "sensitive_step_without_approval:"
                f"{ids[problem['step']]}")
        elif kind == "unknown":
            problems.append(
                "unknown_dependency:"
                f"{ids[problem['step']]}->"
                f"{step_deps[problem['step']][problem['dep']]}")
        elif kind == "over_cap":
            problems.append(
                f"resource_over_cap:{cap_names[problem['cap']]}")
        elif kind == "cycle":
            problems.append("dependency_cycle")
        else:
            raise TypeError(
                f"intel evaluate-plan problem unexpected: "
                f"{kind!r}")
    return {
        "space_id": space_id,
        "valid": verdict["valid"],
        "problems": problems,
        "topological_order": [ids[i] for i in
                              verdict["topological_order"]],
        "resource_usage": usage,
        "dropped_cross_space": verdict["dropped_cross_space"],
        "executed": verdict["executed"],
    }


def clarification_policy(space_id: str, *, missing_params: Any,
                         risk: str, reversible: Any,
                         ambiguity: Any = False) -> dict:
    envelope = _space_gate("clarification_policy", space_id)
    probe = _EvaluatePlanProbe("clarification")
    missing: list[Any] = []
    if not isinstance(missing_params, list):
        probe.refuse("refuse_missing",
                     "missing_params must be string list")
    else:
        try:
            iterator = iter(missing_params)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("missing_probe", exc)
            iterator = iter(())
        while not probe.stopped:
            try:
                param = next(iterator)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001
                probe.error("missing_probe", exc)
                break
            missing.append(param)
            if not isinstance(param, str):
                # Legacy all() stops at the first
                # non-string; probing stops there too.
                probe.refuse("refuse_missing",
                             "missing_params must be string list")
                break
    risk_kind = "low"
    if not probe.stopped:
        try:
            known = bool(risk in ("low", "medium", "high"))
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("risk_probe", exc)
            known = False
        if not probe.stopped and not known:
            probe.refuse("refuse_risk",
                         "risk must be low|medium|high")
        if not probe.stopped and known:
            # Exact-string probe: subclass equality
            # hooks are not re-read (narrowing).
            risk_kind = str.__str__(risk) \
                if isinstance(risk, str) else "low"
            if risk_kind not in ("low", "medium", "high"):
                risk_kind = "low"
    reversible_is_true = reversible is True
    ambiguity_truthy = False
    if not probe.stopped:
        # Legacy only reads ambiguity truthiness on
        # the third branch; probe it only there.
        # ``missing_params or ambiguity`` short-circuits
        # on a non-empty missing list, and high risk
        # already took the first branch.
        reaches_ambiguity = not missing and risk_kind != "high"
        if reaches_ambiguity:
            try:
                ambiguity_truthy = bool(ambiguity)
            except BaseException as exc:  # noqa: BLE001
                probe.error("ambiguity_probe", exc)
    probe.facts["missing_count"] = len(missing)
    probe.facts["risk_kind"] = risk_kind
    probe.facts["reversible_is_true"] = reversible_is_true
    probe.facts["ambiguity_truthy"] = ambiguity_truthy
    verdict = probe.judge("clarification_policy", envelope)
    if verdict.get("action") != "clarification":
        raise TypeError(
            f"intel evaluate-plan clarification verdict "
            f"unexpected: {verdict.get('action')!r}")
    return {
        "space_id": space_id,
        "action": verdict["clarification_action"],
        "missing_params": list(missing_params)
        if not probe.stopped else list(missing),
        "risk": risk,
    }


def conflict_scan(space_id: str, *, records: Any) -> dict:
    """Same key, different values -> side-by-side
    conflict, never auto-fix."""
    envelope = _space_gate("conflict_scan", space_id)
    probe = _EvaluatePlanProbe("conflict")
    kept, dropped = _same_space(probe, space_id, records, "records")
    groups: list[dict[str, Any]] = []
    by_key: dict[Any, int] = {}
    for rec in kept:
        if probe.stopped:
            break
        key = _get(probe, rec, "key")
        if probe.stopped:
            break
        key_ok = _text_ok(probe, key, "text_probe")
        if probe.stopped:
            break
        has_value = False
        if key_ok:
            try:
                has_value = bool("value" in rec)
            except BaseException as exc:  # noqa: BLE001
                probe.error("record_probe", exc)
                break
        if not key_ok or not has_value:
            probe.refuse("refuse_record",
                         "record key and value required")
            break
        try:
            group_index = by_key.get(key)
            if group_index is None:
                group_index = len(groups)
                by_key[key] = group_index
                groups.append({"key": key, "rows": []})
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("record_probe", exc)
            break
        groups[group_index]["rows"].append(rec)
    facts_groups: list[dict[str, Any]] = []
    entries_by_group: list[list[dict[str, Any]]] = []
    if not probe.stopped:
        # Stage repr/entry probes in legacy sorted-key
        # order; the TS core re-derives that order
        # from key codepoints and decides conflicts.
        try:
            staged = sorted(
                range(len(groups)),
                key=lambda i: str.__str__(groups[i]["key"]))
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("record_probe", exc)
            staged = []
        staged_facts: dict[int, dict[str, Any]] = {}
        staged_entries: dict[int, list[dict[str, Any]]] = {}
        for gi in staged:
            if probe.stopped:
                break
            rows = groups[gi]["rows"]
            reprs: set[str] = set()
            for rec in rows:
                try:
                    value = rec["value"]
                    reprs.add(repr(value))
                except BaseException as exc:  # noqa: BLE001
                    probe.error("record_probe", exc)
                    break
            if probe.stopped:
                break
            distinct = len(reprs)
            updated: list[list[int]] = []
            entries: list[dict[str, Any]] = []
            if distinct > 1:
                for rec in rows:
                    raw = _get(probe, rec, "updated_at")
                    if probe.stopped:
                        break
                    try:
                        text = str(raw or "")
                    except BaseException as exc:  # noqa: BLE001
                        probe.error("record_probe", exc)
                        break
                    updated.append(_codepoints(text))
                if probe.stopped:
                    break
                for rec in rows:
                    try:
                        value = rec["value"]
                    except BaseException as exc:  # noqa: BLE001
                        probe.error("record_probe", exc)
                        break
                    source = _get(probe, rec, "source")
                    if probe.stopped:
                        break
                    updated_at = _get(probe, rec, "updated_at")
                    if probe.stopped:
                        break
                    entries.append({
                        "value": value,
                        "source": source,
                        "updated_at": updated_at,
                    })
                if probe.stopped:
                    break
            staged_facts[gi] = {
                "key_codepoints": _codepoints(groups[gi]["key"]),
                "distinct_repr_count": distinct,
                "updated_codepoints": updated,
            }
            staged_entries[gi] = entries
        if not probe.stopped:
            facts_groups = [staged_facts[i]
                            for i in range(len(groups))]
            entries_by_group = [staged_entries[i]
                                for i in range(len(groups))]
    probe.facts["groups"] = facts_groups
    probe.facts["dropped"] = dropped
    verdict = probe.judge("conflict_scan", envelope)
    if verdict.get("action") != "conflict":
        raise TypeError(
            f"intel evaluate-plan conflict verdict unexpected: "
            f"{verdict.get('action')!r}")
    conflicts: list[dict[str, Any]] = []
    for conflict in verdict["conflicts"]:
        gi = conflict["group"]
        entries = entries_by_group[gi]
        conflicts.append({
            "key": groups[gi]["key"],
            "entries": entries,
            "suggested_newest_source":
                entries[conflict["newest_row"]]["source"],
            "auto_resolved": conflict["auto_resolved"],
        })
    return {
        "space_id": space_id,
        "conflicts": conflicts,
        "dropped_cross_space": verdict["dropped_cross_space"],
    }
