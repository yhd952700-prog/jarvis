"""把「需要 Hughes 拍板」的事送进审批中心（0.4.6 D 组）。

电脑操控的危险 shell 命令、小队里需要拍板的子任务，都走这里：建一个
最小的工作流 run（定义里只有一个审批节点），再建一条待办。Hughes 在
审批中心（``GET /v1/approvals``）里能看到、能点通过/拒绝；点了通过，
run 正常完成；点了拒绝，run 取消 —— 用的是工作流引擎现成的
``apply_approval_decision``，不是另起一套审批表，所以审批中心的通过/
拒绝按钮对这些待办同样有效。

调用方拿到 ``approval_id`` 后轮询 ``get_workflow_store().get_approval()``
看状态：``pending`` 还在等，``approved`` / ``rejected`` 已有结论。
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

TEAM_DEF_ID = "jarvis-team-decision"
SHELL_DEF_ID = "jarvis-shell-decision"
DECISION_NODE_ID = "decision"
DECISION_TIMEOUT_SECONDS = 7 * 24 * 3600
#: 危险 shell 命令待办的过期时间：30 分钟（防诱导 §3.1）。
#: 危险命令的上下文很快就过期（一周后谁还记得当时要删的是什么），
#: 7 天太长——Hughes 应该在命令还新鲜的时候就决定，过期未决的待办
#: 自动失效，不再能批。小队拍板（team.decision）仍用 7 天。
SHELL_DANGEROUS_TIMEOUT_SECONDS = 30 * 60
#: 危险 shell 命令批准后的执行窗口：10 分钟。批准不等于永久通行证——
#: 点了确认就应马上执行（前端即刻调用 execute），拖过窗口的批准自动
#: 作废，要执行须重新走一遍审批。消费时与状态翻转同一条 UPDATE 判定。
SHELL_APPROVED_EXECUTE_TTL_SECONDS = 10 * 60


def _definition(name: str) -> Dict[str, Any]:
    return {
        "name": name,
        "nodes": [
            {"id": DECISION_NODE_ID, "type": "approval", "name": "等 Hughes 拍板"},
        ],
        "edges": [],
    }


def create_decision_approval(
    *,
    title: str,
    operation: str,
    reason: str,
    submitted_by: str,
    owner_account_id: str,
    def_id: str = TEAM_DEF_ID,
    timeout_seconds: int = DECISION_TIMEOUT_SECONDS,
    extra_inputs: Optional[Dict[str, Any]] = None,
    approvers: Optional[Sequence[str]] = None,
    space_id: str = "",
    agent_id: str = "",
    amount: Optional[float] = None,
) -> Dict[str, Any]:
    """建 run + step + 待办，返回 ``{"run_id", "approval_id", "approval"}``。

    ``operation`` 是给审批中心看的操作名（如 ``shell.dangerous`` /
    ``team.decision``），``reason`` 写清楚「要决定什么、为什么要问」。
    ``extra_inputs`` 存进 run 的 inputs（例如 shell 危险命令的完整原文），
    供批复后执行时原样取出 —— 绝不能从截断过的标题里反推命令原文。

    ``approvers``：谁能批这条待办。默认是提交人自己（自批）；删文件时
    由调用方按规矩传：提交人不是 Owner 时传 Owner（须 Owner 批），
    Owner 删自己文件时不传（自批）。注意只改 approvers 不够——
    审批中心还允许 ``owner_account_id`` 本人拍板，所以非 Owner 提交
    时调用方必须同时把 ``owner_account_id`` 设成 Owner，否则提交人
    仍能以“归属人”身份自己批掉。
    """
    # approval-check-d: judge EVERYTHING before the first store
    # call -- a rejected approval must not leave an orphan run/step,
    # approvers="alice" is ONE approver (never its characters), and
    # extra_inputs can never override title/operation/reason (what
    # the human sees) or carry secret keys into run inputs.
    import math

    from src.common.approval_value import (
        decision_extra_or_none, identity_or_invalid, text_or_empty,
        body_or_empty, INVALID_IDENTITY)
    from src.common.principal_names import (
        principal_or_none, principals_list_or_none)
    from src.common.shell_value import token_or_none
    from src.common.ttl_value import approval_timeout_or_raise

    judged_title = text_or_empty(title)
    judged_operation = text_or_empty(operation)
    judged_reason = body_or_empty(reason)
    judged_submitted = principal_or_none(submitted_by)
    judged_owner = principal_or_none(owner_account_id)
    judged_def = token_or_none(def_id, 128)
    judged_extra = decision_extra_or_none(extra_inputs)
    judged_approvers = (principals_list_or_none(approvers)
                        if approvers is not None
                        else ([judged_submitted] if judged_submitted
                              else None))
    judged_space = identity_or_invalid(space_id)
    judged_agent = identity_or_invalid(agent_id)
    try:
        judged_timeout = approval_timeout_or_raise(timeout_seconds)
    except Exception:
        judged_timeout = None
    judged_amount = amount
    if amount is not None and (isinstance(amount, bool)
                               or not isinstance(amount, (int, float))
                               or not math.isfinite(float(amount))
                               or float(amount) < 0):
        judged_amount = "invalid"
    if (not judged_title or not judged_operation or not judged_reason
            or judged_submitted is None or judged_owner is None
            or judged_def is None or judged_extra is None
            or judged_approvers is None
            or judged_space == INVALID_IDENTITY
            or judged_agent == INVALID_IDENTITY
            or judged_timeout is None and timeout_seconds is not None
            or judged_amount == "invalid"):
        raise ValueError("decision approval shape invalid")
    title, operation, reason = judged_title, judged_operation, judged_reason
    submitted_by, owner_account_id, def_id = (
        judged_submitted, judged_owner, judged_def)
    space_id, agent_id = judged_space, judged_agent
    amount = float(amount) if amount is not None else None
    timeout_seconds = judged_timeout

    from src.workflow.store import get_workflow_store

    store = get_workflow_store()
    inputs: Dict[str, Any] = {
        "title": title,
        "operation": operation,
        "reason": reason,
    }
    inputs.update(judged_extra)
    run = store.create_run(
        _definition(title),
        def_id=def_id,
        def_version=1,
        trigger_type="manual",
        trigger_payload={"title": title, "operation": operation},
        inputs=inputs,
        owner_account_id=owner_account_id,
        submitted_by=submitted_by,
    )
    run_id = str(run["run_id"])
    step = store.begin_step(
        run_id,
        node={"id": DECISION_NODE_ID, "type": "approval", "name": "等 Hughes 拍板"},
        seq=1,
        inputs={"title": title, "operation": operation},
    )
    approval = store.create_approval(
        run_id=run_id,
        step_id=str(step["step_id"]),
        node_id=DECISION_NODE_ID,
        def_id=def_id,
        title=title,
        operation=operation,
        reason=reason,
        approvers=judged_approvers,
        submitted_by=submitted_by,
        owner_account_id=owner_account_id,
        timeout_seconds=timeout_seconds,
        # 作用域绑定（止血线2）：allow-always 指纹含 Space/agent/金额
        # 上限，建单时有上下文的调用方须透传，跨 Space 不自动批准。
        space_id=space_id,
        agent_id=agent_id,
        amount=amount,
    )
    return {"run_id": run_id, "approval_id": str(approval["approval_id"]), "approval": approval}


def decision_status(approval_id: str) -> Optional[Dict[str, Any]]:
    """读一条拍板待办的最新状态；不存在返回 None。"""
    from src.common.approval_value import approval_id_or_none
    from src.workflow.store import get_workflow_store

    judged = approval_id_or_none(approval_id)
    if judged is None:
        return None
    return get_workflow_store().get_approval(judged)


__all__ = [
    "DECISION_NODE_ID",
    "DECISION_TIMEOUT_SECONDS",
    "SHELL_APPROVED_EXECUTE_TTL_SECONDS",
    "SHELL_DANGEROUS_TIMEOUT_SECONDS",
    "SHELL_DEF_ID",
    "TEAM_DEF_ID",
    "create_decision_approval",
    "decision_status",
]
