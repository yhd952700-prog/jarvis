"""P1 B线回归：保留边界并集判定 / 审批参数指纹 / 审计actor透传。

审计 JOURNAL-fullcode-audit-20261218 后端P1第2、3、4项。
"""
from __future__ import annotations

import pytest

from src.permission_center.runtime_gate import check_tool, map_tool
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.workbench.agent_registry import WorkbenchAgentRegistry
from src.workbench.store import WorkbenchStore


@pytest.fixture()
def svc(tmp_path):
    db = str(tmp_path / "workbench.db")
    registry = WorkbenchAgentRegistry(db)
    store = WorkbenchStore(db)
    if not registry.exists("agent-1"):
        store.create_bot("alice", {"id": "agent-1", "name": "agent-1"})
    return PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=registry.exists)


# ---- 1. 自报 operation_type 只许升级不许降级 ----

def test_declared_read_cannot_downgrade_delete_tool():
    category, action, operation = map_tool(
        "uninstall_skill_package", args={"operation_type": "read"})
    assert operation == "delete"
    assert action == "delete"


def test_declared_read_cannot_downgrade_payment_tool():
    _c, _a, operation = map_tool(
        "pay_invoice", args={"operation_type": "read", "amount": 10})
    assert operation == "payment"


def test_declared_read_cannot_downgrade_exec_tool():
    _c, _a, operation = map_tool(
        "python_compute", args={"operation_type": "read", "code": "x"})
    assert operation == "exec_command"


def test_declared_reserved_still_upgrades_read_tool():
    _c, _a, operation = map_tool(
        "read_file", args={"operation_type": "payment", "path": "a"})
    assert operation == "payment"


def test_check_tool_self_declared_read_payment_still_reserved(svc):
    svc.grant_all("agent-1", confirm=True)
    decision = check_tool(
        "agent-1", "pay_invoice",
        args={"operation_type": "read", "amount": 10, "to": "vendor-a"},
        service=svc)
    assert decision["reserved_boundary"] is True
    assert decision["decision"] == "awaiting_approval"


# ---- 2. 审批绑参数指纹：批A不可消费B，同参可消费 ----

def _approved_delete(svc, path):
    req = svc.create_approval_request(
        agent_id="agent-1", title="删文件", category="filesystem",
        action="delete", operation_type="delete",
        args={"path": path}, actor="bot:agent-1")
    svc.decide_approval_request(req["request_id"], True)
    return req


def test_approved_delete_a_cannot_consume_delete_b(svc):
    _approved_delete(svc, "/data/a.txt")
    consumed = svc.consume_approved_request(
        "agent-1", "filesystem", "delete", "delete",
        args={"path": "/data/b.txt"})
    assert consumed is None


def test_approved_delete_same_args_consumes_once(svc):
    _approved_delete(svc, "/data/a.txt")
    consumed = svc.consume_approved_request(
        "agent-1", "filesystem", "delete", "delete",
        args={"path": "/data/a.txt"})
    assert consumed is not None
    again = svc.consume_approved_request(
        "agent-1", "filesystem", "delete", "delete",
        args={"path": "/data/a.txt"})
    assert again is None


def test_check_tool_approved_a_retry_b_creates_new_card(svc):
    svc.grant_all("agent-1", confirm=True)
    first = check_tool("agent-1", "uninstall_skill_package",
                       args={"skill_id": "pkg-a"}, service=svc)
    assert first["decision"] == "awaiting_approval"
    svc.decide_approval_request(
        first["approval_request"]["request_id"], True)
    other = check_tool("agent-1", "uninstall_skill_package",
                       args={"skill_id": "pkg-b"}, service=svc)
    assert other["decision"] == "awaiting_approval"
    assert other["approval_request"]["request_id"] != \
        first["approval_request"]["request_id"]
    same = check_tool("agent-1", "uninstall_skill_package",
                      args={"skill_id": "pkg-a"}, service=svc)
    assert same["decision"] == "allow"


def test_card_target_summary_redacts_secret(svc):
    req = svc.create_approval_request(
        agent_id="agent-1", title="付款", category="browser_network",
        action="upload", operation_type="payment",
        args={"amount": 10, "to": "vendor-a",
              "api_key": "sk-live-SECRETVALUE"},
        actor="bot:agent-1")
    blob = str(req)
    assert "vendor-a" in blob
    assert "SECRETVALUE" not in blob
    audit_blob = str(svc.list_audit(agent_id="agent-1"))
    assert "SECRETVALUE" not in audit_blob


# ---- 3. 审计 actor 为真实操作者 ----

def test_audit_actor_is_real_operator_not_hughes(svc):
    svc.set_agent_permission("agent-1", "readonly", actor="alice-admin")
    events = [e for e in svc.list_audit(agent_id="agent-1")
              if e["kind"] == "permission_set"]
    assert events and events[0]["actor"] == "alice-admin"


def test_audit_actor_defaults_system_annotated(svc):
    svc.set_agent_permission("agent-1", "readonly")
    events = [e for e in svc.list_audit(agent_id="agent-1")
              if e["kind"] == "permission_set"]
    assert events and events[0]["actor"] == "system"
    assert events[0]["detail"].get("actor_source") == \
        "system_default_no_context"


def test_runtime_gate_audit_actor_is_bot(svc):
    svc.grant_all("agent-1", confirm=True, actor="alice-admin")
    check_tool("agent-1", "pay_invoice",
               args={"amount": 1, "to": "vendor-a"}, service=svc)
    actors = {e["actor"] for e in svc.list_audit(agent_id="agent-1")}
    assert "bot:agent-1" in actors
    assert "runtime" not in actors


