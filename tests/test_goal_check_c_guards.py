"""goal-check-c guards: owner goal snapshot + a3m goal faces."""
import threading

SECRET = {"api_key": "SECRET123"}


def _snapshot(goals):
    import src.gateway.ai_management as aim
    import src.gateway.owner as owner
    from src.gateway.account_context import AccountContext

    class FakeMgr:
        _goal_lock = threading.Lock()
        _goals = goals

    old = aim.AIStateManager
    aim.AIStateManager = lambda: FakeMgr()
    try:
        ctx = AccountContext(principal="root", node=None,
                             subtree=("root",), standalone=True)
        return owner._goals_snapshot(ctx)
    finally:
        aim.AIStateManager = old


def test_owner_snapshot_bad_rows_do_not_crash_or_ride():
    snap = _snapshot({
        "g1": {"goal_id": SECRET, "owner_account_id": "root",
               "state": SECRET, "natural_language": SECRET,
               "tasks": [{"task_id": SECRET, "status": SECRET,
                          "assigned_employee": SECRET,
                          "assigned_employees": "alice"}]},
        "g2": {"goal_id": "g2", "owner_account_id": "root",
               "state": "running", "natural_language": "ok", "tasks": 123},
        "g3": {"goal_id": "g3", "owner_account_id": "root",
               "state": "running", "natural_language": "x" * 5000,
               "tasks": [{"task_id": "t", "status": "running",
                          "assigned_employees": [SECRET, "bob", "bob"]}]},
    })
    assert "SECRET123" not in repr(snap)
    by_id = {g["goal_id"]: g for g in snap}
    assert by_id["g2"]["tasks"] == []
    assert by_id["g3"]["tasks"][0]["assignees"] == ["bob"]
    assert len(by_id["g3"]["title"]) <= 200
    # bare-string assignees are ONE name, never characters
    assert all(g["tasks"][0]["assignees"] == ["alice"]
               for g in snap if g["tasks"] and g["goal_id"] not in ("g3",))


def test_owner_snapshot_unbounded_capped():
    snap = _snapshot({
        f"g{i}": {"goal_id": f"g{i}", "owner_account_id": "root",
                  "state": "running", "natural_language": "t",
                  "tasks": [{"task_id": "t0", "status": "running",
                             "assigned_employees": [f"e{k}" for k in range(500)]}]}
        for i in range(1500)})
    assert len(snap) <= 1000
    assert all(len(t["assignees"]) <= 100
               for g in snap for t in g["tasks"])
    snap2 = _snapshot({"g": {"goal_id": "g", "owner_account_id": "root",
                             "state": "running", "natural_language": "t",
                             "tasks": [{"task_id": f"t{j}", "status": "running"}
                                       for j in range(5000)]}})
    assert len(snap2[0]["tasks"]) <= 1000


def test_goal_bot_id_judged():
    from src.gateway.a3m import _goal_bot_id
    assert _goal_bot_id({"employee_id": SECRET}) == ""
    assert _goal_bot_id({"employee_id": "x" * 100000}) == ""
    assert _goal_bot_id({"employee_id": "bot-1"}) == "bot-1"
    assert _goal_bot_id({"employee_attribution": {"name": SECRET}}) == ""
    assert _goal_bot_id({"employee_attribution": "alice"}) == ""
    assert _goal_bot_id("garbage") == ""
    assert _goal_bot_id(None) == ""


def test_find_bot_container_no_fake_match():
    import src.gateway.a3m as a3m
    old = a3m._target_bots
    a3m._target_bots = lambda target: [
        "garbage", {"employee_id": SECRET, "name": "real"}]
    try:
        import pytest
        with pytest.raises(Exception):
            a3m._find_bot("t", str(SECRET))
        assert a3m._find_bot("t", "real")["name"] == "real"
    finally:
        a3m._target_bots = old


