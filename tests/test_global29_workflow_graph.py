"""全球融合第二十九批分片 C：工作流图编辑面契约。

后端唯一真相：节点/边来自 workflow 定义真数据，保存经
PUT /v1/workflow/definitions/{id}，expected_version 乐观并发
（冲突 409 不覆盖）、Space 成员门（definition 绑定 space_id，
非成员中性 404 零副作用）、保存失败诚实报错。前端：工作页
真入口 + xyflow 懒 chunk 编辑器（不进首屏 bundle），adapter
单通道，失败不假成功。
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

ROOT = GoalViewer(principal="boss", subtree=("boss", "alice"), is_root=True)
ALICE = GoalViewer(principal="alice", subtree=("alice",), is_root=False)
# 祖先非成员：子树含 owner alice，本人无 membership。
MANAGER = GoalViewer(principal="manager", subtree=("manager", "alice"),
                     is_root=False)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    db = tmp_path / "company_space.db"
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(db))
    _reset_company_space_store()
    store = CompanySpaceStore(str(db))
    company = store.create_company("公司A", owner="alice")
    store.close()
    _reset_company_space_store()
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    engine_module._runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=None)
    # TS 定义核心走显式 test transport（oneshot），不拉 supervisor。
    from src.dual_engine import workflow_definition as wd_module
    monkeypatch.setattr(wd_module, "default_client", wd_module.oneshot_client)
    holder = {"viewer": ALICE}
    app = FastAPI()
    app.include_router(workflow_router(lambda: holder["viewer"]))
    yield {"holder": holder, "client": TestClient(app),
           "space_id": company["space_id"]}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()
    _reset_company_space_store()


def _payload(env, name="图编辑流程"):
    payload = builtin_submit_approve_execute_archive()
    payload["name"] = name
    payload["space_id"] = env["space_id"]
    return payload


def _create(env):
    resp = env["client"].post("/v1/workflow/definitions", json=_payload(env))
    assert resp.status_code == 201, resp.text
    return resp.json()["definition"]


def test_graph_save_optimistic_concurrency_and_space_binding(env):
    created = _create(env)
    assert created["version"] == 1
    assert created["space_id"] == env["space_id"]
    assert created["schema_version"] == 1
    assert created["nodes"] and created["edges"]
    def_id = created["def_id"]

    # 图编辑保存：移动节点 + 改名，带正确 expected_version。
    edited = _payload(env, name="图编辑流程-改")
    edited["nodes"][1]["position"] = {"x": 321, "y": 222}
    edited["expected_version"] = 1
    resp = env["client"].put(f"/v1/workflow/definitions/{def_id}", json=edited)
    assert resp.status_code == 200, resp.text
    saved = resp.json()["definition"]
    assert saved["version"] == 2
    assert saved["name"] == "图编辑流程-改"
    assert saved["space_id"] == env["space_id"]
    node = [n for n in saved["nodes"] if n["id"] == edited["nodes"][1]["id"]][0]
    assert node["position"] == {"x": 321, "y": 222}

    # 过期版本再存：409 且不覆盖。
    stale = _payload(env, name="过期覆盖")
    stale["expected_version"] = 1
    resp = env["client"].put(f"/v1/workflow/definitions/{def_id}", json=stale)
    assert resp.status_code == 409, resp.text
    assert resp.json()["detail"]["code"] == "workflow_version_conflict"
    fetched = env["client"].get(
        f"/v1/workflow/definitions/{def_id}").json()["definition"]
    assert fetched["version"] == 2
    assert fetched["name"] == "图编辑流程-改"

    # 非法 expected_version：400 不落库。
    bad = _payload(env)
    bad["expected_version"] = "一"
    resp = env["client"].put(f"/v1/workflow/definitions/{def_id}", json=bad)
    assert resp.status_code == 400, resp.text


def test_space_bound_definition_hidden_from_non_member(env):
    created = _create(env)
    def_id = created["def_id"]
    env["holder"]["viewer"] = MANAGER
    # 子树命中 owner 也绕不过 Space 成员门：读/列表/保存全中性。
    assert env["client"].get(
        f"/v1/workflow/definitions/{def_id}").status_code == 404
    listing = env["client"].get("/v1/workflow/definitions").json()
    assert def_id not in [d["def_id"] for d in listing["definitions"]]
    edited = _payload(env, name="越权改")
    edited["expected_version"] = 1
    assert env["client"].put(
        f"/v1/workflow/definitions/{def_id}", json=edited).status_code == 404
    # 自报他 Space 新建同样拒绝（中性 404，不泄漏存在性）。
    assert env["client"].post(
        "/v1/workflow/definitions", json=_payload(env)).status_code == 404
    # root 不限域，成员本人可读回且未被越权改动。
    env["holder"]["viewer"] = ROOT
    fetched = env["client"].get(
        f"/v1/workflow/definitions/{def_id}").json()["definition"]
    assert fetched["version"] == 1
    assert fetched["name"] == "图编辑流程"


# ── 前端契约（静态面，构建产物另由 build:islands 验证）──────

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _read(rel):
    return (REPO / rel).read_text(encoding="utf-8")


def test_frontend_entry_lazy_chunk_and_single_channel():
    task = _read("frontend/src/workbench/task-island.tsx")
    # 工作页真入口 + 打开才懒载 chunk，首屏不带 xyflow。
    assert "打开流程图编辑" in task
    assert "assets/org-flow.js" in task and "@vite-ignore" in task
    assert "@xyflow/react" not in task
    assert "onLoadWorkflowGraph" in task and "onSaveWorkflowGraph" in task
    # 保存失败诚实报错、草稿保留，不假成功。
    assert "保存失败，未覆盖后端内容" in task
    entry = _read("frontend/src/workbench/entry.ts")
    assert "xyflow" not in entry and "org-flow" not in entry
    chunk = _read("frontend/src/workbench/org-flow-chunk.tsx")
    assert "export function mountWorkflow(" in chunk
    assert "GraphFlowProps" not in chunk  # 未用 generic 占位已删
    assert "onConnect" in chunk and "addNode" in chunk
    assert "fetch(" not in chunk  # 数据只经岛 bridge/adapter 单通道
    html = _read("ui2-clean/index.html")
    assert html.count("workflowGraphDefinitions") >= 2
    assert html.count("workflowSaveGraphDefinition") >= 2
    assert "/v1/workflow/definitions" in html
    assert "expected_version" in html
    # React Flow 本体不进首屏 bundle。
    assert "react-flow__" not in html
