"""Computer-control deep negatives (2026-12-24, slice B).

Red-probe first (probe script against 2fe75338a): key_text/key_press
executed with no approval; an approval for click(5,6) executed
click(999,999) and a browser_navigate; an expired approval executed;
4 concurrent callers with one approval_id executed 3 times; a stale
lease fence was never presented (fence=None) so the old session kept
acting; takeover pause was cleared by a plain resume; forbidden
params (force/clipboard/mcp) were silently ignored.  Each test below
pins one of those holes shut, plus the already-covered surfaces
(unknown/clipboard kinds, always-ask kinds, agent-desktop forbidden
variants) so they cannot regress.
"""
import threading
import time
from types import SimpleNamespace

import pytest

from src.ai.desktop_control.controller import DesktopController
from src.ai.desktop_control.models import BlockedError, DesktopPausedError
from src.ai.desktop_control.service import (
    DesktopSessionService, SpaceDesktopDisabledError)
from src.computer.backends.fake import FakeComputerBackend
from src.computer.guard import requires_approval
from src.computer.lease import LeaseError
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import WorkflowStore

PAGES = {"https://example.test/": {"title": "Home", "text": "welcome",
                                   "elements": {"#go": {}}}}


class StubRegistry:
    """Lease registry double with real fence/enable semantics."""

    def __init__(self):
        self.fence = 1
        self.enabled = True
        self.asserted_fences = []

    def acquire(self, **kw):
        return SimpleNamespace(computer_id="cmp1",
                               company_id=kw.get("company_id", ""),
                               fence=self.fence)

    def assert_action_allowed(self, cid, *, space_id, bot_id, fence=None):
        self.asserted_fences.append(fence)
        if not self.enabled:
            raise LeaseError("space_desktop_disabled")
        if fence is not None and fence != self.fence:
            raise LeaseError("stale_fence")
        return SimpleNamespace(computer_id=cid, fence=self.fence)

    def release(self, *a, **k):
        pass


@pytest.fixture()
def env(tmp_path):
    store = WorkflowStore(str(tmp_path / "wf.db"))
    registry = StubRegistry()
    svc = DesktopSessionService(
        whitelist_check=lambda b, t: True, workflow_store=store,
        backend_factory=lambda: (FakeComputerBackend(),
                                 FakeComputerBackend(pages=PAGES)),
        lock_root=tmp_path, computer_registry=registry)
    sess = svc.start_session(bot_key="bot-a", actor="owner",
                             owner_account_id="owner",
                             space_id="space-a", company_id="co")
    yield svc, store, WorkflowRuntime(store=store), registry, sess["session_id"]
    svc.close_session(sess["session_id"])


def _click_params(env, x, y):
    """Coordinate click params carrying a fresh observation token
    (verify-before-click gate, slice A): observe first, then the
    exact params -- token included -- are what approval binds."""
    svc, _s, _r, _reg, sid = env
    detail = svc.execute(sid, "screenshot")["result"]["detail"]
    token = {"epoch": detail["observation_epoch"],
             "sha256": detail["sha256"]}
    return {"x": x, "y": y, "expected_observation": token}


def _approved(env, kind, params):
    svc, store, runtime, _reg, sid = env
    out = svc.execute(sid, kind, params)
    assert out["status"] == "pending_approval"
    runtime.apply_approval_decision(out["approval_id"],
                                    decision="approved", decided_by="owner")
    return out["approval_id"]


# ---- mandatory-class approval (coordinate click + physical keyboard) --
def test_key_input_requires_approval(env):
    svc, _s, _r, _reg, sid = env
    assert requires_approval("key_text", {"text": "hello"})
    assert requires_approval("key_press", {"keys": ["enter"]})
    for kind, params in (("key_text", {"text": "hello"}),
                         ("key_press", {"keys": ["enter"]})):
        out = svc.execute(sid, kind, params)
        assert out["status"] == "pending_approval", kind
    assert svc.audit(sid) == []  # nothing ran unapproved


