"""后端融合第十九批分片 A：Space 最终负测新面根修。

系统扫 gateway/api 剩余面后确认三处真缺口（避十五至十八批已修面：
workbench 员工/群聊、chat、cross-device、events、dashboard/roster、
usage、ai_management 员工、skills 绑定、org 任职、shared_threads、
goals/workflows；plans/teach/ops_console/a3m owner 面为 root-only、
org_templates 只认本人账号、calendar 无 Space 实体，登记无缺口）：
1. avatar-state 面：snapshot/单查/SSE 可见集/PUT avatar-id 只认
   owner 子树——祖先非成员见甲 Space 员工名/状态/detail/计数并可
   改其头像，被移出成员 owner 本人仍可读写；chief 聚合泄漏
   chief_bot_id 与状态。
2. org-export 面：逐账号合成 viewer（principal=目标账号）+ 知识
   scope space_id=None 全集——有 org_export 权限的祖先非成员导出
   下属甲 Space 员工/目标/知识全文与计数，被移出成员导出自己仍
   带走甲 Space 内容（导出权限不等于 Space membership）。
3. projects 面：项目容器只认 owner 子树，关联 goal 只走
   viewer.sees（owner 口径）未走十八批 goal Space 门——祖先非
   成员在列表/详情见甲 goal 标题/计数/产物路径，被移出成员
   owner 本人仍见，且删项目会解除甲 goal 关联（副作用）。
修法收敛 space_guard 单权威（agent_space_member_ok /
entity_space_member_ok + 既有 _goal_space_ok 单实现复用）；
不可见中性 404/列表剔除计数同步零副作用，root/成员/无 Space
legacy 口径不回退。真实 CompanySpaceStore/身份树/workbench
sqlite/projects+goals 落盘/知识库服务/HTTP，无业务 Mock
（embedder 为确定性本地替身，同既有知识库测试口径）。
"""
from __future__ import annotations

import io
import json
import zipfile
from typing import List

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.kernels.identity as identity_module
from src.api import avatar_state_api
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import ai_management, projects
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway.ai_management import GoalViewer
from src.gateway.org_export import build_org_export_archive
from src.knowledge.documents import KnowledgeDocumentService
from src.kernels.identity import get_identity_manager
from src.workbench.store import _reset_workbench_store, get_workbench_store


