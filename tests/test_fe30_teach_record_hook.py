"""fe30/console Teach 录制钩子接线测试。

实查断线：DesktopController.record_hook 契约与 TeachService 全链
都在位，但生产 DesktopSessionService.start_session 建 controller
未传 record_hook，桌面会话已执行动作永远喂不进 Teach 录制。
本批接线后：owner 归属会话的动作事件喂 owner 进行中录制（键入
脱敏照旧）、无进行中录制如实丢弃、停止后不再喂、无 owner 不接
（隐私 fail-closed）、session_status 明示 teach_hook_wired
（接线 != 正在录制）。机主真实输入钩子仍待真机，不在此冒充。
"""
from __future__ import annotations

import pytest

from src.computer.backends.fake import FakeComputerBackend
from src.ai.desktop_control.service import DesktopSessionService
from src.tasks.routines import RoutineStore
from src.tasks.teach import TeachService, TeachStore

OWNER = "boss"
PAGES = {"https://example.test/": {"title": "Home", "text": "welcome",
         "elements": {"#go": {}, "#q": {}}}}


@pytest.fixture()
def teach(tmp_path):
    routine_store = RoutineStore(db_path=str(tmp_path / "routines.db"))
    svc = TeachService(
        store=TeachStore(db_path=str(tmp_path / "teach.db")),
        routine_store=routine_store,
    )
    yield svc
    svc.store.close()
    routine_store.close()


def _desktop(tmp_path, teach, *, owner=OWNER):
    from src.computer.lease import ComputerLeaseRegistry

    registry = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
    registry.set_space_desktop_enabled("space-test", True,
                                       company_id="co-test")
    return DesktopSessionService(
        whitelist_check=lambda bot, tool: bot == "brief-bot",
        backend_factory=lambda: (FakeComputerBackend(),
                                 FakeComputerBackend(pages=PAGES)),
        lock_root=tmp_path,
        computer_registry=registry,
        teach_record_hook_factory=teach.record_hook_for_owner,
    )


def _start(svc, *, owner=OWNER):
    return svc.start_session(
        bot_key="brief-bot", actor="brief-bot",
        owner_account_id=owner, space_id="space-test",
        company_id="co-test")


def test_hook_drops_events_without_active_recording(teach):
    hook = teach.record_hook_for_owner(OWNER)
    assert teach.active_recording(OWNER) is None
    assert hook({"kind": "mouse_click", "params": {"x": 1, "y": 2}}) is None
    # 无 owner 永不喂（隐私 fail-closed）。
    assert teach.record_hook_for_owner("")(
        {"kind": "mouse_click", "params": {}}) is None
    assert teach.active_recording("") is None


def test_desktop_actions_feed_active_recording_redacted(tmp_path, teach):
    recording = teach.start_recording(owner_account_id=OWNER, name="导出")
    svc = _desktop(tmp_path, teach)
    status = _start(svc)
    assert status["teach_hook_wired"] is True
    sid = status["session_id"]
    result = svc.execute(sid, "mouse_move", {"x": 7, "y": 8})
    assert result["status"] == "executed", result
    events = teach.store.list_events(recording["session_id"])
    assert [e["kind"] for e in events] == ["mouse_move"]
    # 键入事件经钩子照旧脱敏，明文不落库。
    hook = teach.record_hook_for_owner(OWNER)
    hook({"kind": "browser_type", "params": {"text": "secret-pw"}})
    events = teach.store.list_events(recording["session_id"])
    assert events[-1]["params"]["text"]["redacted"] is True
    assert "secret-pw" not in str(events)
    # 停止后钩子不再喂入（下个事件自动丢弃）。
    teach.stop_recording(recording["session_id"])
    assert hook({"kind": "mouse_click", "params": {"x": 1, "y": 1}}) is None
    assert len(teach.store.list_events(recording["session_id"])) == 2


def test_session_without_owner_has_no_teach_hook(tmp_path, teach):
    teach.start_recording(owner_account_id=OWNER)
    svc = _desktop(tmp_path, teach)
    status = _start(svc, owner="")
    assert status["teach_hook_wired"] is False
    result = svc.execute(status["session_id"], "mouse_move",
                         {"x": 3, "y": 4})
    assert result["status"] == "executed", result
    recording = teach.active_recording(OWNER)
    assert teach.store.list_events(recording["session_id"]) == []
