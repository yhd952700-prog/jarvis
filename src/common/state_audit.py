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
        from src.kernels.audit import AuditEventType, AuditScope, get_audit_store

        get_audit_store().log_event(
            event_type=AuditEventType.STATE_CHANGE,
            principal_id=principal or fallback_principal,
            scope=AuditScope.L1,
            outcome=outcome,
            details={"action": action, **details},
        )
    except Exception:  # noqa: BLE001 - 审计不可用不阻断机制本身
        logger.warning("%s: %s", log_label, action, exc_info=True)


__all__ = ["state_change_audit"]
