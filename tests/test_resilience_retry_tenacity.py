"""Tenacity-backed retry contract (global expansion batch 4 shard C).

``src/resilience/retry.py`` delegates the loop/stop/wait to tenacity, the
sole retry authority in ``src/``; these tests pin the preserved JARVIS
contract that the hand-written implementation had.
"""

import pytest

from src.resilience.retry import (
    BackoffStrategy,
    MaxRetriesExceededError,
    Retry,
    with_retry,
)


def test_non_retryable_exception_fails_immediately():
    retry = Retry(
        max_retries=3, base_delay=0.001, retry_on_exceptions=(ValueError,)
    )
    calls = [0]

    def wrong_type():
        calls[0] += 1
        raise TypeError("not retryable")

    with pytest.raises(MaxRetriesExceededError) as exc_info:
        retry.call(wrong_type)
    assert calls[0] == 1
    assert exc_info.value.attempts == 0
    assert isinstance(exc_info.value.last_exception, TypeError)
    assert retry.stats.total_failures == 1
    assert retry.stats.total_retries == 0


def test_retry_condition_false_stops_retrying():
    retry = Retry(
        max_retries=5,
        base_delay=0.001,
        retry_condition=lambda exc: "transient" in str(exc),
    )
    calls = [0]

    def permanent():
        calls[0] += 1
        raise ValueError("permanent")

    with pytest.raises(MaxRetriesExceededError) as exc_info:
        retry.call(permanent)
    assert calls[0] == 1
    assert exc_info.value.attempts == 0


def test_retry_condition_raising_means_no_retry():
    def bad_condition(exc):
        raise RuntimeError("condition broke")

    retry = Retry(max_retries=3, base_delay=0.001, retry_condition=bad_condition)
    calls = [0]

    def fails():
        calls[0] += 1
        raise ValueError("x")

    with pytest.raises(MaxRetriesExceededError):
        retry.call(fails)
    assert calls[0] == 1


@pytest.mark.parametrize(
    "strategy,expected",
    [
        (BackoffStrategy.CONSTANT, [2.0, 2.0, 2.0, 2.0]),
        (BackoffStrategy.EXPONENTIAL, [2.0, 4.0, 8.0, 16.0]),
        (BackoffStrategy.LINEAR, [2.0, 4.0, 6.0, 8.0]),
        (BackoffStrategy.FIBONACCI, [2.0, 4.0, 6.0, 10.0]),
    ],
)
def test_strategy_delays_match_handwritten_contract(strategy, expected):
    retry = Retry(
        max_retries=4, base_delay=2.0, max_delay=60.0, backoff_strategy=strategy
    )
    assert [retry._calculate_delay(i) for i in range(4)] == expected


def test_delay_capped_at_max_delay_for_every_strategy():
    for strategy in BackoffStrategy:
        retry = Retry(
            max_retries=4,
            base_delay=10.0,
            max_delay=3.0,
            backoff_strategy=strategy,
        )
        assert [retry._calculate_delay(i) for i in range(4)] == [3.0] * 4


def test_exhaustion_stats_and_attempts():
    retry = Retry(max_retries=2, base_delay=0.001)

    def always_fails():
        raise ValueError("persistent")

    with pytest.raises(MaxRetriesExceededError) as exc_info:
        retry.call(always_fails)
    assert exc_info.value.attempts == 2
    assert "after 2 retries" in str(exc_info.value)
    stats = retry.stats
    assert (stats.total_calls, stats.total_failures) == (1, 1)
    assert (stats.total_retries, stats.last_retry_count) == (2, 2)


def test_with_retry_decorator_factory():
    calls = [0]

    @with_retry(max_retries=2, base_delay=0.001)
    def flaky(x):
        calls[0] += 1
        if calls[0] < 2:
            raise ValueError("transient")
        return x + 1

    assert flaky(41) == 42
    assert calls[0] == 2
