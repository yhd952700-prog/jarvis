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
import os
import time
import uuid
from typing import Any, Callable, Dict, Optional, Tuple, Type

logger = logging.getLogger("jarvis.mcp_client.approval_flow")

MCP_WRITE_DEF_ID = "jarvis-mcp-write"
_CLAIM_KEY = "mcp_write_claim"
# claim 认领/释放走 store 跨进程 CAS（claim_run_variable）；
# 建单幂等走 store 单事务查+建（create_decision_approval_once）。
# 两处都不再用进程内线程锁冒充跨进程互斥。

#: executor 签名：(server, tool, arguments) -> 结果文本。
Executor = Callable[[str, str, Dict[str, Any]], str]


class MCPWritePendingBusyError(RuntimeError):
    """待批准写单已达上限：快速失败可重试，未建任何新单。"""

    retryable = True
    code = "mcp_write_pending_busy"


def _max_pending_write_calls() -> int:
    """待批准入上限（I/J v64）：默认 32，钳 [1,256]，垃圾回默认。

    此前不同参数写单建单无上限（探针 60/60 全准入），循环
    调度可无限刷待批队列+run/step 三行持久记录，并每次建单
    全量扫 pending/approved 候选（二次方变慢）。
    """
    raw = os.environ.get("JARVIS_MCP_MAX_PENDING_WRITE_CALLS", "")
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return 32
    return max(1, min(256, value))


def _judged():
    from src.common import mcp_value

    return mcp_value


def _audit(action: str, principal: str, outcome: str, details: Dict[str, Any]) -> None:
    state_change_audit(action, principal, outcome, details,
                       fallback_principal="system",
                       log_label="mcp approval-flow audit failed", logger=logger)


def _store(store: Any = None) -> Any:
    if store is not None:
        return store
    from src.workflow.store import get_workflow_store

    return get_workflow_store()


