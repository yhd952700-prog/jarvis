"""后端融合第十八批分片 A：Space 最终负测全量（新面）。

系统扫 API 面后确认三处真缺口（避十七批员工管理/技能绑定、十六批
events/dashboard/roster/usage、十五批 workbench/chat/cross-device
及此前各批已修面）：
1. org 组织任职面：任职引用 space-bound 员工只认账号归属——祖先
   非成员 view_account 读下属组织树/版本见甲员工名与计数，被移出
   成员 owner 本人仍见；写面 _clean_subject 全局解析任意员工，
   非成员可把他 Space 员工挂进自己组织/设负责人（名字+agent id
   泄漏且落盘）。
2. shared_threads 共享话题面：可见性只认 owner 子树，参与者
   Bot 名不验 Space——祖先非成员读/发/交接下属含甲员工的话题
   全文，被移出成员 owner 本人仍可读改；非成员可新建含他
   Space 员工参与者的话题。
3. goals/workflows 面：goal 指派给 space-bound 员工后只认
   owner 子树——祖先非成员列/读下属 goal（标题/任务/产物/
   指派员工名），被移出成员 owner 本人仍可读/停/重规划。
修法收敛 space_guard.agent_space_member_ok 单权威（名字解析
同权威）；不可见中性 404/列表剔除计数同步零副作用，root/
成员/无 Space legacy 口径不回退。真实 CompanySpaceStore /
身份树 / org sqlite / conversation store / goals 落盘 / HTTP，
无业务 Mock。
"""
from __future__ import annotations

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.kernels.identity as identity_module
from src.ai.conversation_store import ConversationStore
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import ai_management, org, shared_threads
from src.gateway.ai_management import GoalViewer
from src.gateway.policy import require_human_principal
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
    monkeypatch.setenv("JARVIS_ORG_DB", str(tmp_path / "org.db"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_company_space_store()
    ai_management.AIStateManager._instance = None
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
    ws = tmp_path / "ws"
    ws.mkdir(parents=True, exist_ok=True)
    employees = {
        "甲公司机密员工": {"name": "甲公司机密员工", "employee_id": "bot-a",
                           "owner_account_id": "alice",
                           "agents": [{"id": "agent-a1"}], "tasks": [],
                           "default_capabilities": [], "system_prompts": {}},
        "乙成员机密员工": {"name": "乙成员机密员工", "employee_id": "bot-d",
                           "owner_account_id": "dave",
                           "agents": [{"id": "agent-d1"}], "tasks": [],
                           "default_capabilities": [], "system_prompts": {}},
        "无空间员工": {"name": "无空间员工", "employee_id": "bot-legacy",
                       "owner_account_id": "alice",
                       "agents": [{"id": "agent-l1"}], "tasks": [],
                       "default_capabilities": [], "system_prompts": {}},
    }
    (ws / "jarvis_employees.json").write_text(
        json.dumps({"version": 1, "employees": employees},
                   ensure_ascii=False), encoding="utf-8")
    goals = {
        "goal-a": {"goal_id": "goal-a", "state": "completed",
                   "natural_language": "甲公司机密目标", "scope": "L1",
                   "error": None, "owner_account_id": "alice",
                   "assigned_agent": "agent-a1",
                   "assigned_employee": "甲公司机密员工",
                   "assigned_employee_id": "bot-a",
                   "tasks": [{"id": "t-a", "name": "甲任务",
                              "status": "completed",
                              "assigned_agent": "agent-a1"}],
                   "artifacts": [], "created_at": 1.0},
        "goal-legacy": {"goal_id": "goal-legacy", "state": "completed",
                        "natural_language": "无空间目标", "scope": "L1",
                        "error": None, "owner_account_id": "alice",
                        "assigned_agent": "agent-l1",
                        "assigned_employee": "无空间员工",
                        "assigned_employee_id": "bot-legacy",
                        "tasks": [], "artifacts": [], "created_at": 2.0},
        "goal-d": {"goal_id": "goal-d", "state": "completed",
                   "natural_language": "乙成员机密目标", "scope": "L1",
                   "error": None, "owner_account_id": "dave",
                   "assigned_agent": "agent-d1",
                   "assigned_employee": "乙成员机密员工",
                   "assigned_employee_id": "bot-d",
                   "tasks": [], "artifacts": [], "created_at": 3.0},
    }
    (ws / "jarvis_goals.json").write_text(
        json.dumps(goals, ensure_ascii=False), encoding="utf-8")
    conv = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(shared_threads, "get_conversation_store",
                        lambda: conv)
    holder = {"viewer": BOSS}
    app = FastAPI()
    app.include_router(org.router)
    app.include_router(shared_threads.build_router())
    app.include_router(ai_management.router)
    app.dependency_overrides[org._org_viewer] = lambda: holder["viewer"]
    # ci51: viewer write sweep moved org writes to
    # _org_write_viewer; fixture must inject it too, else
    # create_node 401s and env dies KeyError 'node'.
    app.dependency_overrides[org._org_write_viewer] = (
        lambda: holder["viewer"])
    app.dependency_overrides[ai_management._goal_viewer] = (
        lambda: holder["viewer"])
    app.dependency_overrides[ai_management._goal_write_viewer] = (
        lambda: holder["viewer"])
    app.dependency_overrides[require_human_principal] = (
        lambda: holder["viewer"].principal)
    client = TestClient(app, raise_server_exceptions=False)

    def as_viewer(viewer):
        holder["viewer"] = viewer

    # alice / dave 各建组织节点并挂 space-bound + legacy 员工。
    as_viewer(ALICE)
    node_a = client.post("/v1/org/nodes",
                         json={"name": "甲部门"}).json()["node"]["node_id"]
    r = client.post(f"/v1/org/nodes/{node_a}/members",
                    json={"subject_type": "employee",
                          "subject_id": "甲公司机密员工"})
    assert r.status_code == 201, r.text
    r = client.post(f"/v1/org/nodes/{node_a}/members",
                    json={"subject_type": "employee",
                          "subject_id": "无空间员工"})
    assert r.status_code == 201, r.text
    as_viewer(DAVE)
    node_d = client.post("/v1/org/nodes",
                         json={"name": "乙部门"}).json()["node"]["node_id"]
    r = client.post(f"/v1/org/nodes/{node_d}/members",
                    json={"subject_type": "employee",
                          "subject_id": "乙成员机密员工"})
    assert r.status_code == 201, r.text
    assignment_d = r.json()["assignment"]["assignment_id"]
    # 共享话题：alice 含甲员工，dave 含乙员工，各发一条机密消息。
    as_viewer(ALICE)
    thread_a = client.post(
        "/v1/threads/shared",
        json={"title": "甲话题",
              "bot_names": ["甲公司机密员工", "无空间员工"]}).json()["thread"]
    r = client.post(f"/v1/threads/{thread_a['thread_id']}/message",
                    json={"bot_name": "甲公司机密员工", "text": "甲机密正文"})
    assert r.status_code == 201, r.text
    as_viewer(DAVE)
    thread_d = client.post(
        "/v1/threads/shared",
        json={"title": "乙话题",
              "bot_names": ["乙成员机密员工"]}).json()["thread"]
    r = client.post(f"/v1/threads/{thread_d['thread_id']}/message",
                    json={"bot_name": "乙成员机密员工", "text": "乙机密正文"})
    assert r.status_code == 201, r.text
    yield {"holder": holder, "client": client,
           "space_id": company["space_id"], "store": store,
           "node_a": node_a, "node_d": node_d,
           "assignment_d": assignment_d,
           "thread_a": thread_a["thread_id"],
           "thread_d": thread_d["thread_id"]}
    _reset_company_space_store()
    ai_management.AIStateManager._instance = None
    monkeypatch.setattr(identity_module, "_global_manager", None)


def _as(env, viewer):
    env["holder"]["viewer"] = viewer


def test_org_assignments_ancestor_removed_and_write_gated(env):
    c = env["client"]
    # 祖先非成员 view_account：不见甲员工，计数同步，legacy 仍在。
    _as(env, MANAGER)
    body = c.get("/v1/org/tree", params={"view_account": "alice"}).json()
    assert "甲公司机密员工" not in json.dumps(body, ensure_ascii=False), body
    assert body["assignment_count"] == 1, body
    assert "无空间员工" in json.dumps(body, ensure_ascii=False), body
    versions = c.get("/v1/org/versions",
                     params={"view_account": "alice"}).json()
    assert "甲公司机密员工" not in json.dumps(
        versions, ensure_ascii=False), versions
    # 正对照：alice 成员、boss root 见甲员工与全计数。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        params = {"view_account": "alice"} if viewer is BOSS else {}
        body = c.get("/v1/org/tree", params=params).json()
        assert body["assignment_count"] == 2, body
        assert "甲公司机密员工" in json.dumps(body, ensure_ascii=False)
    # 写面：祖先非成员把甲员工挂进自己组织/设负责人中性 404 零落盘。
    _as(env, MANAGER)
    node_m = c.post("/v1/org/nodes",
                    json={"name": "经理部门"}).json()["node"]["node_id"]
    r = c.post(f"/v1/org/nodes/{node_m}/members",
               json={"subject_type": "employee",
                     "subject_id": "甲公司机密员工"})
    assert r.status_code == 404, r.text
    r = c.put(f"/v1/org/nodes/{node_m}/lead",
              json={"subject_type": "employee",
                    "subject_id": "甲公司机密员工"})
    assert r.status_code == 404, r.text
    body = c.get("/v1/org/tree").json()
    assert body["assignment_count"] == 0, body
    # 被移出成员 owner 本人：树/版本快照不见乙员工，写/删/影响面 404。
    _as(env, DAVE)
    assert c.get("/v1/org/tree").json()["assignment_count"] == 1
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    body = c.get("/v1/org/tree").json()
    assert body["assignment_count"] == 0, body
    assert "乙成员机密员工" not in json.dumps(body, ensure_ascii=False)
    versions = c.get("/v1/org/versions").json()["versions"]
    detail = c.get(f"/v1/org/versions/{versions[0]['version_id']}").json()
    assert "乙成员机密员工" not in json.dumps(
        detail, ensure_ascii=False), detail
    r = c.delete(f"/v1/org/assignments/{env['assignment_d']}")
    assert r.status_code == 404, r.text
    r = c.post("/v1/org/impact",
               json={"action": "remove_assignment",
                     "assignment_id": env["assignment_d"]})
    assert r.status_code == 404, r.text
    r = c.post(f"/v1/org/nodes/{env['node_d']}/members",
               json={"subject_type": "employee",
                     "subject_id": "乙成员机密员工"})
    assert r.status_code == 404, r.text
    # 零副作用：alice 视角乙任职仍在（root 查 dave 树）。
    _as(env, BOSS)
    body = c.get("/v1/org/tree", params={"view_account": "dave"}).json()
    assert body["assignment_count"] == 1, body


def test_shared_threads_ancestor_removed_and_participant_gated(env):
    c = env["client"]
    tid = env["thread_a"]
    # 祖先非成员：列表不见甲话题，读/发/交接中性 404 零副作用。
    _as(env, MANAGER)
    body = c.get("/v1/threads/shared").json()
    assert tid not in [t["thread_id"] for t in body["threads"]], body
    assert body["total"] == len(body["threads"]), body
    assert c.get(f"/v1/threads/shared/{tid}").status_code == 404
    r = c.post(f"/v1/threads/{tid}/message",
               json={"bot_name": "甲公司机密员工", "text": "越权注入"})
    assert r.status_code == 404, r.text
    r = c.post(f"/v1/threads/{tid}/handoff",
               json={"to_bot": "无空间员工"})
    assert r.status_code == 404, r.text
    # 非成员新建含甲员工参与者话题：404 且不落盘。
    r = c.post("/v1/threads/shared",
               json={"title": "越权话题", "bot_names": ["甲公司机密员工"]})
    assert r.status_code == 404, r.text
    assert c.get("/v1/threads/shared").json()["total"] == 0
    # 正对照：alice 成员、boss root 读全文且无越权注入。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = c.get(f"/v1/threads/shared/{tid}").json()
        texts = [m["content"] for m in body["thread"]["messages"]]
        assert "甲机密正文" in texts, texts
        assert "越权注入" not in texts, texts
    # 被移出成员 owner 本人：乙话题列表/读/发全 404 不可见。
    _as(env, DAVE)
    assert c.get(
        f"/v1/threads/shared/{env['thread_d']}").status_code == 200
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    body = c.get("/v1/threads/shared").json()
    assert env["thread_d"] not in [
        t["thread_id"] for t in body["threads"]], body
    assert c.get(
        f"/v1/threads/shared/{env['thread_d']}").status_code == 404
    r = c.post(f"/v1/threads/{env['thread_d']}/message",
               json={"bot_name": "乙成员机密员工", "text": "移出后注入"})
    assert r.status_code == 404, r.text
    # root 仍见乙话题且无注入（零副作用）。
    _as(env, BOSS)
    body = c.get(f"/v1/threads/shared/{env['thread_d']}").json()
    texts = [m["content"] for m in body["thread"]["messages"]]
    assert texts == ["乙机密正文"], texts


def test_goals_workflows_ancestor_removed_gated(env):
    c = env["client"]
    # 祖先非成员：goal-a 不进列表/workflows，单查 404，legacy 仍在。
    _as(env, MANAGER)
    body = c.get("/v1/goals").json()
    ids = [g["goal_id"] for g in body["goals"]]
    assert "goal-a" not in ids, ids
    assert "goal-legacy" in ids, ids
    assert "甲公司机密" not in json.dumps(body, ensure_ascii=False), body
    assert c.get("/v1/goals/goal-a").status_code == 404
    wf = c.get("/v1/workflows").json()
    assert "goal-a" not in [w["goal_id"] for w in wf["workflows"]], wf
    assert wf["count"] == len(wf["workflows"]), wf
    assert c.get("/v1/workflows/goal-a").status_code == 404
    # 正对照：alice 成员、boss root 见 goal-a 全文。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        assert c.get("/v1/goals/goal-a").status_code == 200
        assert "goal-a" in [g["goal_id"]
                             for g in c.get("/v1/goals").json()["goals"]]
    # 被移出成员 owner 本人：goal-d 消失，读/停/重规划 404 零副作用。
    _as(env, DAVE)
    assert c.get("/v1/goals/goal-d").status_code == 200
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    ids = [g["goal_id"] for g in c.get("/v1/goals").json()["goals"]]
    assert "goal-d" not in ids, ids
    assert c.get("/v1/goals/goal-d").status_code == 404
    assert c.post("/v1/goals/goal-d/stop").status_code == 404
    assert c.post("/v1/goals/goal-d/replan").status_code == 404
    _as(env, BOSS)
    body = c.get("/v1/goals/goal-d").json()
    assert body["state"] == "completed", body
