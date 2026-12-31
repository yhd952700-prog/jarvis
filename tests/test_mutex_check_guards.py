import tempfile, threading
import pytest

def test_desktop_mutex_release_and_reentry():
    from src.ai.desktop_control.cross_process_lock import DesktopCrossProcessLock
    with tempfile.TemporaryDirectory() as d:
        a = DesktopCrossProcessLock(d); a.acquire("outer", actor="alice")
        b = DesktopCrossProcessLock(d); b.release()  # not held: must not clear a metadata
        assert a.read_holder().get("task_id") == "outer" and a.held
        with a:  # nested enter same instance: refcount, exit must not release outer
            pass
        assert a.held and a.read_holder().get("task_id") == "outer"
        with pytest.raises(Exception):
            b.acquire("b")
        a.release(); a.release()
        assert not a.held
        for root in ([], 123, b"/tmp", ""):
            with pytest.raises(ValueError):
                DesktopCrossProcessLock(root)
        c = DesktopCrossProcessLock(d)
        for actor in ([], 0, False, 123):
            with pytest.raises(ValueError):
                c.acquire("t", actor=actor)

def test_os_mutex_stem_and_nesting():
    from src.distribution.coordination import _OsMutex, _safe_name
    n1, n2 = "x"*200+"-alice", "x"*200+"-bob"
    assert _safe_name(n1) != _safe_name(n2)  # digest must survive truncation
    for bad in ([], None, 123, "", "a\ud800b"):
        with pytest.raises(ValueError):
            _safe_name(bad)
    with tempfile.TemporaryDirectory() as d:
        for args in ((d, "../escape"), (d, []), (d, ""), ([], "x"), (123, "x")):
            with pytest.raises(ValueError):
                _OsMutex(*args)
        m = _OsMutex(d, "ok")
        with m.locked():
            with m.locked():  # same-thread reentry
                pass
        with m.locked():
            pass

def test_keyed_locks_judged_and_evicted():
    from src.gateway.a2a import FileWriteQueue
    q = FileWriteQueue(timeout_seconds=0.01)
    for i in range(5):
        assert q.write_queued(f"/tmp/f{i}", lambda: 1)["ok"]
    assert len(q._locks) == 0 and len(q._waiting) == 0
    from src.ai.orchestration import TeamOrchestrator
    o = object.__new__(TeamOrchestrator); o._bot_locks = {}; o._locks_guard = threading.Lock()
    for bad in ([], None, 123, True, 1, "", "  "):
        with pytest.raises(ValueError):
            o._bot_lock(bad)
    assert o._bot_lock(" bot ") is o._bot_lock("bot")

def test_prompt_and_goal_locks():
    from src.gateway.knowledge_context import knowledge_prompt
    class A: system_prompt = "base"
    a = A()
    with knowledge_prompt(a, {"used": True, "context": {"token": "x"}}):
        assert a.system_prompt == "base"  # container context never repr-injected
    with knowledge_prompt(a, "junk"):
        assert a.system_prompt == "base"
    with knowledge_prompt(a, None):
        assert a.system_prompt == "base"
    class Slots:
        __slots__ = ("system_prompt",)
        def __init__(self): self.system_prompt = "base"
    s = Slots()
    with knowledge_prompt(s, {"used": True, "context": "hi"}):
        assert s.system_prompt == "base\n\nhi"
    assert s.system_prompt == "base"
    from src.ai.goal_task_graph import GoalTaskGraph
    g = object.__new__(GoalTaskGraph); g._task_state_lock = "not-a-lock"
    lock = g._state_lock()
    assert lock.acquire(blocking=False); lock.release()

def test_session_key_no_injection():
    from src.gateway.chat import _session_key
    # NUL in either part refuses (fail-closed), never mints a key
    # that could forge the owner segment or merge anonymous.
    for principal, sid in ((None, "alice\x00x"), ("alice\x00bob", "x"),
                           ("alice", "bob\x00x")):
        with pytest.raises(ValueError):
            _session_key(principal, sid)
    assert _session_key("alice", "x") != _session_key(None, "x")
    for p, sid in (("alice", []), ("alice", None), ("alice", 123)):
        with pytest.raises(ValueError):
            _session_key(p, sid)
