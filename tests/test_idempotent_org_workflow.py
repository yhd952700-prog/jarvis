"""建单幂等扫查第五批（登记面）：org 节点/任职 + workflow 定义。

重试/双击此前：org 节点同名 409 误报失败（其实已建）、任职
409、工作流定义/副本/导入每发新建一份。口径与
gateway/idempotency.py 一致：同键同体回放原结果、同键异体
409、无键行为不变。Space 认领/节点存在等门在包装前执行，
非成员/不存在不落幂等表；子资源路径入指纹跨父对象不串。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.gateway import org
from src.gateway.ai_management import GoalViewer
from src.gateway.idempotency import _reset_idempotency_store
from src.gateway.workflow import build_router as build_workflow_router
from src.workflow.definition import builtin_submit_approve_execute_archive

ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ORG_DB", str(tmp_path / "org.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "wf.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_IDEMPOTENCY_DB", str(tmp_path / "idem.db"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    _reset_idempotency_store()
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    app = FastAPI()
    app.include_router(org.router)
    app.include_router(build_workflow_router(lambda: ROOT))
    app.dependency_overrides[org._org_viewer] = lambda: ROOT
    # viewer write sweep 后 org 写路由走 _org_write_viewer；夹具注入
    # ROOT 本人，须同 override 写依赖，否则无令牌 401。
    app.dependency_overrides[org._org_write_viewer] = lambda: ROOT
    yield TestClient(app, raise_server_exceptions=False)
    _reset_idempotency_store()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


def test_org_node_same_key_replays_one(client):
    payload = {"name": "销售部", "kind": "department"}
    r1 = client.post("/v1/org/nodes", json=payload,
                     headers={"Idempotency-Key": "node-1"})
    r2 = client.post("/v1/org/nodes", json=payload,
                     headers={"Idempotency-Key": "node-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["node"]["node_id"] == r2.json()["node"]["node_id"]
    assert r2.headers.get("Idempotency-Replayed") == "true"
    tree = client.get("/v1/org/tree").json()
    assert tree["node_count"] == 1
    # 同键异体 409，不新增
    r3 = client.post("/v1/org/nodes", json=dict(payload, name="市场部"),
                     headers={"Idempotency-Key": "node-1"})
    assert r3.status_code == 409, r3.text
    assert client.get("/v1/org/tree").json()["node_count"] == 1
    # 无键同名仍走既有同名 409（行为不变）
    r4 = client.post("/v1/org/nodes", json=payload)
    assert r4.status_code == 409, r4.text


def test_org_member_same_key_replays_one(client, monkeypatch):
    node = client.post("/v1/org/nodes", json={"name": "运营部"})
    assert node.status_code == 201, node.text
    nid = node.json()["node"]["node_id"]
    # human 主体校验走身份内核：桩成存在账号
    import src.kernels.identity as identity_module

    class _Mgr:
        def get_account(self, sid):
            return object() if sid == "root" else None

    monkeypatch.setattr(identity_module, "get_identity_manager",
                        lambda: _Mgr())
    payload = {"subject_type": "human", "subject_id": "root",
               "title": "负责人"}
    r1 = client.post(f"/v1/org/nodes/{nid}/members", json=payload,
                     headers={"Idempotency-Key": "mem-1"})
    r2 = client.post(f"/v1/org/nodes/{nid}/members", json=payload,
                     headers={"Idempotency-Key": "mem-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert (r1.json()["assignment"]["assignment_id"]
            == r2.json()["assignment"]["assignment_id"])
    assert r2.headers.get("Idempotency-Replayed") == "true"
    assert client.get("/v1/org/tree").json()["assignment_count"] == 1


def test_workflow_definition_same_key_replays_one(client):
    payload = builtin_submit_approve_execute_archive()
    payload["name"] = "审批流"
    r1 = client.post("/v1/workflow/definitions", json=payload,
                     headers={"Idempotency-Key": "wf-1"})
    r2 = client.post("/v1/workflow/definitions", json=payload,
                     headers={"Idempotency-Key": "wf-1"})
    assert r1.status_code == r2.status_code == 201, r2.text
    assert r1.json()["definition"]["def_id"] == \
        r2.json()["definition"]["def_id"]
    assert r2.headers.get("Idempotency-Replayed") == "true"
    rows = client.get("/v1/workflow/definitions").json()["definitions"]
    assert len(rows) == 1
    # 无键同文仍可建第二份（合法同名定义）
    r3 = client.post("/v1/workflow/definitions", json=payload)
    assert r3.status_code == 201, r3.text
    rows = client.get("/v1/workflow/definitions").json()["definitions"]
    assert len(rows) == 2
    # 同键异体 409
    other = dict(payload, name="别的流")
    r4 = client.post("/v1/workflow/definitions", json=other,
                     headers={"Idempotency-Key": "wf-1"})
    assert r4.status_code == 409, r4.text


def test_workflow_duplicate_and_import_same_key_replay_one(client):
    payload = builtin_submit_approve_execute_archive()
    payload["name"] = "源流"
    src = client.post("/v1/workflow/definitions", json=payload)
    assert src.status_code == 201, src.text
    def_id = src.json()["definition"]["def_id"]
    d1 = client.post(f"/v1/workflow/definitions/{def_id}/duplicate",
                     json={"name": "副本流"},
                     headers={"Idempotency-Key": "dup-1"})
    d2 = client.post(f"/v1/workflow/definitions/{def_id}/duplicate",
                     json={"name": "副本流"},
                     headers={"Idempotency-Key": "dup-1"})
    assert d1.status_code == d2.status_code == 201, d2.text
    assert d1.json()["definition"]["def_id"] == \
        d2.json()["definition"]["def_id"]
    assert d2.headers.get("Idempotency-Replayed") == "true"

    imp = builtin_submit_approve_execute_archive()
    imp["name"] = "导入流"
    i1 = client.post("/v1/workflow/import", json={"definition": imp},
                     headers={"Idempotency-Key": "imp-1"})
    i2 = client.post("/v1/workflow/import", json={"definition": imp},
                     headers={"Idempotency-Key": "imp-1"})
    assert i1.status_code == i2.status_code == 201, i2.text
    assert i1.json()["definition"]["def_id"] == \
        i2.json()["definition"]["def_id"]
    rows = client.get("/v1/workflow/definitions").json()["definitions"]
    assert len(rows) == 3
