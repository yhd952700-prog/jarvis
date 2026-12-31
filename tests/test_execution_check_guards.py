"""Execution-check guards (2026-12-27).

Registration: docs/EXECUTION-CHECK-20261227.md
Scope: execution-kernel residual faces (ledger gate, attribution,
result text, Goal/Task/Plan/VerificationResult/Context shapes).
Executor-check Action/ActionResult faces are not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_execution_check_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))

import src.kernels.execution as E  # noqa: E402

SECRET = "sk-" + "x" * 24


def test_ledger_gate_only_true_journal_allows_hard_side_effect():
    E.reset_dedupe_advisories()
    for journal in ("false", "true", 1, [], {"x": 1}):
        gate = E.evaluate_ledger_gate("network_bus", journal_available=journal)
        assert gate.allowed is False, journal
    assert E.evaluate_ledger_gate(
        "network_bus", journal_available=True).allowed is True
    gate = E.evaluate_ledger_gate({"api_key": SECRET}, journal_available=False)
    assert SECRET not in gate.error
    assert all(SECRET not in str(a) for a in E.dedupe_advisories())
    E.reset_dedupe_advisories()


def test_settle_and_replay_judge_flags_and_keys():
    class Journal:
        def __init__(self):
            self.calls = []

        def remember_idempotent_result(self, key, output=None):
            self.calls.append(("remember", key, output))

        def release_idempotency(self, key):
            self.calls.append(("release", key))

        def idempotent_result(self, key):
            return {"output": {"result": "hi", "api_key": SECRET}}

    journal = Journal()
    E.settle_idempotency(journal, "k1", ok="false",
                         output={"x": 1}, raw={})
    assert journal.calls == []
    E.settle_idempotency(journal, "k1", ok=True, output={"x": 1},
                         raw={}, timed_out="false")
    assert journal.calls == [("remember", "k1", {"x": 1})]
    journal.calls.clear()
    E.settle_idempotency(journal, {"api_key": SECRET}, ok=True,
                         output={"x": 1}, raw={})
    assert journal.calls == []
    output, unknown = E.replay_from_journal(journal, "k1")
    assert unknown is False and output == {"result": "hi"}
    output, unknown = E.replay_from_journal(journal, {"api_key": SECRET})
    assert output is None and unknown is True


def test_attribution_and_result_text_never_ride_garbage():
    class GoalLike:
        metadata = ["not-a-dict"]

    assert E._event_agent_id(goal=GoalLike()) is None

    class ActionLike:
        avatar_agent_id = None
        agent_claimed = "false"
        assigned_agent = "bob"

    assert E._event_agent_id(action=ActionLike()) is None
    assert E._with_agent({}, {"api_key": SECRET},
                         run_id={"api_key": SECRET}) == {}
    assert SECRET not in E.humanize_executor_error({"api_key": SECRET})
    assert len(E.humanize_executor_error("x" * 100000)) <= 2000

    class Evil:
        def __str__(self):
            raise RuntimeError(SECRET)

    assert SECRET not in E.humanize_executor_error(Evil())
    assert E.task_result_text(Evil()) is None
    text = E.task_result_text({
        "api_key": SECRET,
        "sources": [{"title": {"api_key": SECRET},
                     "url": "https://example.com"}],
    })
    assert text is not None and SECRET not in text


def test_goal_and_task_shapes_fail_closed():
    goal = E.Goal(id={"api_key": SECRET}, natural_language="x" * 100000,
                  scope="banana", metadata={"api_key": SECRET, "keep": 1},
                  correlation_id={"x": 1})
    assert goal.id == "" and len(goal.natural_language) <= 20000
    assert goal.scope == "L0" and goal.metadata == {"keep": 1}
    assert goal.correlation_id == ""
    task = E.Task(
        id="t1", goal_id="g1", name="n", description="d",
        capability_id="cap", dependencies="dep1", inputs="not-a-dict",
        status="bogus", scope="banana", agent_claimed="false",
        assigned_agent={"api_key": SECRET}, error={"api_key": SECRET},
        error_code={"x": SECRET}, retryable="false")
    assert task.dependencies == ["dep1"] and task.inputs == {}
    assert task.status is E.TaskStatus.PENDING and task.scope == "L0"
    assert task.agent_claimed is False and task.assigned_agent is None
    assert task.error is None and task.error_code is None
    assert task.retryable is None
    exact = E.Task(id="t2", goal_id="g1", name="n", description="d",
                   capability_id="cap", status="completed")
    assert exact.status is E.TaskStatus.COMPLETED


def test_plan_and_verification_shapes_fail_closed():
    task = E.Task(id="t2", goal_id="g1", name="n", description="d",
                  capability_id="cap", dependencies=["dep1"])
    plan = E.ExecutionPlan(id="p1", goal_id="g1", tasks=[task, "junk"],
                           status="bogus")
    assert plan.tasks == [task] and plan.status is E.PlanStatus.DRAFT
    assert plan.get_ready_tasks("dep1x") == []
    assert plan.get_ready_tasks("dep1") == [task]

    class EvilEq:
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 1

    assert plan.get_task(EvilEq()) is None
    verdict = E.VerificationResult(
        task_id={"api_key": SECRET}, result="bogus", score=float("nan"),
        details={"api_key": SECRET, "keep": 2}, feedback="x" * 100000,
        replan_required="false", escalation_required="false")
    assert verdict.task_id == ""
    assert verdict.result is E.VerifyResult.UNVERIFIED
    assert verdict.score == 0.0 and verdict.details == {"keep": 2}
    assert len(verdict.feedback) <= 2000
    assert verdict.replan_required is False
    assert verdict.escalation_required is False
    assert E.VerificationResult(
        task_id="t", result=E.VerifyResult.SUCCESS, score=999).score == 1.0


def test_execution_context_shapes_fail_closed():
    goal = E.Goal(id="g1", natural_language="do it")
    plan = E.ExecutionPlan(id="p1", goal_id="g1", tasks=[])
    ctx = E.ExecutionContext(
        goal=goal, plan=plan, context_kernel=None,
        completed_tasks="task1", failed_tasks=[{"api_key": SECRET}],
        task_results={"a": "junk"}, checkpoints=[{"api_key": SECRET}],
        execution_id={"api_key": SECRET}, deadline_monotonic=float("inf"),
        attempts_used="x", max_total_attempts=-5,
        explicit_retry_names="retry-me")
    assert ctx.completed_tasks == {"task1"} and ctx.failed_tasks == set()
    assert ctx.task_results == {} and ctx.checkpoints == [{}]
    assert ctx.execution_id is None and ctx.deadline_monotonic is None
    assert ctx.attempts_used == 0 and ctx.max_total_attempts == 16
    assert ctx.explicit_retry_names == {"retry-me"}
