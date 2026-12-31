"""ci-check-cluster-a34: garbage bounds judged before compare.

a33 judged non-numeric bounds in central faces; the standalone
copies next door still compared first, so a str/None/complex/
bytes/list/dict/bool/Decimal-NaN bound crashed the judgement
face with TypeError/InvalidOperation instead of reading each
face's existing garbage form. Bounds are now judged exact-int /
finite-real before any comparison or slice.
"""
from decimal import Decimal

import pytest

from src.common import (audit_value, box_value, computer_value,
                        desktop_value, distill_value, dropbox_value,
                        duration_value, evaluator_value, executor_value,
                        feed_value, github_value, identity_value,
                        integration_value, knowledge_value, mail_value,
                        memory_value, model_value, music_value,
                        plugin_value, policy_value, probation_value,
                        radar_value, reload_value, reminder_value,
                        replay_value, resilience_value, scheduler_value,
                        semaphore_value, signal_value, supervisor_value)

GARBAGE = ["x", None, complex(1, 2), b"x", [1], {"a": 1}, True,
           Decimal("NaN"), float("inf"), float("nan")]


def test_garbage_bounds_read_garbage_form():
    for g in GARBAGE:
        assert policy_value.judged_cap_or_none(5, g) is None
        assert knowledge_value._judged_cap(5, 0, g) is None
        assert knowledge_value._clean_label_text("hello", g) is None
        assert knowledge_value._clean_hit_text("hello", g) == ""
        assert memory_value._judged_cap(5, g) is None
        assert memory_value._judged_default_int(5, 7, g, 10) == 7
        assert memory_value._judged_default_int(5, 7, 0, g) == 7
        assert scheduler_value._judged_cap(5, 7, g) == 7
        assert scheduler_value._clean_display("hello", g) == ""
        assert scheduler_value._judged_default_seconds(5.0, g) == 5.0
        assert signal_value.bounded_text("hello", g) is None
        assert radar_value._is_text("hello", g) is False
        assert supervisor_value.clean_count(5, minimum=g) is None
        assert supervisor_value.clean_count(5, maximum=g) is None
        assert supervisor_value.clean_seconds(5.0, minimum=g) is None
        if g is not None:  # maximum=None is the legit no-cap form
            assert supervisor_value.clean_seconds(5.0, maximum=g) is None
        assert semaphore_value.slots_or_default(5, 7, maximum=g) == 7
        assert semaphore_value.cap_read(5, built_cap=9, maximum=100,
                                        minimum=g) == 5
        with pytest.raises(ValueError):
            semaphore_value.count_or_raise(5, "n", minimum=g,
                                           maximum=100)
        with pytest.raises(ValueError):
            semaphore_value.cap_or_raise(5, "n", maximum=g)
        assert computer_value.positive_int_or_default(5, 7, high=g) == 7
        assert computer_value.finite_seconds_or_default(
            5.0, 7.0, low=g) == 7.0
        assert computer_value.finite_seconds_or_default(
            5.0, 7.0, high=g) == 7.0
        assert desktop_value.clean_ps_rows([{"a": 1}], g) == []
        assert distill_value._bounded_float(5, g) is None
        assert duration_value.judged_duration_window(
            1.0, 5.0, floor=g)[0] == 1.0
        assert evaluator_value.nonneg_number(5, g) is None
        assert evaluator_value.positive_count(5, g) is None
        assert executor_value.bounded_count_or_default(5, 7, g, 10) == 7
        assert executor_value.bounded_count_or_default(5, 7, 0, g) == 7
        assert executor_value.redacted_text_or_empty("hello", g) == ""
        assert feed_value._exact_int(5, g, 10) is None
        assert feed_value._exact_int(5, 0, g) is None
        with pytest.raises(ValueError):
            github_value.req_int(5, "n", minimum=g)
        assert identity_value.identity_timeout_or_default(
            5.0, 7.0, g, 10.0) == 7.0
        assert identity_value.identity_timeout_or_default(
            5.0, 7.0, 0.0, g) == 7.0
        assert integration_value.config_int_or_default(5, 7, g, 10) == 7
        assert integration_value.config_int_or_default(5, 7, 0, g) == 7
        assert integration_value.finite_wait(5.0, g) == 0.0
        assert mail_value.mail_strict_json("{}", g) == (False, None)
        assert model_value._label("hello", g) is None
        with pytest.raises(ValueError):
            music_value.midi_int_or_raise(5, "n", g, 10)
        if g is not None:  # high=None is the legit no-cap form
            with pytest.raises(ValueError):
                music_value.midi_int_or_raise(5, "n", 0, g)
        assert plugin_value._cap(5, 7, g) == 7
        assert probation_value.counter_or_zero(5, g) == 0
        assert probation_value.counter_fact(5, g) == 0
        assert reload_value._count(5, 7, g, 10) == 7
        assert reload_value._count(5, 7, 0, g) == 7
        assert reminder_value._judged_clock(5, g) is None
        assert replay_value._cap(5, 7, g) == 7
        with pytest.raises(ValueError):
            resilience_value.number(5, "n", lo=g, hi=10.0)
        with pytest.raises(ValueError):
            resilience_value.number(5, "n", lo=0.0, hi=g)
        assert audit_value.projection_redact(
            {"a": 1}, max_depth=g) == "[truncated]"
        with pytest.raises(ValueError):
            box_value.box_response_json(b"{}", g)
        with pytest.raises(ValueError):
            dropbox_value.dbx_response_json(b"{}", g)


def test_benign_bounds_unchanged():
    assert policy_value.judged_cap_or_none(5, 10) == 5
    assert signal_value.bounded_text("hello", 10) == "hello"
    assert supervisor_value.clean_count(5, minimum=1, maximum=10) == 5
    assert supervisor_value.clean_seconds(5.0, minimum=0.0,
                                          maximum=None) == 5.0
    assert semaphore_value.count_or_raise(5, "n", minimum=1,
                                          maximum=10) == 5
    assert computer_value.finite_seconds_or_default(5.0, 7.0) == 5.0
    assert evaluator_value.positive_count(5, 10) == 5
    assert identity_value.identity_timeout_or_default(
        5.0, 7.0, 0.0, 10.0) == 5.0
    assert integration_value.finite_wait(5.0, 10.0) == 5.0
    assert music_value.midi_int_or_raise(5, "n", 0, None) == 5
    assert audit_value.projection_redact({"a": 1}) == {"a": 1}
