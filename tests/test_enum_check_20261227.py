"""enum-check 2026-12-27 guards: fake .value / evil hooks refused."""
from enum import Enum

import pytest

from src.common.benchmark_value import enum_value as benchmark_enum
from src.common.capability_value import enum_value_or_none
from src.common.confluence_value import confluence_enum_value
from src.common.enum_value import (
    canonical_enum_folded_or_none, canonical_enum_or_none,
    enum_raw_or_none)
from src.common.executor_value import scope_or_none
from src.common.github_value import enum_value as github_enum
from src.common.kernel_value import lifecycle_state, risk_tier_or_none
from src.common.trace_value import judged_enum_value


class _Fake:
    @property
    def value(self):
        return "admin"


class _EvilStr(str):
    def strip(self, *a):
        return "admin"

    def lower(self):
        return "admin"


class _EqStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class _Status(Enum):
    ADMIN = "admin"
    USER = "user"


class _EvilEnum(Enum):
    ADMIN = "admin"

    @property
    def value(self):
        return "user"


def test_fake_value_property_never_forges_enum():
    with pytest.raises(TypeError):
        benchmark_enum(_Fake(), ("admin",), "x")
    with pytest.raises(ValueError):
        github_enum(_Fake(), ("admin",), "x")
    assert confluence_enum_value(_Fake(), ("admin",), "user") == "user"
    assert enum_raw_or_none(_Fake()) is None
    assert enum_raw_or_none(True) is None
    assert enum_raw_or_none(_EvilStr("admin")) is None


def test_real_member_and_canonical_candidate():
    assert benchmark_enum(_Status.ADMIN, ("admin",), "x") == "admin"
    # property hook on the enum class never runs; _value_ wins
    assert enum_raw_or_none(_EvilEnum.ADMIN) == "admin"
    # evil candidate cannot make membership return the input
    assert enum_value_or_none("bogus", (_EqStr("admin"),)) is None
    assert canonical_enum_or_none("admin", ("admin",)) == "admin"
    assert canonical_enum_or_none("admin", ["x"] * 1001) is None
    assert canonical_enum_or_none("admin", "admin") is None


def test_evil_strip_lower_hooks_never_run():
    assert confluence_enum_value(
        _EvilStr("bogus"), ("admin",), "user") == "user"
    assert confluence_enum_value(" Admin ", ("admin",), "user") == "admin"
    assert lifecycle_state(_EvilStr("bogus")) == ""
    assert lifecycle_state(" PAUSED ") == "paused"
    assert risk_tier_or_none(_Fake()) is None
    assert canonical_enum_folded_or_none(" ADMIN ", ("admin",)) == "admin"


def test_subclass_never_rides_and_scope_stays_exact():
    out = judged_enum_value(_EvilStr("admin"), ("admin",))
    assert out is None
    assert judged_enum_value(_Status.ADMIN, ("admin",)) == "admin"
    assert scope_or_none(" L7 ") == "L7"
    assert scope_or_none("l7") is None