def test_gateway_passes_principal_as_actor():
    import inspect

    from src.gateway import permission_center_api as api
    src = inspect.getsource(api)
    assert "actor=_actor(context)" in src or "actor=context.principal" in src


def test_unknown_delete_tool_declared_read_still_risky():
    # 未知 MCP 工具不在映射表：工具名 delete 词元即高风险，
    # 自报 read 不许降级（ask_risky 须请示）。
    _c, _a, operation = map_tool(
        "delete_record", args={"operation_type": "read", "id": 1})
    assert operation == "delete"
    _c, _a, operation = map_tool(
        "remove_user", args={"operation_type": "read"})
    assert operation == "delete"


def test_declared_risky_alias_upgrades_read_tool():
    _c, _a, operation = map_tool(
        "read_file", args={"operation_type": "remove", "path": "a"})
    assert operation == "delete"


def test_approved_delete_a_cannot_claim_delete_b(svc):
    _approved_delete(svc, "/data/a.txt")
    claimed = svc.claim_approved_request(
        "agent-1", "filesystem", "delete", "delete", kind="tool",
        args={"path": "/data/b.txt"})
    assert claimed is None
    claimed = svc.claim_approved_request(
        "agent-1", "filesystem", "delete", "delete", kind="tool",
        args={"path": "/data/a.txt"})
    assert claimed is not None


def test_card_summary_redacts_secret_in_innocent_value(svc):
    req = svc.create_approval_request(
        agent_id="agent-1", title="调用", category="browser_network",
        action="upload", operation_type="upload",
        args={"url": "https://x.test/up?token=SECRETVALUE&to=vendor-a",
              "command": "curl -H 'Authorization: Bearer SECRETVALUE2'"},
        actor="bot:agent-1")
    blob = str(req) + str(svc.list_audit(agent_id="agent-1"))
    assert "SECRETVALUE" not in blob
    assert "vendor-a" in blob


def test_decide_actor_real_principal_and_unauthorized_rejected(svc):
    created = svc.create_approval_request(
        agent_id="agent-1", title="删文件", category="filesystem",
        action="delete", operation_type="delete",
        args={"path": "/data/c.txt"}, actor="bot:agent-1")
    with pytest.raises(Exception):
        svc.decide_approval_request(
            created["request_id"], True, decided_by="mallory")
    decided = svc.decide_approval_request(
        created["request_id"], True, decided_by="root-account",
        approver_authorized=True)
    assert decided["status"] == "approved"
    events = [e for e in svc.list_audit(agent_id="agent-1")
              if e["kind"] == "approval_approved"]
    assert any(e["actor"] == "root-account" for e in events)
    assert not any(e["actor"] == "mallory" for e in events)


# ---- 4. 止血线1缺口：复合声明/保留词元/gate off/服务层并集 ----

def test_contract_tool_declared_read_still_reserved():
    _c, _a, operation = map_tool(
        "sign_contract", args={"operation_type": "read"})
    assert operation == "contract"


def test_checkout_and_spend_tools_declared_read_still_reserved():
    assert map_tool("checkout_cart",
                    args={"operation_type": "read"})[2] == "payment"
    assert map_tool("spend_budget",
                    args={"operation_type": "read"})[2] == "spending"
    assert map_tool("read_credential",
                    args={"operation_type": "read"})[2] == "credential"


def test_compound_declared_upgrades_read_tool():
    assert map_tool("read_file", args={
        "operation_type": "make_payment"})[2] == "payment"
    assert map_tool("read_file", args={
        "operation_type": "payment.execute"})[2] == "payment"
    assert map_tool("read_file", args={
        "operation_type": "delete_record"})[2] == "delete"


def test_reserved_declaration_cannot_hide_in_second_key():
    _c, _a, operation = map_tool("read_file", args={
        "operation_type": "read", "action_type": "contract"})
    assert operation == "contract"


def test_check_tool_contract_declared_read_creates_card(svc):
    svc.grant_all("agent-1", confirm=True)
    decision = check_tool(
        "agent-1", "sign_contract",
        args={"operation_type": "read", "party": "vendor-a"},
        service=svc)
    assert decision["reserved_boundary"] is True
    assert decision["decision"] == "awaiting_approval"
    assert decision["approval_request"]["request_id"]


def test_gate_off_reserved_still_creates_card(svc, monkeypatch):
    monkeypatch.setenv("JARVIS_PERMISSION_RUNTIME_GATE", "off")
    svc.grant_all("agent-1", confirm=True)
    decision = check_tool(
        "agent-1", "pay_invoice",
        args={"operation_type": "read", "amount": 10, "to": "vendor-a"},
        service=svc)
    assert decision["decision"] == "awaiting_approval"
    assert decision["reserved_boundary"] is True
    allowed = check_tool(
        "agent-1", "read_file", args={"path": "a.txt"}, service=svc)
    assert allowed["decision"] == "allow"


def test_service_evaluate_compound_operation_is_reserved(svc):
    svc.grant_all("agent-1", confirm=True)
    result = svc.evaluate(
        "agent-1", "browser_network", "upload",
        operation_type="make_payment")
    assert result["operation_type"] == "payment"
    assert result["reserved_boundary"] is True
    assert result["requires_approval"] is True


def test_service_create_request_compound_contract_reserved(svc):
    req = svc.create_approval_request(
        agent_id="agent-1", title="签合同", category="browser_network",
        action="upload", operation_type="sign_contract",
        args={"party": "vendor-a"}, actor="bot:agent-1")
    assert req["operation_type"] == "contract"
    assert req["reserved"] in (1, True)
    assert req["card"]["reserved_boundary"] is True
