"""后端融合第十六批分片 A：Space 负测扩面（事件/驾驶舱集合/用量汇总）。

新面（避十五批 workbench 员工群聊/chat 读/cross-device、十四批
workflow 运行、十三批审批祖先、十二批知识记忆、十一批 automation/
routines/reminders）：
1. events 列表/stream 省略 space_id 只认 payload principal 归属——
   被移出成员本人仍收甲 Space 事件全文与计数（自报 space_id 已验
   membership，省略反而不验）。
2. dashboard summary 会话集合与 roster 名册只认账号子树/owner——
   祖先非成员见甲员工名与计数，被移出成员 owner 本人仍见甲会话
   id/轮次与甲员工名。
3. usage summary/by-task 省略 space_id 走账号全集——被移出成员
   本人甲 Space 用量行仍进总量/by_bot/by_task 计数，自报正确
   space_id 已验 membership、省略反而不验。
修法收敛 space_guard 单权威（entity_space_member_ok 实体门 +
viewer_visible_space_ids 列表/计数门 + agent 绑定解析）；不可见
零副作用，root/成员/无 Space legacy 口径不回退。真实
CompanySpaceStore / workbench / conversation / EmployeeStore /
account_usage / event bus / HTTP，无业务 Mock。
"""
from __future__ import annotations

import json
import uuid
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.ai.conversation_store as conv_module
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import account_usage
from src.gateway.owner_data import owner_router as owner_data_router
from src.gateway.owner_data import router as accounts_router
from src.gateway.account_context import (
    AccountContext, require_account_principal)
from src.gateway.ai_management import GoalViewer
from src.gateway.dashboard import router as dashboard_router
from src.gateway.events import router as events_router
from src.gateway.policy import require_bearer_payload
from src.gateway.roster import router as roster_router
from src.gateway.usage_summary import build_router as usage_router
from src.kernels.identity import _accounts, get_identity_manager
from src.workbench.store import _reset_workbench_store, get_workbench_store


def _ctx(principal, subtree, root=False):
    node = _accounts.AccountNode(
        principal=principal, parent_id=None if root else "boss",
        depth=0 if root else 1, root_id="boss")
    return AccountContext(principal=principal, node=node,
                          subtree=tuple(subtree))


