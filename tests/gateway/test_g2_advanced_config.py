"""G2 高级设置六组 + 真保存闭环测试。

覆盖：六组创建/编辑同一规则落库读回、重启（重开 store）保留、
Memory 越权拒绝、保留边界不可绕、Provider 手填假 ID 拒绝、
协作同 Space 校验与撤销即失效、预算软提醒不中断、Skill 关闭判定。
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.workbench.advanced_config import (
    AdvancedConfigError,
    budget_status,
    collaboration_allowed,
    memory_visible_to,
    skill_enabled,
    validate_advanced_config,
)
from src.workbench.store import RegistryFieldError, WorkbenchStore, _reset_workbench_store

PASSWORD = "g2-advanced-config-password-1"
ALICE = ["alice"]


def _cfg(**over):
    cfg = {
        "identity": {"position": "盯竞品", "collaboration_role": "lead"},
        "model_memory": {"provider_id": "",
                         "memory": {"private": True, "department_shared": True,
                                    "space_knowledge": False,
                                    "company_knowledge": False}},
        "skills_tools": {"disabled_skills": ["财务核算"], "plugins_enabled": False,
                         "mcp_enabled": True,
                         "tool_categories": {"browser": True, "terminal": False}},
        "security": {"permission_profile": "custom", "approval_policy": "auto_all"},
        "collaboration": {"mode": "same_space", "peer_agent_ids": [],
                          "notifications": {"completed": True, "blocked": True,
                                            "approval": False, "budget": True}},
        "budget": {"soft_limit_usd": 20, "warn_at_ratio": 0.8,
                   "monthly_token_limit": 100000, "model_resource_note": "优先便宜模型"},
    }
    cfg.update(over)
    return cfg


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


def test_six_groups_create_patch_restart_roundtrip(store, tmp_path):
    bot = store.create_bot("alice", {
        "name": "研究员", "department": "增长", "advanced_config": _cfg()})
    cfg = bot["advanced_config"]
    assert cfg["identity"]["collaboration_role"] == "lead"
    assert cfg["skills_tools"]["disabled_skills"] == ["财务核算"]
    assert cfg["security"]["reserved_boundary"] == [
        "payment", "purchase", "contract", "spending", "credential"]
    assert bot["memory_scope"] == "department"
    # 编辑同一规则
    cfg2 = _cfg(budget={"soft_limit_usd": 5, "warn_at_ratio": 0.5})
    updated = store.update_bot(ALICE, bot["id"], {"advanced_config": cfg2})
    assert updated["advanced_config"]["budget"]["soft_limit_usd"] == 5
    # 重启保留：重开 store 读回真值
    reopened = WorkbenchStore(str(tmp_path / "workbench.db")).get_bot(ALICE, bot["id"])
    assert reopened["advanced_config"]["budget"]["soft_limit_usd"] == 5
    assert reopened["advanced_config"]["identity"]["position"] == "盯竞品"


def test_memory_exceeds_scope_rejected(store):
    with pytest.raises(RegistryFieldError):
        store.create_bot("alice", {"name": "x", "advanced_config": _cfg()})  # 无部门却部门共享
    cfg = _cfg(model_memory={"provider_id": "", "memory": {
        "private": True, "department_shared": False,
        "space_knowledge": True, "company_knowledge": False}})
    with pytest.raises(RegistryFieldError):
        store.create_bot("alice", {"name": "y", "department": "增长",
                                   "advanced_config": cfg})  # 无 Space 却 Space 知识


def test_legacy_memory_scope_column_converges_without_department(store):
    """旧列路径 department 无部门：有效配置收敛 private 不越权，
    列值保留；网关首位注入的 identity-only 配置同理且角色不丢。
    显式 memory 越权仍由 test_memory_exceeds_scope_rejected 锁定 422。"""
    bot = store.create_bot("alice", {
        "name": "旧路径", "memory_scope": "department",
        "advanced_config": {"identity": {"collaboration_role": "chief",
                                         "is_chief": True}}})
    assert bot["memory_scope"] == "department"
    mem = bot["advanced_config"]["model_memory"]["memory"]
    assert mem == {"private": True, "department_shared": False,
                   "space_knowledge": False, "company_knowledge": False}
    assert bot["advanced_config"]["identity"]["collaboration_role"] == "chief"


def test_department_memory_scope_with_department_passes(store):
    """有部门归属正例：department 范围真通，配置真共享。"""
    bot = store.create_bot("alice", {
        "name": "有部门", "department": "增长",
        "memory_scope": "department"})
    assert bot["memory_scope"] == "department"
    assert bot["advanced_config"]["model_memory"]["memory"][
        "department_shared"] is True


def test_reserved_boundary_cannot_bypass():
    with pytest.raises(AdvancedConfigError):
        validate_advanced_config(
            {"security": {"approval_policy": "auto_all",
                          "reserved_auto_approve": True}},
            department="增长")
    with pytest.raises(AdvancedConfigError):
        validate_advanced_config(
            {"security": {"reserved_boundary": ["payment"]}}, department="增长")
    with pytest.raises(AdvancedConfigError):
        validate_advanced_config({"budget": {"hard_stop": True}}, department="增长")


def test_collaboration_revoke_immediate_and_cross_space():
    cfg = validate_advanced_config(
        {"collaboration": {"mode": "selected", "peer_agent_ids": ["bot-a"]}},
        department="增长")
    assert collaboration_allowed(cfg, "bot-a", same_space=True)
    assert not collaboration_allowed(cfg, "bot-a", same_space=False)
    revoked = validate_advanced_config(
        {"collaboration": {"mode": "selected", "peer_agent_ids": ["bot-b"]}},
        department="增长")
    assert not collaboration_allowed(revoked, "bot-a", same_space=True)


def test_memory_visibility_and_skill_and_budget_soft():
    cfg = validate_advanced_config(_cfg(), department="增长")
    assert memory_visible_to(cfg, same_department=True, same_space=True,
                             same_company=True, is_self=False)
    assert not memory_visible_to(cfg, same_department=False, same_space=True,
                                 same_company=True, is_self=False)
    assert not skill_enabled(cfg, "财务核算")
    assert skill_enabled(cfg, "市场调研")
    st = budget_status(cfg, spent_usd=999)
    assert st["level"] == "over_soft_limit" and st["blocks_work"] is False


@pytest.fixture
def env(tmp_path, monkeypatch):
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "g2-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in values.items():
        monkeypatch.setenv(k, v)
    import src.kernels.identity as identity_module
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_workbench_store()
    yield values
    _reset_workbench_store()


@pytest.fixture
def client(env):
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c


def _headers(client):
    r = client.post("/v1/accounts/register",
                    json={"principal": "boss", "password": PASSWORD})
    assert r.status_code == 200, r.text
    r = client.post("/v1/auth/login",
                    json={"principal": "boss", "secret": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_gateway_provider_handfill_rejected_and_config_saved(client):
    h = _headers(client)
    bad = _cfg(model_memory={"provider_id": "fake-handfilled-id",
                             "memory": {"private": True, "department_shared": True}})
    r = client.post("/v1/workbench/bots", headers=h, json={
        "name": "假Provider", "department": "增长", "advanced_config": bad})
    assert r.status_code == 422, r.text
    r = client.post("/v1/workbench/bots", headers=h, json={
        "name": "真保存", "department": "增长", "advanced_config": _cfg()})
    assert r.status_code == 201, r.text
    bot = r.json()["bot"]
    assert bot["advanced_config"]["budget"]["soft_limit_usd"] == 20
    # 编辑保存 + 读回后端真值
    r = client.patch(f"/v1/workbench/bots/{bot['id']}", headers=h, json={
        "advanced_config": _cfg(budget={"soft_limit_usd": 7, "warn_at_ratio": 0.9})})
    assert r.status_code == 200, r.text
    r = client.get(f"/v1/workbench/bots/{bot['id']}", headers=h)
    assert r.json()["bot"]["advanced_config"]["budget"]["soft_limit_usd"] == 7
    # 协作跨 Space/不存在对象拒绝
    r = client.patch(f"/v1/workbench/bots/{bot['id']}", headers=h, json={
        "advanced_config": _cfg(collaboration={
            "mode": "selected", "peer_agent_ids": ["bot-nonexistent"]})})
    assert r.status_code == 404, r.text


def test_first_default_chief_and_promotion_demotes_previous(client):
    """首位默认 JARVIS 总负责人；员工可升 JARVIS，原降空间主管；
    空间主管交接原降成员。"""
    h = _headers(client)
    r = client.post("/v1/workbench/bots", headers=h, json={"name": "甲"})
    assert r.status_code == 201, r.text
    a = r.json()["bot"]
    assert a["advanced_config"]["identity"]["collaboration_role"] == "chief"
    assert a["advanced_config"]["identity"]["is_chief"] is True
    assert a["advanced_config"]["identity"]["position"] == "管所有空间，向 Hughes 汇报"
    # 乙升 JARVIS -> 甲自动降空间主管
    r = client.post("/v1/workbench/bots", headers=h, json={
        "name": "乙",
        "advanced_config": {"identity": {"collaboration_role": "chief"}}})
    assert r.status_code == 201, r.text
    b = r.json()["bot"]
    assert b["advanced_config"]["identity"]["position"] == "管所有空间，向 Hughes 汇报"
    assert any("原 JARVIS 降空间主管" in x for x in r.json()["demoted_leads"])
    r = client.get(f"/v1/workbench/bots/{a['id']}", headers=h)
    ident = r.json()["bot"]["advanced_config"]["identity"]
    assert ident["collaboration_role"] == "lead"
    assert ident["is_chief"] is False
    # 丙设空间主管 -> 甲降成员；再把甲升回 JARVIS -> 乙降空间主管
    r = client.post("/v1/workbench/bots", headers=h, json={
        "name": "丙",
        "advanced_config": {"identity": {"collaboration_role": "lead"}}})
    assert r.status_code == 201, r.text
    assert r.json()["demoted_leads"] == ["甲"]
    r = client.patch(f"/v1/workbench/bots/{a['id']}", headers=h, json={
        "advanced_config": {"identity": {"collaboration_role": "chief"}}})
    assert r.status_code == 200, r.text
    assert any("原 JARVIS 降空间主管" in x for x in r.json()["demoted_leads"])
    r = client.get(f"/v1/workbench/bots/{b['id']}", headers=h)
    assert r.json()["bot"]["advanced_config"]["identity"][
        "collaboration_role"] == "lead"
    cfg = validate_advanced_config(
        {"identity": {"collaboration_role": "chief"}})
    assert cfg["identity"]["is_chief"] is True
