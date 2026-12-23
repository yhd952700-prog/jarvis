"""智能簇 HTTP 面（2026-12-23）：src/intelligence 智能20 的网关入口。

决策门/方案评分/风险信号/机会卡/纠错重试闸/复盘校验/经验候选/
因果守卫/状态沙盘/评估裁决/计划校验/主动澄清/冲突扫描/规则推荐/
意图门/情绪分诊/多模态清单/图谱路径/抽取式摘要/记忆整理 dry-run。
存量权威不重造：预测/情景/机会雷达/评估底座/任务图/情感词典/
感知/图谱/压缩/记忆核仍归各自权威，本面只调 src/intelligence
确定性薄层，不假装模型/预测/因果/世界模型能力。

Space 隔离 fail-closed：每端点必带 space_id，服务端验成员
（space_guard.require_space_context 单权威，非成员中性 404）；
经验候选写入另须写角色。auto_applied 恒 False（每响应）：决策/
评分/推荐只建议不自动执行，记忆整理只出 dry-run 计划绝不真改，
经验候选只进台账不生效。经验台账为进程内候选登记（persisted
恒 False，重启清空），不冒充持久记忆权威。挂载时由 main.py
加人类主权闸门。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..company_space import SPACE_WRITE_ROLES
from ..intelligence import (
    ExperienceLedger,
    IntelError,
    causal_check,
    clarification_policy,
    conflict_scan,
    emotion_triage,
    eval_verdict,
    extractive_summary,
    forecast_decision_gate,
    graph_path_check,
    intent_gate,
    memory_consolidation_plan,
    multimodal_manifest,
    opportunity_cards,
    plan_validate,
    postmortem_check,
    retry_gate,
    risk_signals,
    rule_recommend,
    score_options,
    state_sandbox,
)
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .space_guard import require_space_context

router = APIRouter(prefix="/v1/intelligence", tags=["intelligence"])

_MAX_ITEMS = 2000
_experience = ExperienceLedger()


def _call(fn, *args, **kwargs):
    try:
        result = fn(*args, **kwargs)
    except IntelError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if isinstance(result, dict):
        result = dict(result)
        result["auto_applied"] = False
    return result


def _read_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id)
    return space_id


def _write_gate(ctx: AccountContext, space_id: str) -> str:
    require_space_context(ctx, space_id, SPACE_WRITE_ROLES)
    return space_id


class SpaceIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)


# ---------------------------------------------------------------- 总览

@router.get("/overview")
def overview(space_id: str = Query(min_length=1, max_length=128),
             ctx: AccountContext = Depends(require_account_principal)):
    space = _read_gate(ctx, space_id)
    return {
        "space_id": space,
        "capabilities": [
            "forecast_decision_gate", "score_options", "risk_signals",
            "opportunity_cards", "retry_gate", "postmortem_check",
            "experience_candidates", "causal_check", "state_sandbox",
            "eval_verdict", "plan_validate", "clarification_policy",
            "conflict_scan", "rule_recommend", "intent_gate",
            "emotion_triage", "multimodal_manifest", "graph_path_check",
            "extractive_summary", "memory_consolidation_plan",
        ],
        "mode": "deterministic_thin_slice_no_model_claim",
        "auto_applied": False,
        "executed": False,
        "memory_dry_run_only": True,
        "experience_persisted": False,
    }


# ---------------------------------------------------------------- 决策

class ForecastGateIn(SpaceIn):
    sample_count: Any = None
    forecast: Any = None
    action_kind: str = Field(min_length=1, max_length=64)


@router.post("/decision/forecast-gate")
def decision_forecast_gate(body: ForecastGateIn,
                           ctx: AccountContext = Depends(
                               require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(forecast_decision_gate, space,
                 sample_count=body.sample_count, forecast=body.forecast,
                 action_kind=body.action_kind)


class ScoreOptionsIn(SpaceIn):
    options: list[dict[str, Any]] = Field(default_factory=list,
                                          max_length=_MAX_ITEMS)
    weights: dict[str, Any] = Field(default_factory=dict)


@router.post("/decision/score-options")
def decision_score_options(body: ScoreOptionsIn,
                           ctx: AccountContext = Depends(
                               require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(score_options, space, options=body.options,
                 weights=body.weights)


class SignalsIn(SpaceIn):
    signals: list[dict[str, Any]] = Field(default_factory=list,
                                          max_length=_MAX_ITEMS)
    now: str | None = Field(default=None, max_length=64)


@router.post("/decision/risk-signals")
def decision_risk_signals(body: SignalsIn,
                          ctx: AccountContext = Depends(
                              require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(risk_signals, space, signals=body.signals)


@router.post("/decision/opportunity-cards")
def decision_opportunity_cards(body: SignalsIn,
                               ctx: AccountContext = Depends(
                                   require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(opportunity_cards, space, signals=body.signals,
                 now=body.now)


# ---------------------------------------------------------------- 纠错复盘

class RetryGateIn(SpaceIn):
    attempts: list[dict[str, Any]] = Field(default_factory=list,
                                           max_length=_MAX_ITEMS)
    action_kind: str = Field(min_length=1, max_length=64)
    max_attempts: Any = 3


@router.post("/correction/retry-gate")
def correction_retry_gate(body: RetryGateIn,
                          ctx: AccountContext = Depends(
                              require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(retry_gate, space, attempts=body.attempts,
                 action_kind=body.action_kind,
                 max_attempts=body.max_attempts)


class PostmortemIn(SpaceIn):
    record: dict[str, Any] = Field(default_factory=dict)


@router.post("/correction/postmortem-check")
def correction_postmortem_check(body: PostmortemIn,
                                ctx: AccountContext = Depends(
                                    require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(postmortem_check, space, record=body.record)


class ExperienceIn(SpaceIn):
    key: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1, max_length=4000)
    evidence_ref: str = Field(min_length=1, max_length=500)
    scope: str = Field(min_length=1, max_length=200)
    expires_at: str | None = Field(default=None, max_length=64)


@router.post("/experience", status_code=201)
def add_experience(body: ExperienceIn,
                   ctx: AccountContext = Depends(
                       require_write_account_principal)):
    space = _write_gate(ctx, body.space_id)
    row = _call(_experience.add, space, key=body.key, text=body.text,
                evidence_ref=body.evidence_ref, scope=body.scope,
                expires_at=body.expires_at)
    return {"candidate": row, "auto_applied": False, "persisted": False}


@router.get("/experience")
def list_experience(space_id: str = Query(min_length=1, max_length=128),
                    ctx: AccountContext = Depends(
                        require_account_principal)):
    space = _read_gate(ctx, space_id)
    rows = _call(_experience.list, space)
    return {"candidates": rows, "count": len(rows),
            "auto_applied": False, "persisted": False}


# ---------------------------------------------------------------- 因果沙盘

class CausalIn(SpaceIn):
    edges: list[Any] = Field(default_factory=list, max_length=_MAX_ITEMS)
    treatment: str = Field(min_length=1, max_length=200)
    outcome: str = Field(min_length=1, max_length=200)
    confounders_declared: Any = False
    sample_count: Any = 0
    refutation_done: Any = False


@router.post("/causal/check")
def causal_check_ep(body: CausalIn,
                    ctx: AccountContext = Depends(
                        require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(causal_check, space, edges=body.edges,
                 treatment=body.treatment, outcome=body.outcome,
                 confounders_declared=body.confounders_declared,
                 sample_count=body.sample_count,
                 refutation_done=body.refutation_done)


class SandboxIn(SpaceIn):
    initial: dict[str, Any] = Field(default_factory=dict)
    transitions: list[dict[str, Any]] = Field(default_factory=list,
                                              max_length=_MAX_ITEMS)
    nonnegative_keys: list[str] = Field(default_factory=list,
                                        max_length=200)


@router.post("/sandbox/state")
def sandbox_state(body: SandboxIn,
                  ctx: AccountContext = Depends(
                      require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(state_sandbox, space, initial=body.initial,
                 transitions=body.transitions,
                 nonnegative_keys=body.nonnegative_keys)


# ---------------------------------------------------------------- 评估计划

class EvalIn(SpaceIn):
    deterministic_checks: list[dict[str, Any]] = Field(
        default_factory=list, max_length=_MAX_ITEMS)
    judge_score: Any = None


@router.post("/evaluate/verdict")
def evaluate_verdict(body: EvalIn,
                     ctx: AccountContext = Depends(
                         require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(eval_verdict, space,
                 deterministic_checks=body.deterministic_checks,
                 judge_score=body.judge_score)


class PlanIn(SpaceIn):
    steps: list[dict[str, Any]] = Field(default_factory=list,
                                        max_length=_MAX_ITEMS)
    resource_caps: dict[str, Any] | None = None


@router.post("/plan/validate")
def plan_validate_ep(body: PlanIn,
                     ctx: AccountContext = Depends(
                         require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(plan_validate, space, steps=body.steps,
                 resource_caps=body.resource_caps)


class ClarifyIn(SpaceIn):
    missing_params: list[str] = Field(default_factory=list, max_length=200)
    risk: str = Field(min_length=1, max_length=16)
    reversible: Any = False
    ambiguity: Any = False


@router.post("/clarify/policy")
def clarify_policy(body: ClarifyIn,
                   ctx: AccountContext = Depends(
                       require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(clarification_policy, space,
                 missing_params=body.missing_params, risk=body.risk,
                 reversible=body.reversible, ambiguity=body.ambiguity)


class RecordsIn(SpaceIn):
    records: list[dict[str, Any]] = Field(default_factory=list,
                                          max_length=_MAX_ITEMS)


@router.post("/conflict/scan")
def conflict_scan_ep(body: RecordsIn,
                     ctx: AccountContext = Depends(
                         require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(conflict_scan, space, records=body.records)


# ---------------------------------------------------------------- 推荐意图

class RecommendIn(SpaceIn):
    items: list[dict[str, Any]] = Field(default_factory=list,
                                        max_length=_MAX_ITEMS)
    preferences: dict[str, Any] = Field(default_factory=dict)


@router.post("/recommend/rule")
def recommend_rule(body: RecommendIn,
                   ctx: AccountContext = Depends(
                       require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(rule_recommend, space, items=body.items,
                 preferences=body.preferences)


class IntentIn(SpaceIn):
    text: str = Field(min_length=1, max_length=4000)


@router.post("/intent/gate")
def intent_gate_ep(body: IntentIn,
                   ctx: AccountContext = Depends(
                       require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(intent_gate, space, text=body.text)


class MessagesIn(SpaceIn):
    messages: list[dict[str, Any]] = Field(default_factory=list,
                                           max_length=_MAX_ITEMS)


@router.post("/emotion/triage")
def emotion_triage_ep(body: MessagesIn,
                      ctx: AccountContext = Depends(
                          require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(emotion_triage, space, messages=body.messages)


class ItemsIn(SpaceIn):
    items: list[dict[str, Any]] = Field(default_factory=list,
                                        max_length=_MAX_ITEMS)


@router.post("/multimodal/manifest")
def multimodal_manifest_ep(body: ItemsIn,
                           ctx: AccountContext = Depends(
                               require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(multimodal_manifest, space, items=body.items)


# ---------------------------------------------------------------- 图谱摘要记忆

class GraphIn(SpaceIn):
    triples: list[dict[str, Any]] = Field(default_factory=list,
                                          max_length=_MAX_ITEMS)
    at_time: str = Field(min_length=1, max_length=64)


@router.post("/graph/path-check")
def graph_path_check_ep(body: GraphIn,
                        ctx: AccountContext = Depends(
                            require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(graph_path_check, space, triples=body.triples,
                 at_time=body.at_time)


class SummaryIn(SpaceIn):
    sentences: list[dict[str, Any]] = Field(default_factory=list,
                                            max_length=_MAX_ITEMS)
    max_sentences: Any = 3


@router.post("/summary/extractive")
def summary_extractive(body: SummaryIn,
                       ctx: AccountContext = Depends(
                           require_account_principal)):
    space = _read_gate(ctx, body.space_id)
    return _call(extractive_summary, space, sentences=body.sentences,
                 max_sentences=body.max_sentences)


class MemoryPlanIn(SpaceIn):
    entries: list[dict[str, Any]] = Field(default_factory=list,
                                          max_length=_MAX_ITEMS)
    now: str | None = Field(default=None, max_length=64)


@router.post("/memory/consolidation-plan")
def memory_consolidation(body: MemoryPlanIn,
                         ctx: AccountContext = Depends(
                             require_account_principal)):
    """记忆整理只出 dry-run 计划：不删、不改、不生效。"""
    space = _read_gate(ctx, body.space_id)
    result = _call(memory_consolidation_plan, space,
                   entries=body.entries, now=body.now)
    result["dry_run"] = True
    result["deletes_performed"] = False
    return result
