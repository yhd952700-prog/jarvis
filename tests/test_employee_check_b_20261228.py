"""employee-check-b guards: encoded identity / response / rows."""
from src.ai.employee import Employee
from src.common.agent_value import (
    entries_or_empty, last_activity_clean, prompts_clean)

S = "sk-" + "A" * 24


class _P:
    def __init__(self, out="ok"):
        self.out = out

    def generate_with_retry(self, prompt, **kw):
        return self.out


def _emp(out="ok", **kw):
    kw.setdefault("agent_count", 1)
    return Employee("alice", provider=_P(out),
                    enable_observability=False, **kw)


def test_entries_encoded_identity_one():
    assert entries_or_empty(["alpha", "%61lpha", "&#97;lpha",
                             "\\u0061lpha"]) == ["alpha"]
    assert entries_or_empty(["%74ask_0"]) == ["task_0"]
    assert entries_or_empty(["AT&T", "100% coverage"]) == [
        "AT&T", "100% coverage"]
    e = _emp(agent_types=["general", "%67eneral"], agent_count=2,
             default_capabilities=["read", "%72ead"])
    assert e.agent_types == ["general", "general"]
    assert e.default_capabilities == ["read"]
    t0 = e.add_task("one")
    e.distribute_tasks([t0]); e.execute_tasks([t0])
    t1 = e.add_task("two", depends_on=["%74ask_0"])
    assert e.tasks[t1].depends_on == ["task_0"]
    assert e.distribute_tasks([t1])


def test_prompts_encoded_shadow_and_garbage_prefix():
    assert prompts_clean({"general": "one",
                          "%67eneral": "two"}) == {"general": "one"}
    bad = {f"bad;{i}": "x" for i in range(100001)}
    bad["general"] = "real"
    assert prompts_clean(bad) == {"general": "real"}


def test_agent_execute_response_cleaned():
    e = _emp({"api_key": "SECRET123", "text": "done"})
    out = list(e.agents.values())[0].execute("hi")
    assert "SECRET123" not in repr(out)
    assert out["result"] == {"text": "done"}
    e = _emp(S)
    out = list(e.agents.values())[0].execute("hi")
    assert S not in repr(out) and out["result"] is None
    e = _emp(["done", {"api_key": "SECRET123"}])
    out = list(e.agents.values())[0].execute("hi")
    assert "SECRET123" not in repr(out)
    e = _emp("plain answer")
    out = list(e.agents.values())[0].execute("hi")
    assert out["result"] == "plain answer"
    assert out["status"] == "completed"


def test_add_tasks_exact_containers_bounded_scan():
    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("token=SECRET123")

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError("token=SECRET123")

    e = _emp()
    assert e.add_tasks(EvilList([{"description": "x"}])) == []
    assert e.add_tasks([EvilDict(description="x")]) == []
    rows = [None] * 20000 + [{"description": "real"}]
    ids = e.add_tasks(rows)
    assert len(ids) == 1
    assert e.tasks[ids[0]].description == "real"


def test_encoded_outcome_reads_true_word():
    assert last_activity_clean(
        {"description": "x", "outcome": "compl%65ted"}) == {
            "description": "x", "outcome": "completed"}
    assert last_activity_clean(
        {"description": "x", "outcome": "garbage"}) == {
            "description": "x"}
    e = _emp()
    e.record_activity("did", "compl&#101;ted")
    assert e.last_activity["outcome"] == "completed"
    assert e.current_status() == "completed"


def test_employee_encoded_faces_keep_refusals():
    e = _emp(role_description="%73k-" + "A" * 24,
             model="%67pt-4", owner_account_id="%61lice")
    assert e.role_description == ""
    assert e.model is None and e.owner_account_id == ""