BOSS = _ctx("boss", ["boss", "manager", "alice", "dave"], root=True)
MANAGER = _ctx("manager", ["manager", "alice"])
ALICE = _ctx("alice", ["alice"])
DAVE = _ctx("dave", ["dave"])


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB",
                       str(tmp_path / "usage.sqlite3"))
    account_usage._initialised.clear()
    _reset_company_space_store()
    _reset_workbench_store()
    conv_module._conversation_store = None
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("manager", "alice", "dave"):
        manager.register_self_service_account(name)
    store = get_company_space_store()
    company = store.create_company("公司A", owner="alice")
    store.add_member(company["space_id"], "dave", "member", actor="alice")
    store.bind_bot("bot-a", company["company_id"])
    store.bind_bot("bot-d", company["company_id"])
    wb = get_workbench_store()
    wb.create_bot("alice", {"id": "bot-a", "name": "甲公司机密员工",
                            "company_id": company["company_id"],
                            "space_id": company["space_id"]})
    wb.create_bot("dave", {"id": "bot-d", "name": "乙成员机密员工",
                           "company_id": company["company_id"],
                           "space_id": company["space_id"]})
    wb.create_bot("alice", {"id": "bot-legacy", "name": "无空间员工"})
    conv = conv_module.get_conversation_store()
    conv.append_turn("jarvis-alice-workbench-bot-a", 1,
                     "甲公司机密问题甲", "甲公司机密回答甲",
                     owner_principal="alice")
    conv.append_turn("jarvis-dave-workbench-bot-d", 1,
                     "甲公司机密问题乙", "甲公司机密回答乙",
                     owner_principal="dave")
    conv.append_turn("jarvis-dave-default", 1,
                     "个人普通问题", "个人普通回答",
                     owner_principal="dave")
    conv.backfill_chat_session_space_ids()
    ws = tmp_path / "ws"
    ws.mkdir(parents=True, exist_ok=True)
    employees = {
        "甲公司机密员工": {"name": "甲公司机密员工", "employee_id": "bot-a",
                           "owner_account_id": "alice", "agents": [],
                           "tasks": []},
        "乙成员机密员工": {"name": "乙成员机密员工", "employee_id": "bot-d",
                           "owner_account_id": "dave", "agents": [],
                           "tasks": []},
        "无空间员工": {"name": "无空间员工", "employee_id": "bot-legacy",
                       "owner_account_id": "alice", "agents": [],
                       "tasks": []},
    }
    (ws / "jarvis_employees.json").write_text(
        json.dumps({"version": 1, "employees": employees},
                   ensure_ascii=False), encoding="utf-8")
    assert account_usage.record_usage(
        actor="dave", key_owner="dave", model="priced-model",
        tokens_in=100, tokens_out=0, session_id="workbench-bot-d",
        correlation_id="usage-space-dave", estimated=False,
        space_id=company["space_id"])
    assert account_usage.record_usage(
        actor="dave", key_owner="dave", model="priced-model",
        tokens_in=10, tokens_out=0, session_id="default",
        correlation_id="usage-legacy-dave", estimated=False)
    assert account_usage.record_usage(
        actor="alice", key_owner="alice", model="priced-model",
        tokens_in=50, tokens_out=0, session_id="workbench-bot-a",
        correlation_id="usage-space-alice", estimated=False,
        space_id=company["space_id"])
    holder = {"ctx": BOSS, "subject": "boss", "sovereign": False}
    app = FastAPI()
    app.include_router(dashboard_router)
    app.include_router(roster_router)
    app.include_router(events_router)
    app.include_router(accounts_router)
    app.include_router(owner_data_router)
    app.include_router(usage_router(
        viewer_dependency=lambda: GoalViewer(
            principal=holder["ctx"].principal,
            subtree=holder["ctx"].subtree,
            is_root=holder["ctx"].is_root)))
    app.dependency_overrides[require_account_principal] = (
        lambda: holder["ctx"])
    app.dependency_overrides[require_bearer_payload] = lambda: (
        SimpleNamespace(
            sub=holder["subject"],
            metadata={"kind": "human",
                      "scope": "L0" if holder["sovereign"] else ""}))
    yield {"holder": holder, "client": TestClient(app),
           "space_id": company["space_id"], "store": store}
    conv_module._conversation_store = None
    account_usage._initialised.clear()
    _reset_company_space_store()
    _reset_workbench_store()


def _as(env, ctx):
    env["holder"]["ctx"] = ctx
    env["holder"]["subject"] = ctx.principal


def test_events_omit_space_removed_member_denied(env):
    from src.kernels.event import publish_event

    marker = uuid.uuid4().hex[:8]
    publish_event(type=f"probe.{marker}.space", source="t", data={
        "principal": "dave", "space_id": env["space_id"],
        "secret": "甲公司机密事件"})
    publish_event(type=f"probe.{marker}.legacy", source="t", data={
        "principal": "dave", "secret": "个人普通事件"})
    c = env["client"]
    _as(env, DAVE)
    body = c.get("/v1/events", params={"limit": 100}).json()
    assert f"probe.{marker}.space" in {e["type"] for e in body["events"]}
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    # 省略 space_id：甲事件全文/计数不泄漏，个人事件仍在。
    body = c.get("/v1/events", params={"limit": 100}).json()
    types = {e["type"] for e in body["events"]}
    assert f"probe.{marker}.space" not in types, types
    assert f"probe.{marker}.legacy" in types, types
    assert "甲公司机密事件" not in json.dumps(body, ensure_ascii=False)
    assert body["count"] == len(body["events"])
    # 自报正确 space_id：非成员中性 404（既有口径不回退）。
    r = c.get("/v1/events", params={"space_id": env["space_id"]})
    assert r.status_code == 404, r.text
    # 正对照：alice 成员省略可见自己归属的甲事件需 principal=alice，
    # 这里以 alice 发一条同 Space 事件验证成员不被误拦。
    publish_event(type=f"probe.{marker}.alice", source="t", data={
        "principal": "alice", "space_id": env["space_id"]})
    _as(env, ALICE)
    body = c.get("/v1/events", params={"limit": 100}).json()
    assert f"probe.{marker}.alice" in {e["type"] for e in body["events"]}


