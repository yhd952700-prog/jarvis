"""黄金回归门的 HTTP 映射（换模型/技能面共用，判定唯一走 golden_gate）。"""
from __future__ import annotations

import logging
from typing import Any, Callable, Optional

from fastapi import HTTPException

from ..evaluation.golden_gate import GoldenGateDecision, check_golden_gate

logger = logging.getLogger(__name__)


def enforce_golden_gate(
    context: str,
    status_provider: Optional[Callable[[], Any]] = None,
) -> GoldenGateDecision:
    """blocked/unknown -> 409 拒绝；no_baseline -> 放行并如实登记未验。"""
    decision = check_golden_gate(context, status_provider=status_provider)
    if not decision.allowed:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "golden_regression_blocked",
                "message": f"黄金任务回归阻断{context}：{decision.reason}",
                "golden_gate": decision.to_dict(),
            },
        )
    if decision.state == "no_baseline":
        logger.warning("golden gate no-baseline allow [%s]: %s",
                       context, decision.reason)
    return decision
