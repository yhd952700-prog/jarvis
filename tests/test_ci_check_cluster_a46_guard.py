"""ci-check-cluster-a46: astronomical int must not crash judgement.

Probe fed 10**400 (and other extremes) into every parameter of public
*_value faces from a valid baseline: math.isfinite(huge_int) and
float(huge_int) raise OverflowError, and os.read(fd, huge_cap + 1)
overflowed ssize_t, crashing 20 faces across 16 modules.  Each face
now judges through policy finite_number_or_none (astronomical int
reads garbage, the established口径) or clamps the read amount to the
already size-checked file.  dual_engine-delegated faces, file-IO
faces and internal _budget recursion params excluded by口径.
"""
import os

from src.common import (
    browser_value, confirm_value, context_value, diagnostics_value,
    embedding_value, evaluator_value, hotkey_value, mascot_value,
    ops_value, prune_value, purge_value, sandbox_value, span_value,
    tracker_value, trello_value, upgrade_value, vector_value,
)

HUGE = 10 ** 400


def test_threshold_and_epoch_faces_read_garbage_form():
    assert browser_value.judged_element_relocation(
        [{"selector": "a", "similarity": 0.9}], HUGE, 0.1) is None
    assert browser_value.relocated_element_may_use([], 0.5, HUGE) is False
    assert confirm_value.expiry_ok(HUGE, 2000000000, 1700000000, 100) is False
    assert confirm_value.expiry_ok(1, HUGE, 2, 100) is False
    assert confirm_value.expiry_ok(1, 2000000000, HUGE, 100) is False
    assert context_value.original_entry_times_ok(
        {"created_at": 1, "expires_at": 2}, now=HUGE) is False
    assert mascot_value.past_epoch_or_none(100, 200, skew=HUGE) is None
    assert span_value.duration_s(HUGE, 10) == 0.0
    assert span_value.duration_s(1, 4) == 3.0
    assert tracker_value.tracker_lockout_active(2000000000, HUGE) is False


def test_number_faces_read_garbage_form():
    assert embedding_value.timeout_value(HUGE, 5.0) == 5.0
    assert embedding_value.timeout_value(10, 5.0) == 10.0
    assert evaluator_value.nonneg_number(1, cap=HUGE) is None
    assert evaluator_value.nonneg_number(HUGE) is None
    assert evaluator_value.nonneg_number(2) == 2.0
    assert hotkey_value.timeout_or_none(HUGE, 0, 10) is None
    assert hotkey_value.timeout_or_none(5, HUGE, 10) is None
    assert hotkey_value.timeout_or_none(5, 0, 10) == 5.0
    assert ops_value.judged_finite(HUGE, 0, 10) is None
    assert ops_value.judged_finite(5, HUGE, 10) is None
    assert purge_value.judged_retention_number(HUGE, 3) == 3.0
    assert purge_value.judged_retention_number(-1, HUGE) == 0.0
    assert tracker_value.tracker_seconds_or_none(HUGE, 100) is None
    assert trello_value.trello_pos_value(HUGE) == 0.0
    assert trello_value.trello_pos_value(2) == 2.0
    assert vector_value.judged_hybrid_alpha(
        HUGE, "s", True, True) is None
    assert vector_value.hybrid_may_search(HUGE, "s", True, True) is False


def test_huge_cap_read_faces_clamp_to_file(tmp_path):
    path = tmp_path / "data.json"
    path.write_text('{"a": 1}', encoding="utf-8")
    assert prune_value.read_bounded_json_dict(str(path), HUGE) == {"a": 1}
    assert upgrade_value.read_bounded_json_file(
        str(path), HUGE) == ("ok", {"a": 1})
    assert diagnostics_value.tail_bytes(path, HUGE) == b'{"a": 1}'
    assert diagnostics_value.bounded_read_text(path, HUGE) == '{"a": 1}'
    assert diagnostics_value.bounded_read_text(path, 3) == '{"a'
    assert os.path.getsize(path) == 8


def test_sandbox_huge_high_clamps_to_day():
    assert sandbox_value.timeout_or_default(0.5, 7, high=HUGE) == 1
    assert sandbox_value.timeout_or_default(
        999999, 7, high=HUGE) == sandbox_value.MAX_TIMEOUT_SECONDS
    assert sandbox_value.timeout_or_default(0.5, 7) == 1
