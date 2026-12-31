"""权限中心真实后端测试（D 线第 3 步，SPEC §3）。

覆盖：八大类逐项、模式（inherit/all_open/readonly/custom/template）、
一键全部开放确认/范围/撤销/暂停、审批独立维度含 auto_all、
保留边界不可放宽、evaluate 双轴四组合、聊天审批卡全流程、
RBAC 镜像、审计、API 端点。
"""

from __future__ import annotations

import pytest

from src.permission_center.service import (
    CATEGORIES,
    PermissionCenterService,
    PermissionValidationError,
    empty_grants,
)
from src.permission_center.store import PermissionCenterStore
from src.workbench.agent_registry import WorkbenchAgentRegistry
from src.workbench.store import WorkbenchStore


def _agent_registry(tmp_path):
    """W1: 权威注册表——临时 workbench 库里建真实 Bot 行。"""
    db = str(tmp_path / "workbench.db")
    registry = WorkbenchAgentRegistry(db)
    store = WorkbenchStore(db)
    for agent_id in ("agent-1", "agent-new", "a1"):
        if not registry.exists(agent_id):
            store.create_bot("alice", {"id": agent_id, "name": agent_id})
    return registry


@pytest.fixture()
def svc(tmp_path):
    store = PermissionCenterStore(str(tmp_path / "perm.db"))
    return PermissionCenterService(
        store=store, agent_exists=_agent_registry(tmp_path).exists)


def test_default_inherit_denied(svc):
    view = svc.get_agent_permission("agent-1")
    assert view["mode"] == "inherit_global"
    assert view["counts"]["granted"] == 0
    r = svc.evaluate("agent-1", "filesystem", "read")
    assert r["allowed"] is False
    assert r["capability_state"] == "denied"


def test_custom_grants_evaluate_allow(svc):
    grants = empty_grants()
    grants["filesystem"]["read"] = "granted"
    svc.set_agent_permission("agent-1", "custom", grants=grants)
    r = svc.evaluate("agent-1", "filesystem", "read")
    assert r["allowed"] is True and r["capability_state"] == "granted"
    r2 = svc.evaluate("agent-1", "filesystem", "delete")
    assert r2["allowed"] is False


def test_grant_all_requires_confirmation(svc):
    preview = svc.grant_all("agent-1", confirm=False)
    assert preview["requires_confirmation"] is True
    assert preview["counts"]["available"] == sum(len(v) for v in CATEGORIES.values())
    # 未确认不生效
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is False
    done = svc.grant_all("agent-1", confirm=True)
    assert done["mode"] == "all_open"
    assert done["counts"]["granted"] == done["counts"]["available"]
    assert svc.evaluate("agent-1", "computer_terminal", "exec_command")["allowed"]


def test_revoke_all_and_pause(svc):
    svc.grant_all("agent-1", confirm=True)
    svc.revoke_all("agent-1")
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is False
    svc.grant_all("agent-1", confirm=True)
    svc.set_paused("agent-1", True)
    r = svc.evaluate("agent-1", "filesystem", "read")
    assert r["allowed"] is False and "暂停" in r["reason"]
    svc.set_paused("agent-1", False)
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is True


def test_readonly_mode(svc):
    svc.set_agent_permission("agent-1", "readonly")
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is True
    assert svc.evaluate("agent-1", "filesystem", "delete")["allowed"] is False
    assert svc.evaluate("agent-1", "communication", "send_email")["allowed"] is False


def test_template_with_overrides(svc):
    grants = empty_grants()
    grants["filesystem"]["read"] = "granted"
    profile = svc.create_profile("研究员", grants=grants)
    svc.set_agent_permission("agent-1", "template",
                             profile_id=profile["profile_id"])
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is True
    override = empty_grants()
    override["filesystem"]["read"] = "denied"
    svc.set_agent_permission("agent-1", "template",
                             profile_id=profile["profile_id"], grants=override)
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is False


def test_unconnected_category_not_counted(tmp_path):
    store = PermissionCenterStore(str(tmp_path / "perm.db"))
    svc = PermissionCenterService(
        store=store, availability={"external_mcp": False},
        agent_exists=_agent_registry(tmp_path).exists)
    done = svc.grant_all("agent-1", confirm=True)
    assert done["counts"]["available"] < done["counts"]["total"]
    assert done["grants"]["external_mcp"]["call_tool"] == "unconnected"
    r = svc.evaluate("agent-1", "external_mcp", "call_tool")
    assert r["allowed"] is False and r["capability_state"] == "unconnected"


