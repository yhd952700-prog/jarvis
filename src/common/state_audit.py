"""STATE_CHANGE best-effort 审计唯一权威（backend-five17 分片 B）。

此前 bot_patrol / correction_rules / probation / mcp approval_flow
各写一份：get_audit_store().log_event(STATE_CHANGE, L1, details=
{"action": action, **details})，失败只记日志不阻断。principal
回落值与日志标签由调用方绑定（绑模块语义），判定只此一处。
kernels.audit 懒导入避 common->kernels 循环与冷导入。
"""
from __future__ import annotations

from typing import Any, Dict


def state_change_audit(action: str, principal: str, outcome: str,
                       details: Dict[str, Any], *,
                       fallback_principal: str, log_label: str,
                       logger: Any) -> None:
    try:
        from src.common.audit_value import token_or_none, trail_details_or_none
        from src.kernels.audit import AuditEventType, AuditScope, get_audit_store

        # Details can never forge the action or carry plain
        # credentials; garbage shapes write nothing (trail-check).
        clean_action = token_or_none(action)
        clean_outcome = token_or_none(outcome)
        clean_principal = token_or_none(principal) or token_or_none(
            fallback_principal)
        clean_details = trail_details_or_none(details, reserved=("action",))
        if (clean_action is None or clean_outcome is None
                or clean_principal is None or clean_details is None):
            raise ValueError("garbage audit shape")
        get_audit_store().log_event(
            event_type=AuditEventType.STATE_CHANGE,
            principal_id=clean_principal,
            scope=AuditScope.L1,
            outcome=clean_outcome,
            details={"action": clean_action, **clean_details},
        )
    except Exception:  # noqa: BLE001 - 审计不可用不阻断机制本身
        logger.warning("%s: %s", log_label, action, exc_info=True)


__all__ = ["emit_avatar_event_safe", "state_change_audit"]


def emit_avatar_event_safe(agent_id: str, event_type: str,
                           payload: Dict[str, Any] | None = None, *,
                           session_id: str | None = None,
                           **extra: Any) -> None:
    """吉祥物状态事件 best-effort 发出唯一权威（backend-five19）。

    ai.team_service / permission_center / ai.jarvis 此前各写一份
    懒导入 + try/except 吞错。状态表演失败绝不拖垮业务；懒导入避
    common -> avatar_state_adapters 冷导入与循环。
    """
    try:
        from src.avatar_state_adapters import emit_runtime_event

        emit_runtime_event(agent_id, event_type, session_id=session_id,
                           payload={**(payload or {}), **extra})
    except Exception:  # noqa: BLE001 - 状态面不拖垮业务
        pass
