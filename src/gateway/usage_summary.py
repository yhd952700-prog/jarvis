"""用量汇总 HTTP 接口（``/v1/usage``）。

只做汇总呈现，不写账本、不另建口径：

* 总量 / 按模型分：复用 ``account_usage.usage_summary``（全量）或
  ``account_usage.usage_events``（``days`` 窗口时，沿用 a3s
  ``owner_monthly_cost`` 的先例：窗口成本取 events 自带的
  ``_billing_report`` 合计，不自己重算价格）；
* 按任务 / 按 Bot 分：对 ``usage_events`` 逐页取回的明细行做分组——
  行上的 ``cost`` 已由库函数按 ``BillingEngine`` 算好，本模块只做
  求和与分组，不碰定价、不写 SQL。

账本里没有 ``task_id`` 列，任务只能从行上已有字段派生（见
``_task_key``）：目标执行行 ``correlation_id`` 带 ``:task:<id>``
后缀（``ai_management`` 目标快照落账格式，``session_id`` 为
``goal:<goal_id>``）；聊天行按 ``session_id`` 归组。任务名在账本里
没有来源，暂与任务 id 同值（见模块末尾「未决」）。

价格表缺失的模型：费用记 ``None`` 并标 ``unknown_price``，绝不按
0 元充数（与 ``account_usage`` / ops ``unit_cost_view`` 同一口径：
``cost_complete=false`` 时 ``cost`` 只是已定价部分的合计）。

挂载由收口员做；本模块只提供 ``build_router``。
"""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src._time import utc_now

from .account_usage import usage_events, usage_summary

logger = logging.getLogger(__name__)


def _no_viewer() -> None:  # pragma: no cover
    return None


class LlmEvalScoreBody(BaseModel):
    """LLM 评估打分入参（本地启发式指标，无凭证字段）。"""

    space_id: str = Field(max_length=128)
    metric: str = Field(max_length=32)
    output: str = Field(max_length=20000)
    reference: Optional[str] = Field(default=None, max_length=20000)
    regex: Optional[str] = Field(default=None, max_length=512)
    dataset: str = Field(default="", max_length=128)
    model: str = Field(default="", max_length=128)


def _task_key(event: Dict[str, Any]) -> tuple:
    """从用量行派生任务键。

    返回 ``(task_id, source)``：``correlation_task``（``correlation_id``
    含 ``:task:<id>``）、``goal_session``（``session_id`` 为
    ``goal:<id>`` 且无任务后缀）、``chat_session``（其余按
    ``session_id`` 归组）、``correlation``（只有 ``correlation_id``
    时）、``unknown``（两字段都空时）。
    """
    correlation = str(event.get("correlation_id") or "")
    marker = ":task:"
    if marker in correlation:
        task_id = correlation.split(marker, 1)[1].split(":", 1)[0].strip()
        if task_id:
            return task_id, "correlation_task"
    session_id = str(event.get("session_id") or "")
    if session_id.startswith("goal:"):
        return session_id, "goal_session"
    if session_id:
        return session_id, "chat_session"
    if correlation:
        return correlation, "correlation"
    return "unknown", "unknown"


def _window_since(days: Optional[int]) -> Optional[str]:
    if days is None:
        return None
    return (utc_now() - timedelta(days=int(days))).isoformat()


