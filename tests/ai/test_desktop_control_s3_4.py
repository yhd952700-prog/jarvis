"""S3-4 EXEC: cross-process lock ruling + product wiring (service layer).

Covers: two lock instances competing (simulated dual processes), stale
lock identification/reclaim, controller cross-lock integration,
whitelist checkpoint (default deny / injected grant / signature),
approval flow through the canonical WorkflowStore + WorkflowRuntime
(no second approval state), and the full session lifecycle.
"""

import pytest

from src.ai.desktop_control.controller import DesktopController
from src.ai.desktop_control.cross_process_lock import (
    DesktopCrossProcessLock, is_pid_alive)
from src.computer.backends.fake import FakeComputerBackend
from src.ai.desktop_control.models import BlockedError, DesktopPausedError, LockBusyError
from src.ai.desktop_control.service import (
    TOOL_CATEGORY, TOOL_NAME, DesktopSessionService,
    SpaceDesktopDisabledError, WhitelistDeniedError)
from src.workflow.engine import WorkflowRuntime
from src.workflow.store import WorkflowStore

PAGES = {"https://example.test/": {"title": "Home", "text": "welcome",
         "elements": {"#go": {}, "#q": {}}}}


def fake_factory():
    return FakeComputerBackend(), FakeComputerBackend(pages=PAGES)


def make_service(tmp_path, **kw):
    kw.setdefault("backend_factory", fake_factory)
    kw.setdefault("lock_root", tmp_path)
    if "computer_registry" not in kw:
        # Local desktop is default-off per Space: tests opt the test
        # Space in explicitly, exactly like production must.
        from src.computer.lease import ComputerLeaseRegistry

        registry = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
        registry.set_space_desktop_enabled("space-test", True,
                                           company_id="co-test")
        kw["computer_registry"] = registry
    return DesktopSessionService(**kw)


ALLOW = lambda bot, tool: True  # noqa: E731


# ---- cross-process lock: dual-instance competition --------------------

def test_two_lock_instances_only_one_drives(tmp_path):
    a = DesktopCrossProcessLock(tmp_path)
    b = DesktopCrossProcessLock(tmp_path)
    a.acquire("task-a", actor="gw-1")
    assert a.held and a.read_holder()["task_id"] == "task-a"
    with pytest.raises(LockBusyError):
        b.acquire("task-b", actor="gw-2")
    assert not b.held
    a.release()
    info = b.acquire("task-b", actor="gw-2")  # free after release
    assert b.held and info["holder"]["task_id"] == "task-b"
    b.release()


def test_controller_cross_lock_refuses_second_process(tmp_path):
    c1 = DesktopController(FakeComputerBackend(), FakeComputerBackend(pages=PAGES),
                           approver=lambda k, p: True,
                           cross_lock=DesktopCrossProcessLock(tmp_path))
    c2 = DesktopController(FakeComputerBackend(), FakeComputerBackend(pages=PAGES),
                           approver=lambda k, p: True,
                           cross_lock=DesktopCrossProcessLock(tmp_path))
    with c1.acquire("proc-1"):
        with pytest.raises(LockBusyError):
            with c2.acquire("proc-2"):
                pass
    with c2.acquire("proc-2"):
        pass


def test_stale_lock_identified_and_reclaimed(tmp_path):
    # Simulate a dead holder: metadata naming a dead pid, OS lock free
    # (the kernel already released it when the process died).
    dead = DesktopCrossProcessLock(tmp_path)
    dead._lock.publish(pid=999999, task_id="ghost", actor="gw-dead",
                       started_at=1.0)
    assert is_pid_alive(999999) is False
    assert dead.is_stale() is True
    info = dead.acquire("task-new", actor="gw-1")
    assert info["reclaimed_stale"]["task_id"] == "ghost"
    assert dead.read_holder()["task_id"] == "task-new"
    dead.release()


def test_live_holder_is_not_stale(tmp_path):
    a = DesktopCrossProcessLock(tmp_path)
    a.acquire("task-a")
    b = DesktopCrossProcessLock(tmp_path)
    assert b.is_stale() is False  # pid alive + OS lock contended
    with pytest.raises(LockBusyError):
        b.acquire("task-b")
    a.release()
    assert b.is_stale() is False  # no metadata left after clean release


# ---- whitelist checkpoint ----------------------------------------------

def test_whitelist_default_denies_everything(tmp_path):
    svc = make_service(tmp_path)  # no whitelist injected -> deny all
    with pytest.raises(WhitelistDeniedError):
        svc.start_session(bot_key="any-bot", actor="owner", space_id="space-test", company_id="co-test")


def test_whitelist_checkpoint_signature_and_category(tmp_path):
    seen = []

    def check(bot_key, tool_name):
        seen.append((bot_key, tool_name))
        return bot_key == "brief-bot"

    svc = make_service(tmp_path, whitelist_check=check)
    with pytest.raises(WhitelistDeniedError):
        svc.start_session(bot_key="other-bot", space_id="space-test", company_id="co-test")
    sess = svc.start_session(bot_key="brief-bot", actor="owner", space_id="space-test", company_id="co-test")
    assert sess["tool_category"] == TOOL_CATEGORY == "电脑操控"
    assert seen and all(t == TOOL_NAME == "control_desktop" for _, t in seen)
    svc.close_session(sess["session_id"])


