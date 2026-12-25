"""坐标/元素点击前屏幕状态验证（NOCA verify-before-click 门）。

缺口（修复前探针实证）：mouse_click 只在点击后核光标，决策时观察
与点击时屏幕无绑定，窗口已变/目标已移仍照点；Guard 接受任意旧
观察；agent-desktop click_ref 未先复核 ref 就直发 click。
"""
import json
import time

import pytest

from src.ai.desktop_control.controller import DesktopController
from src.ai.desktop_control.models import BlockedError, VerificationFailedError
from src.automation.contracts import ActionRequest, Observation, TargetScope
from src.computer.backends.fake import FakeComputerBackend
from src.computer.guard import Guard


def make(desktop=None, **kw):
    kw.setdefault("approver", lambda k, p: True)
    return DesktopController(desktop or FakeComputerBackend(),
                             FakeComputerBackend(), **kw)


def token_of(controller):
    detail = controller.capture_screenshot().detail
    return {"epoch": detail["observation_epoch"], "sha256": detail["sha256"]}


def clicks(desktop):
    return [e for e in desktop.log if e["op"] == "click"]


# ---- 坐标点击：观察绑定 ---------------------------------------------

def test_click_without_observation_fail_closed():
    desktop = FakeComputerBackend()
    with pytest.raises(BlockedError) as exc:
        make(desktop).mouse_click(7, 8)
    assert exc.value.reason == "observation_required"
    assert clicks(desktop) == []


def test_click_after_screen_change_blocked_and_pauses():
    desktop = FakeComputerBackend()
    controller = make(desktop)
    token = token_of(controller)
    desktop.typed = "window changed / target moved"
    with pytest.raises(VerificationFailedError):
        controller.mouse_click(7, 8, expected_observation=token)
    assert clicks(desktop) == []
    assert controller.paused


def test_click_with_fresh_unchanged_observation_executes_once():
    desktop = FakeComputerBackend()
    controller = make(desktop)
    token = token_of(controller)
    assert controller.mouse_click(7, 8, expected_observation=token).ok
    assert len(clicks(desktop)) == 1
    # 同一观察不得复用第二次点击（点击后屏幕状态已变/未知）。
    with pytest.raises((BlockedError, VerificationFailedError)):
        controller.mouse_click(7, 8, expected_observation=token)
    assert len(clicks(desktop)) == 1


def test_superseded_observation_epoch_blocked():
    desktop = FakeComputerBackend()
    controller = make(desktop)
    old = token_of(controller)
    token_of(controller)  # 新观察取代旧 epoch（画面未变也算）
    with pytest.raises((BlockedError, VerificationFailedError)):
        controller.mouse_click(7, 8, expected_observation=old)
    assert clicks(desktop) == []


def test_expired_observation_blocked():
    now = [1000.0]
    desktop = FakeComputerBackend()
    controller = make(desktop, clock=lambda: now[0])
    token = token_of(controller)
    now[0] += 100000.0
    with pytest.raises((BlockedError, VerificationFailedError)):
        controller.mouse_click(7, 8, expected_observation=token)
    assert clicks(desktop) == []


def test_forged_observation_hash_blocked():
    desktop = FakeComputerBackend()
    controller = make(desktop)
    token = token_of(controller)
    token = dict(token, sha256="0" * 64)
    with pytest.raises((BlockedError, VerificationFailedError)):
        controller.mouse_click(7, 8, expected_observation=token)
    assert clicks(desktop) == []


# ---- 坐标点击：目标元素复核（moved / disappeared / unsupported） ----

class ElementDesktop(FakeComputerBackend):
    def __init__(self, payload):
        super().__init__()
        self.payload = payload

    def read_foreground_elements(self):
        return self.payload


