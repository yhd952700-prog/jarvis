"""ci-check-cluster-a36: garbage bounds judged before compare.

a31-a35 judged NaN/kwonly/central/standalone bounds; the
remaining bound-named faces (log cap, score cap, semaphore
now/window, skill minimum, table bound, throttle now/window,
cron lo/hi) still compared the bound first, so a str/None/
complex/bytes/list/dict/bool/Decimal-NaN/inf bound crashed
the judgement face with TypeError/InvalidOperation instead of
reading each face's existing garbage form. Bounds are now
judged exact-int / finite-real before any comparison.
"""
from decimal import Decimal

from src.common import (cron_value, log_value, score_value,
                        semaphore_value, skill_value, table_value,
                        throttle_value)

GARBAGE = ["x", None, complex(1, 2), b"x", [1], {"a": 1}, True,
           Decimal("NaN"), float("inf"), float("nan")]


def test_garbage_bounds_read_garbage_form():
    for g in GARBAGE:
        assert log_value.capped_redact("hi", str.upper, cap=g) == "HI"
        assert score_value._known_values_or_none(["a"], g) is None
        assert semaphore_value.attempt_events_judged(
            [1.0], now=g) == []
        assert semaphore_value.attempt_events_judged(
            [1.0], now=10.0, window=g) == [] \
            if g is not None else True
        assert skill_value._int_list({"k": [1]}, "k", minimum=g) \
            is None
        assert table_value._index(0, g) is False
        assert throttle_value.judged_failure_stamps(
            [1.0], now=g, window=10.0) == []
        assert throttle_value.judged_failure_stamps(
            [1.0], now=10.0, window=g) == []
        assert cron_value._field_value("5", g, 59, {}) is None
        assert cron_value._field_value("5", 0, g, {}) is None
        assert cron_value._field_values("*", g, 59, {}) is None
        assert cron_value._field_values("*", 0, g, {}) is None


def test_benign_bounds_unchanged():
    assert log_value.capped_redact("hello", str.upper, cap=3) \
        == "HEL…<truncated>"
    assert log_value.capped_redact("hi", str.upper, cap=10) == "HI"
    assert score_value._known_values_or_none(["a"], 5) == {"a"}
    assert semaphore_value.attempt_events_judged(
        [1.0, 9.0], now=10.0, window=5.0) == [9.0]
    assert skill_value._int_list({"k": [1, 2]}, "k", minimum=0) \
        == [1, 2]
    assert table_value._index(0, 3) is True
    assert table_value._index(3, 3) is False
    assert throttle_value.judged_failure_stamps(
        [1.0, 9.0], now=10.0, window=5.0) == [9.0]
    assert cron_value._field_value("5", 0, 59, {}) == 5
    assert cron_value._field_values("5", 0, 59, {}) == {5}
