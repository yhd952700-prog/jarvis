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
    """只读审计报表。service 缺读面/垃圾形状时 fail-closed 抛 ValueError。

    Trail-check: a bare-string agent_ids used to split into single
    letters, garbage now/stale/limit silently widened or crashed,
    "false" paused/expired read true, and a garbage expires_at
    suppressed the all_open finding.
    """
    from src.common.audit_value import flag_true, token_or_none

    for method in ("list_agent_permissions", "list_audit"):
        if not callable(getattr(service, method, None)):
            raise ValueError(f"permission audit needs service.{method}")
    if isinstance(stale_days, bool) or not isinstance(stale_days, int) \
            or not 0 <= stale_days <= 36500:
        raise ValueError("garbage stale_days")
    if isinstance(audit_limit, bool) or not isinstance(audit_limit, int):
        raise ValueError("garbage audit_limit")
    if now is None:
        now_dt = datetime.now(timezone.utc)
    else:
        parsed_now = _parse_ts(now)
        if parsed_now is None:
            raise ValueError("garbage now")
        now_dt = parsed_now
    clean_ids = None
    if agent_ids is not None:
        if isinstance(agent_ids, (str, bytes)) or not isinstance(
                agent_ids, Iterable):
            raise ValueError("garbage agent_ids")
        clean_ids = []
        for item in agent_ids:
            clean = token_or_none(item)
            if clean is None:
                raise ValueError("garbage agent_ids")
            clean_ids.append(clean)
            if len(clean_ids) > 10000:
                raise ValueError("too many agent_ids")
    agents = service.list_agent_permissions(clean_ids)
    audit = service.list_audit(None, max(1, min(audit_limit, 500)))
    if not isinstance(agents, (list, tuple)) \
            or not isinstance(audit, (list, tuple)):
        raise ValueError("permission audit service returned garbage")
    if len(agents) > 100000 or len(audit) > 100000:
        raise ValueError("permission audit service returned too much")

    findings: List[Dict[str, Any]] = []
    agent_views: List[Dict[str, Any]] = []
    for row in agents:
        if not isinstance(row, dict):
            raise ValueError("garbage agent row")
        agent_id = token_or_none(row.get("agent_id"))
        grants = row.get("grants")
        if grants is None:
            grants = {}
        if agent_id is None or not isinstance(grants, dict) \
                or len(grants) > 1000:
            raise ValueError("garbage agent row")
        risky = []
        granted_total = 0
        for cat, acts in grants.items():
            if token_or_none(cat) is None or not isinstance(acts, dict) \
                    or len(acts) > 1000:
                raise ValueError("garbage grants row")
            for act, state in acts.items():
                if token_or_none(act) is None \
                        or token_or_none(state) is None:
                    raise ValueError("garbage grants row")
                if state == "granted":
                    granted_total += 1
                    if act in RISKY_ACTIONS:
                        risky.append(f"{cat}.{act}")
        risky.sort()
        mode_raw = row.get("mode")
        mode = token_or_none(mode_raw).lower() \
            if isinstance(mode_raw, str) and token_or_none(mode_raw) else ""
        expires_dt = _parse_ts(row.get("expires_at"))
        expires_at = expires_dt.isoformat() if expires_dt else None
        expired = flag_true(row.get("expired")) or (
            expires_dt is not None and expires_dt <= now_dt)
        paused = flag_true(row.get("paused"))
        if mode == "all_open" and expires_dt is None:
            findings.append({"agent_id": agent_id,
                             "kind": "all_open_no_expiry",
                             "severity": "high",
                             "detail": "全部开放且无到期日，建议设期限或降档"})
        if risky:
            findings.append({"agent_id": agent_id, "kind": "risky_grant",
                             "severity": "medium",
                             "detail": "高风险授权: " + ", ".join(risky)})
        if expired:
            findings.append({"agent_id": agent_id,
                             "kind": "expired_binding",
                             "severity": "medium",
                             "detail": f"绑定已过期（{expires_at}），应回收或续期"})
        if paused and granted_total:
            findings.append({"agent_id": agent_id,
                             "kind": "paused_with_grants",
                             "severity": "low",
                             "detail": "已暂停但仍保留授权，恢复即生效"})
        granted_dt = _parse_ts(row.get("granted_at"))
        if (risky and granted_dt is not None and granted_dt <= now_dt
                and (now_dt - granted_dt).days > stale_days):
            findings.append({"agent_id": agent_id,
                             "kind": "stale_risky_grant",
                             "severity": "medium",
                             "detail": f"高风险授权已 {(now_dt - granted_dt).days} 天未复核"})
        agent_views.append({
            "agent_id": agent_id, "mode": mode,
            "paused": paused,
            "expires_at": expires_at, "expired": expired,
            "granted_total": granted_total, "risky_grants": risky,
        })

    audit_kinds: Dict[str, int] = {}
    for event in audit:
        if not isinstance(event, dict):
            raise ValueError("garbage audit event row")
        kind = token_or_none(event.get("kind")) or "unknown"
        audit_kinds[kind] = audit_kinds.get(kind, 0) + 1
        if len(audit_kinds) > 1000:
            raise ValueError("too many audit kinds")

    return {
        "read_only": True,
        "generated_at": now_dt.isoformat(),
        "summary": {
            "agents": len(agent_views),
            "findings": len(findings),
            "high": sum(1 for f in findings if f["severity"] == "high"),
            "audit_events": len(audit),
            "audit_kinds": audit_kinds,
        },
        "agents": agent_views,
        "findings": findings,
    }
