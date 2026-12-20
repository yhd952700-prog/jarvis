"""后端融合第十四批分片 B：Space 负测扩面（workflow 运行面）。

新面（避十三批审批三面、十二批知识/记忆、十一批 automation/
routines/reminders）：workflow run 带服务端盖章 space_id，但读/
取消/列表/summary 只认 owner 子树——非 root 祖先借下属 owner
命中、被移出成员的 owner 本人命中，都能看/取消甲 Space 的运行，
summary 的 runs/pending_approvals/definitions 计数全泄漏；且
run 派活自报他 Space 员工 bot_id 即可把运行盖进他 Space。
修法收敛 space_guard 单权威（entity_space_member_ok 单查门 +
viewer_visible_space_ids 列表/计数门）；中性 404/不可见零副作用，
root/成员/无 Space 运行口径不回退。真实 CompanySpaceStore /
workflow store / workbench store / HTTP，无业务 Mock。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.company_space import CompanySpaceStore, _reset_company_space_store
from src.gateway.ai_management import GoalViewer
from src.gateway.workflow import build_router as workflow_router
from src.workflow.definition import builtin_submit_approve_execute_archive
from src.workflow.engine import WorkflowRuntime

ROOT = GoalViewer(principal="boss", subtree=("boss", "manager", "alice"),
                  is_root=True)
# 祖先非成员：子树含甲 Space owner alice，本人无 membership。
MANAGER = GoalViewer(principal="manager", subtree=("manager", "alice"),
                     is_root=False)
ALICE = GoalViewer(principal="alice", subtree=("alice",), is_root=False)
DAVE = GoalViewer(principal="dave", subtree=("dave",), is_root=False)
BOB = GoalViewer(principal="bob", subtree=("bob",), is_root=False)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setattr(
        "src.gateway.ai_management.default_account_id", lambda: "root")
    db = tmp_path / "company_space.db"
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(db))
    _reset_company_space_store()
    from src.workbench.store import _reset_workbench_store, get_workbench_store
    _reset_workbench_store()
    store = CompanySpaceStore(str(db))
    company = store.create_company("公司A", owner="alice")
    store.add_member(company["space_id"], "dave", "member", actor="alice")
    store.bind_bot("bot-a", company["company_id"])
    store.close()
    _reset_company_space_store()
    get_workbench_store().create_bot(
        "alice", {"id": "bot-a", "name": "员工甲",
                  "company_id": company["company_id"],
                  "space_id": company["space_id"]})
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    engine_module._runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=None)
    holder = {"viewer": ROOT}
    app = FastAPI()
    app.include_router(workflow_router(lambda: holder["viewer"]))
    yield {"holder": holder, "client": TestClient(app),
           "space_id": company["space_id"],
           "wf": store_module.get_workflow_store()}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()
    _reset_company_space_store()
    _reset_workbench_store()


def _space_run(env, owner="alice", name="甲公司机密运行"):
    wf = env["wf"]
    definition = wf.create_definition(
        {"name": name, "nodes": [], "edges": []},
        owner_account_id=owner, created_by=owner)
    run = wf.create_run(
        {"name": name}, def_id=definition["def_id"], def_version=1,
        trigger_type="manual", trigger_payload={}, inputs={},
        owner_account_id=owner, submitted_by=owner,
        space_id=env["space_id"])
    wf.create_approval(
        run_id=run["run_id"], step_id="", node_id="",
        def_id=definition["def_id"], title="甲公司机密审批",
        operation="send", reason="r", approvers=[owner],
        submitted_by=owner, owner_account_id=owner,
        timeout_seconds=3600, space_id=env["space_id"])
    return definition, run


def test_workflow_run_ancestor_without_membership_denied(env):
    definition, run = _space_run(env)
    c, holder = env["client"], env["holder"]
    holder["viewer"] = MANAGER
    # 列表/单查/recovery/summary 计数全拒，中性 404 零副作用。
    assert "甲公司机密运行" not in c.get("/v1/workflow/runs").text
    assert c.get(f"/v1/workflow/runs/{run['run_id']}").status_code == 404
    assert c.get(
        f"/v1/workflow/runs/{run['run_id']}/recovery-status"
    ).status_code == 404
    summary = c.get("/v1/workflow/summary").json()
    assert summary["runs"]["pending"] == 0, summary
    assert summary["pending_approvals"] == 0, summary
    # 定义无 Space 归属，祖先子树计数沿既有口径；树外 bob 为零
    # （此前 definitions 全表计数，树外也泄漏）。
    assert summary["definitions"] == 1, summary
    holder["viewer"] = BOB
    assert c.get("/v1/workflow/summary").json()["definitions"] == 0
    holder["viewer"] = MANAGER
    assert c.post(
        f"/v1/workflow/runs/{run['run_id']}/cancel").status_code == 404
    assert env["wf"].get_run(run["run_id"])["status"] == "pending"
    # 正对照：alice 成员可见；boss root 既有全见口径不回退。
    holder["viewer"] = ALICE
    assert "甲公司机密运行" in c.get("/v1/workflow/runs").text
    assert c.get(f"/v1/workflow/runs/{run['run_id']}").status_code == 200
    assert c.get("/v1/workflow/summary").json()["pending_approvals"] == 1
    holder["viewer"] = ROOT
    assert "甲公司机密运行" in c.get("/v1/workflow/runs").text
    assert c.get("/v1/workflow/summary").json()["definitions"] == 1


def test_workflow_run_removed_member_owner_denied(env):
    # dave 是甲 Space 成员时建的运行；被移出后 owner 命中不绕门。
    definition, run = _space_run(env, owner="dave", name="乙成员机密运行")
    c, holder = env["client"], env["holder"]
    holder["viewer"] = DAVE
    assert "乙成员机密运行" in c.get("/v1/workflow/runs").text
    from src.company_space import get_company_space_store
    assert get_company_space_store().remove_member(
        env["space_id"], "dave", actor="alice")
    assert "乙成员机密运行" not in c.get("/v1/workflow/runs").text
    assert c.get(f"/v1/workflow/runs/{run['run_id']}").status_code == 404
    summary = c.get("/v1/workflow/summary").json()
    assert summary["runs"]["pending"] == 0, summary
    assert summary["pending_approvals"] == 0, summary
    assert c.post(
        f"/v1/workflow/runs/{run['run_id']}/cancel").status_code == 404
    assert env["wf"].get_run(run["run_id"])["status"] == "pending"
    # 无 Space 运行口径不变：dave 自己的 legacy 运行仍可见。
    legacy = env["wf"].create_run(
        {"name": "无空间运行"}, def_id=definition["def_id"],
        def_version=1, trigger_type="manual", trigger_payload={},
        inputs={}, owner_account_id="dave", submitted_by="dave",
        space_id="")
    assert "无空间运行" in c.get("/v1/workflow/runs").text
    assert c.get(f"/v1/workflow/runs/{legacy['run_id']}").status_code == 200


def test_workflow_run_dispatch_to_foreign_space_bot_denied(env):
    # bob 自有定义，自报甲 Space 员工 bot-a 派活：与未知员工同形
    # 拒绝、零运行落库；alice 成员派同一员工照常盖甲 Space。
    payload = builtin_submit_approve_execute_archive()
    c, holder = env["client"], env["holder"]
    holder["viewer"] = BOB
    r = c.post("/v1/workflow/definitions", json=payload)
    assert r.status_code == 201, r.text
    def_id = r.json()["definition"]["def_id"]
    before = len(env["wf"].list_runs(owners=["bob"], limit=50))
    r = c.post(f"/v1/workflow/definitions/{def_id}/run",
               json={"bot_id": "bot-a"})
    assert r.status_code == 422, r.text
    assert len(env["wf"].list_runs(owners=["bob"], limit=50)) == before
    holder["viewer"] = ALICE
    r = c.post("/v1/workflow/definitions", json=payload)
    assert r.status_code == 201, r.text
    alice_def = r.json()["definition"]["def_id"]
    r = c.post(f"/v1/workflow/definitions/{alice_def}/run",
               json={"bot_id": "bot-a"})
    assert r.status_code == 201, r.text
    assert r.json()["run"]["space_id"] == env["space_id"]
