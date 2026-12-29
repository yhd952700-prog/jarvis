"""Opik audit guard: deterministic online-evaluation sampling."""
from src.common.eval_value import (
    judged_online_sample,
    online_sample_may_score,
)


def test_same_trace_same_decision_forever():
    for i in range(50):
        trace = f"trace-{i}"
        first = judged_online_sample(trace, "rule-a", 0.5)
        assert first in (True, False)
        for _ in range(3):
            assert judged_online_sample(trace, "rule-a", 0.5) is first
    # A different rule is a different bucket decision space.
    decisions = {judged_online_sample("trace-1", f"rule-{i}", 0.5)
                 for i in range(20)}
    assert decisions == {True, False}


def test_rate_edges_and_monotonicity():
    for i in range(20):
        trace = f"trace-{i}"
        assert judged_online_sample(trace, "r", 0) is False
        assert judged_online_sample(trace, "r", 1) is True
        low = judged_online_sample(trace, "r", 0.2)
        high = judged_online_sample(trace, "r", 0.8)
        assert not (low and not high)  # raising rate never un-samples


def test_may_score_only_on_sampled():
    assert online_sample_may_score("t", "r", 1) is True
    assert online_sample_may_score("t", "r", 0) is False
    assert online_sample_may_score(None, "r", 1) is False


def test_garbage_refuses_never_samples():
    for args in [
        (None, "r", 0.5), ("", "r", 0.5), (" t ", "r", 0.5),
        ("t", None, 0.5), ("t", "", 0.5), (123, "r", 0.5),
        ("t", "r", None), ("t", "r", "0.5"), ("t", "r", True),
        ("t", "r", -0.1), ("t", "r", 1.1),
        ("t", "r", float("nan")), ("t", "r", float("inf")),
        ("x" * 300, "r", 0.5), ("t", "r\n", 0.5),
    ]:
        assert judged_online_sample(*args) is None
        assert online_sample_may_score(*args) is False
