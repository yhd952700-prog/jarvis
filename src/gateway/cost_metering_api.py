"""成本计量端点（E22）：mock 计量状态/写入、节省对比、额度熔断判定。

Key 状态如实呈现：DeepSeek 已接入（不展示 Key）；Claude/GPT/Gemini
待 Hughes 输入。mock 默认关，开启后写入的用量模型名带 mock: 前缀。
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.cost import metering

from .account_context import AccountContext, require_account_principal
from .space_guard import agent_space_member_ok

router = APIRouter(prefix="/v1/cost/metering", tags=["cost-metering"])


class MockUsageIn(BaseModel):
    bot_id: str = Field(..., min_length=1, max_length=128)
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    model: str = Field(default="mock-provider", max_length=128)


class SavingsIn(BaseModel):
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    actual_model: str = Field(..., min_length=1, max_length=128)
    baseline_model: str = Field(..., min_length=1, max_length=128)


@router.get("/status")
def metering_status() -> Dict[str, Any]:
    return {
        "mock_metering_enabled": metering.mock_metering_enabled(),
        "providers": {
            "deepseek": "connected（Key 已接入，不展示）",
            "claude": "待 Hughes 输入 Key",
            "gpt": "待 Hughes 输入 Key",
            "gemini": "待 Hughes 输入 Key",
        },
        "note": "费用未知显未知价；mock 用量标 mock，不冒充真跑",
    }


@router.post("/mock-usage", status_code=201)
def post_mock_usage(payload: MockUsageIn,
                    context: AccountContext = Depends(
                        require_account_principal)) -> Dict[str, Any]:
    # Space 成员门（backend-five23，space_guard 单权威，与 cap 读面
    # 同口径）：猜 bot_id 给他 Space 员工写 mock 用量中性 404、
    # 零副作用；legacy/root 口径不变。
    if not agent_space_member_ok(context.principal, payload.bot_id,
                                 is_root=context.is_root):
        raise HTTPException(404, detail={
            "code": "company_or_space_not_found",
            "message": "找不到该员工/Space"})
    try:
        return metering.record_mock_usage(
            bot_id=payload.bot_id,
            tokens_in=payload.tokens_in,
            tokens_out=payload.tokens_out,
            model=payload.model,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/savings")
def post_savings(payload: SavingsIn) -> Dict[str, Any]:
    return metering.savings_estimate(
        tokens_in=payload.tokens_in,
        tokens_out=payload.tokens_out,
        actual_model=payload.actual_model,
        baseline_model=payload.baseline_model,
    )


@router.get("/cap/{bot_id}")
def get_cap(bot_id: str,
            context: AccountContext = Depends(
                require_account_principal)) -> Dict[str, Any]:
    # Space 成员门（backend-five20，space_guard 单权威）：猜 bot_id
    # 读他 Space 员工额度熔断面中性 404；legacy/root 口径不变。
    if not agent_space_member_ok(context.principal, bot_id,
                                 is_root=context.is_root):
        raise HTTPException(404, detail={
            "code": "company_or_space_not_found",
            "message": "找不到该员工/Space"})
    return metering.cap_fuse_check(bot_id)
