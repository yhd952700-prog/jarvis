"""DeepEval audit guard: metric direction/threshold/explanation gate."""
from src.common.eval_value import (
    judged_metric_verdict,
    metric_case_may_pass,
)


def test_higher_is_better_direction():
    assert judged_metric_verdict(
        0.9, 0.7, "higher_is_better", "claims grounded") == "pass"
    assert metric_case_may_pass(
        0.9, 0.7, "higher_is_better", "claims grounded") is True
    # boundary is inclusive, below threshold fails
    assert judged_metric_verdict(
        0.7, 0.7, "higher_is_better", "at threshold") == "pass"
    assert judged_metric_verdict(
        0.69, 0.7, "higher_is_better", "missed claims") == "fail"
    assert metric_case_may_pass(
        0.69, 0.7, "higher_is_better", "missed claims") is False


def test_lower_is_better_never_reads_backwards():
    # hallucination-style metric: low score is good, high is bad;
    # reading it higher-is-better would pass the worst output
    assert judged_metric_verdict(
        0.1, 0.3, "lower_is_better", "one minor slip") == "pass"
    assert judged_metric_verdict(
        0.3, 0.3, "lower_is_better", "at threshold") == "pass"
    assert judged_metric_verdict(
        0.9, 0.3, "lower_is_better", "invented facts") == "fail"
    assert metric_case_may_pass(
        0.9, 0.3, "lower_is_better", "invented facts") is False


def test_score_without_explanation_never_passes_gate():
    for explanation in [None, "", "   ", 42, ["grounded"], "x" * 3000]:
        assert judged_metric_verdict(
            0.99, 0.7, "higher_is_better",
            explanation) == "refuse_no_explanation"
        assert metric_case_may_pass(
            0.99, 0.7, "higher_is_better", explanation) is False


def test_garbage_refuses_never_passes():
    for args in [
        (None, 0.7, "higher_is_better", "ok"),
        (True, 0.7, "higher_is_better", "ok"),
        ("0.9", 0.7, "higher_is_better", "ok"),
        (float("nan"), 0.7, "higher_is_better", "ok"),
        (float("inf"), 0.7, "higher_is_better", "ok"),
        (1.5, 0.7, "higher_is_better", "ok"),
        (-0.1, 0.7, "higher_is_better", "ok"),
        (0.9, None, "higher_is_better", "ok"),
        (0.9, True, "higher_is_better", "ok"),
        (0.9, "0.7", "higher_is_better", "ok"),
        (0.9, 1.5, "higher_is_better", "ok"),
        (0.9, 0.7, None, "ok"),
        (0.9, 0.7, "higher", "ok"),
        (0.9, 0.7, "Higher_Is_Better", "ok"),
        (0.9, 0.7, "higher_is_better ", "ok"),
        (0.9, 0.7, "lower-is-better", "ok"),
    ]:
        assert judged_metric_verdict(*args) is None
        assert metric_case_may_pass(*args) is False
