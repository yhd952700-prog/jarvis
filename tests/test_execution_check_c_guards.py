"""Execution-check-c guards (2026-12-28).

Registration: docs/EXECUTION-CHECK-C-20261228.md
Scope: execution residual shapes -- decomposer phantom intent
(quoted file content / negation / code-directive prose), agent
pool judgement, pinned-spec recovery shapes, snapshot /
task-inputs / checkpoint labelled riding. Execution-check
first batch + b, executor a-f, verifier a-c not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_execution_check_c_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))

import pytest  # noqa: E402

import src.kernels.execution as E  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate_event_bus(monkeypatch):
    # Per-test isolation only: a module-level assignment poisons
    # the whole shard process at collection time (CI 53176648993:
    # goals trace stayed empty because execution lifecycle events
    # were swallowed shard-wide).
    monkeypatch.setattr(E, "publish_event", lambda **kw: None)


def _dec(text, agent_ids=None):
    d = E.GoalDecomposer.__new__(E.GoalDecomposer)
    d.agent_ids = agent_ids
    d.capability_registry = None
    return d.decompose(E.Goal(id="g1", natural_language=text))


def _caps(text, agent_ids=None):
    return [t.capability_id for t in _dec(text, agent_ids)]


def test_quoted_file_content_conjures_no_phantom_tasks():
    caps = _caps(
        "write a file named a.txt containing "
        "'search the web, plan it, remember this, calculate 2+3'")
    assert caps == ["file_write", "file_write"]
    # Bare content is content too, not instruction.
    caps = _caps("write a file named a.txt containing search and plan")
    assert caps == ["file_write", "file_write"]
    # Real instruction outside the quotes still fires.
    caps = _caps(
        "search for cats and write a file named a.txt containing hello")
    assert caps == ["network_bus", "file_write", "file_write"]


def test_negated_intent_and_code_prose_conjure_nothing():
    assert _caps("do not search for anything, just say hello") == [
        "execution_pipeline"]
    assert _caps("never write a file named x.txt containing hi") == [
        "execution_pipeline"]
    assert _caps("不要搜索任何东西") == ["execution_pipeline"]
    assert _caps("explain what python: means in a sentence") == [
        "execution_pipeline"]
    # Positive forms keep working.
    assert _caps("search for cats") == ["network_bus"]
    assert _caps("do not forget to search for cats") == ["network_bus"]
    assert _caps("python: result=sum(range(10))") == ["python_compute"]
    assert _caps("please run python: result=6*7") == ["python_compute"]


def test_agent_pool_judged_before_claiming():
    tasks = _dec("hello", agent_ids="alice")
    assert all(t.agent_claimed is False for t in tasks)
    assert all(t.assigned_agent != "a" for t in tasks)
    tasks = _dec("search cats and plan it",
                 agent_ids=["tenant:alice", "nu11", "【bob】", 123, None])
    assert all(t.agent_claimed is False for t in tasks)
    tasks = _dec("search cats and plan it", agent_ids=["alice", "alice"])
    assert [t.assigned_agent for t in tasks] == ["alice", "alice"]
    tasks = _dec("search cats and plan it", agent_ids=["emp-a0", "emp-a1"])
    assert [(t.assigned_agent, t.agent_claimed) for t in tasks] == [
        ("emp-a0", True), ("emp-a1", True)]


def test_pinned_specs_fail_closed_and_shadow_same_field():
    goal = E.Goal(id="g1", natural_language="x")

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError("evil")

    for specs in (
        [EvilDict(name="A", capability_id="file_write")],
        ["hello"],
        [{"name": "A", "capability_id": "file_write"},
         {"name": "A", "capability_id": "network_bus"}],
        [{"name": "tenant:alice", "capability_id": "file_write"}],
        [{"name": "A", "capability_id": "nu11"}],
        [{"name": "A", "capability_id": "file_write",
          "【name】": "B"}],
    ):
        try:
            E.ExecutionEngine._tasks_from_pinned_specs(goal, specs)
        except ValueError:
            pass
        else:
            raise AssertionError(f"pinned specs rode: {specs!r}")
    # Bare-string dependencies are ONE dependency, never chars.
    tasks = E.ExecutionEngine._tasks_from_pinned_specs(goal, [{
        "name": "A", "capability_id": "file_write",
        "dependencies": "task1"}])
    assert tasks[0].dependencies == ["task1"]
    # Shadow spelling alone is the same field (verifier-c parity).
    tasks = E.ExecutionEngine._tasks_from_pinned_specs(goal, [{
        "name": "A", "【capability_id】": "network_bus"}])
    assert tasks[0].capability_id == "network_bus"


def test_snapshot_inputs_checkpoint_never_ride_labelled():
    t = E.Task(id="t1", goal_id="g1", name="A", description="d",
               capability_id="file_write")
    t.error = "my pin is 1234"
    t.assigned_agent = "tenant:alice"
    plan = E.ExecutionPlan(id="p1", goal_id="g1", tasks=[t])
    snap = E.ExecutionEngine._task_snapshots(plan)[0]
    assert "1234" not in str(snap["error"])
    assert snap["assigned_agent"] is None

    dep = E.Task(id="d1", goal_id="g1", name="Search", description="d",
                 capability_id="network_bus")
    main = E.Task(id="m1", goal_id="g1", name="Plan", description="d",
                  capability_id="execution_pipeline",
                  inputs={"Upstream": "mine"}, dependencies=["d1", "d1"])
    ctx = E.ExecutionContext.__new__(E.ExecutionContext)
    ctx.goal = E.Goal(id="g1", natural_language="x")
    ctx.plan = E.ExecutionPlan(id="p1", goal_id="g1", tasks=[dep, main])
    ctx.task_results = {"d1": E.ActionResult(
        action_id="a1", success=True,
        output={"note": "my pin is 1234", "bank_account": "6222",
                "author": "y"})}
    ctx.completed_tasks = {"d1"}
    ctx.failed_tasks = set()
    ctx.verification_results = {}
    ctx.checkpoints = []
    inputs = E.ExecutionEngine._task_inputs(ctx, main)
    assert list(inputs) == ["upstream"]
    assert len(inputs["upstream"]) == 1
    assert "1234" not in str(inputs)
    assert "bank_account" not in str(inputs)
    assert inputs["upstream"][0]["output"]["author"] == "y"

    eng = E.ExecutionEngine.__new__(E.ExecutionEngine)
    checkpoint = E.ExecutionEngine.create_checkpoint.__wrapped__(eng, ctx)
    assert "1234" not in str(checkpoint)
    assert "bank_account" not in str(checkpoint)
