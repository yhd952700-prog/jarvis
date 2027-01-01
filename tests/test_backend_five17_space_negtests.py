"""后端融合第十七批分片 A：Space 负测扩面（员工管理面/技能绑定面）。

新面（避十六批 events/dashboard/roster/usage、十五批 workbench/
chat/cross-device 及任务书已修面）：
1. ai_management 员工面（GET /v1/employees 列表/计数/stats）与
   employees_ext（export/copy/budget/model 等）只认 owner/子树——
   祖先非成员见甲 Space 员工名与计数、被移出成员 owner 本人仍可
   导出/复制/改预算甲员工（roster 名册十六批已门，本面未门）。
2. skills 绑定面（GET /v1/skills/bindings、/{id}/bindings、列表
   used_by/related_employees）任一已认证成员见全集——非成员见甲
   Space 员工绑定名与计数，被移出成员仍见。
修法收敛 space_guard.agent_space_member_ok 单权威；不可见中性
404/列表剔除零副作用，root/成员/无 Space legacy 口径不回退。
真实 CompanySpaceStore / EmployeeStore / SkillBindingStore / HTTP，
无业务 Mock。
"""
from __future__ import annotations

import json
from urllib.parse import quote

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import ai_management
from src.gateway.ai_management import GoalViewer
from src.gateway.policy import require_admin_principal, require_human_principal
from src.gateway.skills import router as skills_router
from src.kernels.identity import get_identity_manager


def _viewer(principal, subtree, root=False):
    return GoalViewer(principal=principal, subtree=tuple(subtree),
                      is_root=root)


BOSS = _viewer("boss", ["boss", "manager", "alice", "dave"], root=True)
MANAGER = _viewer("manager", ["manager", "alice"])
ALICE = _viewer("alice", ["alice"])
DAVE = _viewer("dave", ["dave"])


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    _reset_company_space_store()
    # AIStateManager 单例缓存 _employee_store 路径（首个用例的
    # tmp 工作区）；不复位则同 shard 前序用例的空库顶替本夹具
    # 员工文件，列表全空/正对照 export 404（CI 53184780013，
    # 与 five18/19/24 夹具同口径）。
    ai_management.AIStateManager._instance = None
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("manager", "alice", "dave"):
        manager.register_self_service_account(name)
    store = get_company_space_store()
    company = store.create_company("公司A", owner="alice")
    store.add_member(company["space_id"], "dave", "member", actor="alice")
    store.bind_bot("bot-a", company["company_id"])
    store.bind_bot("bot-d", company["company_id"])
    ws = tmp_path / "ws"
    ws.mkdir(parents=True, exist_ok=True)
    employees = {
        "甲公司机密员工": {"name": "甲公司机密员工", "employee_id": "bot-a",
                           "owner_account_id": "alice", "agents": [],
                           "tasks": [], "default_capabilities": ["file_write"],
                           "system_prompts": {}},
        "乙成员机密员工": {"name": "乙成员机密员工", "employee_id": "bot-d",
                           "owner_account_id": "dave", "agents": [],
                           "tasks": [], "default_capabilities": ["file_write"],
                           "system_prompts": {}},
        "无空间员工": {"name": "无空间员工", "employee_id": "bot-legacy",
                       "owner_account_id": "alice", "agents": [],
                       "tasks": [], "default_capabilities": ["file_write"],
                       "system_prompts": {}},
    }
    (ws / "jarvis_employees.json").write_text(
        json.dumps({"version": 1, "employees": employees},
                   ensure_ascii=False), encoding="utf-8")
    (ws / "jarvis_skills.json").write_text(json.dumps({
        "version": 1,
        "skills": {"skill-1": {
            "id": "skill-1", "name": "甲技能", "description": "d",
            "capabilities": ["file_write"], "enabled": True,
            "created_at": "2026-12-19T00:00:00Z",
            "updated_at": "2026-12-19T00:00:00Z"}},
    }, ensure_ascii=False), encoding="utf-8")
    (ws / "jarvis_skill_bindings.json").write_text(json.dumps({
        "version": 1,
        "bindings": [
            {"skill_id": "skill-1", "employee": "甲公司机密员工",
             "employee_id": "bot-a", "created_at": "2026-12-19T00:00:01Z"},
            # 旧行无 employee_id：按唯一名解析同样须门。
            {"skill_id": "skill-1", "employee": "乙成员机密员工",
             "created_at": "2026-12-19T00:00:02Z"},
            {"skill_id": "skill-1", "employee": "无空间员工",
             "employee_id": "bot-legacy",
             "created_at": "2026-12-19T00:00:03Z"},
        ],
    }, ensure_ascii=False), encoding="utf-8")
    holder = {"viewer": BOSS}
    app = FastAPI()
    app.include_router(ai_management.router)
    app.include_router(skills_router)
    app.dependency_overrides[ai_management._goal_viewer] = (
        lambda: holder["viewer"])
    # viewer write sweep 后 employees_ext 写路由经 _goal_write_viewer；
    # 夹具以 holder 注入成员本人，须同 override，否则无令牌 401
    # 而非 Space 中性 404。
    app.dependency_overrides[ai_management._goal_write_viewer] = (
        lambda: holder["viewer"])
    app.dependency_overrides[require_human_principal] = (
        lambda: holder["viewer"].principal)
    app.dependency_overrides[require_admin_principal] = (
        lambda: holder["viewer"].principal)
    yield {"holder": holder, "client": TestClient(app),
           "space_id": company["space_id"], "store": store, "ws": ws}
    _reset_company_space_store()
    ai_management.AIStateManager._instance = None


