"""后端融合第十一批分片 B：Space 负测扩面（新面）。

三面：automation 桌面闸门（自报已开启 Space 绕 membership）/
routines 读面（owner 子树命中绕 Space 成员门）/ reminders 全面
（owner 非成员仍可读改删 space-bound 提醒）。跨 Space、非成员、
自报 space_id 一律拒绝且零副作用；同 Space 成员 / root 正对照照常。
真实 CompanySpaceStore / 真实账号树 / 真实 HTTP / 真实 store，
无业务 Mock。
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token


def _auth(subject: str) -> dict:
    token, _ = create_access_token(
        subject, roles=["admin"], ttl=600,
        metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    from src.company_space import _reset_company_space_store, get_company_space_store
    from src.computer.lease import reset_default_registry
    from src.kernels.identity import get_identity_manager
    from src.tasks.routines import reset_routine_store
    from src.workbench.store import _reset_workbench_store

    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob", "carol", "dave"):
        manager.register_self_service_account(name)

    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_A3S_STATE_FILE", str(tmp_path / "a3s.json"))
    monkeypatch.setenv("JARVIS_ROUTINES_DB", str(tmp_path / "routines.db"))
    monkeypatch.setenv("JARVIS_REMINDERS_DB", str(tmp_path / "reminders.db"))
    monkeypatch.setenv("JARVIS_COMPUTER_LEASE_DB", str(tmp_path / "leases.db"))
    monkeypatch.setenv("JARVIS_AUTOMATION_ENABLED", "1")
    monkeypatch.setenv("JARVIS_AUTOMATION_BACKEND", "native")
    _reset_company_space_store()
    _reset_workbench_store()
    reset_routine_store()
    reset_default_registry()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    b = store.create_company("公司B", "bob")
    store.add_member(a["space_id"], "carol", "viewer", actor="alice")

    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"], "b": b["space_id"],
               "store": store, "tmp": tmp_path}
    reset_default_registry()
    reset_routine_store()
    _reset_company_space_store()
    _reset_workbench_store()


# ------------------------------------------------------------- automation
def test_automation_gate_requires_space_membership(env):
    from src.computer.lease import get_default_registry
    # 甲 Space 已逐 Space 开启本机桌面；乙未开启。
    get_default_registry().set_space_desktop_enabled(env["a"], True)
    c = env["client"]
    # bob 非甲成员自报甲 Space：闸门不得打开（status 不泄漏开关态）。
    r = c.get(f"/v1/automation/status?space_id={env['a']}",
              headers=_auth("bob"))
    assert r.status_code == 200, r.text
    gate = r.json()["gate"]
    assert gate["allowed"] is False and gate["space_open"] is False, gate
    # bob observe/action 自报甲：403 闸门关闭，零执行。
    r = c.post("/v1/automation/observe",
               json={"space_id": env["a"]}, headers=_auth("bob"))
    assert r.status_code == 403, r.text
    assert "automation_gate_closed" in r.text
    r = c.post("/v1/automation/action",
               json={"space_id": env["a"], "action": "list_windows"},
               headers=_auth("bob"))
    assert r.status_code == 403, r.text
    assert "automation_gate_closed" in r.text
    # dave 无任何 Space 自报甲同样拒绝；假 Space 同形拒绝。
    for who, sp in (("dave", env["a"]), ("bob", "sp-nope")):
        r = c.get(f"/v1/automation/status?space_id={sp}", headers=_auth(who))
        assert r.json()["gate"]["allowed"] is False, (who, sp, r.text)
    # 正对照：alice 甲成员 / carol viewer 成员 / boss root 闸门打开；
    # alice 自报乙（非成员且未开启）关闭。
    for who in ("alice", "carol", "boss"):
        r = c.get(f"/v1/automation/status?space_id={env['a']}",
                  headers=_auth(who))
        assert r.json()["gate"]["allowed"] is True, (who, r.text)
    r = c.get(f"/v1/automation/status?space_id={env['b']}",
              headers=_auth("alice"))
    assert r.json()["gate"]["allowed"] is False, r.text
    # alice observe 过闸门（本机非 Windows 后端如实 503，非闸门 403）。
    r = c.post("/v1/automation/observe",
               json={"space_id": env["a"]}, headers=_auth("alice"))
    assert r.status_code != 403, r.text


# --------------------------------------------------------------- routines
def test_routines_read_requires_space_membership(env):
    from src.gateway.ai_management import GoalViewer
    from src.gateway.routines import build_router
    from src.tasks.routines import get_routine_store

    store = get_routine_store()
    routine = store.create_routine(
        name="甲公司例程", owner_account_id="alice", created_by="alice",
        trigger_type="schedule", schedule="0 8 * * *",
        timezone_name="America/Tijuana", action_kind="chat_message",
        action_text="甲公司机密汇报", plan_title="", plan_goal="",
        plan_steps=[], webhook_secret="", agent_bot="bot-a",
        space_id=env["a"])
    rid = routine["routine_id"]
    global_r = store.create_routine(
        name="全局例程", owner_account_id="alice", created_by="alice",
        trigger_type="schedule", schedule="0 9 * * *",
        timezone_name="America/Tijuana", action_kind="chat_message",
        action_text="全局汇报", plan_title="", plan_goal="",
        plan_steps=[], webhook_secret="")

    def client_for(viewer):
        app = FastAPI()
        app.include_router(build_router(lambda: viewer))
        return TestClient(app, raise_server_exceptions=False)

    # dave 是 alice 的上级（子树含 alice）但非甲成员：单查/runs/
    # 列表/汇总全不得见甲例程；全局例程子树口径不变。
    dave = client_for(GoalViewer(
        principal="dave", subtree=("dave", "alice"), is_root=False))
    for path in (f"/v1/routines/{rid}", f"/v1/routines/{rid}/runs"):
        r = dave.get(path)
        assert r.status_code == 404, (path, r.text)
        assert "甲公司" not in r.text
    r = dave.get("/v1/routines")
    assert r.status_code == 200, r.text
    names = {x["name"] for x in r.json()["routines"]}
    assert "甲公司例程" not in names and "全局例程" in names, names
    r = dave.get("/v1/routines/summary")
    assert r.json()["total"] == 1, r.text
    # alice 本人是甲成员正对照；carol viewer 成员但 owner 不在子树
    # 仍不可见（成员门不放宽 owner 口径）；root 不限域。
    alice = client_for(GoalViewer(
        principal="alice", subtree=("alice",), is_root=False))
    r = alice.get(f"/v1/routines/{rid}")
    assert r.status_code == 200 and "甲公司例程" in r.text, r.text
    r = alice.get("/v1/routines")
    assert {x["name"] for x in r.json()["routines"]} == {
        "甲公司例程", "全局例程"}
    carol = client_for(GoalViewer(
        principal="carol", subtree=("carol",), is_root=False))
    assert carol.get(f"/v1/routines/{rid}").status_code == 404
    boss = client_for(GoalViewer(
        principal="boss", subtree=("boss", "alice"), is_root=True))
    assert boss.get(f"/v1/routines/{rid}").status_code == 200
    # alice 被移出甲 Space 后 owner 命中也不再放行。
    env["store"].set_member_role(env["a"], "carol", "owner", actor="alice")
    env["store"].remove_member(env["a"], "alice", actor="carol")
    assert alice.get(f"/v1/routines/{rid}").status_code == 404
    r = alice.get("/v1/routines")
    assert "甲公司例程" not in r.text, r.text
    assert store.get_routine(global_r["routine_id"]) is not None


# -------------------------------------------------------------- reminders
def test_reminders_space_bound_requires_membership(env):
    from src.tasks.reminders import get_reminder_service

    service = get_reminder_service()
    # ci-cx: 硬编码 2026-12-25 到期后成过去时间 (create_explicit
    # 拒绝过去时间, CI run 51760232528 shard4 红)。动态未来
    # 时间, 不再写死日期 (test_queue_producer_space 先例)。
    future = datetime.now(timezone.utc) + timedelta(days=30)
    created = service.create_explicit(
        "dave", title="甲公司机密提醒",
        run_at_local=future.strftime("%Y-%m-%dT%H:%M"),
        repeat="once", space_id=env["a"])
    rid = created["id"] if "id" in created else created["reminder_id"]
    plain = service.create_explicit(
        "dave", title="个人提醒",
        run_at_local=(future + timedelta(hours=1)).strftime(
            "%Y-%m-%dT%H:%M"),
        repeat="once")
    pid = plain["id"] if "id" in plain else plain["reminder_id"]
    c = env["client"]
    # dave 是 owner 但非甲成员：列表不含甲提醒，改/删中性 404
    # 零副作用；个人提醒照常。
    r = c.get("/v1/reminders", headers=_auth("dave"))
    assert r.status_code == 200, r.text
    assert "甲公司机密提醒" not in r.text and "个人提醒" in r.text, r.text
    r = c.patch(f"/v1/reminders/{rid}", json={"title": "被改"},
                headers=_auth("dave"))
    assert r.status_code == 404, r.text
    r = c.delete(f"/v1/reminders/{rid}", headers=_auth("dave"))
    assert r.status_code == 404, r.text
    record = service.store.get(rid, user_id="dave")
    assert record and record["title"] == "甲公司机密提醒", record
    assert not record.get("cancelled_at"), record
    r = c.get("/v1/reminders/pending", headers=_auth("dave"))
    assert r.json()["counts"]["upcoming"] == 1, r.text
    # 正对照：dave 入甲 Space 后可见可改；个人提醒删除照常。
    env["store"].add_member(env["a"], "dave", "member", actor="alice")
    r = c.get("/v1/reminders", headers=_auth("dave"))
    assert "甲公司机密提醒" in r.text, r.text
    r = c.patch(f"/v1/reminders/{rid}", json={"title": "甲提醒改名"},
                headers=_auth("dave"))
    assert r.status_code == 200, r.text
    r = c.delete(f"/v1/reminders/{pid}", headers=_auth("dave"))
    assert r.status_code == 200, r.text
