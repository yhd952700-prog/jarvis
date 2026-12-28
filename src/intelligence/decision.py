"""预测决策门 / 方案评分 / 风险信号 / 机会卡（智能20 之 1/16/17/18）。

存量权威保留：时间序列预测 src.common.forecast（TS 核心）、情景推演
src.common.scenario_sim、机会雷达 src.ai.opportunity_radar、成本异常
src.ai.cost_anomaly。本模块只补确定性决策层薄切片，零新依赖：
不算预测、不报编造概率、不自动执行任何动作。
成熟开源触发位（登记不引入）：StatsForecast Apache-2.0 / Prophet MIT
（预测，真实经营序列触发）、scikit-criteria BSD-3 / pymcdm MIT
（MCDA 方法集）、PyOD BSD-2（异常检测）。

判定唯一权威是 TS 核心
``sidecar/src/intel-decision-judgement.ts``
（双引擎 266A 真移植，判定形态 Paperclip MIT
validators，IPC ``intel.decision``）：
forecast_decision_gate 样本/置信/依据理由与敏感
动作标记、score_options 显式权重 MCDA 评分排名、
risk_signals 阈值方向与样本概率注记、
opportunity_cards 去重结果/时效/相关性排序；
approval_required 恒 True、executed 与
contacted_anyone 恒 False。此前 Python 判定已删，
本模块只做旧序探针适配：探针按旧序执行并在首个
潜在拒绝/探针错误处停探，typed facts 进 IPC
（outcome 枚举、数值、比较/真值布尔、探针错误
源、码点、序号），space/action/option id/
criterion/signal name/title/source 原文与异常
原文不进 IPC 本地回填，_common 强制转换、
datetime 解析与算术、等值/排序比较留 Python
数据面。信封为调用方真 Space；无效 Space 主张
走 global_legacy 信封由 TS 核心裁定旧错误。
核心不可用上抛 fail-closed，绝不本地编造判定。
生产调用方 gateway/intelligence_api 决策端点。

怪癖保：forecast 理由按旧序累积、敏感动作永不
执行；MCDA 权重按最终科目序归一、排名并列按
option id 码点序；risk 概率恒 None（只规则
信号）；opportunity 按归一 title/source 键去重、
stale 严格超 30 天、相关性排序稳定。收窄登记：
evil 强制/等值/hash/datetime 钩子留 Python 探针
按旧序执行，str 子类排序与集合成员钩子不超出
适配器精确字符串探针复现；自定义 datetime-like
对象产出的非有限 age 不复现。
"""
from __future__ import annotations

import math
import re
from datetime import UTC, datetime
from typing import Any

from ._common import IntelError

SENSITIVE_ACTIONS = {"order", "payment", "pricing", "send", "delete", "contract"}
MIN_FORECAST_SAMPLES = 8
MIN_RISK_SAMPLES = 5

_MISSING = object()


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException],
           refusals: dict[str, str]) -> dict[str, Any]:
    from src.dual_engine.intel_decision_judgement import judge

    # decision-check-b 2026-12-27: verdict backfill was
    # unjudged -- tampered executed/approval/auto/contacted
    # read True, indices -1 wrapped, container action/source
    # echoed. Only the exact TS shape passes (decision_value).
    from src.common.decision_value import (
        intel_decision_verdict_or_none)
    verdict = intel_decision_verdict_or_none(
        judge(method, envelope, params))
    if verdict is None:
        raise TypeError("intel decision verdict shape is invalid")
    action = verdict["action"]
    if action == "raise":
        source = verdict["source"]
        if source in errors:
            raise errors[source]
        raise TypeError(
            "intel decision probe failed "
            "without a captured error")
    if action in refusals:
        raise IntelError(refusals[action])
    return verdict


def _space_gate(method: str, space_id: Any) -> str:
    """Probe require_space in legacy order; the TS
    core decides the refusal. An invalid claim
    travels under global_legacy."""
    from src.dual_engine.intel_decision_judgement import GLOBAL_SPACE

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
            "intel decision space verdict unexpected")
    return envelope


class _DecisionProbe:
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


def _text_ok(probe: _DecisionProbe, value: Any, source: str) -> bool:
    """Probe ``isinstance(value, str) and value.strip()``."""
    if not isinstance(value, str):
        return False
    try:
        return bool(value.strip())
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error(source, exc)
        return False


