"""STATE_CHANGE 审计写入唯一权威（backend-five15）。

gateway channels/mcp/plans 与 ai.team_service 此前逐字复制同一
判定：L1 STATE_CHANGE、空 principal 回落 ``system``、action 并入
details、审计写失败 fail-open 只记 warning（各面 warning 标签
不同，由工厂参数保留）。tasks handlers/system_jobs 的 _audit 属
taskiq 核销面、routines 审计标签绑定例程面，均不并入。
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict


def make_state_auditor(
    logger: logging.Logger, label: str
) -> Callable[..., None]:
    """造一个绑定 warning 标签的 STATE_CHANGE 审计函数。"""

    def _audit(action: str, *, principal_id: str, outcome: str,
               details: Dict[str, Any], correlation_id: str) -> None:
        try:
            from src.kernels.audit import AuditEventType, AuditScope, log_event

            log_event(
                AuditEventType.STATE_CHANGE,
                principal_id or "system",
                AuditScope.L1,
                outcome,
                {"action": action, **details},
                correlation_id=correlation_id,
            )
        except Exception:  # noqa: BLE001 - 审计写不进去不能拖垮业务
            logger.warning("%s audit failed: %s", label, action)

    return _audit
