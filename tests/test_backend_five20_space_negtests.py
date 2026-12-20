"""后端融合第二十批分片 A：Space 最终负测新面根修。

系统扫 gateway/api 剩余面后确认四处真缺口（避十五至十九批已修面：
workbench/chat/cross-device、events/dashboard/roster/usage、ai_management
员工/skills 绑定、org 任职/shared_threads/goals/workflows、avatar-state/
org-export/projects；briefing/profile/pet/sync 只认本人、plans/teach/
ops_console/a3m owner 面 root-only、org_templates 只认本人账号、
support 工单无 Space 实体，登记无缺口）：
1. team 任务市场面：GET /v1/team/market 的 members 池只认 owner 子树
   （_market_members）——祖先非成员见甲 Space 员工名/岗位/space_id/
   信誉与负载计数，被移出成员 owner 本人仍见；auto-assign 选人池同病
   （claim 本身已有成员门）。
2. 员工用量/状态面：a2a usage/bot、usage/caps 读写与 a2b bots/{id}/status
   只认 owner 子树（两处重复判定），cost/metering cap/{bot_id} 无员工门
   ——祖先非成员/被移出 owner 可读甲员工用量与额度、改额度、改状态，
   任一已认证成员猜 bot_id 可读额度熔断面。
3. a2b 任务腿面：universal_search 任务腿、migration/export 任务腿、
   collect_overview 计数只按 owners=[本人] 查台账，未传
   visible_space_ids——被移出成员 owner 本人仍搜到/导出甲 Space 任务
   标题与描述、总览计数含甲任务。
4. connection_center test-field/runs 面：运行记录列表全集返回——任一
   已认证成员见他 Space 运行的 bot_id/space_id/detail/summary 摘录与计数。
修法收敛 space_guard 单权威（agent_space_member_ok /
viewer_visible_space_ids），删 a2b 重复员工判定；不可见中性 404/列表
剔除计数同步零副作用，root/成员/无 Space legacy 口径不回退。真实
CompanySpaceStore/身份树/workbench sqlite/任务台账/连接中心 sqlite/HTTP，
无业务 Mock。
"""
from __future__ import annotations

import json
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.kernels.identity as identity_module
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import a2a, a2b, connection_center, cost_metering_api, team
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway.task_ledger import get_task_ledger, reset_task_ledger_instances
from src.integrations.connection_center import (
    ConnectionCenter,
    InMemoryCredentialVault,
)
from src.integrations.test_field import _record
from src.kernels.identity import get_identity_manager
from src.workbench.store import _reset_workbench_store, get_workbench_store