def test_whitelist_check_exception_is_deny(tmp_path):
    def boom(bot, tool):
        raise RuntimeError("whitelist store down")

    svc = make_service(tmp_path, whitelist_check=boom)
    with pytest.raises(WhitelistDeniedError):
        svc.start_session(bot_key="brief-bot", space_id="space-test", company_id="co-test")


# ---- session lifecycle ---------------------------------------------------

def test_session_lifecycle_serial_pause_resume_close(tmp_path):
    svc = make_service(tmp_path, whitelist_check=ALLOW)
    sess = svc.start_session(bot_key="brief-bot", actor="owner", owner_account_id="owner", space_id="space-test", company_id="co-test")
    sid = sess["session_id"]
    out = svc.execute(sid, "mouse_move", {"x": 10, "y": 20})
    assert out["status"] == "executed" and out["result"]["verified"]
    # Second concurrent session refused: one Bot, one live computer
    # lease (the serial lock remains the cross-process backstop).
    with pytest.raises(SpaceDesktopDisabledError) as busy:
        svc.start_session(bot_key="brief-bot", actor="owner", space_id="space-test", company_id="co-test")
    assert busy.value.reason == "bot_already_leased"
    # Pause blocks; nothing auto-resumes.
    svc.pause_session(sid, "owner stepped away")
    with pytest.raises(DesktopPausedError):
        svc.execute(sid, "mouse_move", {"x": 1, "y": 1})
    import time
    time.sleep(0.02)
    assert svc.session_status(sid)["paused"] is True
    svc.resume_session(sid)  # explicit resume only
    assert svc.execute(sid, "mouse_move", {"x": 3, "y": 3})["status"] == "executed"
    # Audit is queryable and records both executed moves.
    audit = svc.audit(sid)
    assert [a["kind"] for a in audit].count("mouse_move") == 2
    # Close releases the lock: a new session may start.
    svc.close_session(sid)
    sess2 = svc.start_session(bot_key="brief-bot", actor="owner", space_id="space-test", company_id="co-test")
    svc.close_session(sess2["session_id"])


# ---- approval via canonical workflow store/runtime -----------------------

def test_approval_flow_uses_workflow_store_and_runtime(tmp_path):
    store = WorkflowStore(str(tmp_path / "wf.db"))
    runtime = WorkflowRuntime(store=store)
    svc = make_service(tmp_path, whitelist_check=ALLOW, workflow_store=store)
    sess = svc.start_session(bot_key="brief-bot", actor="owner", owner_account_id="owner", space_id="space-test", company_id="co-test")
    sid = sess["session_id"]

    # Observe first: the click carries the observation token.
    shot = svc.execute(sid, "screenshot")["result"]["detail"]
    click = {"x": 5, "y": 6, "expected_observation": {
        "epoch": shot["observation_epoch"], "sha256": shot["sha256"]}}
    # Approval-required action: NOT executed, one canonical record created.
    out = svc.execute(sid, "mouse_click", click)
    assert out["status"] == "pending_approval"
    approval_id = out["approval_id"]
    record = store.get_approval(approval_id)
    assert record["kind"] == "desktop_control" and record["ref_id"] == sid
    assert record["status"] == "pending"
    assert [a["kind"] for a in svc.audit(sid)] == ["screenshot"]

    # Unapproved id cannot execute.
    with pytest.raises(BlockedError):
        svc.execute(sid, "mouse_click", click, approval_id=approval_id)

    # Decision ONLY through the canonical runtime entry point.
    runtime.apply_approval_decision(approval_id, decision="approved",
                                    decided_by="owner", comment="ok")
    assert store.get_approval(approval_id)["status"] == "approved"

    out = svc.execute(sid, "mouse_click", click, approval_id=approval_id)
    assert out["status"] == "executed"
    # One-shot: the same approval id cannot execute twice.
    with pytest.raises(BlockedError):
        svc.execute(sid, "mouse_click", click, approval_id=approval_id)
    svc.close_session(sid)


def test_rejected_approval_never_executes(tmp_path):
    store = WorkflowStore(str(tmp_path / "wf.db"))
    runtime = WorkflowRuntime(store=store)
    svc = make_service(tmp_path, whitelist_check=ALLOW, workflow_store=store)
    sess = svc.start_session(bot_key="brief-bot", actor="owner", owner_account_id="owner", space_id="space-test", company_id="co-test")
    sid = sess["session_id"]
    out = svc.execute(sid, "browser_navigate", {"url": "https://example.test/"})
    runtime.apply_approval_decision(out["approval_id"], decision="rejected",
                                    decided_by="owner")
    with pytest.raises(BlockedError):
        svc.execute(sid, "browser_navigate", {"url": "https://example.test/"},
                    approval_id=out["approval_id"])
    assert svc.audit(sid) == []
    svc.close_session(sid)


def test_no_workflow_store_approval_kind_fails_closed(tmp_path):
    svc = make_service(tmp_path, whitelist_check=ALLOW, workflow_store=None)
    svc._workflow_store = None
    # Force the no-store path deterministically: stub the lazy loader.
    svc._store = lambda: None  # type: ignore[method-assign]
    sess = svc.start_session(bot_key="brief-bot", actor="owner", space_id="space-test", company_id="co-test")
    shot = svc.execute(sess["session_id"], "screenshot")["result"]["detail"]
    click = {"x": 1, "y": 1, "expected_observation": {
        "epoch": shot["observation_epoch"], "sha256": shot["sha256"]}}
    with pytest.raises(BlockedError):
        svc.execute(sess["session_id"], "mouse_click", click)
    svc.close_session(sess["session_id"])
