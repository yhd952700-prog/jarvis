"""Feedback-check guard: evaluation feedback loop fail-closed."""
import pytest

from src.kernels.evaluation import (
    Evaluator, EvaluationOutcome, FeedbackEntry, FeedbackType,
    ReplanRequest)

SECRET = {"api_key": "SECRET-FB-1"}


def _ev():
    ev = Evaluator()
    ev.evaluate({"id": "g1", "expected_outputs": {"a": 1, "b": 2}},
                {"a": 1, "b": 0})
    return ev


def test_evaluate_input_shapes_judged():
    ev = Evaluator()
    for intended, actual in (("x", {}), ({}, "x"), (None, {}),
                             ({}, None), (["g"], {})):
        with pytest.raises(ValueError) as exc:
            ev.evaluate(intended, actual)
        assert "SECRET" not in str(exc.value)
    # a dict goal carrying a secret key: key ignored, never rides
    result = ev.evaluate(dict(SECRET), {})
    assert "SECRET" not in result.goal_id
    assert "SECRET" not in result.feedback
    result = ev.evaluate(
        {"id": SECRET, "expected_outputs": {"a": 1}}, {"a": 1},
        task_id=SECRET, correlation_id=["SECRET-FB-1"])
    assert isinstance(result.goal_id, str) and result.goal_id
    assert "SECRET" not in result.goal_id
    assert result.task_id is None
    assert "SECRET" not in result.correlation_id
    with pytest.raises(ValueError):
        ev.evaluate({"id": "g", "expected_outputs": "ab"}, {"a": 1})
    with pytest.raises(ValueError):
        ev.evaluate({"id": "g", "expected_outputs": {7: 1}}, {})


def test_feedback_message_never_embeds_values():
    ev = Evaluator()
    ev.evaluate({"id": "g", "expected_outputs": {"a": SECRET}},
                {"a": {"token": "SECRET-FB-2"}})
    messages = [f.message for f in ev.get_feedback_history()]
    assert messages
    assert all("SECRET" not in m for m in messages)


def test_compare_exact_types_no_hooks():
    class EvilEq:
        def __eq__(self, other):
            raise RuntimeError("SECRET-FB-3")

    class EvilStr(str):
        def lower(self):
            raise RuntimeError("SECRET-FB-4")

    ev = Evaluator()
    # bool is not a numeric 1
    r = ev.evaluate({"id": "g", "expected_outputs": {"a": 1}},
                    {"a": True})
    assert r.overall_score == 0.0
    # evil hooks never run, criterion simply fails
    r = ev.evaluate({"id": "g", "expected_outputs": {"a": EvilEq()}},
                    {"a": 1})
    assert r.overall_score == 0.0
    r = ev.evaluate({"id": "g", "expected_outputs": {"a": EvilStr("x y")}},
                    {"a": "x"})
    assert r.overall_score == 0.0
    # NaN/inf never produce a NaN score
    for bad in (float("nan"), float("inf")):
        r = ev.evaluate({"id": "g", "expected_outputs": {"a": bad}},
                        {"a": 1.0})
        assert r.overall_score == 0.0
    # tampered criteria refuse neutrally instead of crashing
    ev.criteria.success_threshold = "false"
    with pytest.raises(ValueError):
        ev.evaluate({"id": "g", "expected_outputs": {"a": 1}}, {"a": 1})


def test_history_filters_limit_and_copies():
    ev = _ev()
    assert ev.get_feedback_history(limit=0) == []
    assert ev.get_feedback_history(limit=-1) == []
    assert ev.get_feedback_history(limit="2") == []
    assert ev.get_feedback_history(limit=True) == []
    assert len(ev.get_feedback_history(unapplied_only="false")) == 2
    assert ev.get_feedback_history(goal_id=SECRET) == []
    assert ev.get_feedback_history(feedback_type="bogus") == []
    assert len(ev.get_feedback_history(
        feedback_type=FeedbackType.WARNING)) == 1
    # copies: mutating a returned entry cannot poison the store
    ev.get_feedback_history()[0].applied = True
    assert len(ev.get_feedback_history(unapplied_only=True)) == 2
    # tampered rows skipped, never crash or ride along
    ev._feedback_history.append(SECRET)
    ev._feedback_history.append(FeedbackEntry(message="ok"))
    ev._feedback_history[-1].applied = "false"
    rows = ev.get_feedback_history()
    assert all(isinstance(r, FeedbackEntry) for r in rows)
    assert ev.stats()["total_feedback"] == 2


def test_apply_feedback_judged():
    ev = _ev()
    fb = ev.get_feedback_history()[0]
    assert ev.apply_feedback(SECRET) is False
    assert ev.apply_feedback(None) is False
    ev._feedback_history.append(SECRET)  # tampered row: no crash
    assert ev.apply_feedback(fb.id) is True
    applied_at = [f for f in ev.get_feedback_history()
                  if f.id == fb.id][0].applied_at
    assert applied_at is not None
    # second apply is an honest no-op, timestamp untouched
    assert ev.apply_feedback(fb.id) is False
    assert [f for f in ev.get_feedback_history()
            if f.id == fb.id][0].applied_at == applied_at
    assert ev.apply_feedback("nope") is False


def test_entry_construction_judged_and_history_capped():
    for kw in ({"message": SECRET}, {"applied": "false"},
               {"priority": "high"}, {"priority": True},
               {"suggested_actions": "do it"},
               {"suggested_actions": [SECRET]},
               {"feedback_type": "bogus"}, {"goal_id": SECRET},
               {"message": "x" * 5000}):
        with pytest.raises(ValueError) as exc:
            FeedbackEntry(**kw)
        assert "SECRET" not in str(exc.value)
    ok = FeedbackEntry(message="fine", feedback_type="warning",
                       priority=3, suggested_actions=["act"])
    assert ok.feedback_type is FeedbackType.WARNING
    with pytest.raises(ValueError):
        ReplanRequest(reason=SECRET)
    with pytest.raises(ValueError):
        ReplanRequest(status="executed-ish")
    ev = Evaluator()
    for _ in range(400):
        ev.evaluate({"id": "g", "expected_outputs":
                     {"a": 1, "b": 2, "c": 3}},
                    {"a": 0, "b": 0, "c": 0})
    assert len(ev._feedback_history) <= 1000
    assert len(ev._replan_requests) <= 1000
    # bare-string failed list still downgrades (one failed task),
    # garbage container does not fabricate a downgrade
    r = Evaluator().evaluate({"id": "g"}, {"failed": "task1"})
    assert r.outcome is EvaluationOutcome.FAILED
    r = Evaluator().evaluate({"id": "g"}, {"failed": SECRET})
    assert r.outcome is EvaluationOutcome.SUCCESS
