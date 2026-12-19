"""成本计量代码侧（E22）：mock 计量 + 节省对比 + 额度上限熔断判定。

口径（计划 E22 / V10）：
- 真 Keys 未齐（Claude/GPT/Gemini 待 Hughes 输入；DeepSeek 已接入，
  本模块不读、不打印任何 Key）：计量先行用 mock provider，**必须标
  mock**，且默认关——只有 ``JARVIS_MOCK_METERING=1`` 才允许写入，
  模型名带 ``mock:`` 前缀，绝不冒充真跑、绝不混进真实用量口径。
- 费用未知显未知价：价格表没有的模型 cost/savings 一律 ``None`` +
  ``pricing_status="unknown_price"``，绝不报 0、不编数字。
- 额度上限熔断判定与聊天热路径同一口径（``a2a.bot_cap_status``）；
  未定价用量不参与熔断（BUDGET_GUARD_NOTE），判定结果如实带 note。
- 不改 provider 基座 / chat_stream（P2(b) 边界，本轮不实施）。
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional
from uuid import uuid4

MOCK_ENV = "JARVIS_MOCK_METERING"
MOCK_MODEL_PREFIX = "mock:"


def mock_metering_enabled() -> bool:
    return os.environ.get(MOCK_ENV, "").strip() == "1"


def record_mock_usage(
    *,
    bot_id: str,
    tokens_in: int,
    tokens_out: int,
    model: str = "mock-provider",
) -> Dict[str, Any]:
    """记一条 mock 用量（默认关；开启才写账本，模型名强制 mock: 前缀）。"""
    if not mock_metering_enabled():
        raise PermissionError(
            "mock 计量未开启（JARVIS_MOCK_METERING=1 才允许写入 mock 用量）"
        )
    if tokens_in < 0 or tokens_out < 0:
        raise ValueError("token 数不能为负")
    from src.gateway.account_usage import _default_space_resolver, record_usage

    mock_model = model if model.startswith(MOCK_MODEL_PREFIX) else MOCK_MODEL_PREFIX + model
    ok = record_usage(
        actor=str(bot_id),
        key_owner=str(bot_id),
        model=mock_model,
        tokens_in=int(tokens_in),
        tokens_out=int(tokens_out),
        session_id=f"workbench-{bot_id}",
        correlation_id=f"mock-metering:{uuid4()}",
        estimated=True,
        space_id=_default_space_resolver(str(bot_id)),
    )
    return {
        "mock": True,
        "recorded": bool(ok),
        "bot_id": str(bot_id),
        "model": mock_model,
        "tokens_in": int(tokens_in),
        "tokens_out": int(tokens_out),
        "note": "mock 计量（非真实模型调用）；费用未知价，不计入真实花费",
    }


def _estimate(model: str, tokens_in: int, tokens_out: int, price_table: Optional[Dict[str, float]]):
    from src.ai.economy import BillingEngine
    from src.gateway.account_usage import _price_table

    table = price_table if price_table is not None else _price_table([model])
    return BillingEngine(table).estimate_cost(model, tokens_in, tokens_out)


def savings_estimate(
    *,
    tokens_in: int,
    tokens_out: int,
    actual_model: str,
    baseline_model: str,
    price_table: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """节省对比（与 E2 成本对比 310 对齐）：实际模型 vs 基线模型同量试算。

    任一模型价格未知 → savings 为 None + 未知价，绝不报 0。
    """
    actual = _estimate(actual_model, tokens_in, tokens_out, price_table)
    baseline = _estimate(baseline_model, tokens_in, tokens_out, price_table)
    unknown = [m for m, c in ((actual_model, actual), (baseline_model, baseline)) if c is None]
    if unknown:
        return {
            "mock": actual_model.startswith(MOCK_MODEL_PREFIX)
            or baseline_model.startswith(MOCK_MODEL_PREFIX),
            "actual_model": actual_model,
            "baseline_model": baseline_model,
            "actual_cost": None if actual is None else round(float(actual), 6),
            "baseline_cost": None if baseline is None else round(float(baseline), 6),
            "savings": None,
            "pricing_status": "unknown_price",
            "unknown_models": unknown,
            "message": "未知价：价格表没有该模型，节省无法计算（不报 0）",
        }
    return {
        "mock": actual_model.startswith(MOCK_MODEL_PREFIX)
        or baseline_model.startswith(MOCK_MODEL_PREFIX),
        "actual_model": actual_model,
        "baseline_model": baseline_model,
        "actual_cost": round(float(actual), 6),
        "baseline_cost": round(float(baseline), 6),
        "savings": round(float(baseline) - float(actual), 6),
        "pricing_status": "priced",
        "unknown_models": [],
        "message": "",
    }


def cap_fuse_check(bot_id: str) -> Dict[str, Any]:
    """额度上限熔断判定（与聊天热路径 bot_cap_status 同一口径）。"""
    from src.gateway.a2a import bot_cap_status

    status = bot_cap_status(bot_id)
    return {
        "bot_id": str(bot_id),
        "capped": bool(status.get("capped")),
        "warning": bool(status.get("warning")),
        "cap_usd": status.get("cap_usd"),
        "cost": status.get("cost"),
        "cost_complete": status.get("cost_complete"),
        "unknown_models": status.get("unknown_models") or [],
        "usage_ratio": status.get("usage_ratio"),
        "note": (
            "未定价模型只统计用量、不参与预算拦截（费用未知，既不按 0 元放行，"
            "也不因缺价拒绝）"
            if not status.get("cost_complete")
            else ""
        ),
    }
