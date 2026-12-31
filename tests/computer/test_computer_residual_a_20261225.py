"""Computer-control residual A (2026-12-25): approval-binding
cross-process persistence + physical-pause trigger wiring.

Red probe first (against a1e96c086): an owner-approved unexpired
key_text could not execute after a service restart
(approval_not_for_this_session -- bindings/consumed were process
memory only), and creating <data>/run/desktop_estop had no effect
(action executed, pause_origin empty).  Each test below pins one
of those holes shut.  Light stubs only: the real service,
controller and binding store run; workflow DB / lease / backends
are doubles with the same shapes the negatives suite uses.
"""
import json
import multiprocessing
import os
import signal
import stat
import time
import uuid
from types import SimpleNamespace

import pytest

from src.ai.desktop_control.approval_store import (
    ApprovalBindingError, ApprovalBindingStore)
from src.ai.desktop_control.models import BlockedError, DesktopPausedError
from src.ai.desktop_control.service import DesktopSessionService


class FakeDesktop:
    is_real_backend = False

    def __init__(self):
        self.pos = (0, 0)
        self.typed = []

    def screenshot(self):
        return b"fake-screen"

    def mouse_position(self):
        return self.pos

    def mouse_move(self, x, y):
        self.pos = (x, y)

    def mouse_click(self, x, y, button="left"):
        self.pos = (x, y)

    def mouse_scroll(self, dx, dy):
        pass

    def key_press(self, keys):
        pass

    def key_text(self, text):
        self.typed.append(text)


class FakeBrowser:
    is_real_backend = False

    def navigate(self, url):
        pass

    def click(self, selector):
        pass

    def type_text(self, selector, text):
        pass

    def state(self):
        return {"url": "https://example.test/", "title": "Home",
                "elements": {}}


class StubRegistry:
    def acquire(self, **kw):
        return SimpleNamespace(computer_id="cmp1",
                               company_id=kw.get("company_id", ""),
                               fence=1)

    def assert_action_allowed(self, cid, *, space_id, bot_id, fence=None):
        return SimpleNamespace(computer_id=cid, fence=1)

    def release(self, *a, **k):
        pass


class StubStore:
    """Workflow approval rows; the shared dict survives a simulated
    restart the way the workflow DB does."""

    def __init__(self):
        self.rows = {}

    def create_approval(self, **kw):
        aid = "ap_" + uuid.uuid4().hex[:8]
        self.rows[aid] = {
            "approval_id": aid, "kind": kw.get("kind"),
            "ref_id": kw.get("ref_id"), "space_id": kw.get("space_id"),
            "status": "pending",
            "expires_at": time.time() + kw.get("timeout_seconds", 1800)}
        return dict(self.rows[aid])

    def get_approval(self, aid):
        row = self.rows.get(aid)
        return dict(row) if row else None


def _make(tmp_path, store):
    return DesktopSessionService(
        whitelist_check=lambda b, t: True, workflow_store=store,
        backend_factory=lambda: (FakeDesktop(), FakeBrowser()),
        lock_root=tmp_path, computer_registry=StubRegistry())


def _start(svc, space="space-a", bot="bot-a"):
    return svc.start_session(
        bot_key=bot, actor="owner", owner_account_id="owner",
        space_id=space, company_id="co")["session_id"]


def _approved_key_text(tmp_path, store):
    svc = _make(tmp_path, store)
    sid = _start(svc)
    out = svc.execute(sid, "key_text", {"text": "hello"})
    assert out["status"] == "pending_approval"
    store.rows[out["approval_id"]]["status"] = "approved"
    svc.close_session(sid)
    return out["approval_id"]


# ---- approval binding persistence ------------------------------------
def test_approved_action_continues_after_restart_and_never_replays(tmp_path):
    store = StubStore()
    aid = _approved_key_text(tmp_path, store)
    svc = _make(tmp_path, store)  # restart: new process memory
    sid = _start(svc)
    out = svc.execute(sid, "key_text", {"text": "hello"}, approval_id=aid)
    assert out["status"] == "executed"
    with pytest.raises(BlockedError) as exc:  # same process replay
        svc.execute(sid, "key_text", {"text": "hello"}, approval_id=aid)
    assert exc.value.reason == "approval_already_consumed"
    svc.close_session(sid)
    svc2 = _make(tmp_path, store)  # and after another restart
    sid2 = _start(svc2)
    with pytest.raises(BlockedError) as exc:
        svc2.execute(sid2, "key_text", {"text": "hello"}, approval_id=aid)
    assert exc.value.reason == "approval_already_consumed"
    svc2.close_session(sid2)


