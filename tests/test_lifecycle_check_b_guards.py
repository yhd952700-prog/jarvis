"""lifecycle-check-b 20261227 guards: lifecycle residual shapes fail-closed."""
import pytest
from src.ai.employee import Agent, AgentPool, AgentStatus, Employee
from src.computer.terminal.lifecycle import LifecycleError, transition


class _Provider:
    def __init__(self):
        self.calls = []

    def generate_with_retry(self, prompt, **kw):
        self.calls.append(prompt)
        return "ok"


class _Boom:
    def generate_with_retry(self, prompt, **kw):
        raise RuntimeError("key=SECRET123")


def _mk(provider=None, **kw):
    d = dict(id="a1", agent_type="general", name="A",
             provider=provider or _Provider())
    d.update(kw)
    return Agent(**d)


def _emp():
    return Employee(name="E1", provider=_Provider(), agent_count=1,
                    enable_observability=False)


def test_execute_exception_neutral_and_mutated_counters():
    a = _mk(_Boom())
    r = a.execute("hi")
    assert r["status"] == "failed" and "SECRET123" not in str(r)
    assert a.failed_tasks == 1
    a = _mk()
    a.completed_tasks = ["x"]
    a.total_latency_ms = {"token": "SECRET"}
    r = a.execute("hi")
    assert r["status"] == "completed" and a.completed_tasks == 1
    p = _Provider()
    a = _mk(p, system_prompt={"token": "SECRET"})
    assert a.execute("hi")["status"] == "completed"
    assert "SECRET" not in p.calls[0]


def test_pause_stop_recover_mutated_metadata_and_checkpoint_alias():
    a = _mk()
    a.metadata = ["x"]
    assert a.pause() is True
    assert a.resume() is True
    snap = a.checkpoint()
    snap["status"] = "paused"
    snap["completed_tasks"] = 99
    assert a.checkpoint_state["status"] != "paused"
    assert a.checkpoint_state["completed_tasks"] != 99
    a.metadata = "junk"
    assert a.stop() is True
    assert a.recover() is True


def test_employee_employment_and_string_agent_status():
    e = _emp()
    for v in ("disabled ", "DISABLED", ["disabled"], None, "banana"):
        e.employment_status = v
        assert e.is_active() is False
        assert e.current_status() == Employee.STATUS_DISABLED
    e.employment_status = " active "
    assert e.is_active() is True
    agent = list(e.agents.values())[0]
    agent.status = "running"
    assert e.current_status() == Employee.STATUS_RUNNING
    e.mark_agents_idle()  # running is not busy: untouched
    assert agent.status == "running"
    agent.status = "busy"
    e.mark_agents_idle()
    assert agent.status is AgentStatus.IDLE
    agent.status = "idle"
    e.mark_agents_busy()
    assert agent.status is AgentStatus.BUSY
    e.last_activity = ["x"]
    agent.status = AgentStatus.IDLE
    assert e.current_status() == Employee.STATUS_IDLE


def test_pool_garbage_shapes():
    pool = AgentPool("pool")
    pool.add_employee({"name": "x"})  # no crash, not added
    assert pool.employees == {}
    assert pool.remove_employee(["x"]) is False
    assert pool.get_employee(["x"]) is None
    e = _emp()
    pool.add_employee(e)
    assert pool.distribute_workload("abc") == {"E1": []}
    assert pool.distribute_workload([{"t": 1}, "junk", 42]) == {
        "E1": [{"t": 1}]}


def test_terminal_transition_unhashable_neutral():
    for bad in (["active"], {"token": "SECRET"}, 42, None):
        with pytest.raises(LifecycleError) as ei:
            transition({"status": bad}, "closed")
        assert "SECRET" not in str(ei.value)
    s = {"status": "active", "pending": {"x": 1}}
    assert transition(s, "closed")["status"] == "closed"
    assert s["pending"] == {}
