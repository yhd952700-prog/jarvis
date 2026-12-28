"""情景推演 + 决策孪生 HTTP 面（V3-V10 下一档 D，Hughes 2026-12-19）。

唯一权威：推演 ``src.common.scenario_sim``（numpy 蒙特卡洛）、
决策风格/关系图 ``src.ai.decision_twin``（落 kernels/memory
同一账本）；本模块只适配 HTTP。Admin 门：推演与个人孪生都是
owner 面。推演只给对比风险不自动下单；孪生写入须 consent。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import (
    BaseModel, ConfigDict, Field, StrictBool, StrictInt,
    field_validator,
)

from ..ai import decision_twin
from ..common.causal_value import MAX_SEED, scenario_name_or_none
from ..common.scenario_sim import (
    ScenarioError, ScenarioOption, result_to_dict, simulate_scenarios,
)
from ..common.scenario_value import (
    space_id_or_none, twin_id_or_none, twin_text_or_none,
)
from .policy import require_admin_principal

router = APIRouter(prefix="/v1/simulation", tags=["simulation"],
                   dependencies=[Depends(require_admin_principal)])


def _twin_contract_error() -> type:
    # twin-check-c: contract/refusal errors are not
    # SidecarUnavailableError, so the global handler missed
    # them and twin routes crashed 500 with raw text.
    from ..dual_engine.decision_twin import DecisionTwinContractError
    return DecisionTwinContractError


def _twin_unavailable() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail="决策孪生判定服务暂时不可用，本次操作没有完成")


class OptionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=128)
    unit_cost: float = Field(allow_inf_nan=False)
    quantity: float = Field(default=1.0, allow_inf_nan=False)
    fixed_cost: float = Field(default=0.0, allow_inf_nan=False)
    lead_days: float = Field(default=0.0, allow_inf_nan=False)
    lead_std_days: float = Field(default=0.0, allow_inf_nan=False)
    defect_rate: float = Field(default=0.0, allow_inf_nan=False)
    volatility: float = Field(default=0.0, allow_inf_nan=False)

    @field_validator("name", mode="before")
    @classmethod
    def _name_shape(cls, value):
        clean = scenario_name_or_none(value) \
            if type(value) is str else None
        if clean is None:
            raise ValueError("方案名须为单行文字")
        return clean

    @field_validator(
        "unit_cost", "quantity", "fixed_cost", "lead_days",
        "lead_std_days", "defect_rate", "volatility", mode="before")
    @classmethod
    def _number_shape(cls, value):
        if type(value) not in (int, float):
            raise ValueError("数值须为真数值")
        return value


class SimulateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # simulation-check-c: empty options read as a
    # successful simulation with no cheapest option.
    options: List[OptionBody] = Field(
        min_length=1, max_length=64)
    trials: StrictInt = 10_000
    seed: StrictInt = 42
    deadline_days: Optional[float] = Field(
        default=None, allow_inf_nan=False)

    @field_validator("trials")
    @classmethod
    def _trials_bound(cls, value):
        if value < 1 or value > 200_000:
            raise ValueError("抽样次数须 1..200000 整数")
        return value

    @field_validator("seed")
    @classmethod
    def _seed_bound(cls, value):
        if value < 0 or value > MAX_SEED:
            raise ValueError("seed 须非负整数且不超 2^63-1")
        return value

    @field_validator("deadline_days", mode="before")
    @classmethod
    def _deadline_shape(cls, value):
        if value is not None and (type(value) not in (int, float)
                                  or value < 0):
            raise ValueError("交期期限须为非负真数值")
        return value


class TwinEntryBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str = Field(max_length=64)
    text: str = Field(max_length=500)
    consent: StrictBool = False
    space_id: Optional[str] = Field(default=None, max_length=128)

    @field_validator("kind", mode="before")
    @classmethod
    def _kind_shape(cls, value):
        if type(value) is not str:
            raise ValueError("条目类须为文字")
        return value

    @field_validator("text", mode="before")
    @classmethod
    def _text_shape(cls, value):
        clean = twin_text_or_none(value)
        if clean is None:
            raise ValueError("条目内容须为 500 字内文字")
        return clean

    @field_validator("space_id", mode="before")
    @classmethod
    def _space_shape(cls, value):
        ok, clean = space_id_or_none(value)
        if not ok:
            raise ValueError("space_id 形状非法")
        return clean


@router.post("/scenarios")
def simulate(body: SimulateBody) -> Dict[str, Any]:
    try:
        results = simulate_scenarios(
            [ScenarioOption(**o.model_dump()) for o in body.options],
            trials=body.trials, seed=body.seed,
            deadline_days=body.deadline_days)
    except ScenarioError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    rows = [result_to_dict(r) for r in results]
    ranked = sorted(rows, key=lambda r: r["cost_p50"])
    return {"results": rows,
            "cheapest_median": ranked[0]["name"] if ranked else None,
            "trials": body.trials, "seed": body.seed}


@router.get("/twin")
def twin(space_id: Optional[str] = Query(default=None, max_length=128)
         ) -> Dict[str, Any]:
    try:
        return decision_twin.snapshot(space_id=space_id)
    except decision_twin.DecisionTwinError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except _twin_contract_error():
        raise _twin_unavailable()


@router.post("/twin/entries")
def twin_add(body: TwinEntryBody) -> Dict[str, Any]:
    try:
        row = decision_twin.add_entry(
            body.kind, body.text, consent=body.consent,
            space_id=body.space_id)
    except decision_twin.DecisionTwinError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except _twin_contract_error():
        raise _twin_unavailable()
    # Write already succeeded: a summary read failure must not
    # report failure (client retry would duplicate the entry).
    try:
        summary = decision_twin.summary(space_id=body.space_id)
    except (decision_twin.DecisionTwinError, _twin_contract_error()):
        summary = None
    return {"entry": row, "summary": summary}


@router.delete("/twin/entries/{entry_id}")
def twin_delete(entry_id: str,
                space_id: Optional[str] = Query(
                    default=None, max_length=128)
                ) -> Dict[str, Any]:
    clean_id = twin_id_or_none(entry_id)
    if clean_id is None:
        raise HTTPException(status_code=422,
                            detail="entry_id 形状非法")
    try:
        removed = decision_twin.delete_entry(
            clean_id, space_id=space_id)
        if not removed:
            raise HTTPException(
                status_code=404, detail="entry not found")
        removed_id = clean_id
    except decision_twin.DecisionTwinError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except _twin_contract_error():
        raise _twin_unavailable()
    try:
        summary = decision_twin.summary(space_id=space_id)
    except (decision_twin.DecisionTwinError, _twin_contract_error()):
        summary = None
    return {"deleted": removed_id, "summary": summary}