def test_always_ask_marker_in_param_key(env):
    assert requires_approval("mouse_move", {"checkout": 1})
    assert requires_approval("mouse_move", {"opts": {"sudo ": True}})


def test_no_approval_and_unknown_approval_never_execute(env):
    svc, _s, _r, _reg, sid = env
    params = _click_params(env, 5, 6)
    out = svc.execute(sid, "mouse_click", params)
    assert out["status"] == "pending_approval"
    with pytest.raises(BlockedError):
        svc.execute(sid, "mouse_click", params,
                    approval_id="ap_does_not_exist")
    # Only the observation screenshot ran; no click executed.
    assert [e["kind"] for e in svc.audit(sid)] == ["screenshot"]


# ---- approval binding / expiry / one-shot ------------------------------
def test_approval_bound_to_exact_action(env):
    svc, _s, _r, _reg, sid = env
    params = _click_params(env, 5, 6)
    aid = _approved(env, "mouse_click", params)
    with pytest.raises(BlockedError):  # different coordinates
        svc.execute(sid, "mouse_click", dict(params, x=999, y=999),
                    approval_id=aid)
    with pytest.raises(BlockedError):  # different kind entirely
        svc.execute(sid, "browser_navigate",
                    {"url": "https://example.test/"}, approval_id=aid)
    # The exact proposed action still executes once.
    out = svc.execute(sid, "mouse_click", params, approval_id=aid)
    assert out["status"] == "executed"


def test_expired_approval_never_executes(env):
    svc, store, _r, _reg, sid = env
    params = _click_params(env, 1, 1)
    aid = _approved(env, "mouse_click", params)
    with store._tx() as conn:
        conn.execute(
            "UPDATE workflow_approvals SET expires_at=? WHERE approval_id=?",
            (time.time() - 10, aid))
    with pytest.raises(BlockedError):
        svc.execute(sid, "mouse_click", params, approval_id=aid)
    assert [e["kind"] for e in svc.audit(sid)] == ["screenshot"]