def test_approval_auto_all_but_reserved_still_asks(svc):
    svc.grant_all("agent-1", confirm=True)
    svc.set_agent_approval("agent-1", mode="auto_all")
    r = svc.evaluate("agent-1", "filesystem", "delete", operation_type="delete")
    assert r["allowed"] is True and r["requires_approval"] is False
    for op in ("payment", "purchase", "contract", "spending", "credential",
               "api_key", "付款"):
        r = svc.evaluate("agent-1", "data_management", "modify",
                         operation_type=op)
        assert r["requires_approval"] is True, op
        assert r["reserved_boundary"] is True
        assert r["approver"] == "hughes"


def test_reserved_rule_auto_rejected(svc):
    with pytest.raises(PermissionValidationError):
        svc.set_agent_approval("agent-1", mode="auto_all",
                               rules={"payment": "auto"})
    with pytest.raises(PermissionValidationError):
        svc.create_policy("坏策略", mode="auto_all", rules={"credential": "auto"})


def test_approval_modes_ask_all_and_risky(svc):
    svc.grant_all("agent-1", confirm=True)
    svc.set_agent_approval("agent-1", mode="ask_all")
    r = svc.evaluate("agent-1", "filesystem", "read")
    assert r["allowed"] is True and r["requires_approval"] is True
    svc.set_agent_approval("agent-1", mode="ask_risky")
    assert svc.evaluate("agent-1", "filesystem", "read")["requires_approval"] is False
    assert svc.evaluate("agent-1", "filesystem", "delete")["requires_approval"] is True


def test_approval_rule_deny_blocks(svc):
    svc.grant_all("agent-1", confirm=True)
    svc.set_agent_approval("agent-1", mode="auto_all",
                           rules={"deploy": "deny"})
    r = svc.evaluate("agent-1", "development", "deploy", operation_type="deploy")
    assert r["allowed"] is False


def test_policy_entity_binding(svc):
    policy = svc.create_policy("全部开放策略", mode="auto_all")
    svc.set_agent_approval("agent-1", policy_id=policy["policy_id"])
    view = svc.get_agent_approval("agent-1")
    assert view["mode"] == "auto_all" and view["source"] == "policy"


def test_approval_request_card_flow(svc):
    svc.grant_all("agent-1", confirm=True)
    svc.set_agent_approval("agent-1", mode="auto_all")
    r = svc.evaluate("agent-1", "data_management", "modify",
                     operation_type="payment", create_request=True,
                     session_id="sess-1", title="支付供应商货款")
    assert r["requires_approval"] is True
    card = r["approval_request"]["card"]
    assert card["type"] == "approval_request"
    assert card["reserved_boundary"] is True
    assert card["actions"] == ["approve", "reject"]
    pending = svc.list_approval_requests(agent_id="agent-1", status="pending")
    assert len(pending) == 1
    decided = svc.decide_approval_request(card["request_id"], True, note="同意")
    assert decided["status"] == "approved"
    with pytest.raises(Exception):
        svc.decide_approval_request(card["request_id"], True)


def test_approval_decider_must_be_hughes(svc):
    req = svc.create_approval_request("agent-1", "测试审批",
                                      operation_type="payment")
    with pytest.raises(PermissionValidationError):
        svc.decide_approval_request(req["request_id"], True,
                                    decided_by="agent-1")


def test_global_default_inherited(svc):
    grants = empty_grants()
    grants["browser_network"]["search"] = "granted"
    svc.set_global_default(grants=grants, approval_mode="auto_all")
    assert svc.evaluate("agent-new", "browser_network", "search")["allowed"] is True
    assert svc.get_agent_approval("agent-new")["mode"] == "auto_all"


