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
from pydantic import BaseModel

from ..ai.evolution import EvolutionEngine
from ..common.data_paths import workspace_store_path
from .policy import require_admin_principal

router = APIRouter(prefix="/v1/evolution", tags=["evolution"],
                   dependencies=[Depends(require_admin_principal)])

_engine: Optional[EvolutionEngine] = None


def get_engine() -> EvolutionEngine:
    global _engine
    if _engine is None:
        path = workspace_store_path(
            "evolution-experiments.json", env_var="JARVIS_EVOLUTION_STORE")
        _engine = EvolutionEngine(store_path=str(path))
    return _engine


class ProposeBody(BaseModel):
    description: str
    baseline_metric: float
    proposed_change: str
    category: str = "skill"
    proposer: Optional[str] = None


class BenchmarkBody(BaseModel):
    observed_metric: float


class ApproveBody(BaseModel):
    approver: str
    owner_approved: bool = False


class RehearseBody(BaseModel):
    command: list
    cwd: str
    timeout_seconds: float = 120.0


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
            "rehearsed": sum(1 for r in rows if r["rehearsed"]),
            "replay_ok": sum(1 for r in rows if r["replay_ok"]),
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
    return {"id": exp_id, "status": exp.status.value,
            "category": exp.category, "tier": exp.tier.value}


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
    return {"id": exp_id, "approved": ok, "status": exp.status.value,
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
    return {"id": exp_id, "deployed": ok, "status": exp.status.value}


@router.post("/experiments/{exp_id}/rollback")
def rollback(exp_id: str) -> Dict[str, Any]:
    exp = _get_or_404(exp_id)
    ok = get_engine().rollback(exp_id)
    return {"id": exp_id, "rolled_back": ok, "status": exp.status.value}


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
