"""Jitter-check guards 2026-12-27: jitter never breaks the cap.

Residual jitter surfaces after backoff-check: the supervisor restart
jitter pushed the delay to 1.25x backoff_max_s, the coordination lock
jitter slept up to 1.5x _RETRY_MAX_SLEEP, and _JitterWait accepted a
garbage factor/delay (crash or NaN sleep) and could exceed max_delay.
The single authority is src.common.backoff_value.
"""
import math
import random

import pytest


def test_jitter_factor_judged():
    from src.common.backoff_value import jitter_factor
    assert jitter_factor(0.25) == 0.25
    assert jitter_factor(5) == 1.0
    assert jitter_factor(-1) == 0.0
    for garbage in ("x", [], {}, None, True, float("nan"), float("inf")):
        assert jitter_factor(garbage) == 0.1
        assert jitter_factor(garbage, 0.5) == 0.5


def test_positive_jitter_never_exceeds_cap():
    from src.common.backoff_value import positive_jitter_delay
    rng = random.Random(7)
    for _ in range(500):
        d = positive_jitter_delay(30.0, 0.25, cap=30.0, rng=rng)
        assert 0.0 <= d <= 30.0
    for _ in range(500):
        d = positive_jitter_delay(0.05, 0.5, cap=0.05, rng=rng)
        assert 0.0 <= d <= 0.05
    # below the cap the jitter still spreads upward
    vals = {positive_jitter_delay(10.0, 0.25, cap=30.0, rng=rng)
            for _ in range(50)}
    assert max(vals) > 10.0 and min(vals) >= 10.0


def test_jittered_delay_garbage_never_crashes_or_nans():
    from src.common.backoff_value import jittered_delay, positive_jitter_delay
    rng = random.Random(3)
    for garbage in ("x", [], {}, None, True, float("nan"), float("inf"), -5):
        d = jittered_delay(garbage, 0.1, cap=60.0, rng=rng)
        assert math.isfinite(d) and 0.0 <= d <= 60.0
        d = positive_jitter_delay(garbage, 0.25, cap=30.0, rng=rng)
        assert math.isfinite(d) and 0.0 <= d <= 30.0
    for garbage in ("x", [], None, True, float("nan"), float("inf")):
        d = jittered_delay(10.0, garbage, cap=60.0, rng=rng)
        assert math.isfinite(d) and 0.0 <= d <= 60.0
    # symmetric jitter stays within factor band and cap
    for _ in range(500):
        d = jittered_delay(60.0, 0.1, cap=60.0, rng=rng)
        assert 54.0 <= d <= 60.0


def test_coordination_backoff_sleep_capped(monkeypatch):
    pytest.importorskip("portalocker")
    from src.distribution import coordination as c
    slept = []
    monkeypatch.setattr(c.time, "sleep", slept.append)
    for attempt in (0, 1, 5, 100, "x", None, float("nan")):
        c._backoff_sleep(attempt)
    assert slept and all(0.0 <= s <= c._RETRY_MAX_SLEEP for s in slept)


def test_jitter_wait_garbage_and_cap():
    pytest.importorskip("tenacity")
    from src.resilience.retry import _JitterWait
    for factor in ("x", [], float("nan"), float("inf"), -1, 5, True):
        w = _JitterWait(lambda s: 10.0, factor, cap=12.0)
        for _ in range(50):
            d = w(None)
            assert math.isfinite(d) and 0.0 <= d <= 12.0
    for delay in (float("nan"), float("inf"), -5, "x", []):
        w = _JitterWait(lambda s, d=delay: d, 0.1, cap=12.0)
        d = w(None)
        assert math.isfinite(d) and 0.0 <= d <= 12.0
