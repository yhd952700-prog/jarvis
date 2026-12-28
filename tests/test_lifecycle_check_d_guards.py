"""lifecycle-check-d 20261228 guards: shadow/evil/secret lifecycle shapes."""
import pytest
from src.ai.employee import (
    Agent, AgentStatus, Employee, EmployeeTask, EmployeeTaskStatus)
from src.common.lifecycle_value import (
    agent_status_value, checkpoint_snapshot, clean_metadata,
    clean_provider_kwargs, employment_status_value, outcome_value)

SECRET = "sk-1234567890abcdefghij"
SPLIT = "s,k-1234567890abcdefghij"


class _Provider:
    def __init__(self):
        self.calls = []

    def generate_with_retry(self, prompt, **kw):
        self.calls.append((prompt, kw))
        return "ok"


class _EvilStr(str):
    def strip(self, *a):
        return "active"

    def lower(self):
        return "active"


class _EvilDict(dict):
    def items(self):
        raise RuntimeError(SECRET)


def _mk(provider=None, **kw):
    d = dict(id="a1", agent_type="general", name="A",
             provider=provider or _Provider())
    d.update(kw)
    return Agent(**d)


def _emp(**kw):
    d = dict(name="E1", provider=_Provider(), agent_count=1,
             enable_observability=False)
    d.update(kw)
    return Employee(**d)


def test_employment_shadow_evil_garbage_never_active():
    for v in (" disabled ", "ｄisabled", "dіsabled", _EvilStr("disabled")):
        e = _emp(employment_status=v)
        assert e.employment_status == "disabled", v
        assert e.is_active() is False
        assert e.current_status() == Employee.STATUS_DISABLED
    for v in ("garbage", None, 123, ["active"], {"x": 1}):
        e = _emp(employment_status=v)
        assert e.employment_status == "disabled", v
        assert e.is_active() is False
    assert _emp().is_active() is True
    assert _emp(employment_status=" ａctive ").is_active() is True
    assert employment_status_value(_EvilStr("disabled")) == ""
    assert employment_status_value("ｄisabled") == "disabled"


def test_agent_and_task_status_shadow_one_identity():
    assert agent_status_value("ｐaused") == "paused"
    assert agent_status_value("pаused") == "paused"  # Cyrillic a
    assert agent_status_value(_EvilStr("paused")) == ""
    a = _mk(status="ｐaused")
    assert a.status is AgentStatus.PAUSED
    p = a.provider
    assert a.execute("hi")["status"] == "failed" and p.calls == []
    assert a.resume() is True
    assert outcome_value({"outcome": "ｃompleted"}) == "completed"
    assert outcome_value({"outcome": _EvilStr("x")}) == ""
    # String/shadow task status is that status everywhere, never
    # hidden work beside the KPI count.
    e = _emp()
    t = EmployeeTask(id="task_0", description="d", status="ｐending")
    assert t.status is EmployeeTaskStatus.PENDING
    e.tasks = {"task_0": t}
    e.task_queue = ["task_0"]
    assert e.distribute_tasks() != {}
    dep = EmployeeTask(id="task_1", description="d", status="completed")
    main = EmployeeTask(id="task_2", description="d",
                        depends_on=["task_1"])
    e.tasks.update({"task_1": dep, "task_2": main})
    assert e._dependencies_met(main) is True
    with pytest.raises(ValueError):
        EmployeeTask(id="task_3", description="d", status="banana")


def test_clean_metadata_kwargs_exact_and_garbage_prefix():
    assert clean_metadata(_EvilDict(bot_key="alice")) == {}
    assert clean_provider_kwargs(_EvilDict(a=1)) == {}
    meta = {f"token{i}": SECRET for i in range(1000)}
    meta["bot_key"] = "alice"
    assert clean_metadata(meta).get("bot_key") == "alice"
    kwargs = {f"api_key{i}": SECRET for i in range(1000)}
    kwargs["temperature"] = 0.5
    assert clean_provider_kwargs(kwargs) == {"temperature": 0.5}
    a = _mk()
    a.metadata = _EvilDict(bot_key="alice")
    assert a.checkpoint()["metadata"] == {}
    assert a.pause() is True and a.resume() is True


