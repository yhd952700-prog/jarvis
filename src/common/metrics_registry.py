"""经营指标口径登记与复算单出口（数据分析预测模拟线，2026-12-20）。

口径先登记、结论带口径可复算：五组指标（任务完成率/周期、用量
花费日周月、模型成本占比、员工负载、异常阈值）每组写明数据源、
过滤口径、未定价处理与公式，``compute_metrics`` 对同一批已过滤
行复算，响应内附 ``definitions`` 全文，任何人拿同一批行可重算
对账。

权威关系（防重复造）：SQLite 任务台账（``task_ledger``）与用量
账本（``account_usage``）是唯一真相，本模块只读派生聚合、不落
账、不立第二账本；百分位经 ``src.common.percentile``、预测经
``src.common.forecast``（TS 双引擎）、方案推演经
``src.common.scenario_sim``，均不造第二套。DuckDB 分析出口
（be-add2 分片 c9120d59）合并后，任务维度聚合迁入其单出口，
本模块的口径登记与纯函数复算保留为口径权威（见线日志剩余项）。

未定价处理（全指标统一）：用量行 ``cost is None`` 是未定价，
绝不按 0 充数——花费只报已知部分并标 ``cost_complete=false``
与未定价行数/模型；占比分母只用已知费用，未定价模型占比记
``None``。样本不足诚实标注（``insufficient_sample``），不给
假预测/假默认值。
"""

from __future__ import annotations

import math
from datetime import date
from typing import Any, Callable, Dict, List, Optional, Sequence

from .percentile import percentile

__all__ = [
    "METRIC_DEFINITIONS",
    "MIN_FORECAST_SAMPLE",
    "compute_metrics",
    "forecast_presentation",
    "scenario_defaults",
    "task_dimension_aggregate",
]

#: 预测最小样本：少于 4 个时间点不给投影（诚实标注，不编造）。
MIN_FORECAST_SAMPLE = 4

_COMPLETED = "completed"
_FAILED = "failed"
_CANCELLED = "cancelled"
_TERMINAL = frozenset({_COMPLETED, _FAILED, _CANCELLED})
_OPEN = frozenset({"pending_assignment", "pending", "running", "reviewing"})

METRIC_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "id": "task_completion",
        "name": "任务完成率与完成周期",
        "source": "任务台账 task_ledger.list_tasks（已按 owners/Space/visible 过滤的行）",
        "filter": "窗口内全部任务行；完成周期只取 status=completed 且 "
                  "created_at_epoch/completed_at_epoch 均在位且周期非负的行，"
                  "缺时间/负周期行计数剔除不伪造",
        "unpriced": "不涉及费用",
        "formula": "完成率=completed/(completed+failed+cancelled)（终态口径），"
                   "另报 completed/全部；周期 p50/p90 经 percentile 单出口（linear）",
    },
    {
        "id": "usage_spend",
        "name": "用量花费（日/周/月）",
        "source": "用量账本 account_usage.usage_events 明细行（行上 cost 已由库函数按定价算好）",
        "filter": "与 /v1/usage/summary 同权限/Space 过滤；按 created_at 日期分桶，"
                  "周为 ISO 年-周，月为 YYYY-MM；无日期行计数剔除",
        "unpriced": "cost=None 为未定价，绝不按 0：桶内只加已知部分，"
                    "cost_complete=false 并报未定价行数",
        "formula": "桶花费=Σ 已知 cost；calls/tokens 为行数与 token 求和",
    },
    {
        "id": "model_cost_share",
        "name": "模型成本占比",
        "source": "同用量明细行，按 model 分组",
        "filter": "同 usage_spend 过滤口径",
        "unpriced": "占比分母=全部已知费用合计；含未定价行的模型占比记 None 并标 "
                    "unknown_price，绝不按 0 摊薄",
        "formula": "share_pct=该模型已知费用/全部已知费用×100（已知费用为 0 时记 None）",
    },
    {
        "id": "employee_load",
        "name": "员工负载",
        "source": "任务台账行 assignee + 用量行归属（workbench 会话行取会话 bot，其余取 actor）",
        "filter": "同任务/用量过滤口径；无 assignee id 的任务归 unassigned 桶如实报",
        "unpriced": "员工费用只加已知部分，未定价行计数单列",
        "formula": "open=pending_assignment+pending+running+reviewing；"
                   "另报 running/completed/failed 与用量 calls/tokens",
    },
    {
        "id": "anomaly_thresholds",
        "name": "异常阈值",
        "source": "日花费序列（usage_spend 日桶已知费用）+ 完成周期样本 + 员工 open 数",
        "filter": "日花费异常须 ≥7 个有量日才判，样本不足诚实标注不判",
        "unpriced": "日花费只用已知部分，未定价日标 cost_complete=false，"
                    "阈值结论带此口径",
        "formula": "日花费阈值=max(p90, 2×p50)，超阈值日列异常；周期异常=周期>p90 的"
                   "已完成任务计数；负载异常=open≥max(5, 2×open 中位数) 的员工",
    },
    {
        "id": "task_dimensions",
        "name": "任务维度聚合",
        "source": "任务台账行（同 task_completion 过滤）",
        "filter": "状态分布按七态原样计数；按员工取 assignee.id（空归 unassigned）；"
                  "按 Space 取 space_id（空归 no_space，不进任何 Space 报表）",
        "unpriced": "不涉及费用",
        "formula": "每组报 total/completed/完成率（终态口径）/周期 p50/p90（小时）",
    },
]


