"""Evolution Center HTTP surface (V5-V10 advance, Hughes 2026-12-19).

Sole authority is src.ai.evolution.EvolutionEngine with its persistent
store; this module only adapts HTTP. Admin-gated: self-modification
proposals are owner surface. Risk tiers enforced in the engine:
low (preference/memory) may auto-approve after benchmark improvement,
medium (skill/workflow) needs a distinct named approver, high (core code,
security, data deletion, money, external, production upgrade) needs
explicit owner approval. Deploy never bypasses benchmark+improvement.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StrictBool, StrictStr, field_validator

from ..ai.evolution import EvolutionEngine, ExperimentStatus
from ..common import evolution_value as xv
from ..common import experiment_value as ev
from ..common.data_paths import workspace_store_path
from .policy import require_admin_principal

router = APIRouter(prefix="/v1/evolution", tags=["evolution"],
                   dependencies=[Depends(require_admin_principal)])

_engine: Optional[EvolutionEngine] = None


DEPLOY_GATE_KIND = "evolution_deploy"


def _create_deploy_gate(exp) -> Dict[str, Any]:
    """高风险 deploy 待办：workflow_approvals 单一审批权威建卡。

    卡面明示 selfupgrade/发布门：owner 批准后才真应用，绝不绕
    发布门直改生产代码；真代码应用仍走 selfupgrade runner 的
    候选包门禁（gates），本卡是其前置 owner 待办单。同实验已有
    pending 卡幂等返回，不重复建单。
    """
    from ..workflow.store import get_workflow_store
    from .ai_management import default_account_id

    store = get_workflow_store()
    for card in store.list_approvals(status="pending", limit=200):
        if type(card) is dict and card.get("kind") == DEPLOY_GATE_KIND \
                and type(card.get("ref_id")) is str \
                and card.get("ref_id") == exp.id:
            return card
    owner = default_account_id()
    return store.create_approval(
        run_id="", step_id="", node_id="", def_id="evolution-deploy-gate",
        title=f"进化高风险发布门待批：{exp.description}",
        operation="evolution_deploy_gate",
        reason=(
            f"实验 {exp.id} 类别 {exp.category}（高风险/核心类），"
            f"基准 {exp.baseline_metric} -> 观测 {exp.observed_metric}，"
            f"提案：{exp.proposed_change}。批准后才真应用并落进化账本"
            "（可回滚）；真代码变更仍走 selfupgrade 发布门禁，"
            "不绕门直改生产代码。"),
        approvers=[owner], submitted_by=exp.proposer or "evolution",
        owner_account_id=owner, timeout_seconds=0,
        kind=DEPLOY_GATE_KIND, proposer=exp.proposer or "evolution",
        impact="批准后实验应用（APPLIED），账本留痕可回滚",
        consequence="拒绝/未批准不应用，生产状态不变",
        targets=[exp.id], action_text=f"批准进化发布 {exp.id}",
        source="evolution_deploy", ref_id=exp.id)


def apply_deploy_gate_decision(exp_id: str, *, decision: str,
                               decided_by: str = "",
                               approval_id: str = "",
                               comment: str = "") -> Dict[str, Any]:
    """决定漏斗回落（workflow/engine.py kind=evolution_deploy）。"""
    return get_engine().apply_deploy_gate_decision(
        exp_id, decision=decision, decided_by=decided_by,
        approval_id=approval_id, comment=comment)


def get_engine() -> EvolutionEngine:
    global _engine
    if _engine is None:
        path = workspace_store_path(
            "evolution-experiments.json", env_var="JARVIS_EVOLUTION_STORE")
        _engine = EvolutionEngine(
            store_path=str(path), deploy_gate_creator=_create_deploy_gate)
    return _engine


class ProposeBody(BaseModel):
    # Strict shapes: pydantic coercion must not turn True/"1.5"/inf
    # into a metric or 1/"true" into owner approval (evolution-check).
    description: StrictStr
    baseline_metric: float
    proposed_change: StrictStr
    category: StrictStr = "skill"
    proposer: Optional[StrictStr] = None

    @field_validator("baseline_metric", mode="before")
    @classmethod
    def _baseline(cls, value):
        return xv.metric_body(value, "baseline_metric")


class BenchmarkBody(BaseModel):
    observed_metric: float

    @field_validator("observed_metric", mode="before")
    @classmethod
    def _observed(cls, value):
        return xv.metric_body(value, "observed_metric")


class ApproveBody(BaseModel):
    approver: StrictStr
    owner_approved: StrictBool = False


class RehearseBody(BaseModel):
    command: list
    cwd: StrictStr
    timeout_seconds: float = 120.0

    @field_validator("command", mode="before")
    @classmethod
    def _command(cls, value):
        return xv.command_argv(value)

    @field_validator("timeout_seconds", mode="before")
    @classmethod
    def _timeout(cls, value):
        return xv.timeout_body(value)


def _get_or_404(exp_id: str):
    try:
        return get_engine().get(exp_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="experiment not found")


@router.get("/experiments")
def list_experiments() -> Dict[str, Any]:
    rows = get_engine().list_experiments()
    return {"experiments": rows, "total": len(rows),
            "applied": sum(1 for r in rows if r["status"] == "APPLIED"),
            "rehearsed": sum(1 for r in rows if r["rehearsed"] is True),
            "replay_ok": sum(1 for r in rows if r["replay_ok"] is True),
            "pending": sum(1 for r in rows
                           if r["status"] in ("PROPOSED", "RUNNING", "APPROVED"))}


@router.post("/experiments")
def propose(body: ProposeBody) -> Dict[str, Any]:
    try:
        exp_id = get_engine().propose(
            body.description, body.baseline_metric, body.proposed_change,
            category=body.category, proposer=body.proposer)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    exp = get_engine().get(exp_id)
    return {"id": exp_id, "status": xv.status_text(exp.status, ExperimentStatus),
            "category": ev.category_text(exp.category),
            "tier": exp.tier.value}


@router.post("/experiments/{exp_id}/benchmark")
def benchmark(exp_id: str, body: BenchmarkBody) -> Dict[str, Any]:
    _get_or_404(exp_id)
    try:
        return get_engine().benchmark(exp_id, body.observed_metric)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/experiments/{exp_id}/approve")
def approve(exp_id: str, body: ApproveBody) -> Dict[str, Any]:
    exp = _get_or_404(exp_id)
    ok = get_engine().approve(exp_id, body.approver,
                              owner_approved=body.owner_approved)
    return {"id": exp_id, "approved": ok, "status": xv.status_text(exp.status, ExperimentStatus),
            "tier": exp.tier.value}


@router.post("/experiments/{exp_id}/deploy")
def deploy(exp_id: str) -> Dict[str, Any]:
    exp = _get_or_404(exp_id)
    ok = get_engine().deploy(exp_id)
    if not ok:
        # 黄金回归阻断要把原因说清楚（409），不埋成笼统 deployed=false。
        history = get_engine().history(exp_id)
        last = history[-1] if history else {}
        if last.get("reason") == "golden_regression_blocked":
            golden = last.get("golden_gate") or {}
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "golden_regression_blocked",
                    "message": "黄金任务回归阻断 evolution deploy："
                               + str(golden.get("reason") or "分数回落/无最近通过运行"),
                    "golden_gate": golden,
                },
            )
    return {"id": exp_id, "deployed": ok, "status": xv.status_text(exp.status, ExperimentStatus),
            "deploy_gate_approval_id": ev.identity_or_none(
                exp.deploy_gate_approval_id),
            "deploy_gate_status": ev.gate_status(exp.deploy_gate_status)}


@router.post("/experiments/{exp_id}/rollback")
def rollback(exp_id: str) -> Dict[str, Any]:
    exp = _get_or_404(exp_id)
    ok = get_engine().rollback(exp_id)
    return {"id": exp_id, "rolled_back": ok, "status": xv.status_text(exp.status, ExperimentStatus)}


@router.post("/experiments/{exp_id}/rehearse")
def rehearse(exp_id: str, body: RehearseBody) -> Dict[str, Any]:
    _get_or_404(exp_id)
    try:
        return get_engine().rehearse(
            exp_id, body.command, body.cwd,
            timeout_seconds=body.timeout_seconds)
    except Exception as exc:  # SandboxError 等如实 409
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/experiments/{exp_id}/replay")
def replay(exp_id: str) -> Dict[str, Any]:
    _get_or_404(exp_id)
    return get_engine().replay(exp_id)


@router.get("/experiments/{exp_id}/history")
def history(exp_id: str) -> Dict[str, Any]:
    _get_or_404(exp_id)
    return {"id": exp_id, "history": get_engine().history(exp_id)}
