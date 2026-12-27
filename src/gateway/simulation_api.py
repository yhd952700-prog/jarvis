"""情景推演 + 决策孪生 HTTP 面（V3-V10 下一档 D，Hughes 2026-12-19）。

唯一权威：推演 ``src.common.scenario_sim``（numpy 蒙特卡洛）、
决策风格/关系图 ``src.ai.decision_twin``（落 kernels/memory
同一账本）；本模块只适配 HTTP。Admin 门：推演与个人孪生都是
owner 面。推演只给对比风险不自动下单；孪生写入须 consent。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..ai import decision_twin
from ..common.scenario_sim import (
    ScenarioError, ScenarioOption, result_to_dict, simulate_scenarios,
)
from .policy import require_admin_principal

router = APIRouter(prefix="/v1/simulation", tags=["simulation"],
                   dependencies=[Depends(require_admin_principal)])


class OptionBody(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    unit_cost: float
    quantity: float = 1.0
    fixed_cost: float = 0.0
    lead_days: float = 0.0
    lead_std_days: float = 0.0
    defect_rate: float = 0.0
    volatility: float = 0.0


class SimulateBody(BaseModel):
    options: List[OptionBody] = Field(max_length=64)
    trials: int = 10_000
    seed: int = 42
    deadline_days: Optional[float] = None


class TwinEntryBody(BaseModel):
    kind: str
    text: str
    consent: bool = False
    space_id: Optional[str] = None


@router.post("/scenarios")
def simulate(body: SimulateBody) -> Dict[str, Any]:
    try:
        results = simulate_scenarios(
            [ScenarioOption(**o.model_dump()) for o in body.options],
            trials=body.trials, seed=body.seed,
            deadline_days=body.deadline_days)
    except ScenarioError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    ranked = sorted(results, key=lambda r: r.cost_p50)
    return {"results": [result_to_dict(r) for r in results],
            "cheapest_median": ranked[0].name if ranked else None,
            "trials": body.trials, "seed": body.seed}


@router.get("/twin")
def twin(space_id: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    return {"summary": decision_twin.summary(space_id=space_id),
            "entries": decision_twin.list_entries(space_id=space_id)}


@router.post("/twin/entries")
def twin_add(body: TwinEntryBody) -> Dict[str, Any]:
    try:
        row = decision_twin.add_entry(
            body.kind, body.text, consent=body.consent,
            space_id=body.space_id)
    except decision_twin.DecisionTwinError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"entry": row,
            "summary": decision_twin.summary(space_id=body.space_id)}


@router.delete("/twin/entries/{entry_id}")
def twin_delete(entry_id: str,
                space_id: Optional[str] = Query(default=None)
                ) -> Dict[str, Any]:
    removed = decision_twin.delete_entry(entry_id, space_id=space_id)
    if not removed:
        raise HTTPException(status_code=404, detail="entry not found")
    return {"deleted": entry_id,
            "summary": decision_twin.summary(space_id=space_id)}
