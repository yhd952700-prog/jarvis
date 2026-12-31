"""a30 guard: unknown-model list is not a bool flag.

reconcile_metering_cap/savings judged the judged
unknown-model list as a bool, so every real call failed
closed: usage_ratio/savings always None (395 metering
reds: metering_check_c 3 + e22_metering 2).
"""
from src.common.billing_value import (
    reconcile_metering_cap, reconcile_metering_savings)


def test_cap_ratio_derives_with_unknown_list():
    view = reconcile_metering_cap(False, False, 5.0, 9.0, True, [])
    assert view == {"capped": True, "warning": False,
                    "usage_ratio": 1.8, "cost_complete": True}
    view = reconcile_metering_cap(
        False, False, 10.0, 9.0, True, ["x-model"])
    assert view["usage_ratio"] == 0.9
    assert view["warning"] is True
    assert view["cost_complete"] is False  # unknown present


def test_savings_derives_with_empty_unknown_list():
    assert reconcile_metering_savings([], 1.0, 2.0) == (1.0, "priced")
    assert reconcile_metering_savings(False, 1.0, 2.0) == (1.0, "priced")


def test_garbage_unknown_still_fails_closed():
    for bad in (["a-model"], "evil", 1, None, {"x": 1}):
        assert reconcile_metering_savings(bad, 1.0, 2.0) == \
            (None, "unknown_price"), bad
    for bad in ("evil", 1, None, {"x": 1}):
        view = reconcile_metering_cap(False, False, 5.0, 9.0, True, bad)
        assert view["capped"] is True and view["usage_ratio"] is None, bad
