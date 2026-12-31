"""审批单 operation 绑定 + 一单一次扫查负测。

中央写审批门此前只查状态：任意已批单可授权任意写操作且无限重用；
files.delete 恢复后可凭旧单再删；MCP 写单过期仍执行。
"""
from __future__ import annotations

import time

import pytest

from src.workflow.store import WorkflowStore


def _store(tmp_path):
    return WorkflowStore(str(tmp_path / "wf.db"))


def _approved(store, operation, *, expires_in=3600):
    approval = store.create_approval(
        run_id="", step_id="", node_id="", def_id="team",
        title="t", operation=operation, reason="r",
        approvers=["owner"], submitted_by="owner",
        owner_account_id="owner", timeout_seconds=max(expires_in, 3600),
    )
    aid = str(approval["approval_id"])
    store.decide_approval(aid, decision="approved", decided_by="owner")
    if expires_in < 0:  # 批准后过期：回拨 expires_at
        with store._tx() as conn:
            conn.execute(
                "UPDATE workflow_approvals SET expires_at=?"
                " WHERE approval_id=?",
                (time.time() + expires_in, aid))
    return aid


def test_consume_binds_operation_and_once(tmp_path):
    store = _store(tmp_path)
    aid = _approved(store, "mail.send")
    assert store.consume_approval(aid, operation="sheets.append_values") is False
    assert store.get_approval(aid)["status"] == "approved"
    assert store.consume_approval(aid, operation="mail.send") is True
    assert store.consume_approval(aid, operation="mail.send") is False


def test_consume_expired_approved_refused(tmp_path):
    store = _store(tmp_path)
    aid = _approved(store, "mail.send", expires_in=-10)
    assert store.consume_approval(aid, operation="mail.send") is False
    assert store.get_approval(aid)["status"] == "approved"


def test_gate_rejects_wrong_operation_and_replay(tmp_path, monkeypatch):
    store = _store(tmp_path)
    aid = _approved(store, "mail.send")
    monkeypatch.setattr(
        "src.workflow.store.get_workflow_store", lambda: store)
    from src.integrations.approval_gate import (
        ApprovalRequiredError, default_gate,
    )
    gate = default_gate()
    with pytest.raises(ApprovalRequiredError):
        gate.require("connections.gmail.send", aid)
    gate.require("mail.send", aid)
    with pytest.raises(ApprovalRequiredError):
        gate.require("mail.send", aid)


def test_gate_rejects_expired(tmp_path, monkeypatch):
    store = _store(tmp_path)
    aid = _approved(store, "mail.send", expires_in=-10)
    monkeypatch.setattr(
        "src.workflow.store.get_workflow_store", lambda: store)
    from src.integrations.approval_gate import (
        ApprovalRequiredError, default_gate,
    )
    with pytest.raises(ApprovalRequiredError):
        default_gate().require("mail.send", aid)


def test_mcp_execute_expired_refused(tmp_path):
    store = _store(tmp_path)
    from src.mcp_client.approval_flow import (
        decide_write_call, execute_write_call, request_write_call,
    )
    created = request_write_call(
        server="s", tool="t", arguments={}, submitted_by="owner",
        owner_account_id="owner", store=store)
    aid = created["approval_id"]
    decide_write_call(aid, approver="owner", approved=True, store=store)
    # 把单改到已过期（批准后过期）
    with store._tx() as conn:
        conn.execute(
            "UPDATE workflow_approvals SET expires_at=? WHERE approval_id=?",
            (time.time() - 10, aid))
    ran = []
    result = execute_write_call(
        aid, executor=lambda *a: ran.append(a), store=store)
    assert result["executed"] is False
    assert ran == []
