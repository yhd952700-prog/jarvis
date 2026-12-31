"""Agent residual guard (agent-check-b 20261228).

Shadow second identities, secret text riding, garbage-prefix
hiding, and runtime shapes that crashed or read "false" as on.
"""
from unittest.mock import MagicMock, patch

import src.ai.agent_runtime as R
from src.common import agent_value as A

SECRET = "sk-live123456789"


def _runtime(**kw):
    with patch.object(R, "ExecutionEngine", MagicMock()), \
            patch.object(R, "get_evaluator", lambda: MagicMock()), \
            patch.object(R, "get_memory_kernel", lambda: MagicMock()):
        return R.AgentRuntime(**kw)


def test_identity_shadow_secret_edge():
    assert A.agent_id_or_none(" ａｌｉｃｅ ") == "alice"
    assert A.agent_id_or_none("human:alice") == "alice"
    assert A.agent_id_or_none(".alice") is None
    assert A.agent_id_or_none("(alice)") is None
    assert A.agent_id_or_none(SECRET) is None
    assert A.employee_name_or_none("llama3:8b") == "llama3:8b"
    assert A.space_id_or_none("") == ""
    assert A.space_id_or_none(None) == ""
    assert A.space_id_or_none(" Ｓ１ ") == "S1"
    assert A.space_id_or_none(".s1") is None
    assert A.space_id_or_none(SECRET) is None
    assert A.space_id_or_none({"secret": "x"}) is None


def test_entries_registry_garbage_prefix_and_shadow():
    assert A.entries_or_empty(["shell", "ｓｈｅｌｌ", "SHELL"]) == ["shell"]
    assert A.entries_or_empty([SECRET, "shell"]) == ["shell"]
    assert A.entries_or_empty([{"x": 1}] * 300 + ["shell"]) == ["shell"]
    assert A.entries_or_empty("shell") == ["shell"]
    reg = A.registry_or_empty({"alice": 1, "ａｌｉｃｅ": 2, "ALICE": 3})
    assert list(reg.values()) == [1]
    big = {f"k{i}": i for i in range(10001)}
    big["alice"] = 1
    assert A.registry_or_empty(big).get("alice") == 1 or \
        len(A.registry_or_empty(big)) == 10000
    assert A.risk_or_none(" ｈｉｇｈ ") == "HIGH"


def test_text_secret_never_rides():
    assert A.bounded_text(SECRET) == ""
    assert A.bounded_text("a\u202eb") == ""
    assert A.bounded_text("normal text") == "normal text"
    assert A.prompts_clean({SECRET: "v", "k": SECRET, "ok": "hi"}) == {"ok": "hi"}
    assert A.last_activity_clean(
        {"description": SECRET, "outcome": "completed", "at": 1}
    ) == {"outcome": "completed", "at": 1.0}
    assert A.clean_record({"note": "s.k-live123456789"}) is None
    row = A.result_row_clean({"status": "ＣＯＭＰＬＥＴＥＤ"}, "alice", SECRET)
    assert row["status"] == "completed" and SECRET not in repr(row)


def test_runtime_init_shapes():
    rt = _runtime(space_id=" Ｓ１ ", scope=" ｌ７ ",
                  enable_model_planning="false", max_replans="2",
                  model_generator=lambda p: "x")
    # Shadow scope never widens: it reads the L1 default.
    assert rt.space_id == "S1" and rt.scope == "L1"
    assert _runtime(scope="L7").scope == "L7"
    assert rt.enable_model_planning is False
    assert rt.max_replans == 2
    assert _runtime(max_replans=-5).max_replans == 0
    assert _runtime(max_replans=10 ** 9).max_replans <= 10
    assert _runtime(scope=["L7"]).scope == "L1"
    try:
        _runtime(space_id={"secret": "x"})
        raise AssertionError("container space accepted")
    except ValueError:
        pass


