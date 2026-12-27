"""数据簇 HTTP 面（2026-12-23）：src/data_ops 五薄切片的网关入口。

报表渲染、异常告警判定、竞品监视台账、市场情报摘要、问卷分析。
存量权威不重造：duckdb 用量分析、rss/opinion 监视、alert_push
通知、evidence_chain 仍归各自权威，本面只调 src/data_ops 确定性
薄层（审计确认此前无网关/Adapter/UI，真缺口才补）。

Space 隔离 fail-closed：每端点必带 space_id，服务端验成员
（space_guard.require_space_context 单权威，非成员中性 404）；
写端点（告警冷却账本/竞品台账）另须写角色。既有纪律恒守：
竞品本面不抓取（fetched 恒 False，电商域登记即拒绝，快照只收
调用方合规取得的文本）、异常只产 payload 不外发
（external_send 恒 False）、问卷 PII 脱敏+小样本抑制由薄层判定。
挂载时由 main.py 加人类主权闸门。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..company_space import SPACE_WRITE_ROLES
from ..data_ops import anomaly_rules, competitor_watch, market_intel, report_render, survey_analysis
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/data", tags=["data"])

_DATA_ERRORS = (report_render.ReportError, anomaly_rules.AnomalyError,
                competitor_watch.WatchError, market_intel.MarketIntelError,
                survey_analysis.SurveyError)


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except _DATA_ERRORS as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _read_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id)
    return space_id


def _write_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id, SPACE_WRITE_ROLES)
    return space_id


class SpaceIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)


# ---------------------------------------------------------------- 报表

class ReportIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    title: str = Field(default="", max_length=200)
    rows: list[dict[str, Any]] = Field(default_factory=list,
                                       max_length=5000)
    columns: list[str] = Field(min_length=1, max_length=50)
    format: str = Field(default="markdown", max_length=16)


@router.post("/report/render")
def report_render_endpoint(body: ReportIn,
                           ctx: AccountContext = Depends(
                               require_account_principal)):
    """只渲染调用方已按 Space/权限过滤的行；CSV 公式注入由薄层防护。"""
    space = _read_gate(ctx, body.space_id)
    return _call(report_render.render_report, space_id=space,
                 title=body.title, rows=body.rows,
                 columns=body.columns, fmt=body.format)


# ------------------------------------------------------------ 异常告警

class AnomalyIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    rules: list[dict[str, Any]] = Field(default_factory=list,
                                        max_length=100)
    series: dict[str, Any] = Field(default_factory=dict)


@router.post("/anomaly/evaluate")
def anomaly_evaluate(body: AnomalyIn,
                     ctx: AccountContext = Depends(
                         require_write_account_principal)):
    """只产告警 payload 不外发；冷却账本按 Space 隔离（写角色）。"""
    space = _write_gate(ctx, body.space_id)
    alerts = _call(anomaly_rules.evaluate, space_id=space,
                   rules=body.rules, series=body.series)
    return {"alerts": alerts, "count": len(alerts),
            "external_send": False}


# ------------------------------------------------------------ 竞品监视

class WatchIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=120)
    url: str = Field(min_length=1, max_length=2000)


class SnapshotIn(SpaceIn):
    text: str = Field(default="", max_length=200000)


@router.get("/competitor/watches")
def list_watches(space_id: str = Query(min_length=1, max_length=128),
                 ctx: AccountContext = Depends(
                     require_account_principal)):
    space = _read_gate(ctx, space_id)
    watches = _call(competitor_watch.list_watches, space_id=space)
    return {"watches": watches, "count": len(watches),
            "fetched": False}


@router.post("/competitor/watches", status_code=201)
def add_watch(body: WatchIn,
              ctx: AccountContext = Depends(
                  require_write_account_principal)):
    """只登记监视目标不抓取；电商域/私网/凭据 URL 拒绝 fail-closed。"""
    space = _write_gate(ctx, body.space_id)
    watch = _call(competitor_watch.add_watch, space_id=space,
                  name=body.name, url=body.url)
    return {"watch": watch, "fetched": False}


@router.delete("/competitor/watches/{watch_id}")
def delete_watch(watch_id: str,
                 space_id: str = Query(min_length=1, max_length=128),
                 ctx: AccountContext = Depends(
                     require_write_account_principal)):
    space = _write_gate(ctx, space_id)
    try:
        competitor_watch.delete_watch(watch_id, space_id=space)
    except competitor_watch.WatchError as exc:
        # 跨 Space 与不存在同形中性 404，不泄漏他 Space 台账
        raise HTTPException(404, detail="监视目标不存在或不在本 Space") \
            from exc
    return {"deleted": True, "id": watch_id}


@router.post("/competitor/watches/{watch_id}/snapshot")
def record_snapshot(watch_id: str, body: SnapshotIn,
                    ctx: AccountContext = Depends(
                        require_write_account_principal)):
    """只对调用方合规取得的文本快照做 diff；本面不发起网络请求。"""
    space = _write_gate(ctx, body.space_id)
    try:
        diff = competitor_watch.record_snapshot(
            watch_id, space_id=space, text=body.text)
    except competitor_watch.WatchError as exc:
        if "不存在" in str(exc):
            raise HTTPException(
                404, detail="监视目标不存在或不在本 Space") from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    diff["fetched"] = False
    return diff


# ------------------------------------------------------------ 市场情报

class DigestIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    entries: list[dict[str, Any]] = Field(default_factory=list,
                                          max_length=2000)
    topics: dict[str, list[str]] | None = None
    limit: int = Field(default=50, ge=1, le=500)


@router.post("/market-intel/digest")
def market_intel_digest(body: DigestIn,
                        ctx: AccountContext = Depends(
                            require_account_principal)):
    """汇编调用方条目摘要（去重/主题标记）；不建第二阅读器不抓取。"""
    space = _read_gate(ctx, body.space_id)
    return _call(market_intel.build_digest, space_id=space,
                 entries=body.entries, topics=body.topics,
                 limit=body.limit)


# ------------------------------------------------------------ 问卷分析

class SurveyIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
    questions: list[dict[str, Any]] = Field(min_length=1,
                                            max_length=100)
    responses: list[dict[str, Any]] = Field(default_factory=list,
                                            max_length=10000)
    min_sample: int = Field(default=3, ge=1, le=1000)


@router.post("/survey/analyze")
def survey_analyze(body: SurveyIn,
                   ctx: AccountContext = Depends(
                       require_account_principal)):
    """PII 脱敏+小样本抑制由薄层判定；min_sample 不得低于 1。"""
    space = _read_gate(ctx, body.space_id)
    return _call(survey_analysis.analyze, space_id=space,
                 questions=body.questions, responses=body.responses,
                 min_sample=body.min_sample)