def _round(value: Optional[float], digits: int = 6) -> Optional[float]:
    if value is None:
        return None
    return round(float(value), digits)


def _assignee_id(task: Dict[str, Any]) -> str:
    assignee = task.get("assignee") or {}
    if isinstance(assignee, dict):
        return str(assignee.get("id") or "") or "unassigned"
    return "unassigned"


def _cycle_hours(task: Dict[str, Any]) -> Optional[float]:
    created = task.get("created_at_epoch")
    completed = task.get("completed_at_epoch")
    if isinstance(created, bool) or isinstance(completed, bool):
        return None
    if not isinstance(created, (int, float)) or not isinstance(completed, (int, float)):
        return None
    if not (math.isfinite(created) and math.isfinite(completed)):
        return None
    hours = (float(completed) - float(created)) / 3600.0
    return hours if hours >= 0 else None


def _cycle_stats(tasks: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    cycles: List[float] = []
    excluded = 0
    for task in tasks:
        if str(task.get("status") or "") != _COMPLETED:
            continue
        hours = _cycle_hours(task)
        if hours is None:
            excluded += 1
        else:
            cycles.append(hours)
    if not cycles:
        return {"sample": 0, "excluded_no_time": excluded,
                "p50_hours": None, "p90_hours": None, "mean_hours": None}
    return {
        "sample": len(cycles),
        "excluded_no_time": excluded,
        "p50_hours": _round(percentile(cycles, 50), 4),
        "p90_hours": _round(percentile(cycles, 90), 4),
        "mean_hours": _round(sum(cycles) / len(cycles), 4),
    }


def _completion(tasks: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(tasks)
    completed = sum(1 for t in tasks if t.get("status") == _COMPLETED)
    failed = sum(1 for t in tasks if t.get("status") == _FAILED)
    cancelled = sum(1 for t in tasks if t.get("status") == _CANCELLED)
    terminal = completed + failed + cancelled
    return {
        "total": total,
        "completed": completed,
        "failed": failed,
        "cancelled": cancelled,
        "terminal": terminal,
        "open": sum(1 for t in tasks if t.get("status") in _OPEN),
        # 终态口径完成率；无终态任务记 None，不编 0%/100%。
        "completion_rate_terminal": _round(completed / terminal, 4) if terminal else None,
        "completion_rate_all": _round(completed / total, 4) if total else None,
    }


def task_dimension_aggregate(tasks: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """任务维度聚合：状态分布、周期 p50/p90、按员工/Space。纯读。"""
    status_distribution: Dict[str, int] = {}
    by_assignee: Dict[str, List[Dict[str, Any]]] = {}
    by_space: Dict[str, List[Dict[str, Any]]] = {}
    for task in tasks:
        status = str(task.get("status") or "unknown")
        status_distribution[status] = status_distribution.get(status, 0) + 1
        by_assignee.setdefault(_assignee_id(task), []).append(task)
        space_id = str(task.get("space_id") or "") or "no_space"
        by_space.setdefault(space_id, []).append(task)

    def groups(bucket: Dict[str, List[Dict[str, Any]]], key: str) -> List[Dict[str, Any]]:
        out = []
        for name in sorted(bucket):
            rows = bucket[name]
            out.append({key: name, **_completion(rows), "cycle": _cycle_stats(rows)})
        return out

    return {
        "status_distribution": dict(sorted(status_distribution.items())),
        "cycle": _cycle_stats(tasks),
        "by_assignee": groups(by_assignee, "assignee_id"),
        "by_space": groups(by_space, "space_id"),
    }


def _event_day(event: Dict[str, Any]) -> Optional[date]:
    raw = str(event.get("created_at") or "")[:10]
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def _spend_bucket(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    known = 0.0
    unpriced = 0
    for row in rows:
        cost = row.get("cost")
        if cost is None:
            unpriced += 1
        else:
            known += float(cost)
    return {
        "calls": len(rows),
        "tokens_in": sum(int(r.get("tokens_in") or 0) for r in rows),
        "tokens_out": sum(int(r.get("tokens_out") or 0) for r in rows),
        "cost_known_part": _round(known),
        "cost": _round(known) if unpriced == 0 else None,
        "cost_complete": unpriced == 0,
        "unpriced_rows": unpriced,
    }


def _usage_spend(events: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    daily: Dict[str, List[Dict[str, Any]]] = {}
    weekly: Dict[str, List[Dict[str, Any]]] = {}
    monthly: Dict[str, List[Dict[str, Any]]] = {}
    no_date = 0
    for event in events:
        day = _event_day(event)
        if day is None:
            no_date += 1
            continue
        daily.setdefault(day.isoformat(), []).append(event)
        iso = day.isocalendar()
        weekly.setdefault(f"{iso[0]}-W{iso[1]:02d}", []).append(event)
        monthly.setdefault(day.isoformat()[:7], []).append(event)
    return {
        "daily": [{"date": k, **_spend_bucket(v)} for k, v in sorted(daily.items())],
        "weekly": [{"week": k, **_spend_bucket(v)} for k, v in sorted(weekly.items())],
        "monthly": [{"month": k, **_spend_bucket(v)} for k, v in sorted(monthly.items())],
        "rows_without_date": no_date,
        "total": _spend_bucket(events),
    }


def _model_share(events: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by_model: Dict[str, List[Dict[str, Any]]] = {}
    for event in events:
        by_model.setdefault(str(event.get("model") or ""), []).append(event)
    total_known = sum(
        float(e["cost"]) for e in events if e.get("cost") is not None)
    out = []
    for model in sorted(by_model):
        bucket = _spend_bucket(by_model[model])
        share = None
        if bucket["cost_complete"] and total_known > 0:
            share = _round(bucket["cost_known_part"] / total_known * 100, 2)
        out.append({
            "model": model,
            **bucket,
            "share_pct": share,
            "pricing_status": "priced" if bucket["cost_complete"] else "unknown_price",
        })
    out.sort(key=lambda item: (-(item["cost_known_part"] or 0), item["model"]))
    return out


def _event_bot_id(event: Dict[str, Any]) -> str:
    session_id = str(event.get("session_id") or "")
    if session_id.startswith("workbench-") and len(session_id) > 10:
        return session_id[len("workbench-"):]
    return str(event.get("actor") or "") or "unassigned"


def _employee_load(tasks: Sequence[Dict[str, Any]],
                   events: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    load: Dict[str, Dict[str, Any]] = {}

    def entry(bot_id: str) -> Dict[str, Any]:
        return load.setdefault(bot_id, {
            "assignee_id": bot_id, "open": 0, "running": 0,
            "completed": 0, "failed": 0, "total_tasks": 0,
            "usage_rows": [],
        })

    for task in tasks:
        row = entry(_assignee_id(task))
        status = str(task.get("status") or "")
        row["total_tasks"] += 1
        if status in _OPEN:
            row["open"] += 1
        if status == "running":
            row["running"] += 1
        if status == _COMPLETED:
            row["completed"] += 1
        if status == _FAILED:
            row["failed"] += 1
    for event in events:
        entry(_event_bot_id(event))["usage_rows"].append(event)
    out = []
    for bot_id in sorted(load):
        row = load[bot_id]
        usage = _spend_bucket(row.pop("usage_rows"))
        out.append({**row, "usage_calls": usage["calls"],
                    "usage_tokens": usage["tokens_in"] + usage["tokens_out"],
                    "usage_cost_known_part": usage["cost_known_part"],
                    "usage_unpriced_rows": usage["unpriced_rows"]})
    out.sort(key=lambda item: (-item["open"], item["assignee_id"]))
    return out


def _anomalies(spend: Dict[str, Any], tasks: Sequence[Dict[str, Any]],
               load: List[Dict[str, Any]]) -> Dict[str, Any]:
    daily = spend["daily"]
    daily_costs = [d["cost_known_part"] or 0.0 for d in daily]
    if len(daily_costs) >= 7:
        threshold = max(percentile(daily_costs, 90),
                        2.0 * percentile(daily_costs, 50))
        flagged = [d["date"] for d in daily
                   if (d["cost_known_part"] or 0.0) > threshold]
        daily_anomaly: Dict[str, Any] = {
            "status": "ok", "sample_days": len(daily_costs),
            "threshold_known_cost": _round(threshold),
            "flagged_dates": flagged,
        }
    else:
        daily_anomaly = {
            "status": "insufficient_sample", "sample_days": len(daily_costs),
            "required_days": 7, "threshold_known_cost": None,
            "flagged_dates": [],
        }
    cycles = [h for t in tasks if t.get("status") == _COMPLETED
              for h in [_cycle_hours(t)] if h is not None]
    if cycles:
        p90 = percentile(cycles, 90)
        cycle_anomaly = {"status": "ok", "sample": len(cycles),
                         "p90_hours": _round(p90, 4),
                         "over_p90_count": sum(1 for h in cycles if h > p90)}
    else:
        cycle_anomaly = {"status": "insufficient_sample", "sample": 0,
                         "p90_hours": None, "over_p90_count": 0}
    opens = [row["open"] for row in load]
    if opens:
        load_threshold = max(5.0, 2.0 * percentile(opens, 50))
        overloaded = [row["assignee_id"] for row in load
                      if row["open"] >= load_threshold]
    else:
        load_threshold, overloaded = None, []
    return {
        "daily_cost": daily_anomaly,
        "cycle": cycle_anomaly,
        "load": {"threshold_open": load_threshold, "overloaded": overloaded},
    }


def forecast_presentation(values: Sequence[float], *, steps: int = 7,
                          label: str = "",
                          forecaster: Optional[Callable[..., Any]] = None,
                          ) -> Dict[str, Any]:
    """预测呈现：样本不足诚实标注；足够时给投影+不确定区间。

    投影唯一权威 ``forecast.forecast_series``；区间由样本对拟合线
    的残差标准差构造（±1.96σ 预测区间，下限钳 0），口径写在
    ``basis`` 里可复算。核心不可用时诚实 ``unavailable``，不编造。
    """
    series = [float(v) for v in values]
    base: Dict[str, Any] = {"label": label, "sample": len(series),
                            "steps": steps}
    if len(series) < MIN_FORECAST_SAMPLE:
        return {**base, "status": "insufficient_sample",
                "required_sample": MIN_FORECAST_SAMPLE,
                "projected": None, "interval": None,
                "note": f"样本 {len(series)} 个，少于 {MIN_FORECAST_SAMPLE} 个，"
                        "不给假预测"}
    if forecaster is None:
        from .forecast import forecast_series as forecaster  # noqa: N806
    try:
        result = forecaster(series, steps=steps)
    except Exception as exc:  # 核心不可用诚实标，不回落手写公式
        return {**base, "status": "unavailable", "projected": None,
                "interval": None, "note": f"预测核心不可用：{type(exc).__name__}"}
    n = len(series)
    slope = float(result.slope)
    intercept = float(result.historical_avg) - slope * (n - 1) / 2.0
    residuals = [series[i] - (intercept + slope * i) for i in range(n)]
    if n > 2:
        variance = sum(r * r for r in residuals) / (n - 2)
    else:
        variance = 0.0
    sigma = math.sqrt(max(variance, 0.0))
    x_bar = (n - 1) / 2.0
    sxx = sum((i - x_bar) ** 2 for i in range(n)) or 1.0
    interval = []
    for h, projected in enumerate(result.projected, start=1):
        x = n - 1 + h
        half = 1.96 * sigma * math.sqrt(1.0 + 1.0 / n + (x - x_bar) ** 2 / sxx)
        interval.append({"step": h, "projected": _round(projected),
                         "low": _round(max(0.0, projected - half)),
                         "high": _round(projected + half)})
    return {
        **base, "status": "ok",
        "trend": result.trend, "confidence": _round(result.confidence, 4),
        "historical_avg": _round(result.historical_avg),
        "projected": [_round(v) for v in result.projected],
        "interval": interval,
        "basis": f"{n} 个时间点最小二乘趋势投影（forecast 单出口）；"
                 "区间=投影±1.96×残差σ 预测区间，下限钳 0",
    }


def scenario_defaults(tasks: Sequence[Dict[str, Any]],
                      events: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """方案对比真数据默认值：从真实账本聚合推导，假设显式。

    只给 ``scenario_sim.ScenarioOption`` 的输入默认值供对比，
    不自动执行任何方案；样本不足的字段记 None 并写明原因，
    绝不编造。敏感动作审批不变（推演面既有 admin 门）。
    """
    completion = _completion(tasks)
    cycle = _cycle_stats(tasks)
    spend = _usage_spend(events)
    daily_costs = [d["cost_known_part"] or 0.0 for d in spend["daily"]]
    assumptions: List[str] = []
    defaults: Dict[str, Any] = {"quantity": 1.0, "fixed_cost": 0.0}

    completed = completion["completed"]
    total_known = spend["total"]["cost_known_part"] or 0.0
    if completed > 0 and total_known > 0:
        defaults["unit_cost"] = _round(total_known / completed)
        assumptions.append(
            f"unit_cost=已知总费用 {total_known} / 已完成任务 {completed}"
            "（未定价费用不计入，真实单价可能更高）")
    else:
        defaults["unit_cost"] = None
        assumptions.append("unit_cost 无真实依据（无已完成任务或无已知费用），须手填")
    if cycle["sample"] >= 3 and cycle["p50_hours"] is not None:
        defaults["lead_days"] = _round(cycle["p50_hours"] / 24.0, 4)
        spread = (cycle["p90_hours"] - cycle["p50_hours"]) / 24.0
        # 正态近似：p90-p50 ≈ 1.2816σ。
        defaults["lead_std_days"] = _round(max(spread, 0.0) / 1.2816, 4)
        assumptions.append(
            f"lead_days=完成周期 p50（样本 {cycle['sample']}），"
            "lead_std_days=(p90-p50)/1.2816 正态近似")
    else:
        defaults["lead_days"] = None
        defaults["lead_std_days"] = None
        assumptions.append(
            f"lead_days 周期样本 {cycle['sample']} 个（须 ≥3），须手填")
    terminal = completion["completed"] + completion["failed"]
    if terminal > 0:
        defaults["defect_rate"] = _round(completion["failed"] / terminal, 4)
        assumptions.append(
            f"defect_rate=failed/(completed+failed)={completion['failed']}/{terminal}"
            "（任务失败率近似次品/返工率，口径如实标注）")
    else:
        defaults["defect_rate"] = None
        assumptions.append("defect_rate 无终态任务样本，须手填")
    if len(daily_costs) >= MIN_FORECAST_SAMPLE:
        mean = sum(daily_costs) / len(daily_costs)
        if mean > 0:
            variance = sum((v - mean) ** 2 for v in daily_costs) / len(daily_costs)
            defaults["volatility"] = _round(math.sqrt(variance) / mean, 4)
            assumptions.append(
                f"volatility=日已知费用变异系数（{len(daily_costs)} 个有量日）")
        else:
            defaults["volatility"] = None
            assumptions.append("volatility 日费用均值为 0，无依据须手填")
    else:
        defaults["volatility"] = None
        assumptions.append(
            f"volatility 有量日 {len(daily_costs)} 个（须 ≥{MIN_FORECAST_SAMPLE}），须手填")
    return {
        "defaults": defaults,
        "assumptions": assumptions,
        "basis": {"tasks": completion["total"], "completed": completed,
                  "usage_rows": len(events),
                  "unpriced_rows": spend["total"]["unpriced_rows"]},
        "note": "默认值取真实账本聚合，只供方案对比，不自动执行；"
                "None 字段须手填，假设逐条显式如上",
    }


def compute_metrics(tasks: Sequence[Dict[str, Any]],
                    events: Sequence[Dict[str, Any]],
                    *, forecaster: Optional[Callable[..., Any]] = None,
                    ) -> Dict[str, Any]:
    """五指标 + 任务维度 + 预测呈现 + 方案默认值，一次复算。

    输入必须是调用方已按权限/Space 过滤的行；本函数纯读派生，
    不落账。结论附 ``definitions`` 口径全文可复算对账。
    """
    spend = _usage_spend(events)
    load = _employee_load(tasks, events)
    daily_cost_series = [d["cost_known_part"] or 0.0 for d in spend["daily"]]
    completed_by_day: Dict[str, int] = {}
    for task in tasks:
        if task.get("status") != _COMPLETED:
            continue
        epoch = task.get("completed_at_epoch")
        if isinstance(epoch, (int, float)) and not isinstance(epoch, bool) \
                and math.isfinite(epoch):
            from datetime import datetime, timezone
            day = datetime.fromtimestamp(epoch, tz=timezone.utc).date().isoformat()
            completed_by_day[day] = completed_by_day.get(day, 0) + 1
    completed_series = [completed_by_day[d] for d in sorted(completed_by_day)]
    return {
        "definitions": METRIC_DEFINITIONS,
        "task_completion": {**_completion(tasks), "cycle": _cycle_stats(tasks)},
        "usage_spend": spend,
        "model_cost_share": _model_share(events),
        "employee_load": load,
        "anomalies": _anomalies(spend, tasks, load),
        "task_dimensions": task_dimension_aggregate(tasks),
        "forecasts": {
            "daily_cost_known": forecast_presentation(
                daily_cost_series, steps=7, label="日已知费用",
                forecaster=forecaster),
            "daily_completed_tasks": forecast_presentation(
                completed_series, steps=7, label="日完成任务数",
                forecaster=forecaster),
        },
        "scenario_defaults": scenario_defaults(tasks, events),
    }
