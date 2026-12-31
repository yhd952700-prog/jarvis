"""Decimal NaN/sNaN bound must read garbage, never crash judgement.

ci-check-cluster-a31: 42 two/three-arg judgement faces compared
value/len against an unchecked cap/length/low/high bound; a
Decimal('NaN')/sNaN bound (config/payload-shaped) raised
decimal.InvalidOperation out of the face instead of the face's
own garbage result.  Bounds are now exact-int / finite-real
judged before any comparison.
"""
from decimal import Decimal

import pytest

from src.common import (
    analytics_value, argument_value, brief_value, counter_value,
    crm_value, draft_value, duration_value, hotkey_value,
    import_value, log_value, note_value, oauth_value, ops_value,
    policy_value, refresh_value, routine_value, social_value,
    spend_value, subtitle_value, support_value, text_value,
    tracker_value, upgrade_value, usage_value, welcome_value,
    wordpress_value,
)

NAN = Decimal("NaN")
SNAN = Decimal("sNaN")

NONE_FACES = [
    (analytics_value.analytics_label_or_none, ("x",)),
    (brief_value.judged_brief_index, (1,)),
    (draft_value.clean_draft_body, ("x",)),
    (draft_value.clean_draft_label, ("x",)),
    (import_value.judged_import_text, ("x",)),
    (log_value.judged_rotation_int_or_none, (1,)),
    (note_value.note_or_none, ("x",)),
    (oauth_value.opaque_or_none, ("x",)),
    (ops_value.exact_text, ("x",)),
    (ops_value.judged_count, (1,)),
    (ops_value.judged_index, (1,)),
    (policy_value.bounded_plain_text_or_none, ("x",)),
    (policy_value.clean_text_or_none, ("x",)),
    (policy_value.exact_text_within_cap, ("x",)),
    (policy_value.single_line_or_none, ("x",)),
    (routine_value.clean_run_text, ("x",)),
    (social_value.soc_verdict_index, (1,)),
    (social_value.soc_verdict_text_len, (1,)),
    (support_value.support_index_or_none, (1,)),
    (support_value.support_len_or_none, (1,)),
    (text_value.exact_text_or_none, ("x",)),
    (tracker_value.tracker_count_or_none, (1,)),
    (tracker_value.tracker_seconds_or_none, (1,)),
    (upgrade_value.parse_bounded_json, ('{"a":1}',)),
    (usage_value.usage_label_or_none, ("x",)),
    (welcome_value.wizard_text_or_none, ("x",)),
]


@pytest.mark.parametrize("bad", [NAN, SNAN])
def test_nan_bound_reads_garbage_not_crash(bad):
    for fn, args in NONE_FACES:
        result = fn(*args, bad)
        assert result is None or result == "", (fn.__name__, result)
    assert policy_value.int_in_range_or_none(1, bad, 10) is None
    assert policy_value.int_in_range_or_none(1, 0, bad) is None
    assert policy_value.clamped_int_or_none(1, bad, 10) is None
    assert policy_value.clamped_int_or_none(1, 0, bad) is None
    assert policy_value.exact_int_between(1, bad, 10) is False
    assert policy_value.finite_in_range_or_none(1, bad, 10) is None
    assert ops_value.judged_finite(1, bad, 10) is None
    assert hotkey_value.timeout_or_none(1, bad, 10) is None
    assert upgrade_value.judged_exact_int(1, bad, 10) is None
    assert spend_value.spend_index_or_none(1, bad, set()) is None
    assert refresh_value.snapshot_age(1000.0, bad) is None
    assert refresh_value.backoff_active(1000.0, 2000.0, bad) is False
    assert tracker_value.tracker_lockout_active(2000.0, bad) is False
    assert argument_value.tool_result_text_or_empty("x", None, bad) == "x"
    with pytest.raises(ValueError):
        crm_value.crm_limit_or_raise(1, bad)
    with pytest.raises(ValueError):
        wordpress_value.wp_page_or_raise(1, "page", bad)
    with pytest.raises(RuntimeError):
        subtitle_value.verdict_index_or_raise(1, bad)
    with pytest.raises(ValueError):
        counter_value.stepped(1.0, bad)


def test_benign_bounds_unchanged():
    assert brief_value.judged_brief_index(1, 3) == 1
    assert ops_value.judged_count(2, 5) == 2
    assert policy_value.int_in_range_or_none(2, 0, 5) == 2
    assert policy_value.finite_in_range_or_none(2, 0.5, 5.5) == 2.0
    assert policy_value.exact_text_within_cap("x", 5) == "x"
    assert crm_value.crm_limit_or_raise(2, 5) == 2
    assert subtitle_value.verdict_index_or_raise(1, 3) == 1
    assert counter_value.stepped(1.0, 2.0) == 3.0
    assert duration_value.judged_duration_default(5, 1.0, 10.0) == 5.0
    assert duration_value.judged_duration_default("junk", NAN, 10.0) == 0.0
    assert tracker_value.tracker_seconds_or_none(2, 5) == 2.0
    assert upgrade_value.parse_bounded_json('{"a":1}', 100) == {"a": 1}
