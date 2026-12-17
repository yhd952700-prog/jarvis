"""S3-2 示教模式（TEACH 线）测试。

覆盖：合成事件流 → 录制 → 噪声过滤留痕 → 草案 → 确认 → 正式例程
全链；未确认草案永不生效；丢弃草案不能确认；首跑必审（未批不执行、
获批才执行且清标记、后续常规）；EXEC 契约事件校验；网关面全链。
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.tasks import routines as routines_mod
from src.tasks.routines import RoutineError, RoutineRunner, RoutineStore
from src.tasks.teach import (
    ReplayEventSource,
    TeachService,
    TeachStore,
    filter_events,
    validate_event,
)

OWNER = "boss"


def _events():
    base = 1_700_000_000.0
    events = [
        {"kind": "browser_navigate", "params": {"url": "https://example.com/orders"}, "ts": base},
    ]
    # 20 个高频 mouse_move（10ms 间隔、1px 步进）：应被合并到只剩尾点
    for i in range(20):
        events.append({
            "kind": "mouse_move",
            "params": {"x": 100 + i, "y": 200},
            "ts": base + 0.01 * (i + 1),
        })
    events += [
        {"kind": "browser_click", "params": {"selector": "#search"}, "ts": base + 1.0},
        {"kind": "browser_type", "params": {"text": "订"}, "ts": base + 1.1},
        {"kind": "browser_type", "params": {"text": "单号"}, "ts": base + 1.2},
        {"kind": "key_press", "params": {"key": "Enter"}, "ts": base + 1.3},
        {"kind": "wait", "params": {"seconds": 1}, "ts": base + 1.4},
        {"kind": "wait", "params": {"seconds": 2}, "ts": base + 2.4},
        {"kind": "mouse_click", "params": {"x": 10, "y": 20, "label": "导出"}, "ts": base + 3.0},
    ]
    return events


@pytest.fixture()
def service(tmp_path):
    routine_store = RoutineStore(db_path=str(tmp_path / "routines.db"))
    svc = TeachService(
        store=TeachStore(db_path=str(tmp_path / "teach.db")),
        routine_store=routine_store,
    )
    yield svc
    svc.store.close()
    routine_store.close()


def _record_and_stop(svc, name="导出订单"):
    session = svc.start_recording(
        owner_account_id=OWNER, name=name, note="机主备注：每天导出订单",
        source=ReplayEventSource(_events()),
    )
    return svc.stop_recording(session["session_id"])


def test_event_contract_validation():
    ok = validate_event({"kind": "mouse_click", "params": {"x": 1}, "ts": 1.0})
    assert ok["kind"] == "mouse_click"
    with pytest.raises(RoutineError):
        validate_event({"kind": "teleport", "params": {}, "ts": 1.0})
    with pytest.raises(RoutineError):
        validate_event({"kind": "key_text", "params": "not-a-dict", "ts": 1.0})


def test_filter_events_move_merge_and_wait_merge():
    kept, stats = filter_events([validate_event(e) for e in _events()])
    moves = [e for e in kept if e["kind"] == "mouse_move"]
    waits = [e for e in kept if e["kind"] == "wait"]
    assert len(moves) == 1  # 高频移动只剩尾点
    assert len(waits) == 1 and waits[0]["params"]["seconds"] == 3  # 相邻 wait 合并
    assert stats["raw_count"] == len(_events())
    assert stats["mouse_move_dropped"] == 19
    assert stats["wait_merged"] == 1


def test_full_chain_synthetic_to_routine(service):
    result = _record_and_stop(service)
    session, draft = result["session"], result["draft"]
    assert session["status"] == "stopped"
    assert session["raw_count"] == len(_events())
    assert session["event_count"] == result["filter"]["kept_count"]
    assert session["note"] == "机主备注：每天导出订单"
    titles = [s["title"] for s in draft["steps"]]
    assert any("打开网页" in t for t in titles)
    # TEACH2 脱敏口径：两段 browser_type 合并成一步，但标题/步骤不带
    # 原文（原断言查标题含「单号」已按新口径改——见 test_teach_redaction）
    typing_steps = [s for s in draft["steps"] if s.get("needs_manual_input")]
    assert len(typing_steps) == 1
    assert typing_steps[0]["what"] == "在此处键入（3 字，内容已脱敏，运行时由机主补入）"
    assert all("单号" not in s["title"] and "单号" not in s["what"] for s in draft["steps"])
    assert any("含键入文本" in r for r in draft["risks"])
    assert any("浏览器导航" in r for r in draft["risks"])
    assert any("首跑必审" in r for r in draft["risks"])
    # 确认前：正式例程表里什么都没有
    assert service.routine_store.list_routines() == []
    confirmed = service.confirm_draft(draft["draft_id"], owner_account_id=OWNER)
    routine = confirmed["routine"]
    assert routine["source"] == "teach"
    assert routine["first_run_pending"] is True
    assert routine["action_kind"] == "create_plan"
    assert routine["plan_steps"], "确认后的例程应带草案步骤"
    assert confirmed["draft"]["status"] == "confirmed"
    assert confirmed["draft"]["routine_id"] == routine["routine_id"]


def test_unconfirmed_draft_never_activates(service):
    result = _record_and_stop(service)
    draft = result["draft"]
    # 草案躺在草案表里，不确认就永远不是例程
    assert service.routine_store.list_routines() == []
    assert service.get_draft(draft["draft_id"])["status"] == "draft"
    # 丢弃后更不能确认
    service.discard_draft(draft["draft_id"])
    with pytest.raises(RoutineError):
        service.confirm_draft(draft["draft_id"], owner_account_id=OWNER)
    assert service.routine_store.list_routines() == []


def test_record_hook_signature_and_closed_session(service):
    session = service.start_recording(owner_account_id=OWNER, name="钩子")
    recorder = service.recorder_for(session["session_id"])
    out = recorder.record_hook({"kind": "mouse_click", "params": {"x": 1, "y": 2}, "ts": 5.0})
    assert out["seq"] == 0
    service.stop_recording(session["session_id"])
    with pytest.raises(RoutineError):
        recorder.record_hook({"kind": "mouse_click", "params": {}, "ts": 6.0})


def test_first_run_must_be_approved(service, monkeypatch):
    result = _record_and_stop(service)
    routine = service.confirm_draft(
        result["draft"]["draft_id"], owner_account_id=OWNER
    )["routine"]
    # 换成 chat_message 动作以便在测试里真执行（create_plan 口径另有专测）
    routine = service.routine_store.update_routine(
        routine["routine_id"], action_kind="chat_message", action_text="示教首跑"
    )
    sent = []
    monkeypatch.setattr(routines_mod, "notify_chat", lambda text: sent.append(text) or True)
    runner = RoutineRunner(service.routine_store)
    # 未批首跑：只记待审记录，不执行、不计失败、标记不清
    record = runner.run_once(routine, trigger="manual")
    assert record["status"] == "awaiting_first_run_approval"
    assert sent == []
    fresh = service.routine_store.get_routine(routine["routine_id"])
    assert fresh["first_run_pending"] is True
    assert fresh["consecutive_failures"] == 0
    # 定时到点同样被首跑必审拦住
    record2 = runner.run_once(fresh, trigger="schedule")
    assert record2["status"] == "awaiting_first_run_approval"
    assert sent == []
    # 获批首跑：真执行，标记清零
    record3 = runner.run_once(fresh, trigger="manual", first_run_approved=True)
    assert record3["status"] == "success"
    assert sent == ["示教首跑"]
    fresh2 = service.routine_store.get_routine(routine["routine_id"])
    assert fresh2["first_run_pending"] is False
    # 后续运行按常规口径，不再需要首跑批准
    record4 = runner.run_once(fresh2, trigger="manual")
    assert record4["status"] == "success"


def test_normal_routine_unaffected_by_first_run_gate(service, monkeypatch):
    routine = service.routine_store.create_routine(
        name="普通例程", owner_account_id=OWNER, created_by=OWNER,
        trigger_type="schedule", schedule="0 9 * * *", timezone_name="UTC",
        action_kind="chat_message", action_text="hi", plan_title="", plan_goal="",
        plan_steps=[],
    )
    assert routine["first_run_pending"] is False
    assert routine["source"] == ""
    monkeypatch.setattr(routines_mod, "notify_chat", lambda text: True)
    record = RoutineRunner(service.routine_store).run_once(routine, trigger="manual")
    assert record["status"] == "success"


def test_gateway_full_chain(tmp_path):
    from src.gateway.ai_management import GoalViewer
    from src.gateway.teach import build_router

    routine_store = RoutineStore(db_path=str(tmp_path / "routines.db"))
    svc = TeachService(
        store=TeachStore(db_path=str(tmp_path / "teach.db")),
        routine_store=routine_store,
    )
    root = GoalViewer(principal="root", subtree=("root",), is_root=True)
    member = GoalViewer(principal="bob", subtree=("bob",))
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: root, service=svc))
    client = TestClient(app)

    started = client.post("/v1/teach/recordings/start", json={"name": "网关示教", "note": "n"})
    assert started.status_code == 201
    sid = started.json()["session"]["session_id"]
    for event in _events():
        resp = client.post(f"/v1/teach/recordings/{sid}/events", json=event)
        assert resp.status_code == 200
    stopped = client.post(f"/v1/teach/recordings/{sid}/stop", json={})
    assert stopped.status_code == 200
    draft_id = stopped.json()["draft"]["draft_id"]
    assert client.get("/v1/teach/drafts").json()["drafts"]
    assert routine_store.list_routines() == []  # 未确认不生效（网关面同样）
    confirmed = client.post(f"/v1/teach/drafts/{draft_id}/confirm", json={})
    assert confirmed.status_code == 200
    assert confirmed.json()["routine"]["first_run_pending"] is True
    # 非 Owner 不能用示教面
    app2 = FastAPI()
    app2.include_router(build_router(viewer_dependency=lambda: member, service=svc))
    denied = TestClient(app2, raise_server_exceptions=False).post(
        "/v1/teach/recordings/start", json={}
    )
    assert denied.status_code == 403
    svc.store.close()
    routine_store.close()