class _Embedder:
    name = "fake"
    model = "fake"

    def embed(self, texts: List[str]) -> List[List[float]]:
        return [[1.0, float(len(text) % 31)] for text in texts]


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
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_company_space_store()
    _reset_workbench_store()
    ai_management.AIStateManager._instance = None
    projects.ProjectStore._instance = None
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    manager.create_member_account(actor="boss", principal="manager",
                                  role="operator")
    manager.create_member_account(actor="manager", principal="alice",
                                  role="operator")
    manager.create_member_account(actor="boss", principal="dave",
                                  role="operator")
    store = get_company_space_store()
    company = store.create_company("公司A", owner="alice")
    store.add_member(company["space_id"], "dave", "member", actor="alice")
    store.bind_bot("bot-a", company["company_id"])
    store.bind_bot("bot-d", company["company_id"])
    wb = get_workbench_store()
    wb.create_bot("alice", {"id": "bot-a", "name": "甲公司机密员工",
                            "job": "研究", "model_id": "model-x"})
    wb.create_bot("dave", {"id": "bot-d", "name": "乙成员机密员工",
                           "job": "研究", "model_id": "model-x"})
    wb.create_bot("alice", {"id": "bot-legacy", "name": "无空间员工",
                            "job": "研究", "model_id": "model-x"})
    ws = tmp_path / "ws"
    ws.mkdir(parents=True, exist_ok=True)
    employees = {
        "甲公司机密员工": {"name": "甲公司机密员工", "employee_id": "bot-a",
                           "owner_account_id": "alice",
                           "agents": [{"id": "agent-a1", "agent_type": "general", "name": "a1", "status": "idle"}], "tasks": [],
                           "default_capabilities": [], "system_prompts": {}},
        "乙成员机密员工": {"name": "乙成员机密员工", "employee_id": "bot-d",
                           "owner_account_id": "dave",
                           "agents": [{"id": "agent-d1", "agent_type": "general", "name": "d1", "status": "idle"}], "tasks": [],
                           "default_capabilities": [], "system_prompts": {}},
        "无空间员工": {"name": "无空间员工", "employee_id": "bot-legacy",
                       "owner_account_id": "alice",
                       "agents": [{"id": "agent-l1", "agent_type": "general", "name": "l1", "status": "idle"}], "tasks": [],
                       "default_capabilities": [], "system_prompts": {}},
    }
    (ws / "jarvis_employees.json").write_text(
        json.dumps({"version": 1, "employees": employees},
                   ensure_ascii=False), encoding="utf-8")
    goals = {
        "goal-a": {"goal_id": "goal-a", "state": "completed",
                   "natural_language": "甲公司机密目标", "scope": "L1",
                   "error": None, "owner_account_id": "alice",
                   "project_id": "proj-a",
                   "assigned_agent": "agent-a1",
                   "assigned_employee": "甲公司机密员工",
                   "assigned_employee_id": "bot-a",
                   "tasks": [{"id": "t-a", "name": "甲任务",
                              "status": "completed",
                              "assigned_agent": "agent-a1"}],
                   "artifacts": ["甲机密产物.md"], "created_at": 1.0},
        "goal-legacy": {"goal_id": "goal-legacy", "state": "completed",
                        "natural_language": "无空间目标", "scope": "L1",
                        "error": None, "owner_account_id": "alice",
                        "project_id": "proj-a",
                        "assigned_agent": "agent-l1",
                        "assigned_employee": "无空间员工",
                        "assigned_employee_id": "bot-legacy",
                        "tasks": [], "artifacts": ["无空间产物.md"],
                        "created_at": 2.0},
        "goal-d": {"goal_id": "goal-d", "state": "completed",
                   "natural_language": "乙成员机密目标", "scope": "L1",
                   "error": None, "owner_account_id": "dave",
                   "project_id": "proj-d",
                   "assigned_agent": "agent-d1",
                   "assigned_employee": "乙成员机密员工",
                   "assigned_employee_id": "bot-d",
                   "tasks": [], "artifacts": ["乙机密产物.md"],
                   "created_at": 3.0},
    }
    (ws / "jarvis_goals.json").write_text(
        json.dumps(goals, ensure_ascii=False), encoding="utf-8")
    (ws / "jarvis_projects.json").write_text(json.dumps({
        "proj-a": {"project_id": "proj-a", "name": "甲项目",
                   "description": "", "created_at": 1.0, "updated_at": 1.0,
                   "archived_at": None,
                   "goal_ids": ["goal-a", "goal-legacy"],
                   "creator": "alice", "owner_account_id": "alice"},
        "proj-d": {"project_id": "proj-d", "name": "乙项目",
                   "description": "", "created_at": 2.0, "updated_at": 2.0,
                   "archived_at": None, "goal_ids": ["goal-d"],
                   "creator": "dave", "owner_account_id": "dave"},
    }, ensure_ascii=False), encoding="utf-8")
    knowledge = KnowledgeDocumentService(embedder=_Embedder())
    knowledge.ingest("甲公司机密知识正文", doc_id="doc-a",
                     metadata={"title": "甲知识"},
                     owner_account_id="alice",
                     space_id=company["space_id"])
    knowledge.ingest("无空间知识正文", doc_id="doc-legacy",
                     metadata={"title": "无空间知识"},
                     owner_account_id="alice")
    knowledge.ingest("乙成员机密知识正文", doc_id="doc-d",
                     metadata={"title": "乙知识"},
                     owner_account_id="dave",
                     space_id=company["space_id"])

    def ctx(viewer):
        node = manager.get_account(viewer.principal)
        return AccountContext(principal=viewer.principal, node=node,
                              subtree=tuple(viewer.subtree),
                              standalone=False)

    holder = {"viewer": BOSS}
    app = FastAPI()
    app.include_router(avatar_state_api.router)
    app.include_router(projects.router)
    app.dependency_overrides[require_account_principal] = (
        lambda: ctx(holder["viewer"]))
    app.dependency_overrides[require_write_account_principal] = (
        lambda: ctx(holder["viewer"]))
    app.dependency_overrides[projects._projects_viewer] = (
        lambda: holder["viewer"])
    # viewer write sweep 后项目写路由走 _projects_write_viewer；
    # 夹具以 holder 注入成员本人，须同 override，否则无令牌 401
    # 而非 Space 中性 404。
    app.dependency_overrides[projects._projects_write_viewer] = (
        lambda: holder["viewer"])
    client = TestClient(app, raise_server_exceptions=False)
    yield {"holder": holder, "client": client, "ctx": ctx,
           "space_id": company["space_id"], "store": store,
           "knowledge": knowledge}
    _reset_company_space_store()
    _reset_workbench_store()
    ai_management.AIStateManager._instance = None
    projects.ProjectStore._instance = None
    monkeypatch.setattr(identity_module, "_global_manager", None)


def _as(env, viewer):
    env["holder"]["viewer"] = viewer


