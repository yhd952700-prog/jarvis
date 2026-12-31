"""goal-check-b guards: goal-notify contract/adapter + kernel goal entry."""
import pytest

SECRET = {"api_key": "SECRET123"}


def test_envelope_and_build_judged():
    from src.dual_engine import goal_notify as g
    assert g.envelope_space_id(SECRET) == "global_legacy"
    assert g.envelope_space_id("x" * 100000) == "global_legacy"
    assert g.envelope_space_id("space-1") == "space-1"
    with pytest.raises(Exception) as e:
        g.build_request(["classify"], "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(Exception):
        g.build_request("classify", "global_legacy", "ab")
    req = g.build_request("classify", "global_legacy", dict(SECRET, ok=1))
    assert "api_key" not in req["params"] and req["params"]["ok"] == 1


def test_unwrap_and_transport_judged():
    from src.dual_engine import goal_notify as g
    for bad in ("x", {"ok": False, "error": "x"},
                {"ok": False, "error": {"name": SECRET, "message": SECRET}}):
        with pytest.raises(Exception) as e:
            g.unwrap_response(bad)
        assert "SECRET123" not in str(e.value)
    c = g.GoalNotifyClient(
        lambda r: (_ for _ in ()).throw(RuntimeError("SECRET123")))
    with pytest.raises(Exception) as e:
        c.call("classify", "global_legacy", {})
    assert "SECRET123" not in str(e.value)
    c2 = g.GoalNotifyClient(lambda r: "garbage")
    with pytest.raises(Exception):
        c2.call("classify", "global_legacy", {})


def test_sidecar_outcome_judged():
    from src.dual_engine import goal_notify as g

    class SC:
        def call(self, *a, **k):
            return "garbage"
    with pytest.raises(Exception) as e:
        g.sidecar_transport(SC())(
            {"space_id": "global_legacy", "method": "classify",
             "params": {}})
    assert "SECRET" not in str(e.value)

    class SC2:
        def call(self, *a, **k):
            raise RuntimeError("SECRET123")
    with pytest.raises(Exception) as e:
        g.sidecar_transport(SC2())(
            {"space_id": SECRET, "method": "classify", "params": {}})
    assert "SECRET123" not in str(e.value)


class _Client:
    def __init__(self, verdict):
        self.verdict = verdict
        self.params = None

    def call(self, method, space, params):
        self.params = params
        return self.verdict


def test_adapter_entry_and_verdict_judged(monkeypatch):
    import src.tasks.goal_notify as t
    monkeypatch.setattr(t, "_shorten", lambda text, limit=60: str(text)[:limit])
    client = _Client({"outcome": "failed", "failed_tasks": SECRET})
    title, body = t.goal_notification_text(
        {"natural_language": SECRET, "state": SECRET}, client=client)
    assert "SECRET123" not in body
    # non-dict entry / verdict fail closed, never crash-repr
    title, body = t.goal_notification_text("garbage", client=_Client(
        {"outcome": "completed", "failed_tasks": "0"}))
    assert "SECRET" not in body
    with pytest.raises(Exception):
        t.goal_notification_text(
            {"natural_language": "hi"}, client=_Client("garbage"))


def test_adapter_facts_bounded():
    import src.tasks.goal_notify as t
    assert len(t._tasks_fact({"tasks": [{}] * 100000})["items"]) <= 1000
    assert len(t._artifacts_fact(
        {"artifacts": ["x"] * 100000})["items"]) <= 1000
    assert len(str(t._fact("x" * 100000))) < 1000


def test_kernel_goal_entry_judged():
    # source-level guard: container goal must not str()-ify into repr goal
    import inspect
    from src.ai.tools import kernel_tools
    src = inspect.getsource(kernel_tools)
    assert "str(goal or" not in src
    assert "goal_text_or_none" in src
