"""预测决策门 / 方案评分 / 风险信号 / 机会卡（智能20 之 1/16/17/18）。

存量权威保留：时间序列预测 src.common.forecast（TS 核心）、情景推演
src.common.scenario_sim、机会雷达 src.ai.opportunity_radar、成本异常
src.ai.cost_anomaly。本模块只补确定性决策层薄切片，零新依赖：
不算预测、不报编造概率、不自动执行任何动作。
成熟开源触发位（登记不引入）：StatsForecast Apache-2.0 / Prophet MIT
（预测，真实经营序列触发）、scikit-criteria BSD-3 / pymcdm MIT
（MCDA 方法集）、PyOD BSD-2（异常检测）。
"""
from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from ._common import IntelError, finite_number, nonneg_int, require_space, same_space_items

SENSITIVE_ACTIONS = {"order", "payment", "pricing", "send", "delete", "contract"}
MIN_FORECAST_SAMPLES = 8
MIN_RISK_SAMPLES = 5


def forecast_decision_gate(space_id: str, *, sample_count: Any,
                           forecast: Any, action_kind: str) -> dict:
    """Gate a forecast-backed decision; never executes the action."""
    space = require_space(space_id)
    n = nonneg_int(sample_count, "sample_count")
    if not isinstance(action_kind, str) or not action_kind.strip():
        raise IntelError("action_kind required")
    reasons: list[str] = []
    if n < MIN_FORECAST_SAMPLES:
        reasons.append("insufficient_samples")
    confidence = None
    if not isinstance(forecast, dict):
        reasons.append("forecast_missing")
    else:
        raw = forecast.get("confidence")
        if raw is None:
            reasons.append("confidence_missing")
        else:
            confidence = finite_number(raw, "confidence")
            if not 0.0 <= confidence <= 1.0:
                raise IntelError("confidence out of range")
            if confidence < 0.5:
                reasons.append("low_confidence")
        if not forecast.get("basis"):
            reasons.append("basis_missing")
    sensitive = action_kind in SENSITIVE_ACTIONS
    return {
        "space_id": space,
        "decision_ready": not reasons,
        "reasons": reasons,
        "sample_count": n,
        "confidence": confidence,
        "approval_required": True,
        "sensitive_action": sensitive,
        "executed": False,
    }


def score_options(space_id: str, *, options: Any, weights: Any) -> dict:
    """Explicit-weight MCDA scoring; evidence required per option."""
    space = require_space(space_id)
    if not isinstance(weights, dict) or not weights:
        raise IntelError("weights required")
    clean_weights: dict[str, float] = {}
    for crit, w in weights.items():
        val = finite_number(w, f"weight[{crit}]")
        if val <= 0:
            raise IntelError("weights must be positive")
        clean_weights[str(crit)] = val
    total = sum(clean_weights.values())
    norm = {k: v / total for k, v in clean_weights.items()}
    kept, dropped = same_space_items(space, options, "options")
    if not kept:
        raise IntelError("options required")
    ranked = []
    seen: set[str] = set()
    for opt in kept:
        oid = opt.get("id")
        if not isinstance(oid, str) or not oid.strip() or oid in seen:
            raise IntelError("option id required and unique")
        seen.add(oid)
        if not opt.get("evidence_ref"):
            raise IntelError(f"option {oid} missing evidence_ref")
        scores = opt.get("scores")
        if not isinstance(scores, dict):
            raise IntelError(f"option {oid} scores required")
        breakdown = {}
        score = 0.0
        for crit, w in norm.items():
            if crit not in scores:
                raise IntelError(f"option {oid} missing score for {crit}")
            val = finite_number(scores[crit], f"score[{crit}]")
            if not 0.0 <= val <= 10.0:
                raise IntelError("scores must be within 0..10")
            breakdown[crit] = round(val * w, 6)
            score += val * w
        ranked.append({"id": oid, "score": round(score, 6),
                       "breakdown": breakdown,
                       "evidence_ref": opt["evidence_ref"]})
    ranked.sort(key=lambda r: (-r["score"], r["id"]))
    return {"space_id": space, "weights": norm, "ranking": ranked,
            "dropped_cross_space": dropped,
            "recommendation": ranked[0]["id"],
            "decided_by_hughes": False}


def risk_signals(space_id: str, *, signals: Any) -> dict:
    """Rule-based risk register; no probability without enough samples."""
    space = require_space(space_id)
    kept, dropped = same_space_items(space, signals, "signals")
    out = []
    for sig in kept:
        name = sig.get("name")
        if not isinstance(name, str) or not name.strip():
            raise IntelError("signal name required")
        value = finite_number(sig.get("value"), "value")
        threshold = finite_number(sig.get("threshold"), "threshold")
        direction = sig.get("direction", "above")
        if direction not in ("above", "below"):
            raise IntelError("direction must be above|below")
        samples = nonneg_int(sig.get("samples", 0), "samples")
        breached = value > threshold if direction == "above" else value < threshold
        out.append({
            "name": name, "value": value, "threshold": threshold,
            "direction": direction, "breached": breached,
            "level": "alert" if breached else "ok",
            "samples": samples,
            "probability": None,
            "probability_note": ("insufficient_samples" if samples < MIN_RISK_SAMPLES
                                 else "rule_signal_only_no_model"),
        })
    return {"space_id": space, "signals": out,
            "alerts": [s["name"] for s in out if s["breached"]],
            "dropped_cross_space": dropped,
            "auto_action_taken": False, "approval_required_for_action": True}


def opportunity_cards(space_id: str, *, signals: Any, now: Any = None) -> dict:
    """Build opportunity cards from caller-collected signals.

    Collection stays with rss_monitor / opportunity_radar authorities;
    this only dedupes, requires source+timestamp, flags staleness.
    """
    space = require_space(space_id)
    kept, dropped = same_space_items(space, signals, "signals")
    moment = now or datetime.now(UTC)
    if isinstance(moment, str):
        moment = datetime.fromisoformat(moment.replace("Z", "+00:00"))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    cards, seen, rejected = [], set(), 0
    for sig in kept:
        title, source, observed = sig.get("title"), sig.get("source"), sig.get("observed_at")
        if not (isinstance(title, str) and title.strip()
                and isinstance(source, str) and source.strip() and observed):
            rejected += 1
            continue
        try:
            when = datetime.fromisoformat(str(observed).replace("Z", "+00:00"))
        except ValueError:
            rejected += 1
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=UTC)
        key = (re.sub(r"\s+", " ", title.strip().lower()), source.strip().lower())
        if key in seen:
            rejected += 1
            continue
        seen.add(key)
        age_days = (moment - when).total_seconds() / 86400.0
        relevance = finite_number(sig.get("relevance", 0), "relevance")
        cards.append({"title": title.strip(), "source": source.strip(),
                      "observed_at": when.isoformat(),
                      "age_days": round(age_days, 3),
                      "stale": age_days > 30,
                      "relevance": relevance})
    cards.sort(key=lambda c: (-c["relevance"], c["age_days"]))
    return {"space_id": space, "cards": cards, "rejected": rejected,
            "dropped_cross_space": dropped, "contacted_anyone": False}
