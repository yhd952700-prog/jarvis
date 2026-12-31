"""Promptfoo audit guard: assertion-set judgement sole authority."""
from src.common.eval_value import (
    assertion_set_may_pass,
    judged_assertion_set,
)

DET = {"assertions": [
    {"type": "contains", "weight": 2},
    {"type": "is-json", "weight": 1},
    {"type": "cost", "weight": 1},
], "threshold": 0.75}
MODEL = {"assertions": [
    {"type": "contains", "weight": 1},
    {"type": "llm-rubric", "weight": 3},
], "threshold": 0.5, "grader_model": "chosen-grader"}


def test_deterministic_set_needs_no_grader():
    judged = judged_assertion_set(DET)
    assert judged["threshold"] == 0.75
    assert judged["grader_model"] is None
    assert judged["model_graded"] is False
    assert assertion_set_may_pass(DET, [True, True, False]) is True
    assert assertion_set_may_pass(DET, [True, False, False]) is False


def test_model_graded_needs_explicit_grader():
    judged = judged_assertion_set(MODEL)
    assert judged["model_graded"] is True
    assert assertion_set_may_pass(MODEL, [False, True]) is True
    no_grader = {k: v for k, v in MODEL.items()
                 if k != "grader_model"}
    assert judged_assertion_set(no_grader) is None
    assert assertion_set_may_pass(no_grader, [True, True]) is False
    # A grader on a deterministic-only set is silent spend: refuse.
    assert judged_assertion_set({**DET, "grader_model": "x"}) is None


def test_outcomes_exact_and_aligned():
    for outcomes in ([True, True], [True, True, True, True],
                     [True, 1, True], [True, "true", True],
                     [True, None, True], "ttt", None):
        assert assertion_set_may_pass(DET, outcomes) is False


def test_garbage_spec_refuses_never_passes():
    bad = [
        None, [], {}, {**DET, "threshold": 0},
        {**DET, "threshold": 1.5}, {**DET, "threshold": True},
        {**DET, "threshold": float("nan")},
        {**DET, "assertions": []},
        {**DET, "assertions": [{"type": "vibes", "weight": 1}]},
        {**DET, "assertions": [{"type": "contains", "weight": 0}]},
        {**DET, "assertions": [{"type": "contains", "weight": True}]},
        {**DET, "assertions": [{"type": "contains"}]},
        {**DET, "assertions": [
            {"type": "contains", "weight": 1, "extra": 1}]},
        {**DET, "surprise": 1},
        {**MODEL, "grader_model": ""},
        {**MODEL, "grader_model": 123},
        {"assertions": [{"type": "contains", "weight": 1}] * 65,
         "threshold": 0.5},
    ]
    for spec in bad:
        assert judged_assertion_set(spec) is None
        assert assertion_set_may_pass(spec, [True] * 65) is False
