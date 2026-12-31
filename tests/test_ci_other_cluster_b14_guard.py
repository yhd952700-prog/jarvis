"""ci-other-cluster-b14: finite judgement copies delegate to policy.

Probe of every finite-named face in src/common with astronomical
ints (10**400) found eleven faces still converting bare float(value)
beside the policy authority: action/lock finite_time_or_none,
api_usage finite_epoch (negative side only -- the positive bound
was one-sided), estimate _finite_nonnegative, fallback/refresh
finite copies, integration finite_wait, quality finite_metric and
score_or_raise (OverflowError instead of its documented ValueError),
rule finite_epoch_or_none and selfmod finite_number all crashed
instead of reading garbage. They now delegate the conversion to
policy finite_number_or_none, keeping each face's own bounds and
defaults. expiry finite_epoch/ttl deliberately propagate
OverflowError (documented legacy contract) and stay untouched.
"""
from __future__ import annotations

import pytest

from src.common import (
    action_value,
    api_usage_value,
    estimate_value,
    fallback_value,
    integration_value,
    lock_value,
    quality_value,
    refresh_value,
    rule_value,
    selfmod_value,
)

_HUGE = 10 ** 400


def test_astronomical_int_reads_garbage_not_crash():
    for value in (_HUGE, -_HUGE):
        assert action_value.finite_time_or_none(value) is None
        assert api_usage_value.finite_epoch(value) is None
        assert estimate_value._finite_nonnegative(value) is None
        assert fallback_value.finite_or_none(value) is None
        assert integration_value.finite_wait(value) == 0.0
        assert lock_value.finite_time_or_none(value) is None
        assert quality_value.finite_metric(value) == 0.0
        assert refresh_value._finite_number(value) is None
        assert rule_value.finite_epoch_or_none(value) is None
        assert selfmod_value.finite_number(value) == 0.0
        with pytest.raises(ValueError):
            quality_value.score_or_raise(value)


def test_benign_and_garbage_shapes_unchanged():
    assert action_value.finite_time_or_none(7) == 7.0
    assert action_value.finite_time_or_none(-7) == -7.0
    assert estimate_value._finite_nonnegative(1.5) == 1.5
    assert estimate_value._finite_nonnegative(-1.5) is None
    assert fallback_value.finite_or_none(7) == 7.0
    assert integration_value.finite_wait(7200) == 3600.0
    assert integration_value.finite_wait(-5) == 0.0
    assert lock_value.finite_time_or_none(7) == 7.0
    assert lock_value.finite_time_or_none(-7) is None
    assert quality_value.finite_metric(2.5) == 2.5
    assert quality_value.score_or_raise(2) == 2.0
    assert refresh_value._finite_number(7) == 7.0
    assert rule_value.finite_epoch_or_none(7) == 7.0
    assert rule_value.finite_epoch_or_none(-7) is None
    assert selfmod_value.finite_number(7) == 7.0
    assert selfmod_value.finite_number(-7) == 0.0
    for garbage in (True, "7", None, float("nan"), float("inf")):
        assert fallback_value.finite_or_none(garbage) is None
        assert refresh_value._finite_number(garbage) is None
        assert quality_value.finite_metric(garbage) == 0.0
