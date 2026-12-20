"""全球扩展第三批分片B契约测试：工作页消费 recovery_status +
Activepieces 前端消费的后端出口。

* GET /v1/workflow/runs/{id}/recovery-status：可见范围与运行
  详情同口径（看不见=404），Space 身份服务端定，客户端声明
  不符=404（跨 Space 负测），disabled/not_started 如实。
* GET/POST /v1/connect-apps/activepieces/status|connect：
  connected 只在版本锁 probe 通过且账号 connected；probe
  失败如实 degraded/not_connected；他人账号不可见；
  health-check 对 Activepieces 真 probe 降级。
* 前端消费面静态契约：islands + 页面 JS 引用新出口，旧
  Key/OAuth 呈现对 local_runtime 已删。
"""
from __future__ import annotations

import pathlib
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.gateway.ai_management import GoalViewer
from src.gateway.workflow import build_router as build_workflow_router
from src.workflow.definition import builtin_submit_approve_execute_archive
from src.workflow.engine import ExecutionBridge, WorkflowRuntime

ROOT = pathlib.Path(__file__).resolve().parents[1]


class _Bridge(ExecutionBridge):
    def submit_task(self, **kw):
        return {"goal_id": "g", "state": "running"}

    def run_agent(self, **kw):
        return {"goal_id": "g", "state": "completed", "summary": "ok",
                "artifacts": [], "task_count": 0}

    def notify(self, **kw):
        return {"delivered": ["event"]}


@pytest.fixture()
def wf_env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "wf.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.delenv("JARVIS_DBOS_DURABLE", raising=False)
    monkeypatch.delenv("JARVIS_DBOS_DB_DIR", raising=False)
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=_Bridge())
    engine_module._runtime = runtime
    yield store_module.get_workflow_store()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


def _wf_client(viewer):
    app = FastAPI()
    app.include_router(build_workflow_router(lambda: viewer))
    return TestClient(app)


def _make_run(client):
    payload = builtin_submit_approve_execute_archive()
    r = client.post("/v1/workflow/definitions", json=payload)
    assert r.status_code == 201, r.text
    def_id = r.json()["definition"]["def_id"]
    r = client.post(f"/v1/workflow/definitions/{def_id}/run", json={})
    assert r.status_code == 201, r.text
    return r.json()["run"]


def test_recovery_status_disabled_honest(wf_env):
    root = GoalViewer(principal="root", subtree=("root",), is_root=True)
    with _wf_client(root) as client:
        run = _make_run(client)
        r = client.get(f"/v1/workflow/runs/{run['run_id']}/recovery-status")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["run_id"] == run["run_id"]
        assert body["state"] == "disabled"
        assert body["durable_enabled"] is False
        # Space 只认服务端盖章：无员工归属如实无 Space，
        # 归属账号 root 不是 Space、绝不冒充派生 workflow id
        assert body["space_id"] == ""
        assert not body["workflow_id"]


def test_recovery_status_no_space_when_enabled_without_bot(wf_env, monkeypatch):
    monkeypatch.setenv("JARVIS_DBOS_DURABLE", "1")
    root = GoalViewer(principal="root", subtree=("root",), is_root=True)
    with _wf_client(root) as client:
        run = _make_run(client)
        r = client.get(f"/v1/workflow/runs/{run['run_id']}/recovery-status")
        assert r.status_code == 200, r.text
        assert r.json()["state"] == "no_space"
        assert r.json()["durable_enabled"] is True


def test_recovery_status_cross_space_and_invisible_404(wf_env):
    root = GoalViewer(principal="root", subtree=("root",), is_root=True)
    other = GoalViewer(principal="other", subtree=("other",), is_root=False)
    with _wf_client(root) as client:
        run = _make_run(client)
        # 客户端声明他 Space / 他 workflow id：中性 404，不跨读
        r = client.get(
            f"/v1/workflow/runs/{run['run_id']}/recovery-status",
            params={"space_id": "space-b"})
        assert r.status_code == 404
        r = client.get(
            f"/v1/workflow/runs/{run['run_id']}/recovery-status",
            params={"workflow_id": f"jarvis-wf-v1:space-b:{run['run_id']}"})
        assert r.status_code == 404
        # 无声明可读；归属账号冒充 Space 声明同为 404
        r = client.get(f"/v1/workflow/runs/{run['run_id']}/recovery-status")
        assert r.status_code == 200, r.text
        r = client.get(
            f"/v1/workflow/runs/{run['run_id']}/recovery-status",
            params={"space_id": "root"})
        assert r.status_code == 404
    # 看不见运行的查看者：404（与不存在同口径）
    with _wf_client(other) as client:
        r = client.get(f"/v1/workflow/runs/{run['run_id']}/recovery-status")
        assert r.status_code == 404
        r = client.get("/v1/workflow/runs/run-nope/recovery-status")
        assert r.status_code == 404


# ── Activepieces ────────────────────────────────────────────

