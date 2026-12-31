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

from src.common import audit_value as _av


def make_state_auditor(
    logger: logging.Logger, label: str
) -> Callable[..., None]:
    """造一个绑定 warning 标签的 STATE_CHANGE 审计函数。"""

    def _audit(action: str, *, principal_id: str, outcome: str,
               details: Dict[str, Any], correlation_id: str) -> None:
        # 保留字段 action 绝不被 details 伪造；垃圾形状不进链、
        # 也不把容器 repr（含敏感字段）写进 warning 日志。
        clean_action = _av.token_or_none(action, 256)
        clean_outcome = _av.token_or_none(outcome, 64)
        clean_principal = (_av.audit_principal_or_none(principal_id, 256)
                           if principal_id else "system")
        cid_ok, clean_cid = _av.optional_token_or_none(correlation_id, 256)
        clean_details = _av.details_copy_or_none(details)
        if (clean_action is None or clean_outcome is None
                or clean_principal is None or not cid_ok
                or clean_details is None):
            logger.warning("%s audit failed: invalid shape", label)
            return
        try:
            from src.kernels.audit import AuditEventType, AuditScope, log_event

            log_event(
                AuditEventType.STATE_CHANGE,
                clean_principal,
                AuditScope.L1,
                clean_outcome,
                {**clean_details, "action": clean_action},
                correlation_id=clean_cid,
            )
        except Exception:  # noqa: BLE001 - 审计写不进去不能拖垮业务
            logger.warning("%s audit failed: %s", label, clean_action)

    return _audit
