"""成本异常判定适配面（双引擎第三十四批 A 真移植）。

分档判定唯一权威是 TS 核心 ``sidecar/src/cost-anomaly.ts``
（IPC ``cost.anomaly``；统计判定在 TS 内委托 descriptive-stats
唯一权威，不造第二 mean/median/z 公式）。本模块只做事实提取
（按员工按日聚合已知价花费、未知价计数）与报告拼装，旧 Python
分档公式已删。bot 身份与日期串不进 IPC，只送整数 index、日
花费序列与已知/未知行数。核心不可用上抛 fail-closed：探针如实
分档 error，``scan_and_pause`` 一个也不暂停，绝不本地编造判定。

口径（判定在 TS，文案在此登记）：未知价（``cost=None``）绝不作
0——未知价行单独计数，窗口内有未知价整档 ``degraded``，全部
未知价 ``not_configured``；样本不足（已知价日序列 < ``MIN_DAYS``）
标 ``insufficient_data``；异常 = 最近一日 z-score 异常且高于中位
（突增非突降）；自动暂停只经 ops 既有单账本 ``control_bot(pause)``
执行并审计，本模块不另造暂停状态。

完整性修复（2026-12-24 探查实证）：``MIN_DAYS=7``——含突增日本身
的 sample-z 上限为 ``(n-1)/sqrt(n)``，n=5 时上限 1.79 < 阈值 2.0，
[1,1,1,1,1000] 曾被判 ``normal``/整档 ``ready``（假保证）；n=7
上限 2.27，判定域非空。坏账行（cost 非数值/bool/NaN/Inf/负数）
按未知价行计数（整档 degraded、绝不作 0、绝不掩盖突增），一行
坏账不再整扫抛错使保护失效；无 actor/日期的不可归属行同样计数
并单列 ``unattributed_rows``，不再静默消失。输入窗口被调用方
行数上限截断时经 ``rows_truncated`` 事实送 TS，整档不得 ``ready``。

残留修复（2026-12-25）：单日历史突增污染基线掩盖最近一日突增
（漏报）——TS 核 leave-one-out 复判（只移除基线内自身 outlier
的单日，绝不挑删正常日制造误报），``judgement_basis`` 透传到
报告/暂停理由；无效日期串/非字符串 actor 按不可归属行计数，
不再冒充花费日进序列。
"""
from __future__ import annotations

import datetime
import logging
import math
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("jarvis.ai.cost_anomaly")

SCHEMA = "jarvis.cost-anomaly/v1"
MIN_DAYS = 7
Z_THRESHOLD = 2.0
ABSOLUTE_FLOOR_USD = 1.0
# Bounded series (2026-12-26): zero-fill span is capped so one
# corrupt far-past/far-future ledger date cannot inflate the
# daily series to millions of zeros (IPC/memory blow-up that
# kills the scan) -- see scan_cost_anomaly.
MAX_SERIES_DAYS = 366


def _day(row: Dict[str, Any]) -> str:
    raw = row.get("created_at")
    if not isinstance(raw, str):
        return ""
    day = raw[:10]
    try:
        datetime.date.fromisoformat(day)
    except ValueError:
        # A corrupt timestamp must not pose as a spend day in
        # the series (it sorts as a fake latest day and can
        # hide or fabricate the judged last day).
        return ""
    return day