def test_approval_tier_four_levels_persist_and_gate(svc, tmp_path):
    svc.grant_all("agent-1", confirm=True)
    view = svc.get_global_default()
    assert view["approval_tier"] == "ask_first"
    assert view["approval_tier_set"] is False
    # 先询问:高风险问、安全不问
    svc.set_global_default(approval_tier="ask_first")
    assert svc.evaluate("agent-1", "filesystem", "read")[
        "requires_approval"] is False
    assert svc.evaluate("agent-1", "filesystem", "delete")[
        "requires_approval"] is True
    for tier in ("run_all", "never_ask", "purchase_always"):
        out = svc.set_global_default(approval_tier=tier)
        assert out["approval_tier"] == tier
        assert out["approval_tier_set"] is True
        assert out["approval_mode"] == "auto_all"
        # B-06 后三档语义分开:run_all 删除仍确认,其余两档删除自动;
        # 敏感第六类与保留边界三档恒问(见下方断言)。
        assert svc.evaluate("agent-1", "filesystem", "delete")[
            "requires_approval"] is (tier == "run_all")
        r = svc.evaluate("agent-1", "communication", "send_email")
        assert r["requires_approval"] is True
        assert r["sensitive_boundary"] is True
        r = svc.evaluate("agent-1", "development", "publish")
        assert r["requires_approval"] is True
        r = svc.evaluate("agent-1", "data_management", "modify",
                         operation_type="purchase")
        assert r["requires_approval"] is True
        assert r["reserved_boundary"] is True
    # 重启保留档位
    svc2 = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=_agent_registry(tmp_path).exists)
    assert svc2.get_global_default()["approval_tier"] == "purchase_always"
    assert svc2.get_agent_approval("agent-new")["approval_tier"] == \
        "purchase_always"


def test_approval_tier_semantics_distinct_b06(svc):
    """B-06:后三档不再同映射 auto_all,各自真行为差异。

    矩阵(均 grant_all 后 evaluate):
    - delete: ask_first 问 / run_all 问 / purchase_always 自动 /
      never_ask 自动
    - exec_command(高风险非不可逆): ask_first 问 / 其余自动
    - 逐项 ask 规则(exec_command): run_all、purchase_always 仍问,
      never_ask 被档位覆盖不问
    - deny 规则:四档全阻断(never_ask 不覆盖 deny)
    - 敏感 send_email / 保留 purchase:四档恒问
    """
    svc.grant_all("agent-1", confirm=True)

    def asks(category, action, **kw):
        return svc.evaluate("agent-1", category, action, **kw)[
            "requires_approval"]

    expected_delete = {"ask_first": True, "run_all": True,
                       "purchase_always": False, "never_ask": False}
    expected_exec = {"ask_first": True, "run_all": False,
                     "purchase_always": False, "never_ask": False}
    for tier in expected_delete:
        svc.set_global_default(approval_tier=tier)
        assert asks("filesystem", "delete") is expected_delete[tier], tier
        assert asks("computer_terminal", "exec_command") is \
            expected_exec[tier], tier
        assert asks("communication", "send_email") is True, tier
        assert asks("data_management", "modify",
                    operation_type="purchase") is True, tier
    # 逐项 ask 规则:仅 never_ask 覆盖
    for tier, expected in (("run_all", True), ("purchase_always", True),
                           ("never_ask", False)):
        svc.set_global_default(approval_tier=tier,
                               approval_rules={"exec_command": "ask"})
        assert asks("computer_terminal", "exec_command") is expected, tier
    # run_all 的 delete 确认优先于逐项 auto 规则(fail-closed)
    svc.set_global_default(approval_tier="run_all",
                           approval_rules={"delete": "auto"})
    assert asks("filesystem", "delete") is True
    # deny 四档全阻断,never_ask 不覆盖
    for tier in expected_delete:
        svc.set_global_default(approval_tier=tier,
                               approval_rules={"exec_command": "deny"})
        r = svc.evaluate("agent-1", "computer_terminal", "exec_command")
        assert r["allowed"] is False, tier
        assert r["approval_denied"] is True, tier


def test_approval_tier_invalid_and_sensitive_auto_rejected(svc):
    with pytest.raises(PermissionValidationError):
        svc.set_global_default(approval_tier="yolo")
    with pytest.raises(PermissionValidationError):
        svc.set_global_default(approval_tier="never_ask",
                               approval_mode="ask_all")
    with pytest.raises(PermissionValidationError):
        svc.set_agent_approval("agent-1", mode="auto_all",
                               rules={"send_email": "auto"})
    with pytest.raises(PermissionValidationError):
        svc.create_policy("坏策略", mode="auto_all",
                          rules={"publish": "auto"})


