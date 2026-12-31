import threading
import pytest

class Evil(str):
    def strip(self, *a, **k): raise RuntimeError("secret123")
    def replace(self, *a, **k): raise RuntimeError("secret123")

def test_mutex_value_exact_no_truncation_collision():
    from src.common.mutex_value import (mutex_key_or_none, mutex_stem_or_none,
        mutex_name_stem, clean_key_part, is_real_lock)
    assert mutex_key_or_none("x"*300+"A") is None
    assert mutex_key_or_none(" bot ") == "bot"
    assert mutex_key_or_none(Evil("bot")) is None
    assert mutex_stem_or_none(Evil("abc")) is None
    assert mutex_stem_or_none("CON") is None
    assert mutex_stem_or_none("a.") is None
    assert mutex_stem_or_none("ok-1") == "ok-1"
    assert mutex_name_stem(Evil("abc")) is None
    assert mutex_name_stem("x"*5000) is None
    assert clean_key_part(Evil("a\x00b")) is None
    assert clean_key_part("x"*5000) is None
    assert clean_key_part("") is None  # mutex-check-c: absent part refuses
    assert is_real_lock(threading.Lock()) and is_real_lock(threading.RLock())
    assert not is_real_lock("lock")

def test_workflow_run_lock_judged_bounded():
    from src.workflow.engine import WorkflowRuntime
    e = object.__new__(WorkflowRuntime)
    e._locks = {}; e._locks_guard = threading.Lock()
    for bad in ({"s":1}, None, True, 1, "", "  ", Evil("r")):
        with pytest.raises(ValueError):
            with e._lock_for(bad): pass
    with e._lock_for(" run "):
        pass
    assert e._locks == {}  # refcounted entry removed after use
    e._locks = {"r": "garbage"}
    with e._lock_for("r"):
        pass
    e._locks = []
    with e._lock_for("r"):
        pass

def test_shared_tools_principal_judged(monkeypatch):
    from src.ai import jarvis as J
    monkeypatch.setattr(J, "make_tools", lambda p, status_fn=None: [])
    monkeypatch.setattr(J, "build_tool_prompt", lambda t: "")
    class R:
        def register(self,*a): pass
        def validate(self,*a): pass
        def approve(self,*a): pass
        def activate(self,*a): pass
    monkeypatch.setattr(J, "ToolRegistry", R)
    for bad in ({"s":1}, None, "", "  ", Evil("alice")):
        with pytest.raises(ValueError):
            J._shared_tools(bad)
    assert J._shared_tools(" alice ") is J._shared_tools("alice")

def test_session_key_empty_rejected():
    from src.gateway.chat import _session_key
    with pytest.raises(ValueError):
        _session_key(None, "")
    with pytest.raises(ValueError):
        _session_key("alice", Evil("x"))
