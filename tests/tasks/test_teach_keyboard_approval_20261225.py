"""电脑控制残留 B①：teach 路径键盘必批影响核查（2026-12-25）。

口径：teach 录制本身不执行动作，应可录（不经审批门）；回放执行
必批——键盘步（key_press/key_text）在草案/例程计划里必须带
approval_required 且 PATCH 摘不掉，与 guard.APPROVAL_REQUIRED_KINDS
（key_press/key_text 必批）对齐。经 DesktopController 执行键盘仍必批，
未批不执行、也不喂录制钩子。
"""
from __future__ import annotations

import pytest

from src.tasks.routines import RoutineStore
from src.tasks.teach import TeachService, TeachStore

OWNER = "boss"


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


def _record_keyboard(service):
    """录制本身不执行：无 approver 概念，键盘事件直接可录。"""
    session = service.start_recording(owner_account_id=OWNER, name="键盘示教")
    hook = service.record_hook_for_owner(OWNER)
    assert hook is not None
    # controller 实际发出的形态：key_press params={"keys": [...]}
    assert hook({"kind": "key_press", "params": {"keys": ["enter"]},
                 "ts": 1.0}) is not None
    assert hook({"kind": "key_press", "params": {"keys": ["tab"]},
                 "ts": 2.0}) is not None
    assert hook({"kind": "key_text", "params": {"text": "hello"},
                 "ts": 3.0}) is not None
    return service.stop_recording(session["session_id"])


def test_recording_keyboard_needs_no_approval_but_draft_steps_do(service):
    draft = _record_keyboard(service)["draft"]
    key_steps = [s for s in draft["steps"] if s.get("keyboard_step")]
    assert len(key_steps) == 3, draft["steps"]
    for step in key_steps:
        assert step["approval_required"] is True, step
    # 键名须如实进草案（keys 列表形态），Enter 不许读成无名低风险步
    assert any("enter" in s["title"] for s in key_steps), key_steps
    typing = [s for s in draft["steps"] if s.get("needs_manual_input")]
    assert len(typing) == 1 and typing[0]["approval_required"] is True


def test_keyboard_step_approval_cannot_be_patched_away(service):
    draft = _record_keyboard(service)["draft"]
    stripped = []
    for step in draft["steps"]:
        clone = dict(step)
        clone["approval_required"] = False
        clone.pop("keyboard_step", None)
        clone.pop("needs_manual_input", None)
        stripped.append(clone)
    updated = service.update_draft(draft["draft_id"], steps=stripped)
    key_steps = [s for s in updated["steps"] if s.get("keyboard_step")]
    assert len(key_steps) == 3, updated["steps"]
    assert all(s["approval_required"] is True for s in key_steps)
    # 确认成例程后计划步仍必批（回放执行必批）
    # manual 只是草案 suggested_trigger，例程触发白名单无 manual
    # （网关只收 schedule/webhook，routine-check fail-closed）；
    # 用 webhook 确认（网关白名单内），键盘步必批口径不变。
    confirmed = service.confirm_draft(
        draft["draft_id"], owner_account_id=OWNER, trigger_type="webhook")
    assert confirmed["routine"]["trigger_type"] == "webhook"
    plan_key = [s for s in confirmed["routine"]["plan_steps"]
                if s.get("keyboard_step")]
    assert len(plan_key) == 3
    assert all(s["approval_required"] is True for s in plan_key)


def test_controller_keyboard_execution_still_mandatory_approval():
    from src.ai.desktop_control.controller import DesktopController
    from src.ai.desktop_control.models import BlockedError
    from src.computer.backends.fake import FakeComputerBackend

    recorded = []
    desktop = FakeComputerBackend()
    ctl = DesktopController(desktop, FakeComputerBackend(),
                            record_hook=recorded.append)
    with pytest.raises(BlockedError):
        ctl.key_press(["enter"])
    with pytest.raises(BlockedError):
        ctl.key_text("hello")
    # 未批：不执行、不录制（录制钩子只收已执行动作）
    assert recorded == []

    approved = DesktopController(
        FakeComputerBackend(), FakeComputerBackend(),
        approver=lambda kind, params: True,
        record_hook=recorded.append)
    assert approved.key_press(["enter"]).ok
    assert [e["kind"] for e in recorded] == ["key_press"]
    assert recorded[0]["params"] == {"keys": ["enter"]}


def test_typing_step_also_keyboard_step(service):
    draft = _record_keyboard(service)["draft"]
    typing = [s for s in draft["steps"] if s.get("needs_manual_input")]
    assert len(typing) == 1
    assert typing[0].get("keyboard_step") is True
    assert typing[0]["approval_required"] is True


def test_insert_step_before_keyboard_keeps_approval(service):
    draft = _record_keyboard(service)["draft"]
    stripped = []
    for step in draft["steps"]:
        clone = dict(step)
        clone["approval_required"] = False
        clone.pop("keyboard_step", None)
        clone.pop("needs_manual_input", None)
        stripped.append(clone)
    filler = dict(stripped[0])
    filler["title"] = "等待"
    filler["what"] = "等待 1 秒"
    filler.pop("source_events", None)
    updated = service.update_draft(
        draft["draft_id"], steps=[filler] + stripped)
    key_steps = [s for s in updated["steps"] if s.get("keyboard_step")]
    assert len(key_steps) == 3, updated["steps"]
    assert all(s["approval_required"] is True for s in key_steps)
    # 插入的填充步不许被误标（身份回填，非按位）
    assert not updated["steps"][0].get("keyboard_step")