def test_dashboard_sessions_and_roster_space_gated(env):
    c = env["client"]
    # 祖先非成员：roster 不见甲员工名/计数，legacy 员工仍在。
    _as(env, MANAGER)
    body = c.get("/v1/dashboard/roster").json()
    names = [e["name"] for e in body["real_employees"]]
    assert "甲公司机密员工" not in names, names
    assert "无空间员工" in names, names
    assert body["totals"]["employees"] == len(names)
    # 正对照：alice 成员、boss root 名册含甲员工。
    _as(env, ALICE)
    names = [e["name"] for e in
             c.get("/v1/dashboard/roster").json()["real_employees"]]
    assert "甲公司机密员工" in names, names
    _as(env, BOSS)
    names = [e["name"] for e in
             c.get("/v1/dashboard/roster").json()["real_employees"]]
    assert "甲公司机密员工" in names, names
    # 被移出成员 owner 本人：dashboard 会话集合与名册甲项消失，
    # 个人 legacy 会话仍在，计数同步。
    _as(env, DAVE)
    body = c.get("/v1/dashboard/summary").json()
    assert "workbench-bot-d" in body["sessions"]["ids"], body["sessions"]
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    body = c.get("/v1/dashboard/summary").json()
    ids = body["sessions"]["ids"]
    assert "workbench-bot-d" not in ids, ids
    assert "default" in ids, ids
    assert body["sessions"]["count"] == len(ids)
    assert all(d["id"] != "workbench-bot-d"
               for d in body["sessions"]["detail"])
    names = [e["name"] for e in
             c.get("/v1/dashboard/roster").json()["real_employees"]]
    assert "乙成员机密员工" not in names, names


def test_usage_omit_space_removed_member_counts_gated(env):
    c = env["client"]
    _as(env, DAVE)
    body = c.get("/v1/usage/summary").json()
    assert body["calls"] == 2 and body["tokens_in"] == 110, body
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    # 省略 space_id：甲行不进总量/by_bot/by_task，legacy 行仍在。
    body = c.get("/v1/usage/summary").json()
    assert body["calls"] == 1 and body["tokens_in"] == 10, body
    assert "bot-d" not in {b["bot_id"] for b in body["by_bot"]}, body
    assert "workbench-bot-d" not in {
        t["task_id"] for t in body["by_task"]}, body
    body = c.get("/v1/usage/by-task").json()
    assert body["total"] == 1, body
    assert "workbench-bot-d" not in {
        t["task_id"] for t in body["tasks"]}, body
    # accounts 用量面同根因：汇总与逐笔明细甲行同消失。
    body = c.get("/v1/accounts/dave/usage").json()
    assert body["calls"] == 1 and body["tokens_in"] == 10, body
    body = c.get("/v1/owner/usage/events?member=dave").json()
    assert body["total"] == 1, body
    assert env["space_id"] not in {
        e.get("space_id") for e in body["events"]}, body
    # 自报正确 space_id：非成员中性 404（既有口径不回退）。
    r = c.get("/v1/usage/summary", params={"space_id": env["space_id"]})
    assert r.status_code == 404, r.text
    # 正对照：alice 成员省略仍见本人甲行，boss root 全见。
    _as(env, ALICE)
    body = c.get("/v1/usage/summary").json()
    assert body["calls"] == 1 and body["tokens_in"] == 50, body
    _as(env, BOSS)
    body = c.get("/v1/usage/summary").json()
    assert body["calls"] == 3 and body["tokens_in"] == 160, body
