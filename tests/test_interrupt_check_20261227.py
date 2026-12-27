def test_cancel_mode_and_reason_judged():
    from src.ai.providers import TurnCancelToken, TurnCancelled
    for v in [{"secret":1}, ["x"], None, 123, "a\nb"*100]:
        t = TurnCancelToken(); t.cancel(mode=v)
        assert isinstance(t.mode, str) and "\n" not in t.mode and len(t.mode) <= 64
        assert "secret" not in t.mode
        try:
            t.raise_if_cancelled(); assert False
        except TurnCancelled as e:
            assert isinstance(e.reason, str) and "secret" not in e.reason
    assert TurnCancelled({"x":1}).reason == "client_disconnected"

def test_closers_callable_only_and_capped():
    from src.ai.providers import TurnCancelToken
    t = TurnCancelToken()
    t.bind_closer("nope"); t.bind_closer(None); t.bind_closer(123)
    assert t._closers == []
    calls = []
    for i in range(500):
        t.bind_closer(lambda: calls.append(1))
    assert len(t._closers) <= 64
    t.cancel(); assert len(calls) <= 64

def test_iter_with_cancel_garbage_token():
    from src.ai.providers import _iter_with_cancel, TurnCancelled
    class Garbage: cancelled = ["x"]
    class NoAttr: pass
    assert list(_iter_with_cancel([1,2], Garbage())) == [1,2]
    assert list(_iter_with_cancel([1], NoAttr())) == [1]
    assert list(_iter_with_cancel([1], None)) == [1]
    class Real: cancelled = True; mode = {"secret":1}
    try:
        list(_iter_with_cancel([1], Real())); assert False
    except TurnCancelled as e:
        assert "secret" not in e.reason

def test_interrupt_value_authority():
    from src.common.interrupt_value import is_interrupted, interrupt_reason
    class G: cancelled = "false"
    assert is_interrupted(G()) is False
    class R: cancelled = True
    assert is_interrupted(R()) is True
    assert is_interrupted(None) is False
    assert interrupt_reason({"x":1}, "已叫停") == "已叫停"
    assert interrupt_reason(" 停 ", "已叫停") == "停"
    assert interrupt_reason("", "已叫停") == "已叫停"
    assert len(interrupt_reason("x"*9999, "d")) <= 500

def test_team_terminate_reason_container():
    from src.ai.team_store import TeamStore
    s = TeamStore.__new__(TeamStore)
    saved = {}
    s.get_task = lambda tid: {"task_id": tid, "status": "running", "role": "r"}
    s._save_execution = lambda rec: saved.update(rec)
    s._set_member_status = lambda role, st: None
    out = s.cancel_task("t1", reason={"secret":1})
    assert out["error"] == "已叫停" and "secret" not in str(saved)
    out = s.mark_interrupted("t2", reason=["x"])
    assert isinstance(out["error"], str) and out["error"]
