"""deadline-check-c guards: evil hooks, -0.0, garbage bounds, shadow row."""
import math
from src.common.deadline_value import (
    computed_deadline_or_none, epoch_deadline_or_none, epoch_us_or_none,
    monotonic_deadline, upcoming_deadline_row, wait_seconds_or_default)
from src.common.timestamp_value import judged_epoch, judged_finite_number

RAN = []

class EvilFloat(float):
    def __float__(self):
        RAN.append("float"); return 5.0

class EvilInt(int):
    def __float__(self):
        RAN.append("intfloat"); return 5.0
    def __le__(self, other):
        RAN.append("le"); return True
    def __ge__(self, other):
        RAN.append("ge"); return True

class EvilStr(str):
    def strip(self, *a):
        RAN.append("strip"); return "1700000000"

def test_evil_numeric_hooks_never_run():
    RAN.clear()
    assert judged_finite_number(EvilFloat(999)) is None
    assert judged_finite_number(EvilInt(999)) is None
    assert wait_seconds_or_default(EvilFloat(999), 10) == 10.0
    assert epoch_deadline_or_none(EvilFloat(1700000000)) is None
    assert computed_deadline_or_none(EvilInt(3)) is None
    assert epoch_us_or_none(EvilInt(1700000000000000)) is None
    assert RAN == []

def test_negative_zero_normalised():
    assert math.copysign(1, wait_seconds_or_default(-0.0, 10)) == 1
    # deadline-check-d: -0.0 is not a real epoch deadline.
    assert computed_deadline_or_none(-0.0) is None
    assert math.copysign(1, judged_finite_number(-0.0)) == 1

def test_garbage_bounds_never_crash():
    assert wait_seconds_or_default(5, 10, low="x", high=None) == 5.0
    assert wait_seconds_or_default(5, 10, low=100, high=1) == 5.0
    assert wait_seconds_or_default(5, 10, low=float("nan"), high=float("inf")) == 5.0
    RAN.clear()
    assert wait_seconds_or_default(5, 10, low=EvilFloat(0), high=EvilFloat(9)) == 5.0
    assert RAN == []

def test_epoch_str_and_bounds_judged():
    RAN.clear()
    assert judged_epoch(EvilStr("x"), allow_str=True) is None
    assert RAN == []
    assert judged_epoch("１７００００００００", allow_str=True) == 1700000000.0
    assert judged_epoch(1700000000, minimum="x") is None
    assert judged_epoch(1700000000, maximum=EvilFloat(9)) is None
    assert RAN == []

class Gap:
    pass

def test_row_shadow_status_and_evil_target():
    g = Gap()
    g.status = "ｏｐｅｎ"; g.target_date = 1700000000
    g.gap_id = "g1"; g.description = "d"; g.severity = "ｈｉｇｈ"
    row = upcoming_deadline_row(g)
    assert row is not None and row["severity"] == "high"
    RAN.clear()
    g.target_date = EvilFloat(1700000000)
    assert upcoming_deadline_row(g) is None
    assert RAN == []

def test_evil_clock_falls_back():
    RAN.clear()
    value = monotonic_deadline(5, 10, clock=lambda: EvilFloat(100))
    assert value > 5.0  # real monotonic fallback, not evil 100+5
    assert RAN == []