@pytest.fixture()
def ap_env(tmp_path, monkeypatch):
    from src.gateway import connect_apps as gw
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault,
    )

    svc = ConnectAppsService(
        ConnectionCenter(path=str(tmp_path / "cc.db"),
                         vault=InMemoryCredentialVault()),
        space_validator=lambda meta, owners=None: None)
    gw.set_service(svc)
    monkeypatch.setattr(gw, "effective_space_scope",
                        lambda ctx, space_id: space_id)
    app = FastAPI()
    app.include_router(gw.router)
    state = {"ctx": SimpleNamespace(
        principal="hughes", is_root=True, subtree=("hughes",))}
    app.dependency_overrides[gw.require_account_principal] = \
        lambda: state["ctx"]
    app.dependency_overrides[gw.require_write_account_principal] = \
        lambda: state["ctx"]
    yield TestClient(app), svc, state, gw
    gw.set_service(None)


def _patch_probe(monkeypatch, ok):
    import src.integrations.activepieces.adapter as adapter
    monkeypatch.setattr(adapter, "runtime_available", lambda *a, **k: ok)


def test_activepieces_status_not_connected_honest(ap_env, monkeypatch):
    client, svc, state, gw = ap_env
    _patch_probe(monkeypatch, False)
    r = client.get("/v1/connect-apps/activepieces/status")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "not_connected"
    assert body["verified"] is False
    assert body["runtime_available"] is False
    assert body["piece"] == "@activepieces/piece-http"
    assert body["piece_version"] == "0.13.8"
    assert body["accounts"] == []
    # 执行授权面如实：员工工具授权 + 写操作敏感恒问 + 无直执行
    auth = body["authorization"]
    assert auth["tool_id"] == "activepieces.piece_http.send_request"
    assert auth["sensitive_write_always_asks"] is True
    assert auth["requires_employee_tool_grant"] is True
    assert auth["direct_execution"] is False
    assert "始终须先批准" in auth["label"]


def test_activepieces_connect_probe_gate(ap_env, monkeypatch):
    client, svc, state, gw = ap_env
    # probe 失败：connect 如实 degraded，绝不 connected
    _patch_probe(monkeypatch, False)
    r = client.post("/v1/connect-apps/activepieces/connect", json={})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "degraded"
    assert r.json()["verified"] is False
    # probe 通过：connected + verified
    _patch_probe(monkeypatch, True)
    r = client.post("/v1/connect-apps/activepieces/connect", json={})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "connected"
    assert r.json()["verified"] is True
    # 账号 connected 后 probe 转失败：状态如实降 degraded（不冒充）
    _patch_probe(monkeypatch, False)
    r = client.get("/v1/connect-apps/activepieces/status")
    assert r.json()["status"] == "degraded"
    assert r.json()["verified"] is False
    # health-check 真 probe：降级落库
    aid = r.json()["accounts"][0]["account_id"]
    r = client.post(f"/v1/connect-apps/accounts/{aid}/health-check")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "degraded"
    assert r.json()["health"]["detail"] == "local_runtime_probe_failed"


def test_activepieces_status_invisible_to_other(ap_env, monkeypatch):
    client, svc, state, gw = ap_env
    _patch_probe(monkeypatch, True)
    r = client.post("/v1/connect-apps/activepieces/connect", json={})
    assert r.json()["status"] == "connected"
    state["ctx"] = SimpleNamespace(
        principal="member-1", is_root=False, subtree=("member-1",))
    r = client.get("/v1/connect-apps/activepieces/status")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "not_connected"
    assert r.json()["accounts"] == []
    # 非主人无 Space 连接：403（与建账号同口径）
    r = client.post("/v1/connect-apps/activepieces/connect", json={})
    assert r.status_code == 403


def test_frontend_consumes_both_surfaces():
    task_island = (ROOT / "frontend/src/workbench/task-island.tsx") \
        .read_text(encoding="utf-8")
    apps_island = (ROOT / "frontend/src/workbench/apps-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # 工作页恢复卡 + 如实标签
    assert "流程运行恢复" in task_island
    assert "data-recovery-state" in task_island
    for label in ("持久恢复未启用", "持久恢复不可用", "未开始持久恢复"):
        assert label in page
    assert "/recovery-status" in page
    assert "workflowRecoveryStatus" in page
    # 连接应用 Activepieces 真状态卡
    assert "data-activepieces-status" in apps_island
    assert "连接本地运行时" in apps_island
    assert "/v1/connect-apps/activepieces/status" in page
    assert "/v1/connect-apps/activepieces/connect" in page
    # 旧呈现已删：local_runtime 账号不再给 Key/OAuth 入口
    assert 'a.auth_method!=="local_runtime"' in page
    assert "无凭据本地运行时（版本锁探活通过才算已连接）" in page
    # 授权面标签消费后端 authorization.label（不改工作台形态）
    assert "st.activepieces.authorization" in page
    assert "写操作（对外发送）始终须先批准" in page
    # 不新增一级入口：菜单形态未动
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page
