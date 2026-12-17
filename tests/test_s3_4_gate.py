"""S3-4 GATE 线测试：统一审批网关收口 / 适配器生产预注册 /
MCP 写类正式审批流 / ApprovalWorkflow 台账统一。

覆盖任务书四件事：
1. D2：约 339+ 写类方法零审批标注 → base_adapter 中央强制 +
   write_registry 登记表，绕过网关的未标注写操作 = 0。
2. D3：适配器类生产预注册自举（按生产方式启动注册表）。
3. MCP 写类工具正式审批流（stub MCP server 端到端）。
4. ApprovalWorkflow 落盘：重启（重建实例）后待批仍在且可批；
   trial_zone 与 gate 共用同一落盘决策路径；孤儿 pending 如实不可批。
"""

from __future__ import annotations

from unittest import mock

import pytest

from src.integrations.approval_gate import (
    ApprovalRequiredError,
    WriteApprovalGate,
    approval_context,
)
from src.integrations.base_adapter import (
    AuthType,
    BaseIntegrationAdapter,
    IntegrationConfig,
)
from src.integrations.write_registry import coverage_report, scan_adapter_sources


def _cfg(name="stub"):
    return IntegrationConfig(
        name=name, base_url="https://stub.example.com",
        auth_type=AuthType.BEARER_TOKEN, api_key="k", access_token="t",
    )


def _approved_gate():
    return WriteApprovalGate(checker=lambda aid: "approved" if aid == "ok-1" else "pending")


# ─── 1. D2 中央强制 ────────────────────────────────────────────

class _ToyAdapter(BaseIntegrationAdapter):
    """最小具体适配器：写/读方法各一，证明子类定义时即被中央收口。"""

    def connect(self): return True
    def disconnect(self): return True
    def is_connected(self): return True
    def get_status(self): return self._build_status()
    def test_connection(self): return True

    def create_widget(self, label):
        return f"created:{label}"

    def get_widget(self, label):
        return f"got:{label}"


def test_write_method_blocked_without_approval():
    adapter = _ToyAdapter(_cfg())
    adapter.set_central_approval_gate(_approved_gate())
    with pytest.raises(ApprovalRequiredError):
        adapter.create_widget("a")
    # 审计留痕：拒绝被记录
    assert adapter.__dict__["_central_approval_gate"].audit_trail[-1]["verdict"] == "denied_no_approval_id"


def test_write_method_allowed_with_approved_context_and_kwarg():
    adapter = _ToyAdapter(_cfg())
    adapter.set_central_approval_gate(_approved_gate())
    with approval_context("ok-1"):
        assert adapter.create_widget("a") == "created:a"
    assert adapter.create_widget("b", approval_id="ok-1") == "created:b"
    with pytest.raises(ApprovalRequiredError):
        adapter.create_widget("c", approval_id="not-yet")


def test_read_method_not_gated():
    adapter = _ToyAdapter(_cfg())
    adapter.set_central_approval_gate(WriteApprovalGate(checker=None))
    assert adapter.get_widget("x") == "got:x"


def test_real_adapter_write_blocked_before_any_transport():
    from src.integrations.slack_adapter import SlackAdapter

    from src.integrations.slack_adapter import SlackMessage

    adapter = SlackAdapter(_cfg("slack"))
    adapter.set_central_approval_gate(_approved_gate())
    msg = SlackMessage(channel="C1", text="hello")
    with mock.patch.object(adapter, "_api_call", return_value={}) as call:
        with pytest.raises(ApprovalRequiredError):
            adapter.send_message(msg)
        call.assert_not_called()
        with approval_context("ok-1"):
            adapter.send_message(msg)
        call.assert_called()


