"""ci-check-cluster-a35: garbage bounds judged before compare.

a33/a34 judged non-numeric bounds in central and standalone
faces; the remaining standalone copies (cors/env/expiry/input/
log/rate/sandbox/scan/selfmod/snapshot/startup/state/terminal/
usage/vault/vector/voice) still compared or float()-ed the
bound first, so a str/None/complex/bytes/list/dict/bool/
Decimal-NaN/inf bound crashed the judgement face with
TypeError/InvalidOperation/OverflowError instead of reading
each face's existing garbage form. Bounds are now judged
exact-int / finite-real before any comparison, slice or
float() conversion.
"""
from decimal import Decimal

import pytest

from src.common import (cors_value, env_parse, expiry, input_guard,
                        log_value, rate_counting, sandbox_value,
                        scan_value, selfmod_value, snapshot_value,
                        startup_value, state_value, terminal_value,
                        usage_value, vault_value, vector_value,
                        voice_shape_value)

GARBAGE = ["x", None, complex(1, 2), b"x", [1], {"a": 1}, True,
           Decimal("NaN"), float("inf"), float("nan")]


def test_garbage_bounds_read_garbage_form():
    for g in GARBAGE:
        assert cors_value._token_or_none("GET", g) is None
        assert env_parse._clamp_env_int(5, g, g) == 5
        assert expiry.epoch_expired(9999999999, now=g) is True \
            if g is not None else True
        if g is not None:
            assert expiry.epoch_not_yet_valid(1, now=g) is True
        assert expiry.epoch_not_yet_valid(1, now=2, leeway=g) is True
        assert input_guard._exceeds_depth({"a": 1}, g) is True
        assert log_value.judged_jsonable(1, max_depth=g) is None
        assert log_value.judged_jsonable(1, max_items=g) is None
        assert log_value.judged_jsonable("hi", max_string_chars=g) is None
        with pytest.raises(rate_counting.RateCountingError):
            rate_counting._check_positive_number("n", 1, hi=g)
        assert sandbox_value.timeout_or_default(5, 7, high=g) == 7
        assert sandbox_value.first_timeout(5, default=7, high=g) == 7
        assert scan_value._judged_limit(5, g) is None
        assert selfmod_value.bounded_positive_int(5, g) is None
        assert selfmod_value.text_or_none("hi", g) is None
        assert snapshot_value.judged_retention(5, default=7, low=g,
                                               high=10) == 7
        assert snapshot_value.judged_retention(5, default=7, low=0,
                                               high=g) == 7
        assert startup_value._bounded_number(5, g) is None
        assert state_value.state_counter_or_none(5, minimum=g) is None
        assert terminal_value._finite_number(5, low=g, high=10) is None
        assert terminal_value._finite_number(5, low=0, high=g) is None
        assert usage_value._summary_money(5, g) is None
        assert vault_value._cap(5, g) == 0
        assert vault_value._stripped("hi", g) == ""
        assert vector_value.timeout_or_default("5", 7.0, g, 10) == 7.0
        assert vector_value.timeout_or_default("5", 7.0, 0, g) == 7.0
        assert voice_shape_value._bounded_number(5, g, 10) is None
        assert voice_shape_value._bounded_number(5, 0, g) is None


def test_benign_bounds_unchanged():
    assert cors_value._token_or_none("GET", 64) == "GET"
    assert env_parse._clamp_env_int(5, 1, 10) == 5
    assert env_parse._clamp_env_int(5, None, None) == 5
    assert input_guard._exceeds_depth({"a": 1}, 64) is False
    assert log_value.judged_jsonable({"a": [1, "x"]}) == {"a": [1, "x"]}
    assert rate_counting._check_positive_number("n", 1, hi=10) == 1.0
    assert sandbox_value.timeout_or_default(5, 7, high=100) == 5
    assert sandbox_value.first_timeout(5, default=7, high=100) == 5
    assert scan_value._judged_limit(5, 100) == 5
    assert selfmod_value.bounded_positive_int(5, 100) == 5
    assert selfmod_value.text_or_none("hi", 100) == "hi"
    assert snapshot_value.judged_retention(5, default=7, low=0,
                                           high=10) == 5
    assert startup_value._bounded_number(5, 100) == 5.0
    assert state_value.state_counter_or_none(5, minimum=0) == 5
    assert terminal_value._finite_number(5, low=0, high=10) == 5.0
    assert usage_value._summary_money(5, 100) == 5.0
    assert vault_value._cap(5, 100) == 5
    assert vault_value._stripped(" hi ", 100) == "hi"
    assert vector_value.timeout_or_default("5", 7.0, 0, 10) == 5.0
    assert voice_shape_value._bounded_number(5, 0, 10) == 5.0