def test_checkpoint_and_execute_secret_text_never_rides():
    snap = checkpoint_snapshot("ｐaused", f"use {SPLIT}", 3, 1, 2.0,
                               {"note": SPLIT, "bot_key": "alice"})
    assert snap["status"] == "paused"
    assert snap["current_task"] is None
    assert SPLIT not in str(snap) and SECRET not in str(snap)
    assert len(checkpoint_snapshot(
        "idle", "x" * 1000000, 0, 0, 0, {})["current_task"]) <= 20000
    p = _Provider()
    a = _mk(p, system_prompt=_EvilStr("hi"))
    r = a.execute(f"do {SPLIT}")
    assert r["status"] == "failed" and p.calls == []
    assert SPLIT not in str(r)
    r = a.execute("hello")
    assert r["status"] == "completed"
    assert "active" not in p.calls[0][0]


def test_agent_direct_identity_metadata_checkpoint_judged():
    meta = {"token": SECRET, "bot_key": "alice", "nested": {"x": 1}}
    a = _mk(metadata=meta, current_task=f"do {SECRET}",
            checkpoint_state={"current_task": "real",
                              "completed_tasks": 5,
                              "metadata": {"token": SECRET,
                                           "bot_key": "alice"}})
    assert "token" not in a.metadata
    meta["nested"]["x"] = 99
    assert a.metadata["nested"]["x"] == 1
    assert a.current_task is None
    assert SECRET not in str(a.checkpoint_state)
    assert a._avatar_agent_id() == "alice"
    for kw in ({"id": SECRET}, {"id": ["x"]}, {"agent_type": {"x": 1}},
               {"name": SECRET}, {"name": ["x"]}):
        with pytest.raises(ValueError):
            _mk(**kw)
    a = _mk(metadata={"bot_key": SECRET})
    assert a._avatar_agent_id() == "a1"


def test_recover_shadow_fields_and_evil_agent_faces():
    a = _mk()
    a.checkpoint_state = {"ｃurrent_task": "real task",
                          "ｃompleted_tasks": 5,
                          "metadata": {"bot_key": "alice"}}
    assert a.recover() is True
    assert a.current_task == "real task" and a.completed_tasks == 5
    a.checkpoint_state = {"current_task": "one",
                          "ｃurrent_task": "two"}
    assert a.recover() is False
    a.checkpoint_state = _EvilDict(current_task="x")
    assert a.recover() is False

    class _EvilAgent:
        @property
        def status(self):
            raise RuntimeError(SECRET)

    e = _emp()
    e.agents = {"x": _EvilAgent()}
    assert e.current_status() == Employee.STATUS_IDLE
    e.mark_agents_busy()
    e.mark_agents_idle()
    assert e.distribute_tasks([]) == {}



def test_store_lifecycle_faces_shadow_and_tampered():
    from src.ai.employee_store import EmployeeStore
    import threading
    store = EmployeeStore.__new__(EmployeeStore)
    store._lock = threading.RLock()
    store._baselines = {}
    e = _emp()
    a = list(e.agents.values())[0]
    a.status = "ｐaused"
    a.metadata = {"token": SECRET, "bot_key": "E1"}
    a.current_task = f"do {SECRET}"
    e.employment_status = "ｄisabled"
    row = store._serialize_employee(e)
    assert row["employment_status"] == "disabled"
    assert row["agents"][0]["status"] == "paused"
    assert SECRET not in str(row)
    data = store._serialize_employee(_emp())
    data["employment_status"] = "ｄisabled"
    data["agents"][0]["status"] = "ｐaused"
    data["tasks"] = [{
        "id": "task_0", "description": "d", "status": "ｐending",
        "priority": "high", "depends_on": "task_9",
        "result": {"token": SECRET}}]
    emp = store._deserialize_employee(data, provider=_Provider())
    assert emp.employment_status == "disabled"
    assert list(emp.agents.values())[0].status is AgentStatus.PAUSED
    task = emp.tasks["task_0"]
    assert task.status is EmployeeTaskStatus.PENDING
    assert task.depends_on == ["task_9"]
    assert SECRET not in str(task.result)