def test_coverage_report_bypass_zero():
    report = coverage_report()
    scan = scan_adapter_sources()
    # 收口前基线：未标注写方法 >300（S3-3 台账 D2 约 339 口径同族）
    # 2026-12-04 收敛：telegram/twilio 两适配器删除，注册写方法 339 → 337
    assert scan["unannotated_before"] >= 300
    assert report["registered_write_methods"] >= 337
    assert report["bypass_count"] == 0
    assert report["bypassing_unannotated_write_ops"] == []


# ─── 2. D3 生产预注册 ──────────────────────────────────────────

def test_bootstrap_registers_all_adapter_classes():
    from src.integrations.registry import (
        ADAPTER_CLASS_NAMES,
        IntegrationRegistry,
        bootstrap_adapter_classes,
    )

    reg = IntegrationRegistry()
    assert reg.discover_adapter_classes() == {}
    bootstrap_adapter_classes(reg)
    classes = reg.discover_adapter_classes()
    assert set(classes) == set(ADAPTER_CLASS_NAMES)
    # 2026-12-04 收敛：29 → 27（telegram/twilio 两适配器删除）
    assert len(classes) >= 27
    # 预注册真能按生产方式建实例
    inst = reg.create_and_register("slack", _cfg("slack-1"))
    assert isinstance(inst, BaseIntegrationAdapter)
    # 幂等
    bootstrap_adapter_classes(reg)
    assert len(reg.discover_adapter_classes()) == len(classes)


def test_bootstrap_global_registry_production_path():
    import src.integrations.registry as registry_mod

    saved = registry_mod._global_registry
    try:
        registry_mod._global_registry = None
        reg = registry_mod.bootstrap_global_registry()
        # 2026-12-04 收敛：29 → 27（telegram/twilio 两适配器删除）
        assert len(reg.discover_adapter_classes()) >= 27
        assert registry_mod.get_global_registry() is reg
    finally:
        registry_mod._global_registry = saved


# ─── 3. MCP 写类正式审批流（stub MCP server 端到端） ───────────

class _StubMCPServer:
    """stub MCP server：记录每次真实执行，返回确定性结果。"""

    def __init__(self):
        self.calls = []

    def execute(self, server, tool, arguments):
        self.calls.append((server, tool, dict(arguments)))
        return f"stub-result:{tool}:{arguments.get('path', '')}"


def _wf_store(tmp_path):
    from src.workflow.store import WorkflowStore

    return WorkflowStore(str(tmp_path / "wf.db"))


def test_mcp_write_flow_end_to_end(tmp_path):
    from src.mcp_client import approval_flow

    store = _wf_store(tmp_path)
    stub = _StubMCPServer()
    record = approval_flow.request_write_call(
        server="stubfs", tool="delete_file", arguments={"path": "/tmp/x"},
        submitted_by="owner", owner_account_id="owner", store=store)
    assert record["status"] == "pending"
    # 待批记录就是审批中心同一条（workflow_approvals），不是第二套状态
    approval = store.get_approval(record["approval_id"])
    assert approval is not None and approval["status"] == "pending"
    assert approval["def_id"] == approval_flow.MCP_WRITE_DEF_ID
    # 未批不执行
    out = approval_flow.execute_write_call(record["approval_id"], executor=stub.execute, store=store)
    assert out["executed"] is False and stub.calls == []
    # 驳回后不执行
    rec2 = approval_flow.request_write_call(
        server="stubfs", tool="delete_file", arguments={"path": "/tmp/y"},
        submitted_by="owner", owner_account_id="owner", store=store)
    decided = approval_flow.decide_write_call(rec2["approval_id"], approver="owner", approved=False, store=store)
    assert decided["ok"] is True
    out = approval_flow.execute_write_call(rec2["approval_id"], executor=stub.execute, store=store)
    assert out["executed"] is False and out["reason"] == "approval_rejected"
    assert stub.calls == []
    # 批准后只执行一次
    decided = approval_flow.decide_write_call(record["approval_id"], approver="owner", approved=True, store=store)
    assert decided["ok"] is True
    out = approval_flow.execute_write_call(record["approval_id"], executor=stub.execute, store=store, actor="owner")
    assert out["executed"] is True and out["result"] == "stub-result:delete_file:/tmp/x"
    assert len(stub.calls) == 1
    out2 = approval_flow.execute_write_call(record["approval_id"], executor=stub.execute, store=store)
    assert out2["executed"] is False and out2["reason"] == "already_executed"
    assert len(stub.calls) == 1
    status = approval_flow.write_call_status(record["approval_id"], store=store)
    assert status["executed"] is True and status["status"] == "approved"