def test_restart_continue_still_bound_to_exact_action_space_bot(tmp_path):
    store = StubStore()
    aid = _approved_key_text(tmp_path, store)
    svc = _make(tmp_path, store)
    sid = _start(svc)
    with pytest.raises(BlockedError) as exc:  # different params
        svc.execute(sid, "key_text", {"text": "HELLO"}, approval_id=aid)
    assert exc.value.reason == "approval_action_mismatch"
    svc.close_session(sid)
    svc_b = _make(tmp_path, store)
    sid_b = _start(svc_b, space="space-b")
    with pytest.raises(BlockedError) as exc:  # different Space
        svc_b.execute(sid_b, "key_text", {"text": "hello"}, approval_id=aid)
    assert exc.value.reason == "approval_cross_space"
    svc_b.close_session(sid_b)
    svc_c = _make(tmp_path, store)
    sid_c = _start(svc_c, bot="bot-b")
    with pytest.raises(BlockedError) as exc:  # different Bot
        svc_c.execute(sid_c, "key_text", {"text": "hello"}, approval_id=aid)
    assert exc.value.reason == "approval_cross_bot"
    svc_c.close_session(sid_c)
    # None of the failed attempts burned it.
    svc_d = _make(tmp_path, store)
    sid_d = _start(svc_d)
    assert svc_d.execute(sid_d, "key_text", {"text": "hello"},
                         approval_id=aid)["status"] == "executed"
    svc_d.close_session(sid_d)


def test_expired_binding_never_executes_and_is_pruned(tmp_path):
    store = StubStore()
    aid = _approved_key_text(tmp_path, store)
    bindings = tmp_path / "run" / "desktop_approval_bindings.json"
    data = json.loads(bindings.read_text())
    data["bindings"][aid]["expires_at"] = time.time() - 10
    data["bindings"][aid]["created_at"] = time.time() - 1000
    bindings.write_text(json.dumps(data))
    svc = _make(tmp_path, store)
    sid = _start(svc)
    with pytest.raises(BlockedError) as exc:
        svc.execute(sid, "key_text", {"text": "hello"}, approval_id=aid)
    assert exc.value.reason == "approval_expired"
    svc.close_session(sid)
    assert ApprovalBindingStore(tmp_path).cleanup_expired() == 1
    assert json.loads(bindings.read_text())["bindings"] == {}


def test_corrupt_binding_file_fails_closed_and_is_not_reset(tmp_path):
    store = StubStore()
    aid = _approved_key_text(tmp_path, store)
    bindings = tmp_path / "run" / "desktop_approval_bindings.json"
    bindings.write_text("{not json")
    svc = _make(tmp_path, store)
    sid = _start(svc)
    with pytest.raises(BlockedError) as exc:
        svc.execute(sid, "key_text", {"text": "hello"}, approval_id=aid)
    assert exc.value.reason == "approval_binding_store_corrupt"
    # Proposing a new approval also fails closed instead of
    # overwriting (erasing) the corrupt/consumed records.
    with pytest.raises(BlockedError) as exc:
        svc.execute(sid, "key_text", {"text": "again"})
    assert exc.value.reason == "approval_binding_persist_failed"
    assert bindings.read_text() == "{not json"
    svc.close_session(sid)


def test_binding_file_is_0600(tmp_path):
    store = StubStore()
    _approved_key_text(tmp_path, store)
    bindings = tmp_path / "run" / "desktop_approval_bindings.json"
    assert stat.S_IMODE(bindings.stat().st_mode) == 0o600


def _consume_in_child(root, aid, fingerprint, queue):
    try:
        ApprovalBindingStore(root).consume(
            aid, kind="key_text", fingerprint=fingerprint,
            space_id="space-a", bot_key="bot-a")
        queue.put("won")
    except ApprovalBindingError as exc:
        queue.put(exc.reason)


