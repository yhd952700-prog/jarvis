"""ci-check-cluster-a33: garbage bounds must read the garbage shape.

a31/a32 judged Decimal-NaN bounds; non-numeric bounds (str/None/
complex/list/dict/bytes) still crashed TypeError/InvalidOperation
out of central judgement faces.  Bound is judged before compare.
"""
from decimal import Decimal

import pytest

from src.common import (anchor_value, backoff_value, cli_value,
                        confirm_value, crm_value, dashboard_value,
                        diagnostics_value, enterprise_value, eval_value,
                        fallback_value, packaging_value, payment_value,
                        policy_value, quality_value, resilience_value,
                        router_value, scenario_value, store_value,
                        tally_value)

GARBAGE = [complex(1, 1), 'x', None, b'x', [1], {'a': 1},
           Decimal('NaN'), Decimal('Infinity'), True]


def test_garbage_bounds_read_garbage_shape():
    for g in GARBAGE:
        with pytest.raises(ValueError):
            crm_value.crm_text_or_raise('ok', 'name', g)
        assert policy_value.bounded_int_or_none(1, g) is None
        assert policy_value.int_in_range_or_default(1, g, 10, 7) == 7
        assert policy_value.int_in_range_or_default(1, 0, g, 7) == 7
        with pytest.raises(ValueError):
            policy_value.int_in_range_or_raise(1, g, 10, 'bad')
        assert backoff_value.bounded_seconds(1.0, 9.0, lo=g) == 9.0
        assert backoff_value.bounded_seconds(1.0, 9.0, hi=g) == 9.0
        if g is None:
            assert cli_value.int_or_raise(1, 'n', minimum=None) == 1
        else:
            with pytest.raises(ValueError):
                cli_value.int_or_raise(1, 'n', minimum=g)
        with pytest.raises(ValueError):
            cli_value.finite_number_or_raise(1.0, 'n', minimum=g)
        assert confirm_value.expiry_ok(0.0, 10.0, g, 100.0) is False
        assert dashboard_value.count_or_none(1, g) is None
        assert diagnostics_value.judged_count(1, g) == 0
        assert eval_value.eval_count(1, g) == 0
        assert packaging_value.judged_count(1, g) is None
        assert scenario_value.count_or_none(1, g) is None
        with pytest.raises(ValueError):
            fallback_value.count_or_none(1, 'n', g)
        with pytest.raises(ValueError):
            router_value.count(1, 'n', g)
        with pytest.raises(ValueError):
            quality_value.bounded_count(1, maximum=g, name='n')
        with pytest.raises(ValueError):
            tally_value.judged_limit(1, 50, g)
        assert anchor_value.hex_bytes_or_none('ab' * 32, g) is None
        with pytest.raises(ValueError):
            store_value.exact_text('ok', max_len=g)
        assert payment_value.text_or_empty('ok', g) == ''
        with pytest.raises(ValueError):
            enterprise_value.ent_text('ok', 'name', g)
        with pytest.raises(ValueError):
            enterprise_value.ent_mail_limit(1, g)
        with pytest.raises(ValueError):
            resilience_value.clamped_number(1.0, 'n', lo=g, hi=2.0)
        with pytest.raises(ValueError):
            resilience_value.clamped_or_default(
                1.0, 'n', lo=0.0, hi=g, default=1.0)


def test_benign_bounds_unchanged():
    assert crm_value.crm_text_or_raise('ok', 'name', 255) == 'ok'
    assert policy_value.bounded_int_or_none(1, 10) == 1
    assert policy_value.int_in_range_or_default(1, 0, 10, 7) == 1
    assert backoff_value.bounded_seconds(1.0, 9.0, lo=0.0, hi=5.0) == 1.0
    assert cli_value.int_or_raise(1, 'n', minimum=0) == 1
    assert confirm_value.expiry_ok(0.0, 10.0, 5.0, 100.0) is True
    assert dashboard_value.count_or_none(1, 10) == 1
    assert diagnostics_value.judged_count(1, 10) == 1
    assert eval_value.eval_count(1, 10) == 1
    assert packaging_value.judged_count(1, 10) == 1
    assert scenario_value.count_or_none(1, 10) == 1
    assert fallback_value.count_or_none(1, 'n', 10) == 1
    assert router_value.count(1, 'n', 10) == 1
    assert quality_value.bounded_count(1, maximum=10, name='n') == 1
    assert tally_value.judged_limit(1, 50, 250) == 1
    assert anchor_value.hex_bytes_or_none('ab' * 32, 32) == b'\xab' * 32
    assert store_value.exact_text('ok', max_len=10) == 'ok'
    assert payment_value.text_or_empty('ok', 10) == 'ok'
    assert enterprise_value.ent_text('ok', 'name', 1000) == 'ok'
    assert enterprise_value.ent_mail_limit(1, 50) == 1
    assert resilience_value.clamped_number(1.0, 'n', lo=0.0, hi=2.0) == 1.0
