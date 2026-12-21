"""后端融合第二十一批分片 A：Space 负测（PushHub 快照 + 新面）。

1. 二十批登记遗留：a2a overview/team 全局 PushHub 快照不分
   owner/Space——publish_push_refresh(owner) 按 owner 现算总览计数/
   小队成员名后推入全局单槽，任一已认证成员经 GET /v1/a2a/overview
   轮询或 WS /ws/status 重放/直播即可拿甲 Space 计数与成员名，
   且后发布者覆盖先发布者。根修：hub 事件打 owner/Space 标记、
   快照按 owner 分槽，投递/重放/轮询/发送时按订阅者可见 Space
   过滤（space_guard.viewer_visible_space_ids 单权威）；同通道
   notice/bot.status/budget/task/approval 事件带 owner/bot/space
   标记同门，未标记事件只给 root/进程内订阅者。
2. 新面（避十五至二十批已修面）：剩余任务台账腿未传
   visible_space_ids——a2b tasks/stalled、a3s export/tasks（及
   by-type 任务段）、晚间小结 build_evening_digest_text 只按
   owners 查，被移出成员 owner 本人仍见甲 Space 任务标题/计数；
   a2b participants 单查/续记与 human-waits 单查无 owner/Space
   门，任一已认证成员猜 session/task id 可读甲参与者发言/负责
   项与等人问题/上下文；notices/audit 与 ops/log 全集返回，
   任一成员见他人违规通知标题/计数与系统操作标签/详情。
修法收敛 space_guard 单权威；不可见中性空形/列表剔除计数同步
零副作用，root/成员/无 Space legacy 口径不回退。真实
CompanySpaceStore/身份树/team sqlite/任务台账/HTTP/WS，无业务
Mock（WS 令牌校验替身同 test_audit1 既有口径，主体仍走真实
账号树解析）。
"""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.kernels.identity as identity_module
import src.team.store as team_store_module
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway import a2a, a2b, a3s, policy
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway.task_ledger import get_task_ledger, reset_task_ledger_instances
from src.kernels.identity import get_identity_manager
from src.team import get_team_store
from src.workbench.store import _reset_workbench_store, get_workbench_store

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
    monkeypatch.setattr(team_store_module, "_team_store", None)
    from src.kernels.event import EventBus
    monkeypatch.setattr(a2a, "_HUB", a2a.PushHub(bus=EventBus()))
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
    wb = get_workbench_store()
    wb.create_bot("alice", {"id": "bot-a", "name": "甲公司机密员工",
                            "job": "研究", "model_id": "model-x"})
    team = get_team_store()
    team.create_member("alice", "research", "甲小队机密成员")
    team.create_member("dave", "research", "乙小队机密成员")
    team.create_member("manager", "research", "经理小队成员")
    ledger = get_task_ledger()
    for goal_id, state, owner, title, space in (
            ("goal-a", "failed", "alice", "甲公司机密任务", True),
            ("task-d", "failed", "dave", "乙成员机密任务", True),
            ("task-legacy", "failed", "dave", "无空间任务", False)):
        entry = {"goal_id": goal_id, "state": state,
                 "natural_language": title, "owner_account_id": owner,
                 "created_at": 1000.0, "tasks": []}
        if space:
            entry["space_id"] = company["space_id"]
        ledger.sync_goal(entry)

    def ctx(viewer):
        node = manager.get_account(viewer[0])
        return AccountContext(principal=viewer[0], node=node,
                              subtree=tuple(viewer[1]), standalone=False)

    holder = {"viewer": BOSS}
    app = FastAPI()
    for router in (a2a.router, a2b.router, a3s.router):
        app.include_router(router)
    app.dependency_overrides[require_account_principal] = (
        lambda: ctx(holder["viewer"]))
    app.dependency_overrides[require_write_account_principal] = (
        lambda: ctx(holder["viewer"]))

    def fake_validate(x_jarvis, x_liuhao, authorization, **_kw):
        return SimpleNamespace(sub=holder["viewer"][0],
                               metadata={"kind": "human"})

    monkeypatch.setattr(policy, "require_bearer_payload", fake_validate)
    client = TestClient(app, raise_server_exceptions=False)
    yield {"holder": holder, "client": client, "ctx": ctx,
           "space_id": company["space_id"], "store": store,
           "tmp": tmp_path}
    _reset_company_space_store()
    _reset_workbench_store()
    reset_task_ledger_instances()
    monkeypatch.setattr(identity_module, "_global_manager", None)
    monkeypatch.setattr(team_store_module, "_team_store", None)


def _as(env, viewer):
    env["holder"]["viewer"] = viewer


def _dump(body) -> str:
    return json.dumps(body, ensure_ascii=False)


