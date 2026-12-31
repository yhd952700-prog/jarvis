"""spawn-check guards: residual spawn shapes fail-closed, no fake running."""
import threading
import time

import pytest


def _mixin():
    from src.common.thread_stop import StoppableThreadMixin

    class M(StoppableThreadMixin):
        def __init__(self):
            self._stop = threading.Event()
            self._thread = None
            self.interval_s = 0.01

    return M()


def test_thread_spawn_garbage_never_fake_runs():
    m = _mixin()
    assert m._spawn_thread("x", "not-callable") is False
    assert m._thread is None
    assert m._spawn_thread({"secret": 1}, lambda: None) is False
    assert m._spawn_thread("", lambda: None) is False
    assert m._spawn_thread("x" * 500, lambda: None) is False
    assert m._thread is None
    # real spawn still works
    ran = threading.Event()
    assert m._spawn_thread("real", ran.set) is True
    assert ran.wait(2)


def test_thread_spawn_clear_stop_only_true_bool():
    m = _mixin()
    m._stop.set()
    assert m._spawn_thread("x", lambda: time.sleep(0.2),
                           clear_stop="false") is True
    assert m._stop.is_set()  # garbage flag must not clear the stop
    m.stop()
    m2 = _mixin()
    m2._stop.set()
    assert m2._spawn_thread("y", lambda: time.sleep(0.2),
                            clear_stop=True) is True
    assert not m2._stop.is_set()
    m2.stop()


def test_spawn_paused_tampered_state_judged():
    from src.ai.delegation_registry import DelegationRegistry
    r = DelegationRegistry()
    r._spawn_paused = "false"
    assert r.is_spawn_paused() is False
    r._spawn_paused = {"secret": 1}
    assert r.is_spawn_paused() is False
    r._spawn_paused = True
    assert r.is_spawn_paused() is True
    assert r.set_spawn_paused("false") is False
    assert r.set_spawn_paused(True) is True


def test_go_engine_spawn_garbage_fail_closed(monkeypatch, tmp_path):
    import src.common.go_engine as ge
    monkeypatch.setattr(ge, "_proc", "garbage")
    assert ge.status()["running"] is False
    monkeypatch.setattr(ge, "_next_id", "x")
    monkeypatch.setenv("JARVIS_GO_ENGINE_BIN", "/bin/false")
    with pytest.raises(ge.GoEngineUnavailable):
        ge.call("engine.hello", {})
    # non-executable binary: spawn failure is GoEngineUnavailable, no leak
    bad = tmp_path / "engine"
    bad.write_text("not exec")
    monkeypatch.setenv("JARVIS_GO_ENGINE_BIN", str(bad))
    monkeypatch.setattr(ge, "_proc", None)
    monkeypatch.setattr(ge, "_next_id", 0)
    with pytest.raises(ge.GoEngineUnavailable) as exc:
        ge.call("engine.hello", {})
    assert str(bad) not in str(exc.value)


def _bare_team():
    from src.ai.team_service import TeamService
    t = TeamService.__new__(TeamService)
    t._lock = threading.Lock()
    t._members = {}
    t._pool = {}
    t._base_provider = lambda: None
    t.provider_for_member = lambda r: None
    return t


def test_team_spawn_member_garbage_role_and_pool():
    from src.ai.team_service import Role
    t = _bare_team()
    for bad in ("coder", {"secret": 1}, None, 3, True):
        assert t._spawn_member(bad) is None
    assert t._pool == {}
    t._pool = "garbage"
    agent = t._spawn_member(Role.CODER)
    assert agent is not None and agent.agent_type == "coder"
    t._pool = {Role.CODER.value: "garbage"}
    agent2 = t._spawn_member(Role.CODER)
    assert agent2 is not None
    assert isinstance(t._pool[Role.CODER.value], list)


def test_team_acquire_garbage_members_no_crash_no_fake():
    from src.ai.team_service import Role
    t = _bare_team()
    t._members = {Role.CODER.value: "garbage"}
    t._pool = {Role.CODER.value: ["garbage", {"secret": 1}, None]}
    t._dynamic_cap = lambda: (4, "ok")
    agent = t._acquire_member(Role.CODER, reserve=True)
    assert agent is not None and agent.agent_type == "coder"
    assert t._acquire_member("coder", reserve=True) is None
    assert t._acquire_member({"secret": 1}, reserve=True) is None
