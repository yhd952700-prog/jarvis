"""TTL residual guards (ttl-check-d 20261228).

Shadow-digit/underscore/sign/leading-zero/exponent TTL text was
accepted by float(), an evil float __eq__ forged a permanent
approval timeout, garbage env defaults rode out as inf/crash,
a NaN dedupe clock pinned tampered rows, and BoundedTtlDict
popitem/eq/reversed leaked expired entries.
"""
import math
from datetime import timedelta

import pytest


def test_shadow_ttl_text_and_evil_types_refused():
    from src.common.ttl_value import judged_ttl, judged_ttl_timedelta

    for value in ("１２３", "١٢٣", "1_000", "+30", "030", "1e3",
                  " 30 ", "30.", "²"):
        assert judged_ttl(value) is None, value
    assert judged_ttl("30") == 30.0
    assert judged_ttl("30.5") == 30.5
    assert judged_ttl(30) == 30.0
    assert math.copysign(1.0, judged_ttl(-0.0)) == 1.0

    class EvilFloat(float):
        def __float__(self):
            return 10.0

    assert judged_ttl(EvilFloat(999999999)) is None

    class EvilTimedelta(timedelta):
        def total_seconds(self):
            return 10.0

    assert judged_ttl_timedelta(EvilTimedelta(days=3650)) is None
    assert judged_ttl_timedelta(timedelta(seconds=30)) == \
        timedelta(seconds=30)


def test_approval_timeout_evil_eq_never_permanent():
    from src.common.ttl_value import approval_timeout_or_raise

    class EvilFloat(float):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 1

    with pytest.raises(ValueError):
        approval_timeout_or_raise(EvilFloat(5))
    assert approval_timeout_or_raise(None) is None
    assert approval_timeout_or_raise(0) is None
    assert approval_timeout_or_raise(30) == 30.0


def test_env_ttl_default_and_window_judged(monkeypatch):
    from src.common.ttl_value import env_ttl_seconds

    monkeypatch.delenv("TTL_CHECK_D_PROBE", raising=False)
    for default in (math.inf, math.nan, -5, "x", None, True, 10**30):
        result = env_ttl_seconds(
            "TTL_CHECK_D_PROBE", default, low=1.0, high=3600.0)
        assert 1.0 <= result <= 3600.0, default
    assert env_ttl_seconds("TTL_CHECK_D_PROBE", 60, low=1.0,
                           high=3600.0) == 60.0
    monkeypatch.setenv("TTL_CHECK_D_PROBE", "１２３")
    assert env_ttl_seconds("TTL_CHECK_D_PROBE", 60, low=1.0,
                           high=3600.0) == 60.0
    monkeypatch.setenv("TTL_CHECK_D_PROBE", "120")
    assert env_ttl_seconds("TTL_CHECK_D_PROBE", 60, low=1.0,
                           high=3600.0) == 120.0
    assert env_ttl_seconds(None, 60) == 60.0  # type: ignore[arg-type]


def test_dedupe_seen_at_garbage_clock_never_pins():
    from src.common.ttl_value import dedupe_seen_at

    for now in (math.nan, math.inf, -1, "x", None, True):
        assert dedupe_seen_at(253402300799.0, now) == 0.0, now
    assert dedupe_seen_at(253402300799.0, 1000.0) == 1000.0
    assert dedupe_seen_at(500.0, 1000.0) == 500.0
    assert math.copysign(1.0, dedupe_seen_at(-0.0, 1000.0)) == 1.0


def test_bounded_ttl_dict_expired_never_leaks():
    from src.common.ttl_cache import BoundedTtlDict

    clock = [1000.0]
    cache = BoundedTtlDict(10, clock=lambda: clock[0])
    cache["a"] = 1
    cache["b"] = 2
    clock[0] = 2000.0
    with pytest.raises(KeyError):
        cache.popitem()
    cache["a"] = 1
    clock[0] = 3000.0
    assert cache != {"a": 1}
    cache["a"] = 1
    clock[0] = 4000.0
    assert list(reversed(cache)) == []

    class EvilFloat(float):
        def __float__(self):
            return 10.0

    with pytest.raises(ValueError):
        BoundedTtlDict(EvilFloat(999999999))

    class EvilInt(int):
        def __float__(self):
            return 5.0

    with pytest.raises(ValueError):
        BoundedTtlDict(10, max_entries=EvilInt(999999999))
    live = BoundedTtlDict.fromkeys(["x"], 1)
    assert live.get("x") == 1