def _iter_window_events(
    principal: str,
    *,
    include_callers: bool,
    owners: Optional[List[str]],
    since: Optional[str],
    visible_space_ids: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """逐页取回窗口内全部明细行（``usage_events`` 单页上限 200 行）。"""
    events: List[Dict[str, Any]] = []
    offset = 0
    while True:
        page = usage_events(
            principal,
            include_callers=include_callers,
            owners=owners,
            since=since,
            limit=200,
            offset=offset,
            visible_space_ids=visible_space_ids,
        )
        events.extend(page.get("events") or [])
        if not page.get("has_more"):
            break
        offset += len(page.get("events") or [])
        if not page.get("events"):
            break
    return events


def _cost_rollup(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """对一组已带库函数成本的明细行做求和（只加总，不重算价格）。"""
    known = 0.0
    unknown_models: List[str] = []
    for row in rows:
        cost = row.get("cost")
        if cost is None:
            model = str(row.get("model") or "")
            if model and model not in unknown_models:
                unknown_models.append(model)
        else:
            known += float(cost)
    unknown_models.sort()
    complete = not unknown_models
    return {
        "cost": round(known, 6) if complete else None,
        "cost_known_part": round(known, 6),
        "cost_complete": complete,
        "pricing_status": "priced" if complete else "unknown_price",
        "unknown_models": unknown_models,
    }


def _group_tasks(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    buckets: Dict[str, Dict[str, Any]] = {}
    for event in events:
        task_id, source = _task_key(event)
        bucket = buckets.setdefault(
            task_id,
            {
                "task_id": task_id,
                "name": task_id,
                "source": source,
                "rows": [],
                "calls": 0,
                "tokens_in": 0,
                "tokens_out": 0,
                "models": {},
            },
        )
        bucket["rows"].append(event)
        bucket["calls"] += 1
        bucket["tokens_in"] += int(event.get("tokens_in") or 0)
        bucket["tokens_out"] += int(event.get("tokens_out") or 0)
        model = str(event.get("model") or "")
        bucket["models"][model] = bucket["models"].get(model, 0) + 1
    items: List[Dict[str, Any]] = []
    for bucket in buckets.values():
        rows = bucket.pop("rows")
        rollup = _cost_rollup(rows)
        model_counts = bucket.pop("models")
        # 主模型：调用数最多者；并列时按模型名字典序取首个（排序稳定）。
        dominant = sorted(model_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        items.append(
            {
                "task_id": bucket["task_id"],
                "name": bucket["name"],
                "source": bucket["source"],
                "model": dominant,
                "models": sorted(model_counts),
                "calls": bucket["calls"],
                "tokens_in": bucket["tokens_in"],
                "tokens_out": bucket["tokens_out"],
                "total_tokens": bucket["tokens_in"] + bucket["tokens_out"],
                **rollup,
            }
        )
    # 费用降序（未定价组沉底，按已知部分排），再按调用数、任务 id。
    items.sort(
        key=lambda item: (
            1 if item["cost"] is None else 0,
            -(item["cost"] if item["cost"] is not None else item["cost_known_part"]),
            -item["calls"],
            item["task_id"],
        )
    )
    return items


def _group_bots(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """按员工/调用者分组，费用口径未知价记 null。

    W3：工作台聊天行 ``session_id=workbench-{bot_id}``——actor 是账号
    本人，按 actor 分组用量页对不上员工；这类行按会话里的 bot_id
    归员工（``source=workbench_session``）。其余行沿用 ops
    ``unit_cost_view`` 维度（``bot_id = actor``）。
    """
    buckets: Dict[str, Dict[str, Any]] = {}
    for event in events:
        session_id = str(event.get("session_id") or "")
        if session_id.startswith("workbench-") and len(session_id) > 10:
            bot_id = session_id[len("workbench-"):]
            source = "workbench_session"
        else:
            bot_id = str(event.get("actor") or "")
            source = "actor"
        bucket = buckets.setdefault(
            bot_id,
            {"bot_id": bot_id, "source": source, "rows": [], "calls": 0,
             "tokens_in": 0, "tokens_out": 0, "models": {}},
        )
        bucket["rows"].append(event)
        bucket["calls"] += 1
        bucket["tokens_in"] += int(event.get("tokens_in") or 0)
        bucket["tokens_out"] += int(event.get("tokens_out") or 0)
        model = str(event.get("model") or "")
        bucket["models"][model] = bucket["models"].get(model, 0) + 1
    items: List[Dict[str, Any]] = []
    for bucket in buckets.values():
        rows = bucket.pop("rows")
        rollup = _cost_rollup(rows)
        items.append(
            {
                "bot_id": bucket["bot_id"],
                "source": bucket["source"],
                "calls": bucket["calls"],
                "tokens_in": bucket["tokens_in"],
                "tokens_out": bucket["tokens_out"],
                "total_tokens": bucket["tokens_in"] + bucket["tokens_out"],
                "models": sorted(bucket["models"]),
                **rollup,
            }
        )
    items.sort(key=lambda item: item["bot_id"])
    return items


def _event_bot_id(event: Dict[str, Any]) -> str:
    """用量行归属员工：workbench 会话行取会话 bot，其余取 actor
    （与 _group_bots 同口径）。"""
    session_id = str(event.get("session_id") or "")
    if session_id.startswith("workbench-") and len(session_id) > 10:
        return session_id[len("workbench-"):]
    return str(event.get("actor") or "")


def _space_filter(viewer: Any, space_id: Optional[str]):
    """realfix2-B：校验 Space 并返回员工集合；无 space_id 返回 None。
    不存在/不属于调用者 -> 404。"""
    if not space_id:
        return None
    from ..company_space import get_company_space_store
    from .approvals import _is_root, _owners_for, _principal
    owners = _owners_for(viewer)
    if owners and not _is_root(viewer):
        # space-tighten: 非 root 只认本人 membership/owner。
        owners = [_principal(viewer)] if _principal(viewer) else None
    if not owners:
        principal = _principal(viewer)
        owners = [principal] if principal else None
    store = get_company_space_store()
    if owners is not None and not store.get_space(space_id, owners):
        raise HTTPException(404, detail={"code": "company_or_space_not_found",
                                         "message": "找不到该 Space"})
    return {b["bot_id"] for b in store.bots_in_space(space_id)}


def _llm_eval_view(space_id, visible):
    try:
        from src.evaluation.llm_eval import eval_summary

        return eval_summary(space_id=space_id, visible_space_ids=visible)
    except Exception:  # 评估面不可用如实标，不编数字、不拖垮用量
        logger.exception("llm eval summary failed")
        return {"engine": "opik-local", "total": 0, "by_metric": [],
                "space_id": space_id, "unavailable": True}


def _analytics_view(events, space_id):
    """duckdb 只读分析（extra 分档）：行已是本请求作用域
    （principal/owners/可见 Space/Space 员工）过滤后的同一批，
    duckdb 只聚合不落账；未装 extra 如实 unavailable。"""
    from src.common.analytics_query import usage_analytics

    result = usage_analytics(events)
    result["space_id"] = space_id
    return result


def _filter_space_events(events, bot_ids):
    if bot_ids is None:
        return events
    return [e for e in events if _event_bot_id(e) in bot_ids]



def _spend_gate_view() -> Dict[str, Any]:
    try:
        from ..ai.budget import spend_gate_summary
        return spend_gate_summary()
    except Exception as exc:  # noqa: BLE001 - 如实报不可用，不冒充无提醒
        return {"employees": [], "tasks": [], "unavailable": str(exc)}

def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    from .approvals import _is_root, _owners_for, _principal

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/usage", tags=["usage-summary"])

    def _scope(viewer: Any) -> tuple:
        """返回 ``(principal, include_callers, owners, visible)``，与
        ``accounts.py`` 的用量端点同一权限规则：根看整棵子树（含调用者
        身份），成员只看自己发起的调用；取不到视角时不做成员收敛。
        十六批：成员省略 space_id 时已归属行只认本人 membership
        清单（space_guard.viewer_visible_space_ids 单权威），被
        移出成员本人行不进计数；根/无视角不限域。"""
        from .space_guard import viewer_visible_space_ids

        principal = _principal(viewer)
        if not principal:
            return "", True, None, None
        if _is_root(viewer):
            return principal, True, _owners_for(viewer), None
        return (principal, False, [principal],
                viewer_visible_space_ids(viewer))

    @router.get("/summary")
    def get_summary(
        days: Optional[int] = Query(default=None, ge=1, le=365),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        principal, include_callers, owners, visible = _scope(viewer)
        bot_ids = _space_filter(viewer, space_id)
        since = _window_since(days)
        if since is None:
            base = usage_summary(
                principal, include_callers=include_callers, owners=owners,
                visible_space_ids=visible,
            )
            calls = int(base.get("calls") or 0)
            tokens_in = int(base.get("tokens_in") or 0)
            tokens_out = int(base.get("tokens_out") or 0)
            cost = base.get("cost")
            cost_complete = bool(base.get("cost_complete"))
            unknown_models = list(base.get("unknown_models") or [])
            cost_message = str(base.get("cost_message") or "")
            budget_note = str(base.get("budget_note") or "")
            by_model = list(base.get("by_model") or [])
        else:
            # 窗口口径：沿用 a3s owner_monthly_cost 的做法，取
            # usage_events 自带的窗口合计（_billing_report 全量聚合），
            # 不自己重算价格；token 总量由按模型分项加总。
            window = usage_events(
                principal,
                include_callers=include_callers,
                owners=owners,
                since=since,
                limit=1,
                offset=0,
                visible_space_ids=visible,
            )
            by_model = list(window.get("by_model") or [])
            calls = int(window.get("total") or 0)
            tokens_in = sum(int(entry.get("tokens_in") or 0) for entry in by_model)
            tokens_out = sum(int(entry.get("tokens_out") or 0) for entry in by_model)
            cost = window.get("cost")
            cost_complete = bool(window.get("cost_complete"))
            unknown_models = list(window.get("unknown_models") or [])
            cost_message = str(window.get("cost_message") or "")
            budget_note = str(window.get("budget_note") or "")
        events = _iter_window_events(
            principal,
            include_callers=include_callers,
            owners=owners,
            since=since,
            visible_space_ids=visible,
        )
        if bot_ids is not None:
            # Space 口径：总量/by_model 全部从过滤后明细重算，
            # 不拿全局合计冒充（费用仍用行上已算好的 cost 求和）。
            events = _filter_space_events(events, bot_ids)
            rollup = _cost_rollup(events)
            calls = len(events)
            tokens_in = sum(int(e.get("tokens_in") or 0) for e in events)
            tokens_out = sum(int(e.get("tokens_out") or 0) for e in events)
            cost = rollup["cost"]
            cost_complete = rollup["cost_complete"]
            unknown_models = rollup["unknown_models"]
            cost_message = "" if cost_complete else "存在未定价模型，费用为已知部分"
            by_model_map: Dict[str, Dict[str, Any]] = {}
            for e in events:
                m = str(e.get("model") or "")
                entry = by_model_map.setdefault(m, {
                    "model": m, "calls": 0, "tokens_in": 0, "tokens_out": 0,
                    "rows": []})
                entry["calls"] += 1
                entry["tokens_in"] += int(e.get("tokens_in") or 0)
                entry["tokens_out"] += int(e.get("tokens_out") or 0)
                entry["rows"].append(e)
            by_model = []
            for entry in by_model_map.values():
                rows = entry.pop("rows")
                by_model.append({**entry, **_cost_rollup(rows)})
            by_model.sort(key=lambda x: x["model"])
        # W3：by_model 原形状只有 token/费用、没有调用次数，用量页
        # 「按模型 N 次」无从显示——从同一批 events 补 calls，不另算价。
        calls_by_model: Dict[str, int] = {}
        for event in events:
            model = str(event.get("model") or "")
            calls_by_model[model] = calls_by_model.get(model, 0) + 1
        by_model = [
            {**entry, "calls": calls_by_model.get(str(entry.get("model") or ""), 0)}
            for entry in by_model
        ]
        return {
            "principal": principal,
            "scope": "space" if bot_ids is not None else ("subtree" if include_callers else "self"),
            "space_id": space_id,
            "days": days,
            "since": since,
            "calls": calls,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "total_tokens": tokens_in + tokens_out,
            "cost": cost,
            "cost_complete": cost_complete,
            "unknown_models": unknown_models,
            "cost_message": cost_message,
            "budget_note": budget_note,
            "by_model": by_model,
            "by_task": _group_tasks(events),
            "by_bot": _group_bots(events),
            # LLM 观测行（设置/用量单通道）：Opik 本地评估分数汇总，
            # 与用量同 Space 作用域；评估读失败不拖垮用量汇总。
            "llm_eval": _llm_eval_view(space_id, visible),
            # duckdb 只读分析报表（日×模型/p95；SQLite 账本唯一
            # 真相，未装 analytics extra 如实 unavailable）。
            "analytics": _analytics_view(events, space_id),
            "spend_gate": _spend_gate_view(),
        }

    @router.get("/metrics")
    def get_metrics(
        days: Optional[int] = Query(default=30, ge=1, le=365),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """经营指标口径复算（数据分析预测模拟线）。

        五指标+任务维度+预测呈现+方案真数据默认值，口径登记在
        ``src.common.metrics_registry``，响应附 definitions 全文
        可复算。纯读账本不落账；Space 门与 summary 同口径
        （非成员中性 404）；任务行经 task_ledger 同 tasks_api
        的 owners/visible 收敛。DuckDB 出口合并后任务聚合迁
        单出口（线日志剩余项），口径不变。
        """
        from src.common.metrics_registry import compute_metrics

        principal, include_callers, owners, visible = _scope(viewer)
        bot_ids = _space_filter(viewer, space_id)
        since = _window_since(days)
        events = _filter_space_events(_iter_window_events(
            principal,
            include_callers=include_callers,
            owners=owners,
            since=since,
            visible_space_ids=visible,
        ), bot_ids)
        tasks: List[Dict[str, Any]] = []
        truncated = False
        try:
            from .task_ledger import get_task_ledger

            ledger = get_task_ledger()
            offset = 0
            while True:
                page = ledger.list_tasks(
                    owners=_owners_for(viewer),
                    space_id=space_id,
                    visible_space_ids=visible,
                    limit=200,
                    offset=offset,
                )
                tasks.extend(page.get("items") or [])
                offset += len(page.get("items") or [])
                if offset >= int(page.get("total") or 0):
                    break
                if offset >= 10000:
                    truncated = True
                    break
                if not page.get("items"):
                    break
        except Exception:  # 台账不可用如实标，不编任务数字
            logger.exception("metrics task ledger read failed")
            return {"status": "unavailable", "space_id": space_id,
                    "days": days, "note": "任务台账不可用，指标未计算"}
        if since is not None:
            from datetime import datetime

            since_epoch = datetime.fromisoformat(since).timestamp()
            tasks = [t for t in tasks
                     if isinstance(t.get("created_at_epoch"), (int, float))
                     and t["created_at_epoch"] >= since_epoch]
        result = compute_metrics(tasks, events)
        return {
            "status": "ok",
            "principal": principal,
            "scope": "space" if bot_ids is not None else (
                "subtree" if include_callers else "self"),
            "space_id": space_id,
            "days": days,
            "since": since,
            "task_rows": len(tasks),
            "usage_rows": len(events),
            "tasks_truncated": truncated,
            **result,
        }
    @router.get("/spend-gate")
    def get_spend_gate(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """花费硬闸总览：接近提醒/到线暂停清单 + 建议默认上限。"""
        _scope(viewer)
        return _spend_gate_view()

    @router.get("/by-task")
    def list_by_task(
        days: Optional[int] = Query(default=None, ge=1, le=365),
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        principal, include_callers, owners, visible = _scope(viewer)
        bot_ids = _space_filter(viewer, space_id)
        since = _window_since(days)
        events = _filter_space_events(_iter_window_events(
            principal,
            include_callers=include_callers,
            owners=owners,
            since=since,
            visible_space_ids=visible,
        ), bot_ids)
        tasks = _group_tasks(events)
        page = tasks[offset: offset + limit]
        return {
            "principal": principal,
            "scope": "subtree" if include_callers else "self",
            "days": days,
            "since": since,
            "total": len(tasks),
            "limit": limit,
            "offset": offset,
            "count": len(page),
            "has_more": offset + len(page) < len(tasks),
            "tasks": page,
        }

    @router.get("/report")
    def get_report(days: int = Query(default=30, ge=1, le=365),
                   viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """E6 537/541-550: daily series, forecast, compare, billing,
        allocation, saving tips - all from real usage events."""
        principal, include_callers, owners, visible = _scope(viewer)
        since = _window_since(days)
        events = _iter_window_events(principal, include_callers=include_callers, owners=owners, since=since, visible_space_ids=visible)
        prev_since = _window_since(days * 2)
        prev_all = _iter_window_events(principal, include_callers=include_callers, owners=owners, since=prev_since, visible_space_ids=visible)
        prev = [e for e in prev_all if str(e.get("created_at") or "") < str(since or "")]

        def agg(rows):
            r = _cost_rollup(rows)
            return {"calls": len(rows),
                    "total_tokens": sum(int(e.get("tokens_in") or 0) + int(e.get("tokens_out") or 0) for e in rows),
                    **r}
        daily_map: Dict[str, list] = {}
        monthly_map: Dict[str, list] = {}
        for e in events:
            day = str(e.get("created_at") or "")[:10]
            if day:
                daily_map.setdefault(day, []).append(e)
                monthly_map.setdefault(day[:7], []).append(e)
        daily = [{"date": d, **agg(rows)} for d, rows in sorted(daily_map.items())]
        monthly = [{"month": m, **agg(rows)} for m, rows in sorted(monthly_map.items())]
        cur, old = agg(events), agg(prev)
        active_days = max(1, len(daily))
        daily_avg_cost = (cur["cost_known_part"] / active_days) if cur["cost_known_part"] else 0.0
        # 预测唯一权威 src.common.forecast（TS 双引擎最小二乘，V5-V10提前B）：
        # 删日均×30 手写外推；按日已知费用序列投影未来30天求和。
        from src.common.forecast import forecast_series
        _fc = forecast_series([d["cost_known_part"] for d in daily], steps=30)
        forecast_30d = round(sum(_fc.projected), 6)
        by_bot, by_model_rows = _group_bots(events), {}
        for e in events:
            by_model_rows.setdefault(str(e.get("model") or ""), []).append(e)
        total_known = cur["cost_known_part"] or 0.0

        def share(rows):
            return round((_cost_rollup(rows)["cost_known_part"] / total_known * 100), 1) if total_known else None
        allocation = {
            "by_bot": [{"bot_id": b["bot_id"], "cost_known_part": b["cost_known_part"],
                        "share_pct": round(b["cost_known_part"] / total_known * 100, 1) if total_known else None} for b in by_bot],
            "by_model": [{"model": m, "cost_known_part": _cost_rollup(r)["cost_known_part"], "share_pct": share(r)}
                         for m, r in sorted(by_model_rows.items())],
        }
        tips = []
        if cur["unknown_models"]:
            tips.append("未定价模型费用记未知价：" + "、".join(cur["unknown_models"]) + "，先定价才能控成本。")
        if allocation["by_model"]:
            top = max(allocation["by_model"], key=lambda x: x["cost_known_part"])
            if top["share_pct"] and top["share_pct"] >= 50:
                tips.append(f"模型 {top['model']} 占已知费用 {top['share_pct']}%，可评估换更便宜模型。")
        if not events:
            tips.append("窗口内暂无用量，先用起来再谈省钱。")
        return {"days": days, "current": cur, "previous": old,
                "compare": {"calls_delta": cur["calls"] - old["calls"],
                            "tokens_delta": cur["total_tokens"] - old["total_tokens"],
                            "cost_known_delta": round(cur["cost_known_part"] - old["cost_known_part"], 6)},
                "daily": daily, "monthly_billing": monthly,
                "forecast": {"daily_avg_cost_known": round(daily_avg_cost, 6), "next_30d_cost_known": forecast_30d,
                             "basis": f"窗口内 {active_days} 个有量日已知费用最小二乘趋势投影（趋势 {_fc.trend}，置信 {_fc.confidence}）", "trend": _fc.trend, "confidence": _fc.confidence},
                "allocation": allocation, "saving_tips": tips,
                "free_quota": None, "free_quota_note": "未配置免费额度，不编数字；上限见成本上限设置。",
                "recharge": None, "recharge_note": "未接入支付/充值通道；模型密钥与账单在各渠道后台处理。",
                "invoice_note": "发票数据即 monthly_billing（按月汇总）；正式发票需渠道后台开具，未接入。"}

    @router.get("/llm-eval")
    def get_llm_eval(
        space_id: Optional[str] = Query(default=None, max_length=128),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """LLM 评估汇总（Opik 本地指标，分数在单一账本）。

        Space fail-closed：space_id 给了先验归属（不存在/不属于
        调用者 404，与用量 summary 同口径）；成员视角再按可见
        Space 清单收敛。
        """
        _principal_name, _callers, _owners, visible = _scope(viewer)
        _space_filter(viewer, space_id)
        return _llm_eval_view(space_id, visible)

    @router.post("/llm-eval/score")
    def post_llm_eval_score(
        body: LlmEvalScoreBody,
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        """本地算一个启发式评估分数并落单一账本（带 Space 归属）。

        无服务端、无追踪上报（OTel 仍唯一追踪权威）；space_id
        必须属于调用者，否则 404 不落账。
        """
        from src.evaluation.llm_eval import LlmEvalError, record_score

        principal, _callers, _owners, _visible = _scope(viewer)
        _space_filter(viewer, body.space_id)
        try:
            return record_score(
                space_id=body.space_id,
                metric=body.metric,
                output=body.output,
                reference=body.reference,
                regex=body.regex,
                dataset=body.dataset,
                model=body.model,
                actor=principal,
            )
        except LlmEvalError as exc:
            raise HTTPException(
                422, detail={"code": "llm_eval_rejected",
                             "message": str(exc)}) from exc

    return router


__all__ = ["build_router"]