def _match_reusable_write_call(
    candidates, *, server: str, tool: str, arguments: Dict[str, Any],
    submitted_by: str, owner_account_id: str, bot_id: str,
    agent_id: str, space_id: Optional[str],
) -> Optional[str]:
    """事务内纯判定：同调用同身份已有待批/已批未执行单则返回其 id。

    已驳/已过期/已执行不复用——那是终态，重新发起须建新单。
    待批但已过决策期限不复用（批不了的单不能当恢复点）。
    旧单（无身份绑定键）只在本次也无绑定时才可能命中，参数与
    归属仍须全等。候选由 store 在建单事务内给出，本函数不查库。
    """
    mv = _judged()
    if not isinstance(candidates, (list, tuple)):
        return None
    now = time.time()
    for status in ("pending", "approved"):
        for row in candidates:
            if not isinstance(row, dict):
                continue  # 篡改候选行跳过，不拖垮建单
            if row.get("status") != status:
                continue
            if status == "pending":
                from src.common.expiry import epoch_expired

                if epoch_expired(row.get("expires_at"), now=now):
                    continue  # 畸形/NaN 过期 fail-closed，不当恢复点
            inputs = row.get("inputs")
            variables = row.get("variables")
            if not isinstance(inputs, dict) \
                    or not isinstance(variables, dict):
                continue
            if variables.get(_CLAIM_KEY):
                continue
            if inputs.get("mcp_server", "") != server:
                continue
            if inputs.get("mcp_tool", "") != tool:
                continue
            stored_args = mv.mcp_arguments_or_none(
                inputs.get("mcp_arguments"))
            if stored_args is None or stored_args != arguments:
                continue
            if mv.mcp_identity_or_empty(row.get("submitted_by")) \
                    != submitted_by:
                continue
            if mv.mcp_identity_or_empty(row.get("owner_account_id")) \
                    != owner_account_id:
                continue
            if mv.mcp_identity_or_empty(inputs.get("bot_id")) != bot_id:
                continue
            if mv.mcp_identity_or_empty(inputs.get("mcp_agent_id")) \
                    != agent_id:
                continue
            bound_space = (mv.mcp_identity_or_empty(
                inputs.get("mcp_space_id"))
                if "mcp_space_id" in inputs else None)
            if (bound_space if bound_space is not None else "") \
                    != (space_id or ""):
                continue
            approval_id = mv.mcp_identity_or_none(
                row.get("approval_id"))
            if approval_id:
                return approval_id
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
    （返回 ``reused=True`` 与该单当前 status）。同调用跨进程
    并发提交也只建一张：查可复用单与建单在 store 同一
    BEGIN IMMEDIATE 事务内完成（此前进程内线程锁护不住两网关
    进程，各建一张、各批一次即可双执行）。
    """
    mv = _judged()
    server = mv.mcp_name_or_none(server)
    tool = mv.mcp_tool_name_or_none(tool)
    arguments = mv.mcp_arguments_or_none(arguments)
    submitted_by = mv.mcp_optional_identity_or_none(submitted_by)
    owner_account_id = mv.mcp_optional_identity_or_none(
        owner_account_id)
    bot_id = mv.mcp_optional_identity_or_none(bot_id)
    agent_id = mv.mcp_optional_identity_or_none(agent_id)
    space_id = mv.mcp_optional_identity_or_none(space_id)
    vault_approval_request_id = mv.mcp_optional_identity_or_none(
        vault_approval_request_id)
    if server is None or tool is None or arguments is None \
            or submitted_by is None or owner_account_id is None \
            or bot_id is None or agent_id is None \
            or space_id is None \
            or vault_approval_request_id is None:
        # 垃圾形状零建单、零回吐（容器身份 repr 不进审批记录）。
        raise ValueError("invalid MCP write call")
    submitted_by = submitted_by or owner_account_id
    owner_account_id = owner_account_id or submitted_by
    if not submitted_by:
        raise ValueError("invalid MCP write call")
    title = f"MCP 写类调用：{server}.{tool}"
    operation = f"mcp.write:{server}.{tool}"
    reason = (
        f"外部 MCP 工具「{tool}」（server「{server}」）是写类工具，"
        "须机主批准后才执行，且只执行一次。"
    )
    extra_inputs = {
        "mcp_server": server,
        "mcp_tool": tool,
        "mcp_arguments": arguments,
        # 吉祥物归属（调用方已确证员工才传）：审批决定事件据此
        # 解除 awaiting_approval，无 bot_id 不写、不猜。
        **({"bot_id": bot_id} if bot_id else {}),
        # 身份绑定：回调执行只认建单时员工+Space，回调体换身份
        # 一律拒绝（网关校验），保险库批准不能挪给另一位员工的写单。
        # space_id 恒写（含空串）以区别旧单的未绑定（键缺失=None）。
        "mcp_agent_id": agent_id,
        "mcp_space_id": space_id or "",
        **({"mcp_vault_approval_request_id": vault_approval_request_id}
           if vault_approval_request_id else {}),
    }
    from src.gateway.decision_approval import (
        DECISION_NODE_ID, DECISION_TIMEOUT_SECONDS)

    st = _store(store)
    inputs = {"title": title, "operation": operation,
              "reason": reason, **extra_inputs}
    try:
        created_new, approval = st.create_decision_approval_once(
            definition={"name": title, "nodes": [
                {"id": DECISION_NODE_ID, "type": "approval",
                 "name": "等机主拍板"}], "edges": []},
            def_id=MCP_WRITE_DEF_ID,
            node_id=DECISION_NODE_ID,
            node_name="等机主拍板",
            title=title, operation=operation, reason=reason,
            inputs=inputs,
            approvers=[submitted_by],
            submitted_by=submitted_by,
            owner_account_id=owner_account_id,
            timeout_seconds=DECISION_TIMEOUT_SECONDS,
            space_id=space_id or "",
            agent_id=agent_id,
            reusable_matcher=lambda candidates: _match_reusable_write_call(
                candidates, server=server, tool=tool,
                arguments=arguments,
                submitted_by=submitted_by,
                owner_account_id=owner_account_id, bot_id=bot_id,
                agent_id=agent_id, space_id=space_id),
            max_pending=_max_pending_write_calls())
    except Exception as exc:
        if getattr(exc, "code", "") == "mcp_write_pending_busy":
            raise MCPWritePendingBusyError(
                "待批准的 MCP 写单已达上限，"
                "请先处理已有待批单后重试") from exc
        raise
    if not isinstance(approval, dict):
        raise ValueError("invalid MCP write call")
    approval_id = mv.mcp_identity_or_none(approval.get("approval_id"))
    run_id = mv.mcp_identity_or_none(approval.get("run_id"))
    if approval_id is None or run_id is None:
        raise ValueError("invalid MCP write call")
    if not created_new:
        reusable = write_call_status(approval_id, store=st) or {}
        return {
            "approval_id": approval_id,
            "run_id": run_id,
            "status": approval.get("status")
            if approval.get("status") in ("pending", "approved")
            else "pending",
            "server": server,
            "tool": tool,
            "arguments": arguments,
            "reused": True,
            "agent_id": agent_id,
            "space_id": space_id or "",
            "vault_approval_request_id":
                reusable.get("vault_approval_request_id") or "",
        }
    created = {"run_id": run_id, "approval_id": approval_id}
    _audit(
        "mcp.write_requested", submitted_by, "pending",
        {"server": server, "tool": tool,
         "approval_id": created["approval_id"],
         "agent_id": agent_id,
         "vault_approval_request_id":
             vault_approval_request_id},
    )
    return {
        "approval_id": created["approval_id"],
        "run_id": created["run_id"],
        "status": "pending",
        "server": server,
        "tool": tool,
        "arguments": arguments,
        "reused": False,
        "agent_id": agent_id,
        "space_id": space_id or "",
        "vault_approval_request_id": vault_approval_request_id,
    }


def write_call_status(approval_id: str, store: Any = None) -> Optional[Dict[str, Any]]:
    """读一条 MCP 写类待批/已决记录；不存在返回 None。

    存量行形状不可信：容器身份/server/tool/arguments 不骑行
    回网关，claim 假值不读已执行，非 dict 行不崩。
    """
    mv = _judged()
    approval_id = mv.mcp_identity_or_none(approval_id)
    if approval_id is None:
        return None
    st = _store(store)
    approval = st.get_approval(approval_id)
    if not isinstance(approval, dict) \
            or approval.get("def_id") != MCP_WRITE_DEF_ID:
        return None
    run_id = mv.mcp_identity_or_none(approval.get("run_id"))
    run = st.get_run(run_id) if run_id else None
    if not isinstance(run, dict):
        run = {}
    inputs = run.get("inputs")
    if not isinstance(inputs, dict):
        inputs = {}
    variables = run.get("variables")
    if not isinstance(variables, dict):
        variables = {}
    arguments = mv.mcp_arguments_or_none(inputs.get("mcp_arguments"))
    status = approval.get("status")
    return {
        "approval_id": approval_id,
        "run_id": run_id or "",
        "status": status if status in (
            "pending", "approved", "rejected", "expired") else "pending",
        "server": mv.mcp_name_or_none(inputs.get("mcp_server")) or "",
        "tool": mv.mcp_tool_name_or_none(inputs.get("mcp_tool")) or "",
        "arguments": arguments if arguments is not None else {},
        "decided_by": mv.mcp_identity_or_empty(
            approval.get("decided_by")),
        "bot_id": mv.mcp_identity_or_empty(inputs.get("bot_id")),
        "executed": mv.mcp_claim_executed(variables.get(_CLAIM_KEY)),
        # 身份绑定（旧单无键：agent_id=""、space_id=None=未绑定，
        # 网关按旧口径用回调身份；新单恒有键，回调换身份拒绝）。
        "agent_id": mv.mcp_identity_or_empty(
            inputs.get("mcp_agent_id")),
        "space_id": (mv.mcp_identity_or_empty(
            inputs.get("mcp_space_id"))
            if "mcp_space_id" in inputs else None),
        "vault_approval_request_id": mv.mcp_identity_or_empty(
            inputs.get("mcp_vault_approval_request_id")),
        "submitted_by": mv.mcp_identity_or_empty(
            approval.get("submitted_by")),
        "owner_account_id": mv.mcp_identity_or_empty(
            approval.get("owner_account_id")),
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
    mv = _judged()
    approver = mv.mcp_identity_or_none(approver)
    reason = mv.mcp_reason_or_none(reason)
    # 只有真 bool 能批/驳："false" 字符串绝不读批准，垃圾
    # 零 store 调用（此前真值读 approved 是 fail-open）。
    if not isinstance(approved, bool) or approver is None \
            or reason is None \
            or mv.mcp_identity_or_none(approval_id) is None:
        return {"ok": False, "reason": "invalid_decision",
                "approval_id": mv.mcp_identity_or_empty(approval_id)}
    approval_id = mv.mcp_identity_or_none(approval_id)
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
    decided_status = decided.get("status") \
        if isinstance(decided, dict) else None
    return {"ok": True, "approval_id": approval_id,
            "status": decided_status if decided_status in (
                "approved", "rejected") else (
                "approved" if approved else "rejected")}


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
    mv = _judged()
    actor = mv.mcp_optional_identity_or_none(actor)
    # 执行器/暂停异常/actor 垃圾在认领前拒绝，绝不烧 claim
    # 后才崩（烧了 at-most-once 认领，写单就废了）。
    if not callable(executor) or actor is None \
            or not isinstance(pause_exceptions, tuple) \
            or not all(isinstance(e, type)
                       and issubclass(e, BaseException)
                       for e in pause_exceptions) \
            or mv.mcp_identity_or_none(approval_id) is None:
        return {"executed": False, "reason": "invalid_executor",
                "approval_id": mv.mcp_identity_or_empty(approval_id)}
    approval_id = mv.mcp_identity_or_none(approval_id)
    st = _store(store)
    record = write_call_status(approval_id, store=st)
    if record is None:
        return {"executed": False, "reason": "approval_not_found", "approval_id": approval_id}
    if not record["server"] or not record["tool"] or not record["run_id"]:
        return {"executed": False, "reason": "approval_invalid",
                "approval_id": approval_id}
    if record["status"] != "approved":
        return {
            "executed": False,
            "reason": f"approval_{record['status']}",
            "approval_id": approval_id,
        }
    from src.common.expiry import epoch_expired

    if epoch_expired(record.get("expires_at")):
        return {
            "executed": False,
            "reason": "approval_expired",
            "approval_id": approval_id,
        }
    claim_token = uuid.uuid4().hex
    fresh = record
    # 跨进程 CAS 认领（store 同事务读-判-写+原值 CAS，同事务复核
    # approved/未过期）：线程锁只护本进程，两网关进程双认领曾可
    # 双执行；现只许一个 claimed，余者 already_executed 不执行。
    outcome = st.claim_run_variable(
        fresh["run_id"], _CLAIM_KEY,
        {"by": actor, "server": fresh["server"], "tool": fresh["tool"],
         "token": claim_token, "claimed_at": time.time()},
        approval_id=approval_id)
    if outcome != "claimed":
        reason = ("already_executed" if outcome == "already_claimed"
                  else outcome if outcome in (
                      "approval_not_found", "approval_expired",
                      "approval_not_approved") else "not_claimed")
        return {"executed": False, "reason": reason,
                "approval_id": approval_id}
    _audit(
        "mcp.write_execute_claimed", actor, "allow",
        {"approval_id": approval_id, "server": fresh["server"], "tool": fresh["tool"]},
    )
    try:
        result = executor(
            fresh["server"], fresh["tool"], fresh["arguments"])
    except pause_exceptions:
        # 暂停且工具确定未执行：只释放自己这枚 token 的认领，
        # 并发下别人已认领/已执行绝不误放。释放后同一写单可恢复。
        st.release_run_variable_claim(
            fresh["run_id"], _CLAIM_KEY, claim_token)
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
        "result": mv.mcp_result_text_or_empty(result),
    }


# ------------------------------------------------------------ async 包装
# 写路径同步执行隔离（I/J v36）：建单/状态是 DB 事务读写，
# 执行含 claim + 同步工具调用（call_external_tool_sync 最长
# 等满配置 timeout），此前全在 gateway async 端点 loop 内
# 同步跑——探针慢执行 1.2s 让 loop 心跳停摆 1.249s，全部
# 请求陪堵。改走 bridge 有界线程池（v33-v35 同池）：建单/
# 状态 10s 时限（建单超时重试同请求复用同一单，幂等安全；
# 状态只读），执行无时限等真结束（弃等副作用续跑+claim
# 已烧），满员在 claim 前 fail-fast busy 不烧单，暂停异常
# 与执行器异常原样上抛，语义与同步版全等。
_WRITE_DB_TIMEOUT_S = 10.0


async def request_write_call_async(**kwargs: Any) -> dict[str, Any]:
    from src.mcp_client.bridge import run_blocking_async

    return await run_blocking_async(
        lambda: request_write_call(**kwargs),
        timeout_s=_WRITE_DB_TIMEOUT_S,
        busy_label="写审批建单", timeout_label="写审批建单")


async def write_call_status_async(
        approval_id: str,
        store: Any = None) -> dict[str, Any] | None:
    from src.mcp_client.bridge import run_blocking_async

    return await run_blocking_async(
        lambda: write_call_status(approval_id, store=store),
        timeout_s=_WRITE_DB_TIMEOUT_S,
        busy_label="写审批状态读取", timeout_label="写审批状态读取")


async def execute_write_call_async(
        approval_id: str, **kwargs: Any) -> dict[str, Any]:
    from src.mcp_client.bridge import run_blocking_async

    return await run_blocking_async(
        lambda: execute_write_call(approval_id, **kwargs),
        timeout_s=None,
        busy_label="写审批执行", timeout_label="写审批执行")


__all__ = [
    "MCPWritePendingBusyError",
    "MCP_WRITE_DEF_ID",
    "decide_write_call",
    "execute_write_call",
    "execute_write_call_async",
    "request_write_call",
    "request_write_call_async",
    "write_call_status",
    "write_call_status_async",
]