def _known_cost(value: Any) -> float | None:
    """Finite non-negative numeric cost, else None (unknown price).

    Corrupt ledger values (text/bool/NaN/Inf/negative) are
    unknown-price rows: counted and degrading, never 0, never
    offsetting a spike, never crashing the whole scan.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        cost = float(value)
    except OverflowError:
        return None
    if not math.isfinite(cost) or cost < 0:
        return None
    return cost


def scan_cost_anomaly(
    rows: List[Dict[str, Any]],
    *,
    min_days: int = MIN_DAYS,
    threshold: float = Z_THRESHOLD,
    rows_truncated: bool = False,
    today: datetime.date | None = None,
) -> Dict[str, Any]:
    """按员工日花费序列判突增；只读判定，不执行暂停。"""
    from src.common.cost_value import (
        cost_anomaly_actor_or_empty,
        cost_anomaly_min_days_or_none,
        cost_anomaly_threshold_or_none,
        cost_anomaly_verdict_or_none,
    )
    from src.common.restart_value import judged_flag

    if not isinstance(rows, (list, tuple)):
        raise ValueError("rows must be a list of usage rows")
    judged_min_days = cost_anomaly_min_days_or_none(min_days)
    if judged_min_days is None:
        raise ValueError("min_days must be an int in [1, 366]")
    judged_threshold = cost_anomaly_threshold_or_none(threshold)
    if judged_threshold is None:
        raise ValueError("threshold must be finite and positive")
    if today is not None and not isinstance(today, datetime.date):
        raise ValueError("today must be a date")
    rows_truncated = judged_flag(rows_truncated)
    # Future-dated spend is a corrupt ledger row, never the
    # judged last day: it counts unattributed/degrading like
    # other corrupt rows. One grace day covers timezone edges
    # in created_at stamps.
    horizon = (today or datetime.datetime.now(
        datetime.timezone.utc).date()) + datetime.timedelta(days=1)
    per_bot: Dict[str, Dict[str, float]] = {}
    unknown_rows = 0
    unattributed_rows = 0
    known_rows = 0
    for row in rows:
        if not isinstance(row, dict):
            unknown_rows += 1
            unattributed_rows += 1
            continue
        bot = cost_anomaly_actor_or_empty(row.get("actor"))
        day = _day(row)
        if not bot or not day or (
                datetime.date.fromisoformat(day) > horizon):
            # Spend that cannot be attributed to a bot/day must
            # not vanish from the scan (it degrades the tier).
            unknown_rows += 1
            unattributed_rows += 1
            continue
        cost = _known_cost(row.get("cost"))
        if cost is None:
            unknown_rows += 1
            continue
        known_rows += 1
        per_bot.setdefault(bot, {})[day] = (
            per_bot.setdefault(bot, {}).get(day, 0.0) + cost
        )
    ordered = sorted(per_bot)
    # Calendar zero-fill (2026-12-26): days between a bot's first
    # and last known-price day with no spend are true 0-cost days,
    # not missing samples -- omitting them compresses the baseline
    # and hides dormancy-then-spike. Unknown-price rows still count
    # separately and degrade; they are never filled as 0.
    series_by_bot = {}
    zero_filled_days = 0
    series_windowed_bots = 0
    for bot in ordered:
        days = sorted(per_bot[bot])
        first = datetime.date.fromisoformat(days[0])
        last = datetime.date.fromisoformat(days[-1])
        span = (last - first).days + 1
        if span > MAX_SERIES_DAYS:
            # Window to the most recent MAX_SERIES_DAYS calendar
            # days; older history dropping out degrades the tier
            # via the rows_truncated fact, never reads ready.
            first = last - datetime.timedelta(
                days=MAX_SERIES_DAYS - 1)
            span = MAX_SERIES_DAYS
            series_windowed_bots += 1
            rows_truncated = True
        series = []
        for offset in range(span):
            day = (first + datetime.timedelta(days=offset)).isoformat()
            if day in per_bot[bot]:
                series.append(per_bot[bot][day])
            else:
                series.append(0.0)
                zero_filled_days += 1
        series_by_bot[bot] = series
    from src.dual_engine.cost_anomaly import GLOBAL_SPACE, default_client

    verdict = default_client().call(
        "scan",
        GLOBAL_SPACE,
        {
            "space_id": GLOBAL_SPACE,
            "cost_anomaly_space_id": GLOBAL_SPACE,
            "min_days": judged_min_days,
            "threshold": judged_threshold,
            "absolute_floor": ABSOLUTE_FLOOR_USD,
            "zero_filled_days": zero_filled_days,
            "known_rows": known_rows,
            "unknown_rows": unknown_rows,
            "rows_truncated": bool(rows_truncated),
            "bots": [
                {"index": index, "series": series_by_bot[bot]}
                for index, bot in enumerate(ordered)
            ],
        },
    )
    cleaned = cost_anomaly_verdict_or_none(verdict)
    if cleaned is None:
        raise ValueError("cost anomaly verdict shape invalid")
    verdict = cleaned
    judged = verdict["bots"]
    bots: List[Dict[str, Any]] = []
    anomalies: List[Dict[str, Any]] = []
    for index, bot in enumerate(ordered):
        days = sorted(per_bot[bot])
        series = series_by_bot[bot]
        calendar_days = len(series)
        item = judged.get(index, {"tier": "insufficient_data"})
        entry: Dict[str, Any] = {
            "bot_id": bot,
            "days": calendar_days,
            "last_day": days[-1] if days else "",
            "last_day_cost": round(series[-1], 6) if series else None,
        }
        if "median_daily_cost" in item:
            entry["median_daily_cost"] = round(
                float(item["median_daily_cost"]), 6)
            entry["mean_daily_cost"] = round(
                float(item["mean_daily_cost"]), 6)
        entry["tier"] = item["tier"]
        if "judgement_basis" in item:
            entry["judgement_basis"] = item["judgement_basis"]
        bots.append(entry)
        if item["tier"] == "anomaly":
            anomalies.append({
                "bot_id": bot,
                "day": days[-1],
                "cost": round(series[-1], 6),
                "median_daily_cost": entry["median_daily_cost"],
                "days": calendar_days,
                "judgement_basis": entry.get(
                    "judgement_basis", "full_series"),
            })
    return {
        "schema": SCHEMA,
        "tier": verdict["tier"],
        "bots": bots,
        "anomalies": anomalies,
        "counts": {
            "bots": len(bots),
            "anomalies": len(anomalies),
            "known_price_rows": known_rows,
            "unknown_price_rows": unknown_rows,
            "unattributed_rows": unattributed_rows,
        },
        "unknown_price_rows": unknown_rows,
        "unattributed_rows": unattributed_rows,
        "rows_truncated": bool(rows_truncated),
        "series_windowed_bots": series_windowed_bots,
        "judgement": (
            "z-score outlier on per-bot daily known-price cost "
            "(descriptive-stats core, leave-one-out re-judgement "
            "without a single baseline-outlier day); unknown "
            "price never counted as 0"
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
        from src.common.cost_value import cost_label_or_none
        from src.common.restart_value import judged_flag

        if not isinstance(result, dict):
            result = {}
        actions.append({
            "bot_id": anomaly["bot_id"],
            "action": "pause",
            "paused": judged_flag(result.get("paused")),
            "delegated_to": cost_label_or_none(
                result.get("delegated_to"), 128,
                required=False) or "",
            "reason": (
                f"cost spike {anomaly['cost']} on {anomaly['day']} "
                f"(median {anomaly['median_daily_cost']})"
            ),
        })
    report["actions"] = actions
    return report


__all__ = ["MAX_SERIES_DAYS", "MIN_DAYS", "SCHEMA",
           "Z_THRESHOLD", "scan_and_pause",
           "scan_cost_anomaly"]
