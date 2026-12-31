"""ci-other-cluster-b16: score/amount/confidence/count faces vs huge int.

Probe of src/common judgement faces (5318 single-arg faces fed
10**400) found 46 OverflowError crash faces beside the policy
authority; b15 fixed the timeout/epoch family, this batch fixes
the remaining judgement families (score/amount/confidence/count/
rate/threshold/timeout roots): exact-type faces delegate conversion
to policy finite_number_or_none / finite_nonnegative_or_none,
isinstance faces guard the conversion, each face keeping its own
bounds/defaults/messages; huge int reads garbage like inf.
Excluded, recorded: expiry finite_epoch/ttl deliberately raise
OverflowError (documented), atomic _finite_float(text) and model
_num_fact(float) are internal typed faces, fs_permissions/
windows_acl/temp_sweep take paths not numbers.
"""
from __future__ import annotations

import pytest

from src.common import (
    benchmark_value, capacity_value, content_value, counter_value,
    crm_value, database_value, delegate_value, eval_value,
    evolution_value, gateway_value, history_value, http_value,
    interval_overlap, jira_value, locale_format, media_value,
    ocr_value, org_value, perception_value, planner_value,
    publish_value, quality_value, salesforce_value, sms_value,
    threshold_value, upload_value, vector_value, vision_value,
)

_HUGE = 10 ** 400


def test_astronomical_int_reads_garbage_not_crash():
    for value in (_HUGE, -_HUGE):
        assert capacity_value.activation_or_none(value) is None
        assert content_value.content_date_or_none(value) is None
        assert counter_value.judged_count(value) is None
        assert counter_value.count_or_zero(value) == 0.0
        assert crm_value.crm_float_value(value) == 0.0
        assert delegate_value.judged_trust(value) is None
        assert eval_value.eval_score(value) is None
        assert eval_value.eval_unit(value) is None
        assert gateway_value.trust_unit(value) is None
        assert history_value.score_or_none(value) is None
        assert interval_overlap._number(value) is None
        assert locale_format._valid_number(value) is False
        assert media_value.media_number(value) is None
        assert media_value.video_timestamp(value) is None
        assert media_value.video_interval(value) is None
        assert ocr_value.ocr_confidence_or_zero(value) == 0.0
        assert perception_value.verdict_confidence(value) == 0.0
        assert planner_value._audit_timestamp(value) is None
        assert publish_value.pub_number(value) == 0.0
        assert threshold_value.threshold_number_or_none(value) is None
        assert upload_value._epoch(value) is None
        assert vision_value.confidence_or_zero(value) == 0.0


def test_astronomical_int_raises_documented_value_error():
    raisers = [
        benchmark_value.num_fact,
        benchmark_value.num_out,
        crm_value.crm_amount_or_raise,
        database_value.connect_timeout_or_raise,
        evolution_value.metric_body,
        evolution_value.timeout_body,
        http_value.http_timeout_or_raise,
        jira_value.jira_story_points_or_raise,
        org_value.org_capacity,
        quality_value.verdict_rate,
        salesforce_value.sf_amount_or_raise,
        sms_value.sms_credits_or_raise,
        vector_value.threshold_or_raise,
    ]
    for fn in raisers:
        for value in (_HUGE, -_HUGE):
            with pytest.raises(ValueError):
                fn(value)


def test_benign_and_garbage_shapes_unchanged():
    assert capacity_value.activation_or_none(0.5) == 0.5
    assert capacity_value.activation_or_none(2) is None
    assert counter_value.judged_count(3) == 3.0
    assert counter_value.judged_count(-1) is None
    assert crm_value.crm_amount_or_raise("12.5") == "12.5"
    assert crm_value.crm_amount_or_raise(12.5) == "12.5"
    assert crm_value.crm_float_value("2.5") == 2.5
    assert database_value.connect_timeout_or_raise(5) == 5.0
    assert eval_value.eval_unit(0.25) == 0.25
    assert evolution_value.metric_body(1.5) == 1.5
    assert gateway_value.trust_unit(1) == 1.0
    assert history_value.score_or_none(0) == 0.0
    assert http_value.http_timeout_or_raise(3) == 3.0
    assert jira_value.jira_story_points_or_raise(8) == 8.0
    assert locale_format._valid_number(1.5) is True
    assert media_value.media_number("2.5") == 2.5
    assert ocr_value.ocr_confidence_or_zero(2) == 1.0
    assert org_value.org_capacity(50) == 50.0
    assert planner_value._audit_timestamp(123) == 123
    assert publish_value.pub_number(7) == 7.0
    assert quality_value.verdict_rate("0.5") == 0.5
    assert salesforce_value.sf_amount_or_raise(-3) == -3.0
    assert sms_value.sms_credits_or_raise(9) == 9.0
    assert threshold_value.threshold_number_or_none("3.7") == 3.7
    assert upload_value._epoch(1000) == 1000.0
    assert vector_value.threshold_or_raise(0.5) == 0.5
    assert vector_value.threshold_or_raise(None) is None
    assert benchmark_value.num_fact(1.5) == 1.5
    assert benchmark_value.num_out({"special": "inf"}) == float("inf")
    assert content_value.content_date_or_none(45000) is not None
