"""Routines 独立页后端契约：列表 Space 隔离、编辑动作/员工/归属、
启停/删除、下次与最近运行字段。"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.tasks.routines as routines_module
from src.company_space import CompanySpaceStore, _reset_company_space_store
from src.gateway.ai_management import GoalViewer
from src.gateway.routines import build_router as build_routines_router

ALICE = GoalViewer(principal="alice", subtree=("alice",), is_root=True)
BOB = GoalViewer(principal="bob", subtree=("bob",), is_root=True)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ROUTINES_DB", str(tmp_path / "routines.db"))
    db = str(tmp_path / "company_space.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    _reset_company_space_store()
    routines_module.reset_routine_store()
    store = CompanySpaceStore(db)
    comp_a = store.create_company("甲空间", "alice")
    comp_b = store.create_company("乙空间", "bob")
    store.bind_bot("bot-a", comp_a["company_id"])
    yield {"a": comp_a, "b": comp_b}
    routines_module.reset_routine_store()
    _reset_company_space_store()


def _client(viewer):
    app = FastAPI()
    app.include_router(build_routines_router(lambda: viewer))
    return TestClient(app)


def _payload(name, **kw):
    body = {
        "name": name, "trigger_type": "schedule",
        "schedule_text": "每天早上8点", "timezone": "America/Tijuana",
        "action_kind": "chat_message", "action_text": "汇报进度",
    }
    body.update(kw)
    return body


def test_list_space_isolation_and_cross_space_404(env):
    alice, bob = _client(ALICE), _client(BOB)
    sp_a, sp_b = env["a"]["space_id"], env["b"]["space_id"]
    r1 = alice.post("/v1/routines", json=_payload("甲例程", space_id=sp_a))
    assert r1.status_code == 201, r1.text
    r2 = alice.post("/v1/routines", json=_payload("全局例程"))
    assert r2.status_code == 201, r2.text
    # 带 space_id 只列该 Space，全局不串入
    names = [r["name"] for r in
             alice.get("/v1/routines", params={"space_id": sp_a}).json()["routines"]]
    assert names == ["甲例程"]
    # 不带 = 全部（含全局）
    names = [r["name"] for r in alice.get("/v1/routines").json()["routines"]]
    assert set(names) == {"甲例程", "全局例程"}
    # 非成员跨 Space 中性 404；不存在同形
    assert bob.get("/v1/routines", params={"space_id": sp_a}).status_code == 404
    assert alice.get("/v1/routines",
                     params={"space_id": "sp-nope"}).status_code == 404
    # 下次/最近运行字段在位
    row = alice.get("/v1/routines",
                    params={"space_id": sp_a}).json()["routines"][0]
    assert row["next_run_at"] and row["space_id"] == sp_a
    assert "last_run_at" in row and row["enabled"] is True


def test_edit_action_agent_space_and_lifecycle(env):
    alice = _client(ALICE)
    sp_a = env["a"]["space_id"]
    rid = alice.post("/v1/routines", json=_payload("待改")).json()["routine"]["routine_id"]
    # 编辑动作+员工+归属
    r = alice.patch(f"/v1/routines/{rid}", json={
        "name": "已改", "action_text": "查库存", "agent_bot": "bot-a",
        "space_id": sp_a, "schedule_text": "每天晚上9点"})
    assert r.status_code == 200, r.text
    row = r.json()["routine"]
    assert row["name"] == "已改" and row["action_text"] == "查库存"
    assert row["agent_bot"] == "bot-a" and row["space_id"] == sp_a
    assert row["next_run_at"]
    # 移回全局（显式 null）
    r = alice.patch(f"/v1/routines/{rid}", json={"space_id": None})
    assert r.json()["routine"]["space_id"] is None
    # 员工属甲 Space、归属乙 Space（alice 非乙成员先 404）
    r = alice.patch(f"/v1/routines/{rid}",
                    json={"space_id": env["b"]["space_id"]})
    assert r.status_code == 404
    # 空动作拒绝
    assert alice.patch(f"/v1/routines/{rid}",
                       json={"action_text": "  "}).status_code == 422
    # 启停/手动跑记录/删除
    assert alice.post(f"/v1/routines/{rid}/disable").json()["routine"]["enabled"] is False
    assert alice.post(f"/v1/routines/{rid}/run").status_code == 409
    assert alice.post(f"/v1/routines/{rid}/enable").json()["routine"]["enabled"] is True
    run = alice.post(f"/v1/routines/{rid}/run")
    assert run.status_code == 200, run.text
    runs = alice.get(f"/v1/routines/{rid}/runs").json()["runs"]
    assert len(runs) == 1
    assert alice.delete(f"/v1/routines/{rid}").json()["deleted"] is True
    assert alice.get(f"/v1/routines/{rid}").status_code == 404
