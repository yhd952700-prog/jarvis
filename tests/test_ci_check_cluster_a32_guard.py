"""ci-check-cluster-a32: kwonly bound garbage must read the garbage
form, never crash Decimal InvalidOperation out of the judgement face.

a31 judged positional bounds; the kwonly lo/hi/low/high bounds were
never fed garbage. Decimal('NaN')/sNaN comparisons raise
InvalidOperation (not ValueError), so a config-shaped NaN bound
crashed 9 faces in 5 files.
"""
from decimal import Decimal

import pytest

from src.common.alert_value import alert_number_or_none
from src.common.backoff_value import attempt_or_default
from src.common.interval_value import (
    interval_ms_or_default,
    interval_or_raise,
    interval_seconds_or_default,
)
from src.common.poll_value import judged_poll_ms
from src.common.sandbox_value import (
    bounded_positive_int,
    bounded_positive_number,
    nonneg_int_or_zero,
)

NAN = Decimal("NaN")
SNAN = Decimal("sNaN")
INF = Decimal("Infinity")


@pytest.mark.parametrize("bound", [NAN, SNAN, INF, "x", None, True])
def test_kwonly_bound_garbage_reads_garbage_form(bound):
    assert attempt_or_default(5, lo=bound) == 1
    assert attempt_or_default(5, hi=bound) == 1
    assert alert_number_or_none(5, low=bound) is None
    assert alert_number_or_none(5, high=bound) is None
    assert interval_seconds_or_default(5, 2.0, low=bound) == 2.0
    assert interval_seconds_or_default(5, 2.0, high=bound) == 2.0
    assert interval_ms_or_default(5, 500, low=bound, high=60000) == 500
    assert interval_ms_or_default(5, 500, low=100, high=bound) == 500
    assert judged_poll_ms(5, low=bound) == 500
    assert bounded_positive_int(5, high=bound) is None
    assert bounded_positive_number(5, high=bound) is None
    assert nonneg_int_or_zero(5, high=bound) == 0
    with pytest.raises(ValueError):
        interval_or_raise(5, low=bound)
    with pytest.raises(ValueError):
        interval_or_raise(5, high=bound)


def test_benign_bounds_unchanged():
    assert attempt_or_default(5, lo=0, hi=10) == 5
    assert attempt_or_default(50, lo=0, hi=10) == 10
    assert alert_number_or_none(5, low=0.0, high=10.0) == 5.0
    assert alert_number_or_none(50, low=0.0, high=10.0) is None
    assert interval_or_raise(5, low=0.0, high=10.0) == 5.0
    assert interval_seconds_or_default(5, 2.0, low=0.0, high=10.0) == 5.0
    assert interval_ms_or_default(5, 500, low=100, high=60000) == 100
    assert judged_poll_ms(5000) == 5000
    assert bounded_positive_int(5, high=10) == 5
    assert bounded_positive_number(5, high=10.0) == 5.0
    assert nonneg_int_or_zero(5, high=10) == 5