def _as(env, viewer):
    env["holder"]["viewer"] = viewer


def _employee_names(env):
    body = env["client"].get("/v1/employees").json()
    names = [e["name"] for e in body["employees"]]
    assert body["employee_count"] == len(names), body
    return names, body


def test_employees_list_ancestor_and_removed_owner_gated(env):
    # 祖先非成员：不见甲员工名，legacy 员工仍在。
    _as(env, MANAGER)
    names, _ = _employee_names(env)
    assert "甲公司机密员工" not in names, names
    assert "无空间员工" in names, names
    # 正对照：alice 成员、boss root 含甲员工。
    _as(env, ALICE)
    names, _ = _employee_names(env)
    assert "甲公司机密员工" in names, names
    _as(env, BOSS)
    names, _ = _employee_names(env)
    assert "甲公司机密员工" in names, names
    # 被移出成员 owner 本人：乙员工从列表消失。
    _as(env, DAVE)
    names, _ = _employee_names(env)
    assert "乙成员机密员工" in names, names
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    names, _ = _employee_names(env)
    assert "乙成员机密员工" not in names, names


def test_employees_ext_export_copy_budget_zero_side_effect(env):
    c = env["client"]
    a = quote("甲公司机密员工")
    d = quote("乙成员机密员工")
    # 祖先非成员：export/copy 中性 404，零新员工落盘。
    _as(env, MANAGER)
    assert c.get(f"/v1/employees/{a}/export").status_code == 404
    before = (env["ws"] / "jarvis_employees.json").read_text(
        encoding="utf-8")
    r = c.post(f"/v1/employees/{a}/copy", json={"name": "甲副本"})
    assert r.status_code == 404, r.text
    assert (env["ws"] / "jarvis_employees.json").read_text(
        encoding="utf-8") == before
    # 正对照：alice 成员 export 可达。
    _as(env, ALICE)
    assert c.get(f"/v1/employees/{a}/export").status_code == 200
    # 被移出成员 owner 本人：export/预算写中性 404 零副作用。
    _as(env, DAVE)
    assert c.get(f"/v1/employees/{d}/export").status_code == 200
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    assert c.get(f"/v1/employees/{d}/export").status_code == 404
    r = c.put(f"/v1/employees/{d}/budget",
              json={"enabled": True, "calls_limit": 1})
    assert r.status_code == 404, r.text
    assert c.get(f"/v1/employees/{d}/budget").status_code == 404


def test_skill_bindings_space_gated_counts(env):
    c = env["client"]
    # 祖先非成员：绑定全集只剩 legacy，计数同步；used_by/related 同门。
    _as(env, MANAGER)
    body = c.get("/v1/skills/bindings").json()
    names = [b["employee"] for b in body["bindings"]]
    assert names == ["无空间员工"], names
    assert body["total"] == 1, body
    body = c.get("/v1/skills/skill-1/bindings").json()
    assert body["total"] == 1, body
    skills = c.get("/v1/skills").json()["skills"]
    item = next(s for s in skills if s["id"] == "skill-1")
    assert item["used_by"] == ["无空间员工"], item
    assert "甲公司机密员工" not in (item["related_employees"] or []), item
    assert "乙成员机密员工" not in (item["related_employees"] or []), item
    # 正对照：alice 成员、boss root 见全部绑定。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = c.get("/v1/skills/bindings").json()
        assert body["total"] == 3, body
    # 被移出成员：甲乙绑定（含无 id 旧行）消失，只剩 legacy。
    _as(env, DAVE)
    assert c.get("/v1/skills/bindings").json()["total"] == 3
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    body = c.get("/v1/skills/bindings").json()
    assert [b["employee"] for b in body["bindings"]] == ["无空间员工"], body
    assert body["total"] == 1, body
    # 写面同门：祖先非成员 bind/unbind 甲员工中性 404 零副作用。
    _as(env, MANAGER)
    r = c.post("/v1/skills/skill-1/bind", json={"employee": "甲公司机密员工"})
    assert r.status_code == 404, r.text
    r = c.delete("/v1/skills/skill-1/bind/" + quote("甲公司机密员工"))
    assert r.status_code == 404, r.text
    _as(env, ALICE)
    assert c.get("/v1/skills/bindings").json()["total"] == 3
