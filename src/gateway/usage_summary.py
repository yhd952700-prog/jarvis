"""用量汇总 HTTP 接口（``/v1/usage``）。

只做汇总呈现，不写账本、不另建口径：

* 总量 / 按模型分：复用 ``account_usage.usage_summary``（全量）或
  ``account_usage.usage_events``（``days`` 窗口时，沿用 a3s
  ``owner_monthly_cost`` 的先例：窗口成本取 events 自带的
  ``_billing_report`` 合计，不自己重算价格）；
* 按任务 / 按 Bot 分：对 ``usage_events`` 逐页取回的明细行做分组——
  行上的 ``cost`` 已由库函数按 ``BillingEngine`` 算好，本模块只做
  求和与分组，不碰定价、不写 SQL。

账本里没有 ``task_id`` 列，任务只能从行上已有字段派生（判定在双引擎 TS
核心 ``usage.grouping``）：目标执行行 ``correlation_id`` 带 ``:task:<id>``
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
from src.common.query_value import query_offset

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


# 用量分组判定唯一权威是双引擎 TS 核心
# ``sidecar/src/usage-grouping.ts``（IPC ``usage.grouping``，
# 第六十二批 A）；本节只是适配层，不再保留 Python 判定副本——
# 任务键派生/费用汇总/按任务员工模型分组/排序全在 TS，
# 任务/bot/模型身份编码不进 IPC，核心不可用抛错
# fail-closed，绝不回落本地判定编造分组。


def _cost_rollup(rows, space_id=None):
    from src.dual_engine.usage_grouping import judge_rollup

    return judge_rollup(rows, space_id=space_id)


def _group_tasks(events, space_id=None):
    from src.dual_engine.usage_grouping import judge_group_tasks

    return judge_group_tasks(events, space_id=space_id)


def _group_bots(events, space_id=None):
    from src.dual_engine.usage_grouping import judge_group_bots

    return judge_group_bots(events, space_id=space_id)


def _window_since(days: Optional[int]) -> Optional[str]:
    if days is None:
        return None
    from src.common.usage_value import usage_window_days_or_none

    judged = usage_window_days_or_none(days)
    if judged is None:
        raise ValueError("usage window days is invalid")
    return (utc_now() - timedelta(days=judged)).isoformat()


def _iter_window_events(
    principal: str,
    *,
    include_callers: bool,
    owners: Optional[List[str]],
    since: Optional[str],
    visible_space_ids: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """逐页取回窗口内全部明细行（``usage_events`` 单页上限 200 行）。"""
    from src.common.usage_value import (
        MAX_SUMMARY_EVENTS, usage_page_or_none)

    events: List[Dict[str, Any]] = []
    offset = 0
    while True:
        page = usage_page_or_none(usage_events(
            principal,
            include_callers=include_callers,
            owners=owners,
            since=since,
            limit=200,
            offset=offset,
            visible_space_ids=visible_space_ids,
        ))
        if page is None:
            raise ValueError("usage events page is invalid")
        rows, has_more = page
        events.extend(rows)
        if len(events) > MAX_SUMMARY_EVENTS:
            raise ValueError("usage events page is invalid")
        if not has_more:
            break
        offset += len(rows)
    return events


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
        from src.common.usage_value import (
            usage_llm_eval_view_or_none)
        from src.evaluation.llm_eval import eval_summary

        view = usage_llm_eval_view_or_none(
            eval_summary(space_id=space_id,
                         visible_space_ids=visible))
        if view is not None:
            return view
        logger.warning("llm eval summary shape invalid")
    except Exception:  # 评估面不可用如实标，不编数字、不拖垮用量
        logger.exception("llm eval summary failed")
    return {"engine": "opik-local", "total": 0, "by_metric": [],
            "space_id": space_id if isinstance(space_id, str)
            else None, "unavailable": True}


def _analytics_view(events, space_id):
    """duckdb 只读分析（extra 分档）：行已是本请求作用域
    （principal/owners/可见 Space/Space 员工）过滤后的同一批，
    duckdb 只聚合不落账；未装 extra 如实 unavailable。"""
    from src.common.analytics_query import usage_analytics
    from src.common.usage_value import (
        usage_analytics_view_or_none)

    try:
        result = usage_analytics_view_or_none(
            usage_analytics(events))
    except Exception:
        logger.exception("usage analytics failed")
        result = None
    if result is None:
        result = {"engine": "duckdb", "available": False,
                  "reason": "分析引擎不可用", "calls": 0,
                  "total_tokens": 0, "daily_by_model": [],
                  "p95_total_tokens": None,
                  "cost_known_part": None,
                  "cost_complete": False}
    # Exact judged space only: an evil/secret subclass used
    # to ride into the stamped view verbatim.
    from src.common.analytics_value import analytics_space_ok
    result["space_id"] = space_id if space_id is not None \
        and analytics_space_ok(space_id) else None
    return result


def _filter_space_events(events, bot_ids, space_id=None):
    if bot_ids is None:
        return events
    from src.dual_engine.usage_grouping import judge_bot_ids

    attributed = judge_bot_ids(events, space_id=space_id)
    return [e for e, bot_id in zip(events, attributed)
            if bot_id in bot_ids]


def _spend_gate_view() -> Dict[str, Any]:
    try:
        from ..ai.budget import spend_gate_summary
        from src.common.usage_value import (
            usage_spend_gate_view_or_none)

        view = usage_spend_gate_view_or_none(spend_gate_summary())
        if view is not None:
            return view
        logger.warning("spend gate summary shape invalid")
    except Exception:  # noqa: BLE001 - 如实报不可用，不冒充无提醒
        logger.exception("spend gate summary failed")
    # 异常原文可能带 secret，只报不可用，不回吐。
    return {"employees": [], "tasks": [],
            "unavailable": "spend gate unavailable"}


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    from .approvals import _is_root, _owners_for, _principal

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/usage", tags=["usage-summary"])

    def _scope(viewer: Any) -> tuple:
        """返回 ``(principal, include_callers, owners, visible)``，与
        ``owner_data.py`` 的用量端点同一权限规则：根看整棵子树（含调用者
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
        from src.common.usage_value import (
            usage_summary_view_or_none)

        if since is None:
            judged = usage_summary_view_or_none(usage_summary(
                principal, include_callers=include_callers,
                owners=owners, visible_space_ids=visible,
            ))
        else:
            # 窗口口径：沿用 a3s owner_monthly_cost 的做法，取
            # usage_events 自带的窗口合计（_billing_report 全量聚合），
            # 不自己重算价格；token 总量由判定后的按模型分项加总。
            judged = usage_summary_view_or_none(usage_events(
                principal,
                include_callers=include_callers,
                owners=owners,
                since=since,
                limit=1,
                offset=0,
                visible_space_ids=visible,
            ), window=True)
        if judged is None:
            raise HTTPException(
                502, detail={"code": "usage_summary_unavailable",
                             "message": "用量汇总不可用"})
        calls = judged["calls"]
        tokens_in = judged["tokens_in"]
        tokens_out = judged["tokens_out"]
        cost = judged["cost"]
        cost_complete = judged["cost_complete"]
        unknown_models = judged["unknown_models"]
        cost_message = judged["cost_message"]
        budget_note = judged["budget_note"]
        by_model = judged["by_model"]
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
            events = _filter_space_events(events, bot_ids, space_id)
            from src.dual_engine.usage_grouping import judge_model_group

            grouped = judge_model_group(events, space_id=space_id)
            rollup = grouped["rollup"]
            calls = grouped["calls"]
            tokens_in = grouped["tokens_in"]
            tokens_out = grouped["tokens_out"]
            cost = rollup["cost"]
            cost_complete = rollup["cost_complete"]
            unknown_models = rollup["unknown_models"]
            cost_message = "" if cost_complete else "存在未定价模型，费用为已知部分"
            by_model = grouped["by_model"]
        # W3：by_model 原形状只有 token/费用、没有调用次数，用量页
        # 「按模型 N 次」无从显示——从同一批 events 补 calls，不另算价。
        from src.dual_engine.usage_grouping import judge_model_calls

        calls_by_model = judge_model_calls(events, space_id=space_id)
        by_model = [
            {**entry, "calls": calls_by_model.get(
                entry.get("model") if isinstance(
                    entry.get("model"), str) else "", 0)}
            for entry in by_model
            if isinstance(entry, dict)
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
            "by_task": _group_tasks(events, space_id),
            "by_bot": _group_bots(events, space_id),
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
        ), bot_ids, space_id)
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
            from src.common.iso_time import iso_epoch_or_none

            # _window_since 是 naive UTC 戳，按 UTC 读；按本机时区
            # 读会把指标窗口整体挪数小时。
            since_epoch = iso_epoch_or_none(since) or 0.0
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
        """花费硬闸总览：接近提醒/到线暂停清单 + 默认上限（每天 5 美元/单任务 1 美元，已自动生效）。"""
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
        ), bot_ids, space_id)
        tasks = _group_tasks(events, space_id)
        offset = query_offset(offset)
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
        # 报表组装判定唯一权威在 TS 核心（usage-report.ts，
        # IPC usage.report；rollup/分组/预测组合既有
        # usage-grouping/series-forecast 权威）；核心不可用
        # fail-closed 上抛，绝不本地猜报表。行抓取与
        # scope 过滤仍是 Python 单一真相。
        from src.dual_engine.usage_report import judge_report

        return judge_report(events, prev_all, since=since, days=days)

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
