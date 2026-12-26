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
  唯一例外是调用方明确声明的「工具确定未执行」暂停异常
  （如保险库未批 ``MCPVaultError``，在工具调用前抛出）：认领
  按 token 精确释放，同一写单批准后可恢复执行，不丢单。
* 身份绑定与幂等提交（vault-write-order）：建单时把员工
  agent_id / Space / bot_id 与保险库审批单号写进 run inputs，
  回调只能用绑定身份执行（网关校验）；同 server/tool/arguments/
  身份的待批或已批未执行单重复提交时复用同一单，不刷重复单
  （两张单各批一次即可把同一写操作执行两次）。
* 每一步（建单/决策/认领/执行/拒绝）经 audit kernel 留痕。
"""

from __future__ import annotations
from src.common.state_audit import state_change_audit

import logging
import threading
import time
import uuid
from typing import Any, Callable, Dict, Optional, Tuple, Type

logger = logging.getLogger("jarvis.mcp_client.approval_flow")

MCP_WRITE_DEF_ID = "jarvis-mcp-write"
_CLAIM_KEY = "mcp_write_claim"
_CLAIM_LOCK = threading.Lock()
_REQUEST_LOCK = threading.Lock()

#: executor 签名：(server, tool, arguments) -> 结果文本。
Executor = Callable[[str, str, Dict[str, Any]], str]


def _audit(action: str, principal: str, outcome: str, details: Dict[str, Any]) -> None:
    state_change_audit(action, principal, outcome, details,
                       fallback_principal="system",
                       log_label="mcp approval-flow audit failed", logger=logger)


def _store(store: Any = None) -> Any:
    if store is not None:
        return store
    from src.workflow.store import get_workflow_store

    return get_workflow_store()


def _find_reusable_write_call(
    st: Any, *, server: str, tool: str, arguments: Dict[str, Any],
    submitted_by: str, owner_account_id: str, bot_id: str,
    agent_id: str, space_id: Optional[str],
) -> Optional[Dict[str, Any]]:
    """同调用同身份已有待批/已批未执行单时返回其 status（幂等提交）。

    已驳/已过期/已执行不复用——那是终态，重新发起须建新单。
    待批但已过决策期限不复用（批不了的单不能当恢复点）。
    旧单（无身份绑定键）只在本次也无绑定时才可能命中，参数与
    归属仍须全等。
    """
    now = time.time()
    for status in ("pending", "approved"):
        try:
            rows = st.list_approvals(
                status=status,
                owners=[owner_account_id] if owner_account_id else None,
                limit=200)
        except Exception:  # noqa: BLE001 - 查不到就新建，不假装复用
            return None
        for row in rows:
            if str(row.get("def_id") or "") != MCP_WRITE_DEF_ID:
                continue
            if status == "pending":
                expires = row.get("expires_at")
                if expires is not None and float(expires) <= now:
                    continue
            record = write_call_status(
                str(row.get("approval_id") or ""), store=st)
            if record is None or record["executed"]:
                continue
            if record["server"] != server or record["tool"] != tool:
                continue
            if (record["arguments"] or {}) != arguments:
                continue
            if str(record.get("submitted_by") or "") != submitted_by:
                continue
            if str(record.get("owner_account_id") or "") \
                    != owner_account_id:
                continue
            if str(record.get("bot_id") or "") != bot_id:
                continue
            if str(record.get("agent_id") or "") != agent_id:
                continue
            bound_space = record.get("space_id")
            if (bound_space if bound_space is not None else "") \
                    != (space_id or ""):
                continue
            return record
    return None


def request_write_call(
    *,
    server: str,
    tool: str,
    arguments: Optional[Dict[str, Any]] = None,
    submitted_by: str = "",
    owner_account_id: str = "",
    store: Any = None,
    bot_id: str = "",
    agent_id: str = "",
    space_id: Optional[str] = None,
    vault_approval_request_id: str = "",
) -> Dict[str, Any]:
    """为一次写类调用生成待批记录（不执行任何外部调用）。

    身份（agent_id/space_id/bot_id）与保险库单号在建单时绑定，
    回调执行只认绑定身份；同调用重复提交复用待批/已批未执行单
    （返回 ``reused=True`` 与该单当前 status）。
    """
    with _REQUEST_LOCK:
        return _request_write_call_locked(
            server=server, tool=tool, arguments=arguments,
            submitted_by=submitted_by,
            owner_account_id=owner_account_id, store=store,
            bot_id=bot_id, agent_id=agent_id, space_id=space_id,
            vault_approval_request_id=vault_approval_request_id)


def _request_write_call_locked(
    *,
    server: str,
    tool: str,
    arguments: Optional[Dict[str, Any]] = None,
    submitted_by: str = "",
    owner_account_id: str = "",
    store: Any = None,
    bot_id: str = "",
    agent_id: str = "",
    space_id: Optional[str] = None,
    vault_approval_request_id: str = "",
) -> Dict[str, Any]:
    title = f"MCP 写类调用：{server}.{tool}"
    operation = f"mcp.write:{server}.{tool}"
    reason = (
        f"外部 MCP 工具「{tool}」（server「{server}」）是写类工具，"
        "须机主批准后才执行，且只执行一次。"
    )
    submitted_by = submitted_by or owner_account_id
    owner_account_id = owner_account_id or submitted_by
    bot_id = str(bot_id or "").strip()
    agent_id = str(agent_id or "").strip()
    extra_inputs = {
        "mcp_server": server,
        "mcp_tool": tool,
        "mcp_arguments": dict(arguments or {}),
        # 吉祥物归属（调用方已确证员工才传）：审批决定事件据此
        # 解除 awaiting_approval，无 bot_id 不写、不猜。
        **({"bot_id": bot_id} if bot_id else {}),
        # 身份绑定：回调执行只认建单时员工+Space，回调体换身份
        # 一律拒绝（网关校验），保险库批准不能挪给另一位员工的写单。
        # space_id 恒写（含空串）以区别旧单的未绑定（键缺失=None）。
        "mcp_agent_id": agent_id,
        "mcp_space_id": space_id or "",
        **({"mcp_vault_approval_request_id":
            str(vault_approval_request_id).strip()}
           if str(vault_approval_request_id or "").strip() else {}),
    }
    reusable = _find_reusable_write_call(
        _store(store), server=server, tool=tool,
        arguments=dict(arguments or {}), submitted_by=submitted_by,
        owner_account_id=owner_account_id, bot_id=bot_id,
        agent_id=agent_id, space_id=space_id)
    if reusable is not None:
        return {
            "approval_id": reusable["approval_id"],
            "run_id": reusable["run_id"],
            "status": reusable["status"],
            "server": server,
            "tool": tool,
            "arguments": dict(arguments or {}),
            "reused": True,
            "agent_id": agent_id,
            "space_id": space_id or "",
            "vault_approval_request_id":
                reusable.get("vault_approval_request_id") or "",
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
            space_id=space_id or "",
            agent_id=agent_id,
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
            space_id=space_id or "",
            agent_id=agent_id,
        )
        created = {"run_id": run_id, "approval_id": str(approval["approval_id"])}
    _audit(
        "mcp.write_requested", submitted_by, "pending",
        {"server": server, "tool": tool,
         "approval_id": created["approval_id"],
         "agent_id": agent_id,
         "vault_approval_request_id":
             str(vault_approval_request_id or "")},
    )
    return {
        "approval_id": created["approval_id"],
        "run_id": created["run_id"],
        "status": "pending",
        "server": server,
        "tool": tool,
        "arguments": dict(arguments or {}),
        "reused": False,
        "agent_id": agent_id,
        "space_id": space_id or "",
        "vault_approval_request_id":
            str(vault_approval_request_id or ""),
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
        # 身份绑定（旧单无键：agent_id=""、space_id=None=未绑定，
        # 网关按旧口径用回调身份；新单恒有键，回调换身份拒绝）。
        "agent_id": str(inputs.get("mcp_agent_id") or ""),
        "space_id": (str(inputs.get("mcp_space_id") or "")
                     if "mcp_space_id" in inputs else None),
        "vault_approval_request_id": str(
            inputs.get("mcp_vault_approval_request_id") or ""),
        "submitted_by": str(approval.get("submitted_by") or ""),
        "owner_account_id": str(approval.get("owner_account_id") or ""),
        "expires_at": approval.get("expires_at"),
        "decided_at": approval.get("decided_at"),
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
    pause_exceptions: Tuple[Type[BaseException], ...] = (),
) -> Dict[str, Any]:
    """批准后执行一次：未批/已驳/已执行一律不执行并如实返回原因。

    ``pause_exceptions`` 是调用方确证「工具确定未执行」的暂停
    异常（如保险库未批在工具调用前抛出）：命中时按 claim token
    精确释放认领并原样上抛，同一写单在暂停解除后可恢复执行；
    其余异常认领不释放（at-most-once，防副作用重复）。
    """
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
    expires_at = record.get("expires_at")
    if expires_at is not None:
        try:
            expired = float(expires_at) <= time.time()
        except (TypeError, ValueError):
            expired = True  # 畸形过期 fail-closed
        if expired:
            return {
                "executed": False,
                "reason": "approval_expired",
                "approval_id": approval_id,
            }
    claim_token = uuid.uuid4().hex
    with _CLAIM_LOCK:
        fresh = write_call_status(approval_id, store=st)
        if fresh is None or fresh["executed"]:
            return {"executed": False, "reason": "already_executed", "approval_id": approval_id}
        if fresh["status"] != "approved":
            return {
                "executed": False,
                "reason": f"approval_{fresh['status']}",
                "approval_id": approval_id,
            }
        run = st.get_run(str(fresh["run_id"])) or {}
        variables = dict(run.get("variables") or {})
        variables[_CLAIM_KEY] = {
            "by": actor, "server": fresh["server"], "tool": fresh["tool"],
            "token": claim_token, "claimed_at": time.time()}
        st.update_run_variables(str(fresh["run_id"]), variables)
    _audit(
        "mcp.write_execute_claimed", actor, "allow",
        {"approval_id": approval_id, "server": fresh["server"], "tool": fresh["tool"]},
    )
    try:
        result = executor(
            fresh["server"], fresh["tool"], dict(fresh["arguments"] or {}))
    except pause_exceptions:
        # 暂停且工具确定未执行：只释放自己这枚 token 的认领，
        # 并发下别人已认领/已执行绝不误放。释放后同一写单可恢复。
        with _CLAIM_LOCK:
            run = st.get_run(str(fresh["run_id"])) or {}
            variables = dict(run.get("variables") or {})
            claim = variables.get(_CLAIM_KEY) or {}
            if isinstance(claim, dict) \
                    and claim.get("token") == claim_token:
                variables.pop(_CLAIM_KEY, None)
                st.update_run_variables(str(fresh["run_id"]), variables)
        _audit(
            "mcp.write_claim_released", actor, "pending",
            {"approval_id": approval_id, "server": fresh["server"],
             "tool": fresh["tool"], "reason": "paused_not_executed"},
        )
        raise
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