def test_mcp_write_flow_unknown_approval_honest(tmp_path):
    from src.mcp_client import approval_flow

    store = _wf_store(tmp_path)
    stub = _StubMCPServer()
    assert approval_flow.write_call_status("ap_nope", store=store) is None
    out = approval_flow.execute_write_call("ap_nope", executor=stub.execute, store=store)
    assert out["executed"] is False and out["reason"] == "approval_not_found"
    decided = approval_flow.decide_write_call("ap_nope", approver="o", approved=True, store=store)
    assert decided["ok"] is False


# ─── 4. ApprovalWorkflow 台账统一 ──────────────────────────────

class _AuditStub:
    def __init__(self):
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


def test_approval_workflow_persists_across_rebuild(tmp_path):
    from src.ai.approval import ApprovalWorkflow

    path = tmp_path / "wf.db"
    wf1 = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    req = wf1.submit(subject="Bot 动作审批：b1", action="send", requester="b1", risk_level="HIGH")
    assert wf1.status(req.id) == "pending"
    # 模拟重启：全新实例从同一台账恢复
    wf2 = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    assert wf2.status(req.id) == "pending"
    assert [r.id for r in wf2.pending()] == [req.id]
    decided = wf2.approve(req.id, "owner", "ok")
    assert decided is not None and decided.status.value == "approved"
    # 决策也落盘：再重建，已决状态不回退成 pending
    wf3 = ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path)
    assert wf3.status(req.id) == "approved"
    assert wf3.pending() == []
    assert wf3.approve(req.id, "owner") is None  # 已决不可重复批


def test_probation_gate_decision_survives_workflow_rebuild(tmp_path):
    """trial_zone/gate 与 gate-approvals 共用同一落盘决策路径：
    ProbationGate 经落盘 workflow 提交的单，重启后仍可 decide 并计数。"""
    from src.ai.approval import ApprovalWorkflow
    from src.ai.probation import ProbationGate, new_probation_record

    path = tmp_path / "wf.db"
    gate1 = ProbationGate(workflow=ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path))
    record = new_probation_record()
    verdict = gate1.authorize(record, "bot-x", {"kind": "task_execute", "summary": "run task"})
    assert verdict["decision"] == "needs_approval"
    approval_id = verdict["approval_id"]
    # 重启：新 gate + 新 workflow（同台账），record 是落盘后的员工记录形态
    gate2 = ProbationGate(workflow=ApprovalWorkflow(audit_store=_AuditStub(), persist_path=path))
    result = gate2.decide(record, approval_id, "owner", True)
    assert result["ok"] is True
    assert result["total_approved"] == 1


def test_orphan_pending_record_is_not_decidable(tmp_path):
    """员工记录有 pending 条目但 workflow 无此单 → 如实不可批，不假装。"""
    from src.ai.approval import ApprovalWorkflow
    from src.ai.probation import ProbationGate, new_probation_record

    gate = ProbationGate(workflow=ApprovalWorkflow(audit_store=_AuditStub(), persist_path=tmp_path / "wf.db"))
    record = new_probation_record()
    record["pending"]["apr_orphan0000"] = {
        "action": {"kind": "task_execute"}, "status": "pending",
        "created_at": 0.0, "consumed": False,
    }
    result = gate.decide(record, "apr_orphan0000", "owner", True)
    assert result["ok"] is False
    assert gate.workflow.status("apr_orphan0000") is None
    assert record["total_approved"] == 0
