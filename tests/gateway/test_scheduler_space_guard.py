"""正式包门 1 网关面：/v1/scheduler Space 校验 + cancel/redrive 权限。"""
from __future__ import annotations

import types

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.gateway import space_guard
from src.gateway.ai_management import GoalViewer
from src.gateway.scheduler_status import build_router
from src.tasks.local_scheduler import CANCELLED, DEAD, PENDING, LocalScheduler

MEMBERSHIPS = {  # (principal, space) -> role
    ("alice", "space-a"): "member",
    ("bob", "space-a"): "admin",
    ("carol", "space-b"): "admin",
}


def _fake_require_space_context(context, space_id, required_roles=None):
    role = MEMBERSHIPS.get((context.principal, space_id))
    if role is None and not context.is_root:
        raise HTTPException(404, detail={"code": "company_or_space_not_found"})
    role = role or "owner"
    if required_roles and role not in required_roles:
        raise HTTPException(403, detail={"code": "space_role_required"})
    return types.SimpleNamespace(space_id=space_id, role=role)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(
        space_guard, "require_space_context", _fake_require_space_context)
    sched = LocalScheduler(str(tmp_path / "s.db"), audit_sink=lambda *a: None)
    a = sched.enqueue("j", job_key="a1", space_id="space-a")
    b = sched.enqueue("j", job_key="b1", space_id="space-b")
    dead = sched.enqueue("j", job_key="d1", space_id="space-a")
    sched._conn.execute(
        "UPDATE local_jobs SET status='dead', attempts=3 WHERE id=?", (dead,))
    holder = {"viewer": GoalViewer(principal="root", subtree=("root",), is_root=True)}
    app = FastAPI()
    app.state.local_scheduler_host = types.SimpleNamespace(scheduler=sched)
    app.include_router(build_router(lambda: holder["viewer"]))
    yield TestClient(app), sched, holder, {"a": a, "b": b, "dead": dead}
    sched.close()


def _as(holder, principal, is_root=False):
    holder["viewer"] = GoalViewer(
        principal=principal, subtree=(principal,), is_root=is_root)


def test_root_unscoped_unchanged(env):
    client, sched, holder, ids = env
    r = client.get("/v1/scheduler/jobs")
    assert r.status_code == 200
    assert {j["id"] for j in r.json()["jobs"]} == set(ids.values())
    assert client.get(f"/v1/scheduler/jobs/{ids['b']}").status_code == 200


def test_member_without_space_context_403(env):
    client, sched, holder, ids = env
    _as(holder, "alice")
    assert client.get("/v1/scheduler/jobs").status_code == 403
    assert client.get("/v1/scheduler/stats").status_code == 403
    assert client.get("/v1/scheduler/dead-letters").status_code == 403
    assert client.get(f"/v1/scheduler/jobs/{ids['a']}").status_code == 403


def test_member_scoped_read_and_cross_space_404(env):
    client, sched, holder, ids = env
    _as(holder, "alice")
    r = client.get("/v1/scheduler/jobs", params={"space_id": "space-a"})
    assert {j["id"] for j in r.json()["jobs"]} == {ids["a"], ids["dead"]}
    # 跨 Space job 与不存在同形
    assert client.get(f"/v1/scheduler/jobs/{ids['b']}",
                      params={"space_id": "space-a"}).status_code == 404
    assert client.get("/v1/scheduler/jobs/99999",
                      params={"space_id": "space-a"}).status_code == 404
    # 自报他人 Space（非成员）404
    assert client.get("/v1/scheduler/jobs",
                      params={"space_id": "space-b"}).status_code == 404


def test_member_cannot_cancel_admin_can_idempotent(env):
    client, sched, holder, ids = env
    _as(holder, "alice")  # member 角色不足
    r = client.post(f"/v1/scheduler/jobs/{ids['a']}/cancel",
                    params={"space_id": "space-a"})
    assert r.status_code == 403
    assert sched.get_job(ids["a"])["status"] == PENDING

    _as(holder, "carol")  # space-b admin 跨 Space cancel 不可见
    r = client.post(f"/v1/scheduler/jobs/{ids['a']}/cancel",
                    params={"space_id": "space-b"})
    assert r.status_code == 404
    assert sched.get_job(ids["a"])["status"] == PENDING

    _as(holder, "bob")  # space-a admin
    r = client.post(f"/v1/scheduler/jobs/{ids['a']}/cancel",
                    params={"space_id": "space-a"})
    assert r.status_code == 200 and r.json()["job"]["status"] == CANCELLED
    r = client.post(f"/v1/scheduler/jobs/{ids['a']}/cancel",
                    params={"space_id": "space-a"})
    assert r.status_code == 200 and r.json()["job"]["cancelled"] is True
    # dead 终态不被 cancel 覆盖
    r = client.post(f"/v1/scheduler/jobs/{ids['dead']}/cancel",
                    params={"space_id": "space-a"})
    assert r.json()["job"]["status"] == DEAD
    assert r.json()["job"]["already_terminal"] is True


def test_redrive_permission_and_cancelled_409(env):
    client, sched, holder, ids = env
    _as(holder, "alice")
    assert client.post(f"/v1/scheduler/dead-letters/{ids['dead']}/redrive",
                       params={"space_id": "space-a"}).status_code == 403
    _as(holder, "bob")
    r = client.post(f"/v1/scheduler/dead-letters/{ids['dead']}/redrive",
                    params={"space_id": "space-a"})
    assert r.status_code == 200
    assert r.json()["redriven_from"] == ids["dead"]
    assert r.json()["job"]["status"] == PENDING
    assert r.json()["job"]["space_id"] == "space-a"
    assert sched.get_job(ids["dead"])["status"] == DEAD
    # cancelled 不可重投
    sched.cancel_job(ids["a"], space_id="space-a")
    r = client.post(f"/v1/scheduler/dead-letters/{ids['a']}/redrive",
                    params={"space_id": "space-a"})
    assert r.status_code == 409
    assert sched.get_job(ids["a"])["status"] == CANCELLED