def test_avatar_state_ancestor_removed_and_write_gated(env):
    c = env["client"]
    # 祖先非成员：快照不见甲员工/计数同步，legacy 仍在，单查/改头像 404。
    _as(env, MANAGER)
    body = c.get("/v1/avatar-state/snapshot").json()
    ids = [e["bot_id"] for e in body["employees"]]
    assert "bot-a" not in ids, body
    assert "bot-legacy" in ids, body
    assert body["count"] == len(ids), body
    assert "甲公司机密员工" not in json.dumps(body, ensure_ascii=False)
    assert c.get("/v1/avatar-state/snapshot/bot-a").status_code == 404
    r = c.put("/v1/avatar-state/bots/bot-a/avatar-id",
              json={"avatar_id": "jarvis-family-02"})
    assert r.status_code == 404, r.text
    # 正对照：alice 成员、boss root 见甲员工，头像未被越权改动。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = c.get("/v1/avatar-state/snapshot").json()
        assert "bot-a" in [e["bot_id"] for e in body["employees"]], body
        one = c.get("/v1/avatar-state/snapshot/bot-a")
        assert one.status_code == 200, one.text
        assert one.json()["employee"]["avatar_id"] != "jarvis-family-02"
    # 被移出成员 owner 本人：乙员工快照/单查/改头像全不可见。
    _as(env, DAVE)
    assert c.get("/v1/avatar-state/snapshot/bot-d").status_code == 200
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    body = c.get("/v1/avatar-state/snapshot").json()
    assert "bot-d" not in [e["bot_id"] for e in body["employees"]], body
    assert body["count"] == len(body["employees"]), body
    assert c.get("/v1/avatar-state/snapshot/bot-d").status_code == 404
    r = c.put("/v1/avatar-state/bots/bot-d/avatar-id",
              json={"avatar_id": "jarvis-family-03"})
    assert r.status_code == 404, r.text
    _as(env, BOSS)
    one = c.get("/v1/avatar-state/snapshot/bot-d").json()
    assert one["employee"]["avatar_id"] != "jarvis-family-03"


def _export_text(env, viewer, accounts):
    content, manifest = build_org_export_archive(
        env["ctx"](viewer), reason="季度审计", accounts=accounts,
        knowledge_service=env["knowledge"])
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        text = "\n".join(
            archive.read(name).decode("utf-8", "replace")
            for name in archive.namelist())
    return text, manifest


def test_org_export_ancestor_removed_gated(env):
    # 祖先非成员（已授 org_export 的管理者视角）：甲员工/目标/知识
    # 不进包，计数同步，legacy 员工/目标/知识仍在。
    text, manifest = _export_text(env, MANAGER, ["alice"])
    assert "甲公司机密" not in text, text
    assert "无空间员工" in text and "无空间目标" in text, text
    assert "无空间知识正文" in text, text
    contents = manifest["contents"]["alice"]
    assert contents == {"knowledge_documents": 1, "employees": 1,
                        "goals": 1}, contents
    # 正对照：alice 成员、boss root 导出含甲内容与全计数。
    for viewer in (ALICE, BOSS):
        text, manifest = _export_text(env, viewer, ["alice"])
        assert "甲公司机密员工" in text and "甲公司机密目标" in text
        assert "甲公司机密知识正文" in text, text
        assert manifest["contents"]["alice"] == {
            "knowledge_documents": 2, "employees": 2, "goals": 2}, manifest
    # 被移出成员导出自己：乙 Space 内容不进包、计数归零。
    _text, manifest = _export_text(env, DAVE, ["dave"])
    assert manifest["contents"]["dave"]["employees"] == 1, manifest
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    text, manifest = _export_text(env, DAVE, ["dave"])
    assert "乙成员机密" not in text, text
    assert manifest["contents"]["dave"] == {
        "knowledge_documents": 0, "employees": 0, "goals": 0}, manifest
    # root 导出乙知识仍在（零副作用、数据未删）；员工/目标逐账号
    # 收集沿十七批口径以目标账号 membership 为准，被移出后不进包。
    text, _manifest = _export_text(env, BOSS, ["dave"])
    assert "乙成员机密知识正文" in text, text


def test_projects_linked_goals_ancestor_removed_gated(env):
    c = env["client"]
    # 祖先非成员：项目容器可见但甲 goal 不进列表/详情/计数/产物。
    _as(env, MANAGER)
    body = c.get("/v1/projects").json()
    proj = [p for p in body["projects"]
            if p["project_id"] == "proj-a"][0]
    assert proj["goal_count"] == 1, proj
    assert proj["output_count"] == 1, proj
    assert "甲公司机密" not in json.dumps(body, ensure_ascii=False), body
    detail = c.get("/v1/projects/proj-a").json()
    assert [g["goal_id"] for g in detail["goals"]] == ["goal-legacy"]
    assert detail["goal_count"] == 1, detail
    assert "甲机密产物" not in json.dumps(detail, ensure_ascii=False)
    # 正对照：alice 成员、boss root 见两 goal 与全计数。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        detail = c.get("/v1/projects/proj-a").json()
        assert detail["goal_count"] == 2, detail
        assert "甲公司机密目标" in json.dumps(detail, ensure_ascii=False)
    # 被移出成员 owner 本人：乙 goal 消失，删项目中性 404 零副作用
    # （不得解除甲 Space goal 的项目关联）。
    _as(env, DAVE)
    assert c.get("/v1/projects/proj-d").json()["goal_count"] == 1
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    detail = c.get("/v1/projects/proj-d").json()
    assert detail["goal_count"] == 0, detail
    assert "乙成员机密" not in json.dumps(detail, ensure_ascii=False)
    r = c.delete("/v1/projects/proj-d", params={"force": "true"})
    assert r.status_code == 404, r.text
    _as(env, BOSS)
    detail = c.get("/v1/projects/proj-d").json()
    assert detail["goal_count"] == 1, detail
    assert "乙成员机密目标" in json.dumps(detail, ensure_ascii=False)