# (principal, subtree)
BOSS = ("boss", ("boss", "manager", "alice", "dave"))
MANAGER = ("manager", ("manager", "alice"))
ALICE = ("alice", ("alice",))
DAVE = ("dave", ("dave",))


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB", str(tmp_path / "ledger.db"))
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(tmp_path / "a2a.json"))
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(tmp_path / "a2b.json"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_company_space_store()
    _reset_workbench_store()
    reset_task_ledger_instances()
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
    ledger = get_task_ledger()
    for goal_id, state, owner, bot, title in (
            ("goal-a", "completed", "alice", "bot-a", "甲公司机密任务"),
            ("open-a", "created", "alice", "", "甲公司待分配任务"),
            ("task-d", "created", "dave", "", "乙成员机密任务")):
        entry = {"goal_id": goal_id, "state": state,
                 "natural_language": title, "owner_account_id": owner,
                 "created_at": 1000.0, "tasks": [],
                 "space_id": company["space_id"]}
        if bot:
            entry["assigned_employee_id"] = bot
            entry["assigned_employee"] = bot
        ledger.sync_goal(entry)
    ledger.sync_goal({"goal_id": "task-legacy", "state": "created",
                      "natural_language": "无空间任务",
                      "owner_account_id": "dave",
                      "created_at": 1000.0, "tasks": []})
    center = ConnectionCenter(str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    connection_center.set_center(center)
    _record(center, {"run_id": "run-a", "service_id": "google-drive",
                     "bot_id": "bot-a", "space_id": company["space_id"],
                     "operation": "list_files", "status": "ok",
                     "detail": "甲公司机密摘录",
                     "summary": {"count": 7}, "task_id": "",
                     "created_at": time.time()})
    _record(center, {"run_id": "run-legacy", "service_id": "google-drive",
                     "bot_id": "", "space_id": "",
                     "operation": "status", "status": "ok",
                     "detail": "无空间运行", "summary": {"count": 1},
                     "task_id": "", "created_at": time.time() - 1})

    def ctx(viewer):
        node = manager.get_account(viewer[0])
        return AccountContext(principal=viewer[0], node=node,
                              subtree=tuple(viewer[1]), standalone=False)

    holder = {"viewer": BOSS}
    app = FastAPI()
    for router in (team.router, a2a.router, a2b.router,
                   cost_metering_api.router, connection_center.router):
        app.include_router(router)
    app.dependency_overrides[require_account_principal] = (
        lambda: ctx(holder["viewer"]))
    app.dependency_overrides[require_write_account_principal] = (
        lambda: ctx(holder["viewer"]))
    client = TestClient(app, raise_server_exceptions=False)
    yield {"holder": holder, "client": client, "ctx": ctx,
           "space_id": company["space_id"], "store": store}
    connection_center.set_center(None)
    _reset_company_space_store()
    _reset_workbench_store()
    reset_task_ledger_instances()
    monkeypatch.setattr(identity_module, "_global_manager", None)


def _as(env, viewer):
    env["holder"]["viewer"] = viewer


def test_team_market_members_ancestor_removed_gated(env):
    c = env["client"]
    # 祖先非成员：members 池不见甲员工名/计数，legacy 员工仍在，
    # 待分配甲任务本就走 visible_space_ids 不可见。
    _as(env, MANAGER)
    body = c.get("/v1/team/market").json()
    ids = [m["id"] for m in body["members"]]
    assert "bot-a" not in ids, body
    assert "bot-legacy" in ids, body
    assert "甲公司机密" not in json.dumps(body, ensure_ascii=False), body
    assert [t["task_id"] for t in body["open_tasks"]] == ["task-legacy"], body
    assert body["open_total"] == 1, body
    # 正对照：alice 成员、boss root 见甲员工与待分配任务。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = c.get("/v1/team/market").json()
        assert "bot-a" in [m["id"] for m in body["members"]], body
        assert body["open_total"] == 3, body
    # 被移出成员 owner 本人：乙员工退出 members 池。
    _as(env, DAVE)
    body = c.get("/v1/team/market").json()
    assert "bot-d" in [m["id"] for m in body["members"]], body
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    body = c.get("/v1/team/market").json()
    assert "bot-d" not in [m["id"] for m in body["members"]], body
    assert "乙成员机密" not in json.dumps(body, ensure_ascii=False), body


def test_bot_usage_caps_status_ancestor_removed_gated(env):
    c = env["client"]
    # 祖先非成员：读用量/额度、改额度、改状态、猜 id 读熔断面全 404。
    _as(env, MANAGER)
    assert c.get("/v1/a2a/usage/bot/bot-a").status_code == 404
    assert c.get("/v1/a2a/usage/caps/bot-a").status_code == 404
    r = c.post("/v1/a2a/usage/caps",
               json={"bot_id": "bot-a", "cap_usd": 1.0})
    assert r.status_code == 404, r.text
    r = c.post("/v1/a2b/bots/bot-a/status",
               json={"bot_id": "bot-a", "status": "thinking"})
    assert r.status_code == 404, r.text
    assert c.get("/v1/cost/metering/cap/bot-a").status_code == 404
    # 正对照：alice 成员、boss root 可读，额度未被越权改动。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        assert c.get("/v1/a2a/usage/bot/bot-a").status_code == 200
        cap = c.get("/v1/a2a/usage/caps/bot-a")
        assert cap.status_code == 200, cap.text
        assert cap.json().get("cap_usd") != 1.0, cap.text
        assert c.get("/v1/cost/metering/cap/bot-a").status_code == 200
    # legacy 员工祖先口径不变（owner 子树可见）。
    _as(env, MANAGER)
    assert c.get("/v1/a2a/usage/bot/bot-legacy").status_code == 200
    # 被移出成员 owner 本人：乙员工用量/额度/状态/熔断面全 404。
    _as(env, DAVE)
    assert c.get("/v1/a2a/usage/bot/bot-d").status_code == 200
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    assert c.get("/v1/a2a/usage/bot/bot-d").status_code == 404
    assert c.get("/v1/a2a/usage/caps/bot-d").status_code == 404
    r = c.post("/v1/a2a/usage/caps",
               json={"bot_id": "bot-d", "cap_usd": 2.0})
    assert r.status_code == 404, r.text
    r = c.post("/v1/a2b/bots/bot-d/status",
               json={"bot_id": "bot-d", "status": "thinking"})
    assert r.status_code == 404, r.text
    assert c.get("/v1/cost/metering/cap/bot-d").status_code == 404
    _as(env, BOSS)
    cap = c.get("/v1/a2a/usage/caps/bot-d")
    assert cap.status_code == 200 and cap.json().get("cap_usd") != 2.0


def test_a2b_task_legs_removed_owner_gated(env):
    # 成员时：搜索/导出/总览含乙 Space 任务与 legacy 任务。
    found = a2b.universal_search("dave", "乙成员机密",
                                 context=env["ctx"](DAVE))
    assert "乙成员机密任务" in json.dumps(found, ensure_ascii=False), found
    export = a2b.build_migration_export("dave", context=env["ctx"](DAVE))
    titles = [t.get("title") for t in export["tasks"]]
    assert "乙成员机密任务" in titles and "无空间任务" in titles, titles
    overview = a2b.collect_overview("dave")
    assert overview["tasks"]["total"] == 2, overview
    # 被移出后：三腿只剩 legacy，甲 Space 标题/计数不泄漏。
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    found = a2b.universal_search("dave", "乙成员机密",
                                 context=env["ctx"](DAVE))
    assert "乙成员机密" not in json.dumps(found["results"],
                                           ensure_ascii=False), found
    export = a2b.build_migration_export("dave", context=env["ctx"](DAVE))
    titles = [t.get("title") for t in export["tasks"]]
    assert titles == ["无空间任务"], titles
    overview = a2b.collect_overview("dave")
    assert overview["tasks"]["total"] == 1, overview
    # 正对照：alice 成员总览含甲两任务，root 不限域（本人名下无任务
    # 时为 0，口径不变）；alice 搜索见甲任务。
    assert a2b.collect_overview("alice")["tasks"]["total"] == 2
    found = a2b.universal_search("alice", "甲公司机密",
                                 context=env["ctx"](ALICE))
    assert "甲公司机密任务" in json.dumps(found, ensure_ascii=False), found


def test_test_field_runs_cross_space_gated(env):
    c = env["client"]
    # 祖先非成员与无关成员：只见 legacy 运行，计数同步。
    for viewer in (MANAGER, DAVE):
        _as(env, viewer)
        if viewer is DAVE:
            # dave 是成员，正对照在下方；此处先移出再验不可见。
            assert env["store"].remove_member(env["space_id"], "dave",
                                               actor="alice")
        body = c.get("/v1/connection-center/test-field/runs").json()
        ids = [r["run_id"] for r in body["runs"]]
        assert ids == ["run-legacy"], body
        assert body["count"] == 1, body
        assert "甲公司机密" not in json.dumps(body, ensure_ascii=False)
    # 正对照：alice 成员、boss root 见全部运行与计数。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = c.get("/v1/connection-center/test-field/runs").json()
        assert {r["run_id"] for r in body["runs"]} == {
            "run-a", "run-legacy"}, body
        assert body["count"] == 2, body