def test_runtime_replan_learning_needs_shapes():
    rt = _runtime()
    rt._goal_texts = {}
    rt.run_goal = lambda *a, **k: MagicMock(replan_count=0)
    prior = MagicMock()
    prior.replan_count = "0"
    prior.goal_id = "g1"
    prior.correlation_id = "c1"
    prior.context = None
    assert rt.replan(prior, goal_text="hi") is prior
    prior.replan_count = 0
    assert rt.replan(prior, max_replans="0", goal_text="hi") is prior
    assert rt.replan(None).state == R.AgentRunState.FAILED
    assert rt._replan_for_evaluator(["x"]).state == R.AgentRunState.FAILED
    goal = MagicMock()
    goal.natural_language = "write report.txt"
    entry = MagicMock()
    entry.tags = {"learning"}
    entry.tier = R.MemoryTier.MID_TERM
    entry.value = {"directive": ["never write files"]}
    rt.memory = MagicMock()
    rt.memory.scope_filter = lambda *a, **k: [entry]
    assert rt._check_learning_blockers(goal, "L1") is None
    entry.value = {"directive": "NEVER write files"}
    entry.tags = "notlearningx"
    assert rt._check_learning_blockers(goal, "L1") is None
    entry.tags = {"learning"}
    entry.value = {"directive": f"NEVER write files {SECRET}"}
    blocked = rt._check_learning_blockers(goal, "L1")
    assert blocked and SECRET not in blocked
    ctx = MagicMock()
    v = MagicMock()
    v.replan_required = "false"
    ctx.verification_results = {"t": v}
    ctx.failed_tasks = {"t"}
    ev = MagicMock()
    ev.replan_triggered = "false"
    assert rt._needs_replan(ctx, ev) is False
    ctx.verification_results = ["garbage"]
    assert rt._needs_replan(ctx, ev) is False


def test_trace_observer_record_shapes():
    tr = R.ExecutionTrace(correlation_id={"secret": "x"})
    tr.entries = [R.TraceEntry(task_id=["x"], event_type=["task_failed"],
                               ts=None, error=SECRET)]
    summary = tr.summary()
    assert SECRET not in repr(summary)
    tr.entries = "garbage"
    assert tr.summary()["event_count"] == 0
    obs = R.AgentObserver("corr1")
    ev = MagicMock()
    ev.data = ["secret"]
    ev.type = "task_failed"
    ev.timestamp = None
    ev.correlation_id = "corr1"
    obs._on_event(ev)
    ev2 = MagicMock()
    ev2.data = {"task_id": {"secret": "x"}, "error": SECRET}
    ev2.type = "task_failed"
    ev2.timestamp = None
    ev2.correlation_id = "corr1"
    obs._on_event(ev2)
    assert SECRET not in repr(obs.trace.summary())
    assert all(isinstance(e.task_id, (str, type(None)))
               for e in obs.trace.entries)
    task = MagicMock()
    task.assigned_employee = {"secret": "x"}
    task.assigned_agent = None
    assert R._record_employee(task, None, None) is None
    assert R._record_employee(task, lambda a: SECRET, "alice") is None
    assert R._record_employee(task, lambda a: a, {"secret": "x"}) is None
    task.assigned_employee = "ａｌｉｃｅ"
    assert R._record_employee(task, None, None) == "alice"


def test_run_goal_garbage_never_crashes_or_executes():
    rt = _runtime()
    rt._goal_texts = {}
    rt._stop_events = {}
    rt._preflight_capability_notices = lambda t: []
    rt.engine.execute_goal = MagicMock(side_effect=AssertionError("ran"))
    result = rt._run_goal_bound("hi", goal_id=["x"], correlation_id={"s": 1})
    assert result.state == R.AgentRunState.FAILED
    assert isinstance(result.goal_id, str) and result.goal_id
    result = rt._run_goal_bound({"secret": SECRET})
    assert result.state == R.AgentRunState.FAILED
    assert SECRET not in repr(rt._goal_texts)
    result = rt._run_goal_bound("   ")
    assert result.state == R.AgentRunState.FAILED