def _a3m_env(monkeypatch_goals, bot=None):
    import src.gateway.a3m as a3m

    class Mgr:
        def subtree_principals(self, owner):
            return [owner]
    old = (a3m._manager, a3m._target_node, a3m._find_bot,
           a3m._ai_state_manager, a3m._record_bot_control,
           a3m._owner_audit)
    a3m._manager = lambda: Mgr()
    a3m._target_node = lambda m, t: None
    a3m._find_bot = lambda t, b: bot or {"employee_id": "bot-1",
                                         "name": "Bot"}
    a3m._record_bot_control = lambda *a, **k: {"action": a[3], **k}
    a3m._owner_audit = lambda *a, **k: None
    return a3m, old


def _restore(a3m, old):
    (a3m._manager, a3m._target_node, a3m._find_bot,
     a3m._ai_state_manager, a3m._record_bot_control,
     a3m._owner_audit) = old


def test_pause_goal_rows_judged():
    a3m, old = _a3m_env(None)
    stopped = []

    class AI:
        def list_goals(self, viewer):
            return ["garbage",
                    {"state": SECRET, "employee_id": "bot-1",
                     "goal_id": "g-secret-state"},
                    {"state": "running", "employee_id": SECRET,
                     "goal_id": "g-secret-bot"},
                    {"state": "running", "employee_id": "bot-1",
                     "goal_id": SECRET},
                    {"state": "running", "employee_id": "bot-1",
                     "goal_id": "g-ok"}]

        def stop_goal(self, gid):
            stopped.append(gid)
    a3m._ai_state_manager = lambda: AI()
    try:
        rec = a3m.pause_bot("root", "member", "bot-1")
    finally:
        _restore(a3m, old)
    assert stopped == ["g-ok"]
    assert rec["goal_ids"] == ["g-ok"]
    assert "SECRET123" not in repr(rec)


def test_collect_goal_rows_judged():
    a3m, old = _a3m_env(None)

    class AI:
        def list_goals(self, viewer):
            return ["garbage",
                    {"employee_id": "bot-1", "goal_id": SECRET,
                     "state": SECRET, "natural_language": SECRET,
                     "result": SECRET, "created_at": SECRET},
                    {"employee_id": "bot-1", "goal_id": "g2",
                     "state": "completed", "natural_language": "task",
                     "result": {"summary": "done", "api_key": "SECRET123"},
                     "created_at": "2026-01-01"}]
    a3m._ai_state_manager = lambda: AI()
    try:
        out = a3m.collect_bot_result("root", "member", "bot-1",
                                     limit="garbage")
        out2 = a3m.collect_bot_result("root", "member", "bot-1",
                                      limit=10 ** 9)
    finally:
        _restore(a3m, old)
    assert "SECRET123" not in repr(out) + repr(out2)
    assert out["results"] and out["results"][0]["goal_id"] in ("", "g2")


def test_dispatch_outcome_judged():
    a3m, old = _a3m_env(None)

    class AI:
        def create_and_execute_goal(self, *a, **k):
            return {"state": SECRET, "goal_id": SECRET}
    a3m._ai_state_manager = lambda: AI()
    try:
        rec = a3m.dispatch_bot("root", "member", "bot-1", "do it")
        assert "SECRET123" not in repr(rec)

        class AI2:
            def create_and_execute_goal(self, *a, **k):
                raise RuntimeError("SECRET123")
        a3m._ai_state_manager = lambda: AI2()
        import pytest
        with pytest.raises(Exception) as e:
            a3m.dispatch_bot("root", "member", "bot-1", "do it")
        assert "SECRET123" not in str(e.value)

        class AI3:
            def create_and_execute_goal(self, *a, **k):
                return "garbage"
        a3m._ai_state_manager = lambda: AI3()
        rec3 = a3m.dispatch_bot("root", "member", "bot-1", "do it")
        assert rec3["goal_id"] == ""
        with pytest.raises(Exception):
            a3m.dispatch_bot("root", "member", "bot-1", SECRET)
    finally:
        _restore(a3m, old)