def test_sensitive_still_asks_under_agent_auto_all(svc):
    svc.grant_all("agent-1", confirm=True)
    svc.set_agent_approval("agent-1", mode="auto_all")
    r = svc.evaluate("agent-1", "communication", "send_message")
    assert r["allowed"] is True and r["requires_approval"] is True
    assert r["sensitive_boundary"] is True


def test_audit_recorded(svc):
    svc.grant_all("agent-1", confirm=True)
    svc.evaluate("agent-1", "filesystem", "read")
    kinds = [e["kind"] for e in svc.list_audit(agent_id="agent-1")]
    assert "permission_grant_all" in kinds
    assert "evaluate" in kinds


def test_no_rbac_mirror_single_write_surface(tmp_path):
    """B-05 负断言：镜像符号不存在、旧引擎不可导入、唯一写面仍工作。"""
    import importlib

    import pytest as _pytest

    assert not hasattr(PermissionCenterService, "_mirror_rbac")
    for mod in ("src.security.rbac", "src.security.rbac_store",
                "src.security.abac", "src.security.authorization"):
        with _pytest.raises(ModuleNotFoundError):
            importlib.import_module(mod)
    store = PermissionCenterStore(str(tmp_path / "perm.db"))
    svc = PermissionCenterService(
        store=store, agent_exists=_agent_registry(tmp_path).exists)
    svc.grant_all("agent-1", confirm=True)
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is True
    svc.revoke_all("agent-1")
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is False
    kinds = [e["kind"] for e in svc.list_audit(agent_id="agent-1")]
    assert "rbac_mirror_failed" not in kinds


def test_persistence_across_restart(tmp_path):
    db = str(tmp_path / "perm.db")
    exists = _agent_registry(tmp_path).exists
    svc = PermissionCenterService(
        store=PermissionCenterStore(db), agent_exists=exists)
    svc.grant_all("agent-1", confirm=True)
    svc.set_agent_approval("agent-1", mode="auto_all")
    svc2 = PermissionCenterService(
        store=PermissionCenterStore(db), agent_exists=exists)
    assert svc2.evaluate("agent-1", "filesystem", "read")["allowed"] is True
    assert svc2.get_agent_approval("agent-1")["mode"] == "auto_all"


def test_api_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_PERMISSION_CENTER_DB", str(tmp_path / "api.db"))
    _agent_registry(tmp_path)
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway import permission_center_api as api
    api._service = None
    app = FastAPI()
    app.include_router(api.router)
    # fullaudit-F3: 端点带账号门控，裸路由测试注入根账号上下文。
    from src.gateway.account_context import (AccountContext,
                                             _standalone_node,
                                             require_account_principal)
    app.dependency_overrides[require_account_principal] = lambda: AccountContext(
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    client = TestClient(app)

    r = client.post("/api/v2/agents/a1/permission-profile/grant-all",
                    json={"confirm": False})
    assert r.status_code == 200 and r.json()["requires_confirmation"] is True
    r = client.post("/api/v2/agents/a1/permission-profile/grant-all",
                    json={"confirm": True})
    assert r.status_code == 200 and r.json()["mode"] == "all_open"
    r = client.put("/api/v2/agents/a1/approval-policy",
                   json={"mode": "auto_all"})
    assert r.status_code == 200
    r = client.post("/api/v2/permissions/evaluate", json={
        "agent_id": "a1", "category": "data_management", "action": "modify",
        "operation_type": "payment", "create_request": True,
        "session_id": "s1", "title": "付款审批"})
    body = r.json()
    assert body["requires_approval"] is True
    assert body["reserved_boundary"] is True
    req_id = body["approval_request"]["request_id"]
    r = client.get("/api/v2/approval-requests",
                   params={"agent_id": "a1", "status": "pending"})
    assert len(r.json()) == 1
    r = client.post(f"/api/v2/approval-requests/{req_id}/approve",
                    json={"note": "批"})
    assert r.json()["status"] == "approved"
    r = client.post("/api/v2/agents/a1/permission-profile/revoke-all")
    assert r.json()["counts"]["granted"] == 0
    r = client.get("/api/v2/permissions/audit", params={"agent_id": "a1"})
    assert len(r.json()) >= 3
    api._service = None
