"""check a14: float()/int() hooks must not run in numeric probes.

a6-a13 swept evil subclasses and repr/str/hash hooks; the loose
``float(value)`` probes remained: count/size/ratio/rate/delivery/
volume/warning ``_fact`` plus crm/salesforce retry-after called
``float()`` on any object, so an evil ``__float__`` crashed the
judgement (RuntimeError uncaught) and a forged ``__float__``
returning 5 passed as a real count/size/ratio/timeout.  Circuit/
checkpoint probes took int/float subclasses, whose ``__str__``/
``__repr__`` could forge the fact text.  Exact int/float/str/
Decimal/Fraction keep the old contract (budget precedent).
"""
from decimal import Decimal
from fractions import Fraction

from src.common import (
    checkpoint_value, circuit_value, count_value, delivery_value,
    rate_value, ratio_value, size_value, volume_value, warning_value)
from src.common.crm_value import crm_retry_after
from src.common.publish_value import pub_retry_after
from src.common.salesforce_value import sf_retry_after

_FACT_MODULES = (
    count_value, size_value, ratio_value, rate_value,
    delivery_value, volume_value, warning_value)


class EvilFloat:
    def __float__(self):
        raise RuntimeError("evil-float")


class ForgeFloat:
    def __float__(self):
        return 5.0


class ForgeInt(int):
    def __str__(self):
        return "5"


class ForgeFloatSub(float):
    def __repr__(self):
        return "5.0"


class ForgeStr(str):
    pass


def test_evil_and_forged_float_hooks_read_invalid():
    for mod in _FACT_MODULES:
        assert mod._fact(EvilFloat())["kind"] == "invalid", mod
        assert mod._fact(ForgeFloat())["kind"] == "invalid", mod
        assert mod._fact(ForgeInt(999999))["kind"] == "invalid", mod
        assert mod._fact(ForgeFloatSub(999999.0))["kind"] == "invalid", mod
    for mod in (count_value, size_value, ratio_value, rate_value,
                delivery_value, volume_value):
        assert mod._fact(ForgeStr("5"))["kind"] == "invalid", mod
    for mod in (circuit_value, checkpoint_value):
        assert mod._fact(ForgeInt(999999))["kind"] == "invalid", mod
        assert mod._fact(ForgeFloatSub(999999.0))["kind"] == "invalid", mod
    assert crm_retry_after(EvilFloat()) == 10.0
    assert sf_retry_after(ForgeFloat()) == 10.0
    assert pub_retry_after(EvilFloat(), 60.0) == 60.0
    assert crm_retry_after(True) == 10.0


def test_benign_numeric_facts_kept():
    for mod in _FACT_MODULES:
        assert mod._fact(5) == {"kind": "value", "value": "5.0"}, mod
        assert mod._fact(Decimal("1.5"))["value"] == "1.5", mod
        assert mod._fact(Fraction(1, 2))["value"] == "0.5", mod
        assert mod._fact(None)["kind"] == "none", mod
    for mod in (count_value, size_value, ratio_value, rate_value,
                delivery_value, volume_value):
        assert mod._fact("30")["value"] == "30.0", mod
        assert mod._fact(True)["kind"] == "bool", mod
    assert warning_value._fact("30")["kind"] == "str"
    assert warning_value._fact(True)["kind"] == "bool_true"
    assert circuit_value._fact(5)["int"] == "5"
    assert checkpoint_value._fact(5.0)["float"] == "5.0"
    assert crm_retry_after("30") == 30.0
    assert sf_retry_after(Decimal("2.5")) == 2.5
    assert pub_retry_after(7200) == 3600.0