def test_pushhub_overview_team_polling_owner_space_gated(env):
    c = env["client"]
    # alice（成员）发布自己的快照；本人与 root 轮询可见计数+成员名。
    _as(env, ALICE)
    a2b.publish_push_refresh(env["holder"]["viewer"][0])
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = c.get("/v1/a2a/overview").json()
        assert "甲小队机密成员" in _dump(body), body
        assert body["overview"]["data"]["tasks"]["total"] == 1, body
    # 祖先非成员与同 Space 另一成员：拿不到甲计数/成员名（各自无
    # 快照时为空形，不借甲的）。
    for viewer in (MANAGER, DAVE):
        _as(env, viewer)
        body = c.get("/v1/a2a/overview").json()
        assert "甲小队机密" not in _dump(body), body
        assert body["overview"] is None and body["team"] is None, body
    # dave 发布自己的快照不覆盖 alice 的分槽；各自只见自己的。
    _as(env, DAVE)
    a2b.publish_push_refresh(env["holder"]["viewer"][0])
    body = c.get("/v1/a2a/overview").json()
    assert "乙小队机密成员" in _dump(body), body
    assert body["overview"]["data"]["tasks"]["total"] == 2, body
    _as(env, ALICE)
    body = c.get("/v1/a2a/overview").json()
    assert "甲小队机密成员" in _dump(body), body
    assert "乙小队机密" not in _dump(body), body
    # 被移出成员：旧快照（含甲 Space 计数/成员名）不再回放。
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    _as(env, DAVE)
    body = c.get("/v1/a2a/overview").json()
    assert "乙小队机密" not in _dump(body), body
    assert body["overview"] is None and body["team"] is None, body
    # 移出后重新发布：只剩 legacy 计数与本人小队（现算口径不变）。
    a2b.publish_push_refresh(env["holder"]["viewer"][0])
    body = c.get("/v1/a2a/overview").json()
    assert body["overview"]["data"]["tasks"]["total"] == 1, body


def test_pushhub_ws_replay_and_live_owner_space_gated(env):
    c = env["client"]
    _as(env, ALICE)
    a2b.publish_push_refresh(env["holder"]["viewer"][0])
    # 祖先非成员连 WS：重放只得空 snapshot，直播收不到 alice 的
    # 快照（随后 manager 自己发布，先到的必须是自己的）。
    _as(env, MANAGER)
    with c.websocket_connect("/v1/a2a/ws/status",
                             headers={"Authorization": "Bearer x"}) as ws:
        first = [ws.receive_json(), ws.receive_json()]
        assert [m["type"] for m in first] == [
            "overview.snapshot", "team.snapshot"], first
        assert "甲小队机密" not in _dump(first), first
        assert first[0]["data"]["tasks"] is None, first
        assert first[1]["data"]["members"] == [], first
        a2b.publish_push_refresh("alice")
        a2b.publish_push_refresh("manager")
        live = [ws.receive_json(), ws.receive_json()]
        assert "经理小队成员" in _dump(live), live
        assert "甲小队机密" not in _dump(live), live
    # 成员本人连 WS：重放得自己的计数与成员名。
    _as(env, ALICE)
    with c.websocket_connect("/v1/a2a/ws/status",
                             headers={"Authorization": "Bearer x"}) as ws:
        replay = [ws.receive_json(), ws.receive_json()]
        assert "甲小队机密成员" in _dump(replay), replay
    # root 连 WS：可见已发布快照（不回归）。
    _as(env, BOSS)
    with c.websocket_connect("/v1/a2a/ws/status",
                             headers={"Authorization": "Bearer x"}) as ws:
        replay = [ws.receive_json(), ws.receive_json()]
        assert "小队成员" in _dump(replay), replay
        assert "_audience" not in _dump(replay), replay


def test_pushhub_notice_bot_status_audience_gated(env):
    # 进程内订阅者（avatar 适配层）仍收全量；带 viewer 的订阅者
    # 只收自己/root 的 notice 与 bot.status。
    internal = a2a._HUB.subscribe()
    manager_q = a2a._HUB.subscribe(env["ctx"](MANAGER))
    alice_q = a2a._HUB.subscribe(env["ctx"](ALICE))
    boss_q = a2a._HUB.subscribe(env["ctx"](BOSS))
    a2a.push_notice("done", "甲机密通知", "甲机密正文", owner="alice",
                    bot_id="bot-a")
    a2b.set_bot_status("bot-a", "working", owner="alice")
    a2a.publish_push("digest.ready", data={"kind": "morning",
                                           "text": "甲机密汇总"})
    def drain(q):
        out = []
        while not q.empty():
            out.append(q.get_nowait())
        return out
    assert "甲机密通知" not in _dump(drain(manager_q))
    alice_events = drain(alice_q)
    assert "甲机密通知" in _dump(alice_events), alice_events
    assert "甲机密汇总" not in _dump(alice_events), alice_events
    boss_events = drain(boss_q)
    assert "甲机密通知" in _dump(boss_events), boss_events
    assert "甲机密汇总" in _dump(boss_events), boss_events
    internal_events = drain(internal)
    assert "甲机密通知" in _dump(internal_events), internal_events
    assert "甲机密汇总" in _dump(internal_events), internal_events
    # 内部标记不外泄到外发形状（publish 返回/轮询/WS 已剥除，
    # 进程内队列保留标记供发送时复核）。
    assert "_audience" not in _dump(
        a2a.publish_push("notice", data={"owner": "alice"}))