def _payload(bounds, automation_id="ok-btn"):
    return {"supported": True, "count": 1, "reason": "", "elements": [
        {"index": 0, "control_type": "ButtonControl",
         "automation_id": automation_id, "bounds": bounds,
         "center": {"x": (bounds["left"] + bounds["right"]) // 2,
                    "y": (bounds["top"] + bounds["bottom"]) // 2}
         if bounds else None, "offscreen": False}]}


def test_expected_element_still_at_point_executes():
    desktop = ElementDesktop(_payload(
        {"left": 0, "top": 0, "right": 20, "bottom": 20}))
    controller = make(desktop)
    token = token_of(controller)
    result = controller.mouse_click(
        7, 8, expected_observation=token,
        expected_element={"automation_id": "ok-btn"})
    assert result.ok and len(clicks(desktop)) == 1


def test_expected_element_moved_away_blocked():
    desktop = ElementDesktop(_payload(
        {"left": 100, "top": 100, "right": 140, "bottom": 140}))
    controller = make(desktop)
    token = token_of(controller)
    with pytest.raises(VerificationFailedError):
        controller.mouse_click(
            7, 8, expected_observation=token,
            expected_element={"automation_id": "ok-btn"})
    assert clicks(desktop) == []


def test_expected_element_disappeared_or_unsupported_blocked():
    for payload in ({"supported": True, "count": 0, "elements": []},
                    {"supported": False, "count": 0,
                     "reason": "uiautomation_unavailable", "elements": []}):
        desktop = ElementDesktop(payload)
        controller = make(desktop)
        token = token_of(controller)
        with pytest.raises(VerificationFailedError):
            controller.mouse_click(
                7, 8, expected_observation=token,
                expected_element={"automation_id": "ok-btn"})
        assert clicks(desktop) == []


# ---- Guard 观察新鲜度 -------------------------------------------------

def _guard_req():
    return ActionRequest(session_id="s", step_no=1, action="click",
                         target=TargetScope.WINDOW, target_ref="notepad",
                         expected_focus="notepad")


def test_guard_rejects_stale_and_future_observation():
    guard = Guard(allowlist=("notepad",))
    stale = Observation(focus="notepad", captured_at=time.time() - 86400)
    decision = guard.check(_guard_req(), stale)
    assert not decision.allowed and decision.reason == "observation_stale"
    future = Observation(focus="notepad", captured_at=time.time() + 3600)
    decision = guard.check(_guard_req(), future)
    assert not decision.allowed and decision.reason == "observation_stale"
    assert guard.check(_guard_req(), Observation(focus="notepad")).allowed


# ---- agent-desktop ref 写动作：点击前复核 ref --------------------------

class _Proc:
    def __init__(self, stdout, returncode=0):
        self.stdout, self.returncode = stdout, returncode


def _agent_backend(tmp_path, fail_on=()):
    from src.computer.backends.agent_desktop import AgentDesktopBackend
    binary = tmp_path / "agent-desktop"
    binary.write_text("#!/bin/sh\nexit 0\n")
    binary.chmod(0o755)
    calls = []

    def runner(argv, input=None, timeout=None):
        calls.append(list(argv))
        cmd = argv[1]
        if cmd in fail_on:
            return _Proc(json.dumps(
                {"version": "2.7", "ok": False, "command": cmd,
                 "error": {"code": "STALE_REF", "message": "gone"}}), 1)
        if cmd == "get":
            data = {"property": "text", "ref": argv[2], "value": "OK"}
        elif cmd == "snapshot":
            data = {"snapshot_id": "snap", "ref_count": 2, "tree": {}}
        else:
            data = {"action": cmd}
        return _Proc(json.dumps(
            {"version": "2.7", "ok": True, "command": cmd, "data": data}))

    return AgentDesktopBackend(binary=str(binary), runner=runner), calls


def _ref_req(action, **params):
    return ActionRequest(session_id="s", step_no=1, action=action,
                         params=params)


def test_click_ref_revalidates_ref_before_click(tmp_path):
    backend, calls = _agent_backend(tmp_path)
    result = backend.execute(_ref_req("click_ref", ref="@snap:e1"))
    assert result.ok
    verbs = [c[1] for c in calls]
    assert verbs.index("get") < verbs.index("click")


def test_stale_ref_never_reaches_click(tmp_path):
    backend, calls = _agent_backend(tmp_path, fail_on=("get",))
    result = backend.execute(_ref_req("click_ref", ref="@snap:e1"))
    assert not result.ok and result.error == "STALE_REF"
    assert "click" not in [c[1] for c in calls]


def test_type_ref_revalidates_ref_before_type(tmp_path):
    backend, calls = _agent_backend(tmp_path, fail_on=("get",))
    result = backend.execute(
        _ref_req("type_ref", ref="@snap:e1", text="hello"))
    assert not result.ok
    assert "type" not in [c[1] for c in calls]


# ---- 服务层：审批绑定参数 + 批准后屏幕变化 ----------------------------

def test_approval_binds_click_params_and_screen_state(tmp_path):
    from src.ai.desktop_control.service import DesktopSessionService
    from src.computer.lease import ComputerLeaseRegistry
    from src.workflow.engine import WorkflowRuntime
    from src.workflow.store import WorkflowStore

    desktop = FakeComputerBackend()
    registry = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
    registry.set_space_desktop_enabled("space-test", True,
                                       company_id="co-test")
    store = WorkflowStore(str(tmp_path / "wf.db"))
    svc = DesktopSessionService(
        whitelist_check=lambda bot, tool: True, workflow_store=store,
        backend_factory=lambda: (desktop, FakeComputerBackend()),
        lock_root=tmp_path, computer_registry=registry)
    sess = svc.start_session(bot_key="brief-bot", actor="owner",
                             owner_account_id="owner",
                             space_id="space-test", company_id="co-test")
    sid = sess["session_id"]
    shot = svc.execute(sid, "screenshot")["result"]["detail"]
    token = {"epoch": shot["observation_epoch"], "sha256": shot["sha256"]}
    params = {"x": 5, "y": 6, "expected_observation": token}
    out = svc.execute(sid, "mouse_click", params)
    assert out["status"] == "pending_approval"
    approval_id = out["approval_id"]
    WorkflowRuntime(store=store).apply_approval_decision(
        approval_id, decision="approved", decided_by="owner")
    # 批准后换坐标：审批不覆盖新参数，fail-closed 且不执行。
    with pytest.raises(BlockedError):
        svc.execute(sid, "mouse_click", dict(params, x=500),
                    approval_id=approval_id)
    assert clicks(desktop) == []
    # 批准后屏幕变化：观察绑定不符，不执行。
    desktop.typed = "another window"
    with pytest.raises(VerificationFailedError):
        svc.execute(sid, "mouse_click", params, approval_id=approval_id)
    assert clicks(desktop) == []
    svc.close_session(sid)
