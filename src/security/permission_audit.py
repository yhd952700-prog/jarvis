"""权限审计只读报表（安全组候选，2026-12-23；140cov B37/S10）。

权限中心（src.permission_center）是唯一写面，本模块只读它的
list_agent_permissions / list_audit 两个读面，产出最小权限审计
报表：all_open 无期限、高风险授权、过期绑定、长期未复核授权、
暂停但仍带授权。绝不写权限、绝不撤销、绝不自批——回收动作
仍走权限中心既有流程与 Hughes 审批。

策略引擎（Casbin/OpenFGA/OPA/Cedar，均 Apache-2.0）只登记不引入：
现有模型够用时加引擎即第二权威（S10 定序）。
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional

#: 与 permission_center.service.RISKY_OPERATIONS 同口径（报表侧
#: 独立列出，避免 import 服务层拖入写面依赖；改口径须两处同改）。
RISKY_ACTIONS = {
    "delete", "deploy", "publish", "send_email", "send_message",
    "exec_command", "install_software", "export", "upload",
    "computer_control", "manage_tool_config", "use_authorized_account",
}


def _parse_ts(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def build_permission_audit(service: Any, *,
                           agent_ids: Optional[Iterable[str]] = None,
                           stale_days: int = 90,
                           now: Optional[str] = None,
                           audit_limit: int = 200) -> Dict[str, Any]:
    """只读审计报表。service 缺读面时 fail-closed 抛 ValueError。"""
    for method in ("list_agent_permissions", "list_audit"):
        if not callable(getattr(service, method, None)):
            raise ValueError(f"permission audit needs service.{method}")
    now_dt = _parse_ts(now) or datetime.now(timezone.utc)
    agents = service.list_agent_permissions(
        list(agent_ids) if agent_ids is not None else None)
    audit = service.list_audit(None, max(1, min(int(audit_limit), 500)))

    findings: List[Dict[str, Any]] = []
    agent_views: List[Dict[str, Any]] = []
    for row in agents or []:
        agent_id = str(row.get("agent_id") or "")
        grants = row.get("grants") or {}
        risky = sorted(
            f"{cat}.{act}"
            for cat, acts in grants.items() if isinstance(acts, dict)
            for act, state in acts.items()
            if state == "granted" and act in RISKY_ACTIONS)
        granted_total = sum(
            1 for acts in grants.values() if isinstance(acts, dict)
            for state in acts.values() if state == "granted")
        mode = str(row.get("mode") or "")
        expires_at = row.get("expires_at")
        if mode == "all_open" and not expires_at:
            findings.append({"agent_id": agent_id,
                             "kind": "all_open_no_expiry",
                             "severity": "high",
                             "detail": "全部开放且无到期日，建议设期限或降档"})
        if risky:
            findings.append({"agent_id": agent_id, "kind": "risky_grant",
                             "severity": "medium",
                             "detail": "高风险授权: " + ", ".join(risky)})
        if row.get("expired"):
            findings.append({"agent_id": agent_id,
                             "kind": "expired_binding",
                             "severity": "medium",
                             "detail": f"绑定已过期（{expires_at}），应回收或续期"})
        if row.get("paused") and granted_total:
            findings.append({"agent_id": agent_id,
                             "kind": "paused_with_grants",
                             "severity": "low",
                             "detail": "已暂停但仍保留授权，恢复即生效"})
        granted_dt = _parse_ts(row.get("granted_at"))
        if (risky and granted_dt is not None
                and (now_dt - granted_dt).days > stale_days):
            findings.append({"agent_id": agent_id,
                             "kind": "stale_risky_grant",
                             "severity": "medium",
                             "detail": f"高风险授权已 {(now_dt - granted_dt).days} 天未复核"})
        agent_views.append({
            "agent_id": agent_id, "mode": mode,
            "paused": bool(row.get("paused")),
            "expires_at": expires_at, "expired": bool(row.get("expired")),
            "granted_total": granted_total, "risky_grants": risky,
        })

    audit_kinds: Dict[str, int] = {}
    for event in audit or []:
        kind = str(event.get("kind") or "unknown")
        audit_kinds[kind] = audit_kinds.get(kind, 0) + 1

    return {
        "read_only": True,
        "generated_at": now_dt.isoformat(),
        "summary": {
            "agents": len(agent_views),
            "findings": len(findings),
            "high": sum(1 for f in findings if f["severity"] == "high"),
            "audit_events": len(audit or []),
            "audit_kinds": audit_kinds,
        },
        "agents": agent_views,
        "findings": findings,
    }