def test_two_processes_consume_exactly_once(tmp_path):
    from src.ai.desktop_control.service import _params_fingerprint
    fingerprint = _params_fingerprint("key_text", {"text": "hello"})
    ApprovalBindingStore(tmp_path).put("ap_race", {
        "session_id": "dcs_old", "space_id": "space-a",
        "bot_key": "bot-a", "kind": "key_text",
        "fingerprint": fingerprint, "created_at": time.time(),
        "expires_at": time.time() + 600, "consumed": False})
    ctx = multiprocessing.get_context("fork")
    queue = ctx.Queue()
    procs = [ctx.Process(target=_consume_in_child,
                         args=(str(tmp_path), "ap_race", fingerprint, queue))
             for _ in range(2)]
    for proc in procs:
        proc.start()
    # 子进程各自冷启动 expiry 判定 sidecar：等待预算给足，
    # 恰好一次的断言不变。
    results = sorted(queue.get(timeout=120) for _ in procs)
    for proc in procs:
        proc.join(timeout=120)
    assert results == ["approval_already_consumed", "won"]


# ---- physical pause triggers ------------------------------------------
def test_estop_file_pause_and_removal_clears_only_its_own(tmp_path):
    store = StubStore()
    svc = _make(tmp_path, store)
    sid = _start(svc)
    estop = tmp_path / "run" / "desktop_estop"
    estop.parent.mkdir(parents=True, exist_ok=True)
    estop.write_text("stop")
    with pytest.raises(DesktopPausedError):
        svc.execute(sid, "mouse_move", {"x": 1, "y": 1})
    status = svc.session_status(sid)
    assert status["paused"] and status["pause_origin"] == "physical"
    assert status["physical_pause_triggers"]["estop_active"] is True
    with pytest.raises(DesktopPausedError):  # remote/owner cannot clear
        svc.resume_session(sid, by_owner=True)
    estop.unlink()  # local physical clear of the file-caused pause
    assert svc.session_status(sid)["paused"] is False
    assert svc.execute(sid, "mouse_move",
                       {"x": 1, "y": 1})["status"] == "executed"
    svc.close_session(sid)


def test_estop_file_does_not_burn_approval(tmp_path):
    store = StubStore()
    svc = _make(tmp_path, store)
    sid = _start(svc)
    out = svc.execute(sid, "key_text", {"text": "hello"})
    aid = out["approval_id"]
    store.rows[aid]["status"] = "approved"
    estop = tmp_path / "run" / "desktop_estop"
    estop.write_text("stop")
    with pytest.raises(DesktopPausedError):
        svc.execute(sid, "key_text", {"text": "hello"}, approval_id=aid)
    estop.unlink()
    assert svc.execute(sid, "key_text", {"text": "hello"},
                       approval_id=aid)["status"] == "executed"
    svc.close_session(sid)


def test_session_starts_physically_paused_when_estop_present(tmp_path):
    estop = tmp_path / "run" / "desktop_estop"
    estop.parent.mkdir(parents=True, exist_ok=True)
    estop.write_text("stop")
    svc = _make(tmp_path, StubStore())
    sid = _start(svc)
    status = svc.session_status(sid)
    assert status["paused"] and status["pause_origin"] == "physical"
    svc.close_session(sid)


def test_signal_pause_not_cleared_by_estop_file_removal(tmp_path):
    svc = _make(tmp_path, StubStore())
    sid = _start(svc)
    assert svc.pause_all_physical("signal stop") == 1
    estop = tmp_path / "run" / "desktop_estop"
    estop.parent.mkdir(parents=True, exist_ok=True)
    estop.write_text("stop")
    with pytest.raises(DesktopPausedError):
        svc.execute(sid, "mouse_move", {"x": 1, "y": 1})
    estop.unlink()  # file did not cause this pause: must not clear it
    assert svc.session_status(sid)["pause_origin"] == "physical"
    with pytest.raises(DesktopPausedError):
        svc.resume_session(sid, by_owner=True)
    svc._sessions[sid]["controller"].clear_physical_pause()
    svc.close_session(sid)


@pytest.mark.skipif(not hasattr(signal, "SIGUSR1"),
                    reason="no SIGUSR1 on this platform (Windows hotkey "
                           "trigger is real-machine unverified)")
def test_sigusr1_installs_and_physically_pauses(tmp_path):
    svc = _make(tmp_path, StubStore())
    sid = _start(svc)
    status = svc.install_physical_pause_signal()
    assert status["installed"] is True
    try:
        os.kill(os.getpid(), signal.SIGUSR1)
        assert svc.session_status(sid)["pause_origin"] == "physical"
        with pytest.raises(DesktopPausedError):
            svc.resume_session(sid, by_owner=True)
    finally:
        svc.uninstall_physical_pause_signal()
    svc._sessions[sid]["controller"].clear_physical_pause()
    svc.close_session(sid)
