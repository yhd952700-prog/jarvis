"""b18: astronomical int must not crash finite-number judgement.

math.isfinite(10**400) and float(10**400) raise OverflowError;
callback timeout, gauge/counter delta, CRM config timeout and
RBAC attribute comparison still converted bare.  Huge int now
reads garbage/default/ValueError like inf, benign values kept.
"""
import pytest

from src.common.callback_value import callback_timeout_or_default
from src.common.counter_value import increment
from src.common.crm_value import crm_config_timeout
from src.common.gauge_value import delta, finite_number, stepped
from src.common.rbac_value import attr_value_or_none, condition_holds

HUGE = 10 ** 400


def test_huge_int_reads_garbage_not_crash():
    assert callback_timeout_or_default(HUGE) == 10.0
    assert callback_timeout_or_default(-HUGE) == 10.0
    assert callback_timeout_or_default("x", default=HUGE) == 10.0
    assert callback_timeout_or_default(5, cap=HUGE) == 5.0
    assert crm_config_timeout(HUGE) == 30.0
    assert crm_config_timeout(-HUGE) == 30.0
    assert attr_value_or_none(HUGE) is None
    assert attr_value_or_none(-HUGE) is None
    assert condition_holds(HUGE, "eq", HUGE) is False
    assert condition_holds(HUGE, "gt", 1) is False
    for call in (lambda: increment(HUGE), lambda: increment(-HUGE),
                 lambda: finite_number(HUGE, "x"),
                 lambda: delta(HUGE, "x"),
                 lambda: stepped(1.0, HUGE, 1, "x"),
                 lambda: stepped(HUGE, 1.0, 1, "x")):
        with pytest.raises(ValueError):
            call()


def test_benign_values_unchanged():
    assert callback_timeout_or_default(5) == 5.0
    assert callback_timeout_or_default(50) == 10.0
    assert callback_timeout_or_default(5, default=3, cap=2) == 2.0
    assert callback_timeout_or_default(True) == 10.0
    assert increment(2) == 2.0
    assert stepped(1.5, 2.0, 1, "x") == 3.5
    assert crm_config_timeout(5) == 5.0
    assert crm_config_timeout(0) == 0.2
    assert crm_config_timeout(9999) == 600.0
    assert attr_value_or_none(7) == 7
    assert attr_value_or_none(2.5) == 2.5
    assert condition_holds(3, "gt", 1) is True
    assert condition_holds(3, "eq", 3.0) is True