def test_concurrent_same_approval_executes_once(env):
    svc, _s, _r, _reg, sid = env
    params = _click_params(env, 2, 2)
    aid = _approved(env, "mouse_click", params)
    results = []

    def run():
        try:
            results.append(svc.execute(
                sid, "mouse_click", params, approval_id=aid)["status"])
        except BlockedError:
            results.append("blocked")

    threads = [threading.Thread(target=run) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("executed") == 1
    assert results.count("blocked") == 3


def test_approval_not_burned_while_paused(env):
    svc, _s, _r, _reg, sid = env
    params = _click_params(env, 3, 3)
    aid = _approved(env, "mouse_click", params)
    svc.pause_session(sid, "owner stepped away")
    with pytest.raises(DesktopPausedError):
        svc.execute(sid, "mouse_click", params, approval_id=aid)
    svc.resume_session(sid)
    out = svc.execute(sid, "mouse_click", params, approval_id=aid)
    assert out["status"] == "executed"


# ---- Space isolation / stale epoch (fence) ------------------------------
def test_cross_space_and_cross_bot_session_reuse_denied(env):
    svc, _s, _r, _reg, sid = env
    with pytest.raises(BlockedError):
        svc.execute(sid, "mouse_move", {"x": 1, "y": 1},
                    space_id="space-b")
    with pytest.raises(BlockedError):
        svc.execute(sid, "mouse_move", {"x": 1, "y": 1}, bot_key="bot-b")
    assert svc.list_sessions(space_id="space-b") == []
    assert len(svc.list_sessions(space_id="space-a")) == 1


def test_stale_fence_session_cannot_act_or_observe(env):
    svc, _s, _r, registry, sid = env
    registry.fence = 2  # lease re-acquired: this session is stale epoch
    with pytest.raises(SpaceDesktopDisabledError) as exc:
        svc.execute(sid, "mouse_move", {"x": 1, "y": 1})
    assert exc.value.reason == "stale_fence"
    assert registry.asserted_fences[-1] == 1  # pinned fence presented
    with pytest.raises(SpaceDesktopDisabledError):
        svc.screen_frame(sid)


def test_screen_frame_denied_after_space_disabled(env):
    svc, _s, _r, registry, sid = env
    registry.enabled = False
    with pytest.raises(SpaceDesktopDisabledError):
        svc.screen_frame(sid)


# ---- takeover / physical pause ------------------------------------------
def test_takeover_pause_not_cleared_by_remote_resume(env):
    svc, _s, _r, _reg, sid = env
    svc.pause_session(sid, "owner took over", origin="takeover")
    with pytest.raises(DesktopPausedError):
        svc.resume_session(sid)  # bot/remote resume
    assert svc.session_status(sid)["paused"] is True
    svc.resume_session(sid, by_owner=True)  # owner face may resume
    assert svc.session_status(sid)["paused"] is False


def test_physical_pause_not_cleared_remotely(env):
    svc, _s, _r, _reg, sid = env
    svc.pause_session(sid, "physical stop", origin="physical")
    with pytest.raises(DesktopPausedError):
        svc.resume_session(sid)
    with pytest.raises(DesktopPausedError):
        svc.resume_session(sid, by_owner=True)  # even owner remote
    # A weaker later pause must not downgrade the physical pause.
    svc.pause_session(sid, "manual", origin="manual")
    with pytest.raises(DesktopPausedError):
        svc.resume_session(sid, by_owner=True)
    ctl = svc._sessions[sid]["controller"]
    ctl.clear_physical_pause()  # local-only clear, no remote surface
    assert svc.session_status(sid)["paused"] is False


def test_safety_pause_needs_owner_resume():
    ctl = DesktopController(FakeComputerBackend(),
                            FakeComputerBackend(pages=PAGES),
                            approver=lambda k, p: True)
    with pytest.raises(BlockedError):
        ctl.browser_navigate("https://captcha.test/")
    assert ctl.paused and ctl.pause_origin == "safety"
    with pytest.raises(DesktopPausedError):
        ctl.resume()
    ctl.resume(by_owner=True)
    assert not ctl.paused


# ---- forbidden surfaces ---------------------------------------------------
def test_forbidden_params_and_kinds_rejected(env):
    svc, _s, _r, _reg, sid = env
    for params in ({"x": 1, "y": 1, "force": True},
                   {"x": 1, "y": 1, "--mcp": True},
                   {"x": 1, "y": 1, "nested": {"clipboard": "x"}},
                   {"x": 1, "y": 1, " physical ": True}):
        with pytest.raises(BlockedError):
            svc.execute(sid, "mouse_move", params)
    for kind in ("clipboard_read", "mcp_call", "eval", "purchase",
                 "sudo", "login_fill"):
        with pytest.raises((BlockedError, ValueError)):
            svc.execute(sid, kind, {})
    assert svc.audit(sid) == []


def test_agent_desktop_forbidden_param_variants(tmp_path):
    import os
    from src.automation.contracts import ActionRequest
    from src.computer.backends.agent_desktop import AgentDesktopBackend

    binary = tmp_path / "agent-desktop"
    binary.write_text("#!/bin/sh\necho '{\"ok\": true}'\n")
    os.chmod(binary, 0o755)
    calls = []

    class Proc:
        stdout = '{"ok": true}'
        returncode = 0

    def runner(argv, input=None, timeout=None):
        calls.append(argv)
        return Proc()

    backend = AgentDesktopBackend(binary=str(binary), space_id="s1",
                                  employee_id="e1", runner=runner)
    for params in ({"ref": "@snap:e1", "--force": True},
                   {"ref": "@snap:e1", " force ": True},
                   {"ref": "@snap:e1", "nested": {"clipboard": 1}}):
        result = backend.execute(ActionRequest(
            session_id="s", step_no=1, action="click_ref", params=params))
        assert not result.ok
        # Only the best-effort snapshot observe may reach the CLI;
        # the forbidden click never does.
        assert all(argv[1] == "snapshot" for argv in calls)
        calls.clear()
