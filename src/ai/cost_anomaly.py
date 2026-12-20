"""成本异常唯一判定面（后端建议 D 分片 B：成本异常告警）。

此前成本面只有余额告警线（Paperclip budget policy，ops
``balance_alerts``）与单位成本汇总，没有「单员工花费突增」的统计
判定。本模块补这一面，口径写死：

* 统计判定唯一权威是成熟统计核心 ``src.common.descriptive_stats``
  （TS 双引擎 descriptive-stats，z-score 异常下标）；本模块只做
  事实提取（按员工按日聚合已知价花费）与分档适配，绝不手写
  mean/std/z 公式。核心不可用上抛，探针如实分档 error。
* 未知价（``cost=None``）绝不作 0：未知价行单独计数，窗口内有
  未知价时整档降为 ``degraded`` 并标注判定只覆盖已知价部分；
  全部未知价时 ``not_configured``，不编造异常结论。
* 样本不足（某员工已知价日序列 < ``MIN_DAYS``）如实标
  ``insufficient_data``，不判异常也不判正常。
* 异常 = 最近一日花费落在 z-score 异常下标且高于中位（突增，
  不是突降）；自动暂停只经 ops 既有单账本 ``control_bot(pause)``
  执行并审计，本模块不另造暂停状态。
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("jarvis.ai.cost_anomaly")

SCHEMA = "jarvis.cost-anomaly/v1"
MIN_DAYS = 5
Z_THRESHOLD = 2.0


def _day(row: Dict[str, Any]) -> str:
    return str(row.get("created_at") or "")[:10]


def scan_cost_anomaly(
    rows: List[Dict[str, Any]],
    *,
    outlier_fn: Optional[Callable[..., List[int]]] = None,
    summary_fn: Optional[Callable[..., Dict[str, float]]] = None,
    min_days: int = MIN_DAYS,
    threshold: float = Z_THRESHOLD,
) -> Dict[str, Any]:
    """按员工日花费序列判突增；只读判定，不执行暂停。"""
    if outlier_fn is None or summary_fn is None:
        from src.common.descriptive_stats import (
            descriptive_summary,
            zscore_outlier_indices,
        )

        outlier_fn = outlier_fn or zscore_outlier_indices
        summary_fn = summary_fn or descriptive_summary
    per_bot: Dict[str, Dict[str, float]] = {}
    unknown_rows = 0
    known_rows = 0
    for row in rows:
        bot = str(row.get("actor") or "")
        day = _day(row)
        if not bot or not day:
            continue
        cost = row.get("cost")
        if cost is None:
            unknown_rows += 1
            continue
        known_rows += 1
        per_bot.setdefault(bot, {})[day] = (
            per_bot.setdefault(bot, {}).get(day, 0.0) + float(cost)
        )
    bots: List[Dict[str, Any]] = []
    anomalies: List[Dict[str, Any]] = []
    for bot in sorted(per_bot):
        days = sorted(per_bot[bot])
        series = [per_bot[bot][d] for d in days]
        entry: Dict[str, Any] = {
            "bot_id": bot,
            "days": len(days),
            "last_day": days[-1] if days else "",
            "last_day_cost": round(series[-1], 6) if series else None,
        }
        if len(days) < int(min_days):
            entry["tier"] = "insufficient_data"
            bots.append(entry)
            continue
        summary = summary_fn(series)
        outliers = outlier_fn(series, threshold)
        entry["median_daily_cost"] = round(float(summary["median"]), 6)
        entry["mean_daily_cost"] = round(float(summary["mean"]), 6)
        last_is_spike = (
            (len(series) - 1) in outliers
            and series[-1] > float(summary["median"])
        )
        entry["tier"] = "anomaly" if last_is_spike else "normal"
        bots.append(entry)
        if last_is_spike:
            anomalies.append({
                "bot_id": bot,
                "day": days[-1],
                "cost": round(series[-1], 6),
                "median_daily_cost": entry["median_daily_cost"],
                "days": len(days),
            })
    if known_rows == 0:
        tier = "not_configured"
    elif anomalies:
        tier = "degraded"
    elif unknown_rows:
        tier = "degraded"
    elif any(b["tier"] == "insufficient_data" for b in bots):
        tier = "degraded"
    else:
        tier = "ready"
    return {
        "schema": SCHEMA,
        "tier": tier,
        "bots": bots,
        "anomalies": anomalies,
        "counts": {
            "bots": len(bots),
            "anomalies": len(anomalies),
            "known_price_rows": known_rows,
            "unknown_price_rows": unknown_rows,
        },
        "unknown_price_rows": unknown_rows,
        "judgement": (
            "z-score outlier on per-bot daily known-price cost "
            "(descriptive-stats core); unknown price never counted as 0"
        ),
    }


def scan_and_pause(
    rows: List[Dict[str, Any]],
    *,
    actor: str = "owner",
    store: Any = None,
    control_fn: Optional[Callable[..., Dict[str, Any]]] = None,
    **scan_kwargs: Any,
) -> Dict[str, Any]:
    """判定 + 对突增员工经 ops 单账本自动暂停（审计在 control 内）。"""
    report = scan_cost_anomaly(rows, **scan_kwargs)
    if control_fn is None:
        from src.ai.ops_console import control_bot as control_fn  # type: ignore
    actions = []
    for anomaly in report["anomalies"]:
        result = control_fn(
            anomaly["bot_id"], "pause", actor=actor, store=store)
        actions.append({
            "bot_id": anomaly["bot_id"],
            "action": "pause",
            "paused": bool(result.get("paused")),
            "delegated_to": result.get("delegated_to", ""),
            "reason": (
                f"cost spike {anomaly['cost']} on {anomaly['day']} "
                f"(median {anomaly['median_daily_cost']})"
            ),
        })
    report["actions"] = actions
    return report


__all__ = ["MIN_DAYS", "SCHEMA", "Z_THRESHOLD", "scan_and_pause",
           "scan_cost_anomaly"]