def _finite(probe: _DecisionProbe, value: Any, name: str,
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


def _nonneg(probe: _DecisionProbe, value: Any, name: str,
            action: str) -> int | None:
    """Probe nonneg_int; return the count capped
    for IPC (the TS core only compares it against
    small thresholds; the original is refilled
    locally)."""
    if isinstance(value, bool) or not isinstance(value, int):
        probe.refuse(
            action, f"{name} must be a non-negative integer")
        return None
    try:
        negative = bool(value < 0)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("nonneg_probe", exc)
        return None
    if negative:
        probe.refuse(
            action, f"{name} must be a non-negative integer")
        return None
    return value if value < 1000000 else 1000000


def _get(probe: _DecisionProbe, obj: Any, key: str,
         default: Any = _MISSING) -> Any:
    try:
        if default is _MISSING:
            return obj.get(key)
        return obj.get(key, default)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error("get_probe", exc)
        return None


def _same_space(probe: _DecisionProbe, space: Any, items: Any,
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


def forecast_decision_gate(space_id: str, *, sample_count: Any,
                           forecast: Any, action_kind: str) -> dict:
    """Gate a forecast-backed decision; never executes the action."""
    envelope = _space_gate("forecast_decision_gate", space_id)
    probe = _DecisionProbe("forecast")
    capped = _nonneg(probe, sample_count, "sample_count",
                     "refuse_sample_count")
    confidence: float | None = None
    if not probe.stopped:
        probe.facts["sample_count_capped"] = capped
        if not _text_ok(probe, action_kind, "text_probe"):
            if not probe.stopped:
                probe.refuse("refuse_action",
                             "action_kind required")
    if not probe.stopped:
        is_dict = isinstance(forecast, dict)
        probe.facts["forecast_is_dict"] = is_dict
        probe.facts["confidence_state"] = "none"
        probe.facts["basis_truthy"] = False
        if is_dict:
            raw = _get(probe, forecast, "confidence")
            if not probe.stopped and raw is not None:
                confidence = _finite(
                    probe, raw, "confidence",
                    "refuse_confidence")
                if not probe.stopped:
                    if not 0.0 <= confidence <= 1.0:
                        probe.refuse(
                            "refuse_confidence_range",
                            "confidence out of range")
                    else:
                        probe.facts["confidence_state"] = "value"
                        probe.facts["confidence"] = confidence
            if not probe.stopped:
                basis = _get(probe, forecast, "basis")
                if not probe.stopped:
                    try:
                        probe.facts["basis_truthy"] = bool(basis)
                    except BaseException as exc:  # noqa: BLE001
                        probe.error("basis_probe", exc)
    if not probe.stopped:
        try:
            probe.facts["sensitive"] = bool(
                action_kind in SENSITIVE_ACTIONS)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("sensitive_probe", exc)
    verdict = probe.judge("forecast_decision_gate", envelope)
    if verdict.get("action") != "forecast" \
            or verdict["sensitive_action"] is not \
            probe.facts.get("sensitive") \
            or verdict["confidence"] != confidence:
        raise TypeError(
            "intel decision forecast verdict unexpected")
    return {
        "space_id": space_id,
        "decision_ready": verdict["decision_ready"],
        "reasons": verdict["reasons"],
        "sample_count": sample_count,
        "confidence": confidence,
        "approval_required": verdict["approval_required"],
        "sensitive_action": verdict["sensitive_action"],
        "executed": verdict["executed"],
    }


def score_options(space_id: str, *, options: Any, weights: Any) -> dict:
    """Explicit-weight MCDA scoring; evidence required per option."""
    envelope = _space_gate("score_options", space_id)
    probe = _DecisionProbe("score")
    clean: dict[str, float] = {}
    if not isinstance(weights, dict):
        probe.refuse("refuse_weights", "weights required")
    else:
        try:
            weights_truthy = bool(weights)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("weights_probe", exc)
            weights_truthy = False
        if not probe.stopped and not weights_truthy:
            probe.refuse("refuse_weights", "weights required")
    if not probe.stopped:
        try:
            items = iter(weights.items())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("weights_probe", exc)
            items = iter(())
        while not probe.stopped:
            try:
                crit, weight = next(items)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001
                probe.error("weights_probe", exc)
                break
            try:
                name = f"weight[{crit}]"
            except BaseException as exc:  # noqa: BLE001
                probe.error("weights_probe", exc)
                break
            value = _finite(probe, weight, name,
                            "refuse_weight")
            if probe.stopped:
                break
            if value <= 0:
                probe.refuse("refuse_weights_positive",
                             "weights must be positive")
                break
            try:
                label = str(crit)
            except BaseException as exc:  # noqa: BLE001
                probe.error("weights_probe", exc)
                break
            clean[label] = value
    labels = list(clean)
    kept: list[Any] = []
    dropped = 0
    if not probe.stopped:
        kept, dropped = _same_space(
            probe, space_id, options, "options")
    if not probe.stopped and not kept:
        probe.refuse("refuse_options", "options required")
    oids: list[Any] = []
    evidence_refs: list[Any] = []
    matrix: list[list[float]] = []
    codepoints: list[list[int]] = []
    seen: set = set()
    for opt in kept:
        if probe.stopped:
            break
        oid = _get(probe, opt, "id")
        if probe.stopped:
            break
        oid_ok = _text_ok(probe, oid, "text_probe")
        if probe.stopped:
            break
        duplicate = False
        if oid_ok:
            try:
                duplicate = bool(oid in seen)
            except BaseException as exc:  # noqa: BLE001
                probe.error("seen_probe", exc)
                break
        if not oid_ok or duplicate:
            probe.refuse("refuse_option_id",
                         "option id required and unique")
            break
        try:
            seen.add(oid)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("seen_probe", exc)
            break
        evidence = _get(probe, opt, "evidence_ref")
        if probe.stopped:
            break
        try:
            evidence_truthy = bool(evidence)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("evidence_probe", exc)
            break
        if not evidence_truthy:
            try:
                message = f"option {oid} missing evidence_ref"
            except BaseException as exc:  # noqa: BLE001
                probe.error("evidence_probe", exc)
                break
            probe.refuse("refuse_evidence", message)
            break
        scores = _get(probe, opt, "scores")
        if probe.stopped:
            break
        if not isinstance(scores, dict):
            try:
                message = f"option {oid} scores required"
            except BaseException as exc:  # noqa: BLE001
                probe.error("scores_probe", exc)
                break
            probe.refuse("refuse_scores", message)
            break
        row: list[float] = []
        for crit in labels:
            try:
                present = bool(crit in scores)
            except BaseException as exc:  # noqa: BLE001
                probe.error("scores_probe", exc)
                break
            if not present:
                try:
                    message = (f"option {oid} missing "
                               f"score for {crit}")
                except BaseException as exc:  # noqa: BLE001
                    probe.error("scores_probe", exc)
                    break
                probe.refuse("refuse_missing_score", message)
                break
            try:
                raw = scores[crit]
            except BaseException as exc:  # noqa: BLE001
                probe.error("scores_probe", exc)
                break
            value = _finite(probe, raw, f"score[{crit}]",
                            "refuse_score")
            if probe.stopped:
                break
            if not 0.0 <= value <= 10.0:
                probe.refuse("refuse_scores_range",
                             "scores must be within 0..10")
                break
            row.append(value)
        if probe.stopped:
            break
        oids.append(oid)
        evidence_refs.append(evidence)
        matrix.append(row)
        codepoints.append(
            [ord(ch) for ch in str.__str__(oid)])
    probe.facts.update({
        "weight_values": [clean[label] for label in labels],
        "score_matrix": matrix,
        "id_codepoints": codepoints,
        "dropped": dropped,
    })
    verdict = probe.judge("score_options", envelope)
    if verdict.get("action") != "score" \
            or len(verdict["order"]) != len(oids) \
            or len(verdict["weights_norm"]) != len(labels) \
            or verdict["dropped_cross_space"] != dropped:
        raise TypeError(
            "intel decision score verdict unexpected")
    ranking = [{
        "id": oids[i],
        "score": float(verdict["scores"][i]),
        "breakdown": dict(zip(
            labels,
            [(-0.0 if float(v) == 0
              and math.copysign(1.0, matrix[i][j]) < 0
              else float(v))
             for j, v in enumerate(
                 verdict["breakdowns"][i])],
            strict=True)),
        "evidence_ref": evidence_refs[i],
    } for i in verdict["order"]]
    return {
        "space_id": space_id,
        "weights": dict(zip(
            labels,
            [float(v) for v in verdict["weights_norm"]],
            strict=True)),
        "ranking": ranking,
        "dropped_cross_space": verdict["dropped_cross_space"],
        "recommendation": oids[verdict["recommendation_index"]],
        "decided_by_hughes": verdict["decided_by_hughes"],
    }


def risk_signals(space_id: str, *, signals: Any) -> dict:
    """Rule-based risk register; no probability without enough samples."""
    envelope = _space_gate("risk_signals", space_id)
    probe = _DecisionProbe("risk")
    kept, dropped = _same_space(
        probe, space_id, signals, "signals")
    names: list[Any] = []
    values: list[float] = []
    thresholds: list[float] = []
    directions: list[Any] = []
    above: list[bool] = []
    samples_list: list[Any] = []
    samples_capped: list[int] = []
    for sig in kept:
        if probe.stopped:
            break
        name = _get(probe, sig, "name")
        if probe.stopped:
            break
        if not _text_ok(probe, name, "text_probe"):
            if not probe.stopped:
                probe.refuse("refuse_signal_name",
                             "signal name required")
            break
        raw_value = _get(probe, sig, "value")
        if probe.stopped:
            break
        value = _finite(probe, raw_value, "value",
                        "refuse_value")
        if probe.stopped:
            break
        raw_threshold = _get(probe, sig, "threshold")
        if probe.stopped:
            break
        threshold = _finite(probe, raw_threshold,
                            "threshold", "refuse_threshold")
        if probe.stopped:
            break
        direction = _get(probe, sig, "direction", "above")
        if probe.stopped:
            break
        try:
            direction_ok = bool(direction == "above")
            if not direction_ok:
                direction_ok = bool(direction == "below")
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("direction_probe", exc)
            break
        if not direction_ok:
            probe.refuse("refuse_direction",
                         "direction must be above|below")
            break
        raw_samples = _get(probe, sig, "samples", 0)
        if probe.stopped:
            break
        capped = _nonneg(probe, raw_samples, "samples",
                         "refuse_samples")
        if probe.stopped:
            break
        try:
            is_above = bool(direction == "above")
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("direction_probe", exc)
            break
        names.append(name)
        values.append(value)
        thresholds.append(threshold)
        directions.append(direction)
        above.append(is_above)
        samples_list.append(raw_samples)
        samples_capped.append(capped)
    probe.facts.update({
        "values": values,
        "thresholds": thresholds,
        "direction_above": above,
        "samples_capped": samples_capped,
        "dropped": dropped,
    })
    verdict = probe.judge("risk_signals", envelope)
    if verdict.get("action") != "risk" \
            or len(verdict["breached"]) != len(names) \
            or verdict["dropped_cross_space"] != dropped:
        raise TypeError(
            "intel decision risk verdict unexpected")
    out = [{
        "name": names[i],
        "value": values[i],
        "threshold": thresholds[i],
        "direction": directions[i],
        "breached": verdict["breached"][i],
        "level": verdict["levels"][i],
        "samples": samples_list[i],
        "probability": verdict["probability"],
        "probability_note": verdict["probability_notes"][i],
    } for i in range(len(names))]
    return {
        "space_id": space_id,
        "signals": out,
        "alerts": [names[i]
                   for i in verdict["alert_indices"]],
        "dropped_cross_space": verdict["dropped_cross_space"],
        "auto_action_taken": verdict["auto_action_taken"],
        "approval_required_for_action":
            verdict["approval_required_for_action"],
    }


def opportunity_cards(space_id: str, *, signals: Any, now: Any = None) -> dict:
    """Build opportunity cards from caller-collected signals.

    Collection stays with rss_monitor / opportunity_radar authorities;
    this only dedupes, requires source+timestamp, flags staleness.
    """
    envelope = _space_gate("opportunity_cards", space_id)
    probe = _DecisionProbe("opportunity")
    kept, dropped = _same_space(
        probe, space_id, signals, "signals")
    moment: Any = None
    if not probe.stopped:
        try:
            now_truthy = bool(now)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("now_probe", exc)
            now_truthy = False
        if not probe.stopped:
            if not now_truthy:
                moment = datetime.now(UTC)
            elif isinstance(now, str):
                try:
                    moment = datetime.fromisoformat(
                        now.replace("Z", "+00:00"))
                except BaseException as exc:  # noqa: BLE001
                    probe.error("now_probe", exc)
            else:
                moment = now
        if not probe.stopped:
            try:
                if moment.tzinfo is None:
                    moment = moment.replace(tzinfo=UTC)
            except BaseException as exc:  # noqa: BLE001
                probe.error("now_probe", exc)
    outcomes: list[str] = []
    ages: list[float] = []
    relevance_values: list[float] = []
    cards_local: list[dict[str, Any]] = []
    seen_keys: list[tuple[Any, Any]] = []
    for sig in kept:
        if probe.stopped:
            break
        title = _get(probe, sig, "title")
        if probe.stopped:
            break
        source = _get(probe, sig, "source")
        if probe.stopped:
            break
        observed = _get(probe, sig, "observed_at")
        if probe.stopped:
            break
        valid = _text_ok(probe, title, "text_probe")
        if probe.stopped:
            break
        if valid:
            valid = _text_ok(probe, source, "text_probe")
            if probe.stopped:
                break
        if valid:
            try:
                valid = bool(observed)
            except BaseException as exc:  # noqa: BLE001
                probe.error("observed_probe", exc)
                break
        if not valid:
            outcomes.append("rejected")
            continue
        try:
            when = datetime.fromisoformat(
                str(observed).replace("Z", "+00:00"))
        except ValueError:
            outcomes.append("rejected")
            continue
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("observed_probe", exc)
            break
        try:
            if when.tzinfo is None:
                when = when.replace(tzinfo=UTC)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("observed_probe", exc)
            break
        try:
            key = (re.sub(r"\s+", " ",
                          title.strip().lower()),
                   source.strip().lower())
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("key_probe", exc)
            break
        duplicate = False
        for seen_key in seen_keys:
            try:
                duplicate = bool(key == seen_key)
            except BaseException as exc:  # noqa: BLE001
                probe.error("key_probe", exc)
                break
            if duplicate:
                break
        if probe.stopped:
            break
        if duplicate:
            outcomes.append("rejected")
            continue
        seen_keys.append(key)
        try:
            age_days = (moment - when).total_seconds() / 86400.0
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("age_probe", exc)
            break
        raw_relevance = _get(probe, sig, "relevance", 0)
        if probe.stopped:
            break
        relevance = _finite(probe, raw_relevance,
                            "relevance", "refuse_relevance")
        if probe.stopped:
            break
        try:
            card_title = title.strip()
            card_source = source.strip()
            card_observed = when.isoformat()
        except BaseException as exc:  # noqa: BLE001 - TS selects
            probe.error("card_probe", exc)
            break
        outcomes.append("kept")
        ages.append(age_days)
        relevance_values.append(relevance)
        cards_local.append({
            "title": card_title,
            "source": card_source,
            "observed_at": card_observed,
            "relevance": relevance,
        })
    probe.facts.update({
        "outcomes": outcomes,
        "age_days": ages,
        "relevance": relevance_values,
        "dropped": dropped,
    })
    verdict = probe.judge("opportunity_cards", envelope)
    if verdict.get("action") != "opportunity" \
            or len(verdict["order"]) != len(cards_local) \
            or verdict["dropped_cross_space"] != dropped \
            or verdict["rejected"] != \
            len(outcomes) - len(cards_local):
        raise TypeError(
            "intel decision opportunity verdict unexpected")
    cards = []
    for i in verdict["order"]:
        rounded = float(verdict["age_days_rounded"][i])
        if rounded == 0 and ages[i] < 0:
            rounded = -0.0
        cards.append({
            "title": cards_local[i]["title"],
            "source": cards_local[i]["source"],
            "observed_at": cards_local[i]["observed_at"],
            "age_days": rounded,
            "stale": verdict["stale"][i],
            "relevance": cards_local[i]["relevance"],
        })
    return {
        "space_id": space_id,
        "cards": cards,
        "rejected": verdict["rejected"],
        "dropped_cross_space": verdict["dropped_cross_space"],
        "contacted_anyone": verdict["contacted_anyone"],
    }
