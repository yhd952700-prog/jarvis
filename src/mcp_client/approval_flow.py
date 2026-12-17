"""MCP 写类工具正式审批流（S3-4 GATE）。

S3-3 只留了网关 ``confirm=true`` 落点。本模块把写类调用建成正式流：

    写类调用 → 生成待批记录 → 机主批/驳 → 批准后只执行一次 → 全程审计

不建第二套审批状态：

* 待批记录就是审批中心的记录——经既有
  ``src/gateway/decision_approval.create_decision_approval`` 建单
  （``workflow_approvals`` 表，def_id=``jarvis-mcp-write``），机主在
  既有审批中心 / 手机批文面看到的就是同一条，批/驳走既有
  ``WorkflowStore.decide_approval`` 原子决策（与引擎
  ``apply_approval_decision`` 同一落点）。
* 调用载荷（server/tool/arguments）存进该审批 run 的 inputs，
  执行时原样取出，不从标题反推。
* 「只执行一次」：执行认领标记落在同一 run 的 variables 里
  （``mcp_write_claim``），认领后才执行；重复执行请求如实返回
  ``already_executed``，绝不第二次调用外部工具。认领先于执行
  （at-most-once）：执行中崩溃不会自动重跑，须机主重新发起。
* 每一步（建单/决策/认领/执行/拒绝）经 audit kernel 留痕。
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("jarvis.mcp_client.approval_flow")

MCP_WRITE_DEF_ID = "jarvis-mcp-write"
_CLAIM_KEY = "mcp_write_claim"
_CLAIM_LOCK = threading.Lock()

#: executor 签名：(server, tool, arguments) -> 结果文本。
Executor = Callable[[str, str, Dict[str, Any]], str]


def _audit(action: str, principal: str, outcome: str, details: Dict[str, Any]) -> None:
    try:
        from src.kernels.audit import AuditEventType, AuditScope, get_audit_store

        get_audit_store().log_event(
            event_type=AuditEventType.STATE_CHANGE,
            principal_id=principal or "system",
            scope=AuditScope.L1,
            outcome=outcome,
            details={"action": action, **details},
        )
    except Exception:  # noqa: BLE001 - 审计写不进只记日志，不假装留痕
        logger.warning("mcp approval-flow audit failed: %s", action, exc_info=True)


def _store(store: Any = None) -> Any:
    if store is not None:
        return store
    from src.workflow.store import get_workflow_store

    return get_workflow_store()


def request_write_call(
    *,
    server: str,
    tool: str,
    arguments: Optional[Dict[str, Any]] = None,
    submitted_by: str = "",
    owner_account_id: str = "",
    store: Any = None,
    bot_id: str = "",
) -> Dict[str, Any]:
    """为一次写类调用生成待批记录（不执行任何外部调用）。"""
    title = f"MCP 写类调用：{server}.{tool}"
    operation = f"mcp.write:{server}.{tool}"
    reason = (
        f"外部 MCP 工具「{tool}」（server「{server}」）是写类工具，"
        "须机主批准后才执行，且只执行一次。"
    )
    extra_inputs = {
        "mcp_server": server,
        "mcp_tool": tool,
        "mcp_arguments": dict(arguments or {}),
        # 吉祥物归属（调用方已确证员工才传）：审批决定事件据此
        # 解除 awaiting_approval，无 bot_id 不写、不猜。
        **({"bot_id": str(bot_id).strip()}
           if str(bot_id or "").strip() else {}),
    }
    if store is None:
        # 生产路径：走既有 decision_approval 建单函数（全局 workflow 台账）。
        from src.gateway.decision_approval import create_decision_approval

        created = create_decision_approval(
            title=title,
            operation=operation,
            reason=reason,
            submitted_by=submitted_by or owner_account_id,
            owner_account_id=owner_account_id or submitted_by,
            def_id=MCP_WRITE_DEF_ID,
            extra_inputs=extra_inputs,
        )
    else:
        # 注入 store（测试/隔离）：用与 decision_approval 完全相同的
        # store 原语在该台账上建 run+step+待办，不另设审批状态。
        from src.gateway.decision_approval import DECISION_NODE_ID, DECISION_TIMEOUT_SECONDS

        st = _store(store)
        inputs = {"title": title, "operation": operation, "reason": reason, **extra_inputs}
        run = st.create_run(
            {"name": title, "nodes": [{"id": DECISION_NODE_ID, "type": "approval", "name": "等机主拍板"}], "edges": []},
            def_id=MCP_WRITE_DEF_ID, def_version=1, trigger_type="manual",
            trigger_payload={"title": title, "operation": operation},
            inputs=inputs,
            owner_account_id=owner_account_id or submitted_by,
            submitted_by=submitted_by or owner_account_id,
        )
        run_id = str(run["run_id"])
        step = st.begin_step(
            run_id,
            node={"id": DECISION_NODE_ID, "type": "approval", "name": "等机主拍板"},
            seq=1, inputs={"title": title, "operation": operation},
        )
        approval = st.create_approval(
            run_id=run_id, step_id=str(step["step_id"]), node_id=DECISION_NODE_ID,
            def_id=MCP_WRITE_DEF_ID, title=title, operation=operation, reason=reason,
            approvers=[submitted_by or owner_account_id],
            submitted_by=submitted_by or owner_account_id,
            owner_account_id=owner_account_id or submitted_by,
            timeout_seconds=DECISION_TIMEOUT_SECONDS,
        )
        created = {"run_id": run_id, "approval_id": str(approval["approval_id"])}
    _audit(
        "mcp.write_requested", submitted_by or owner_account_id, "pending",
        {"server": server, "tool": tool, "approval_id": created["approval_id"]},
    )
    return {
        "approval_id": created["approval_id"],
        "run_id": created["run_id"],
        "status": "pending",
        "server": server,
        "tool": tool,
        "arguments": dict(arguments or {}),
    }


def write_call_status(approval_id: str, store: Any = None) -> Optional[Dict[str, Any]]:
    """读一条 MCP 写类待批/已决记录；不存在返回 None。"""
    st = _store(store)
    approval = st.get_approval(approval_id)
    if approval is None or str(approval.get("def_id") or "") != MCP_WRITE_DEF_ID:
        return None
    run = st.get_run(str(approval.get("run_id") or "")) or {}
    inputs = run.get("inputs") or {}
    variables = run.get("variables") or {}
    return {
        "approval_id": approval_id,
        "run_id": approval.get("run_id"),
        "status": approval.get("status"),
        "server": inputs.get("mcp_server", ""),
        "tool": inputs.get("mcp_tool", ""),
        "arguments": inputs.get("mcp_arguments") or {},
        "decided_by": approval.get("decided_by", ""),
        "bot_id": str(inputs.get("bot_id") or ""),
        "executed": bool(variables.get(_CLAIM_KEY)),
    }


def decide_write_call(
    approval_id: str,
    *,
    approver: str,
    approved: bool,
    reason: str = "",
    store: Any = None,
) -> Dict[str, Any]:
    """机主批/驳：唯一落点是既有 ``WorkflowStore.decide_approval``。

    未知单/已决单由 store 原子校验如实抛错（404/409 语义在调用方
    映射），本函数不另设状态。
    """
    st = _store(store)
    record = write_call_status(approval_id, store=st)
    if record is None:
        return {"ok": False, "reason": "approval_not_found", "approval_id": approval_id}
    decided = st.decide_approval(
        approval_id,
        decision="approved" if approved else "rejected",
        decided_by=approver,
        comment=reason,
    )
    _audit(
        "mcp.write_decided", approver, "allow" if approved else "deny",
        {"approval_id": approval_id, "server": record["server"], "tool": record["tool"]},
    )
    return {"ok": True, "approval_id": approval_id, "status": decided.get("status")}


def execute_write_call(
    approval_id: str,
    *,
    executor: Executor,
    store: Any = None,
    actor: str = "",
) -> Dict[str, Any]:
    """批准后执行一次：未批/已驳/已执行一律不执行并如实返回原因。"""
    st = _store(store)
    record = write_call_status(approval_id, store=st)
    if record is None:
        return {"executed": False, "reason": "approval_not_found", "approval_id": approval_id}
    if record["status"] != "approved":
        return {
            "executed": False,
            "reason": f"approval_{record['status']}",
            "approval_id": approval_id,
        }
    with _CLAIM_LOCK:
        fresh = write_call_status(approval_id, store=st)
        if fresh is None or fresh["executed"]:
            return {"executed": False, "reason": "already_executed", "approval_id": approval_id}
        run = st.get_run(str(fresh["run_id"])) or {}
        variables = dict(run.get("variables") or {})
        variables[_CLAIM_KEY] = {"by": actor, "server": fresh["server"], "tool": fresh["tool"]}
        st.update_run_variables(str(fresh["run_id"]), variables)
    _audit(
        "mcp.write_execute_claimed", actor, "allow",
        {"approval_id": approval_id, "server": fresh["server"], "tool": fresh["tool"]},
    )
    result = executor(fresh["server"], fresh["tool"], dict(fresh["arguments"] or {}))
    _audit(
        "mcp.write_executed", actor, "success",
        {"approval_id": approval_id, "server": fresh["server"], "tool": fresh["tool"]},
    )
    return {
        "executed": True,
        "approval_id": approval_id,
        "server": fresh["server"],
        "tool": fresh["tool"],
        "result": result,
    }


__all__ = [
    "MCP_WRITE_DEF_ID",
    "decide_write_call",
    "execute_write_call",
    "request_write_call",
    "write_call_status",
]
