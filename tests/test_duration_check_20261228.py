"""duration-check 2026-12-28 residual shapes."""
import math
from decimal import Decimal

from src.common.duration_value import (
    bounded_duration, clamped_duration, duration_or_default,
    judged_days)
from src.common.timeout_value import (
    timeout_seconds_or_default, timeout_seconds_or_none)
from src.common.tray_value import duration_or_default as tray_duration


class EvilFloat(float):
    def __float__(self):
        return 42.0


class EvilObj:
    def __float__(self):
        return 42.0


def test_shadow_and_evil_duration_rejected_contract_kept():
    for bad in ("１２３", "١٢٣", "1_000", "+60", "060", "6e1",
                "60\nx", EvilFloat(1), EvilObj(), True, "9" * 100):
        assert bounded_duration(bad) is None, repr(bad)
    assert bounded_duration(" 60 ") == 60.0
    assert bounded_duration(Decimal("1.5")) == 1.5
    assert bounded_duration("-5", low=-10, high=10) == -5.0
    assert math.copysign(1, bounded_duration(-0.0)) == -1  # pinned parity


def test_garbage_window_and_default_judged():
    assert bounded_duration(60, high=math.inf) == 60.0
    assert bounded_duration(1e308, high=math.inf) is None
    assert bounded_duration(60, low=math.nan, high=math.nan) == 60.0
    assert duration_or_default("x", math.inf) == 0.0
    assert duration_or_default("x", math.nan) == 0.0
    assert duration_or_default("x", 1e308) <= 10 * 365 * 86400.0
    assert duration_or_default("x", True) == 0.0
    assert clamped_duration("x", default="６０") == 0.0
    assert duration_or_default("x", 99999, low=10, high=900) == 900.0


def test_timeout_shadow_evil_and_garbage_high():
    assert timeout_seconds_or_none("１２") is None
    assert timeout_seconds_or_none("1_0") is None
    assert timeout_seconds_or_none("+5") is None
    assert timeout_seconds_or_none(EvilFloat(5)) is None
    assert timeout_seconds_or_none(1e308, high=math.inf) is None
    assert timeout_seconds_or_none(" 5 ") == 5.0
    assert timeout_seconds_or_default("x", math.inf) == 10.0


def test_tray_garbage_bounds_and_default():
    assert tray_duration(60, 5.0, low=math.nan, high=math.inf) == 60.0
    assert tray_duration("x", math.inf, low=0, high=60) == 0.0
    assert tray_duration(999, 5.0, low=0, high=60) == 60.0
    assert tray_duration("60", 5.0, low=0, high=60) == 5.0


def test_judged_days():
    assert judged_days(3) == 3
    assert judged_days(-3) == -3
    assert judged_days(3.0) == 3
    for bad in (True, 1.5, "3", math.inf, math.nan, 10 ** 9,
                EvilFloat(3), None):
        assert judged_days(bad) is None, repr(bad)


def test_add_days_judged_no_crash_no_echo():
    from src.ai.tools.builtin import DateTimeTool
    tool = DateTimeTool()
    out = tool._execute("add_days", date_str="2026-01-01", days=3)
    assert out["days_added"] == 3 and out["result"] == "2026-01-04"
    for bad in (True, 1.5, "3", 10 ** 9, math.inf):
        try:
            tool._execute("add_days", date_str="2026-01-01", days=bad)
        except ValueError as exc:
            assert repr(bad) not in str(exc)
        else:
            raise AssertionError(repr(bad))
    try:
        tool._execute("add_days", date_str="9999-12-31", days=3)
    except ValueError:
        pass
    else:
        raise AssertionError("overflow must read ValueError")