def test_remaining_task_ledger_legs_removed_owner_gated(env):
    c = env["client"]
    # 成员时：搁置/导出/晚间小结含乙 Space 任务与 legacy 任务。
    _as(env, DAVE)
    from src.gateway.task_ledger import TaskLedger
    stalled = a2b.detect_stalled_tasks(TaskLedger(), owner="dave")
    assert {t["task_id"] for t in stalled} == {
        "task-d", "task-legacy"}, stalled
    exported = a3s.collect_tasks_export("dave")
    assert {t["task_id"] for t in exported} == {"task-d", "task-legacy"}
    from src.tasks.routines import RoutineStore, build_evening_digest_text
    routines = RoutineStore(str(env["tmp"] / "routines.db"))
    text = build_evening_digest_text(routines, "dave")
    assert "乙成员机密任务" in text and "无空间任务" in text, text
    # 被移出后：三腿只剩 legacy，甲 Space 标题/计数不泄漏。
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    stalled = a2b.detect_stalled_tasks(TaskLedger(), owner="dave")
    assert [t["task_id"] for t in stalled] == ["task-legacy"], stalled
    assert "乙成员机密" not in _dump(stalled), stalled
    exported = a3s.collect_tasks_export("dave")
    assert [t["task_id"] for t in exported] == ["task-legacy"], exported
    text = build_evening_digest_text(routines, "dave")
    assert "乙成员机密" not in text and "无空间任务" in text, text
    # 正对照：alice 成员搁置腿见甲任务，root 导出本人名下口径不变。
    _as(env, ALICE)
    stalled = a2b.detect_stalled_tasks(TaskLedger(), owner="alice")
    assert [t["task_id"] for t in stalled] == ["goal-a"], stalled


def test_participants_human_waits_owner_space_gated(env):
    c = env["client"]
    _as(env, ALICE)
    a2b.record_turn("sess-a", "甲公司机密员工", "甲机密发言",
                    responsible=["甲机密负责项"], owner="alice")
    a2b.request_human_decision(
        task_id="goal-a", question="甲机密问题", context_text="甲机密上下文",
        submitted_by="alice", owner="alice", bot_id="bot-a")
    # 祖先非成员：单查只得中性空形，续记被拒且零副作用。
    _as(env, MANAGER)
    body = a2b.session_participants("sess-a", viewer=env["ctx"](MANAGER))
    assert body["participants"] == [], body
    assert "甲机密" not in _dump(body), body
    with pytest.raises(ValueError):
        a2b.record_turn("sess-a", "manager", "越权续记",
                        responsible=[], owner="manager")
    body = a2b.human_wait_status("goal-a", viewer=env["ctx"](MANAGER))
    assert body["status"] == "not_waiting", body
    assert "甲机密" not in _dump(body), body
    # 正对照：alice 本人、root 可读，越权续记未落盘。
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = a2b.session_participants("sess-a", viewer=env["ctx"](viewer))
        assert "甲机密发言" in _dump(body), body
        assert "越权续记" not in _dump(body), body
        body = a2b.human_wait_status("goal-a", viewer=env["ctx"](viewer))
        assert "甲机密问题" in _dump(body), body


def test_notices_audit_ops_log_global_gated(env):
    c = env["client"]
    state = a2a.load_state()
    state.setdefault("notifications", []).append({
        "id": "n-a", "kind": "process", "title": "甲违规通知标题",
        "body": "甲机密", "owner": "alice", "bot_id": "bot-a",
        "acked": False})
    a2a.save_state(state)
    a2b._log_operation("shell", "甲机密操作", 1, True, "甲机密详情")
    _as(env, MANAGER)
    body = a2b.audit_result_only_notices(viewer=env["ctx"](MANAGER))
    assert "甲违规" not in _dump(body), body
    assert body["total"] == 0, body
    operations = a2b.list_operation_log("", 50, viewer=env["ctx"](MANAGER))
    assert operations == [], operations
    assert "甲机密" not in _dump(operations), operations
    for viewer in (ALICE, BOSS):
        _as(env, viewer)
        body = a2b.audit_result_only_notices(viewer=env["ctx"](viewer))
        assert "甲违规通知标题" in _dump(body), body
    _as(env, BOSS)
    operations = a2b.list_operation_log("", 50, viewer=env["ctx"](BOSS))
    assert "甲机密操作" in _dump(operations), operations
