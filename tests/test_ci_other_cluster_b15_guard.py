"""ci-other-cluster-b15: timeout/epoch/duration faces vs huge int.

Probe of src/common judgement faces with 10**400 found 93 faces
crashing OverflowError on bare float(value)/math.isfinite(value)
beside the policy authority. This batch fixes the timeout/epoch/
duration/seconds family (36 files incl. evidence): conversion now
delegates to policy finite_number_or_none, each face keeping its
own bounds/defaults/clamps; huge int reads garbage like inf.
Resilience number() root also fixes fallback/router delegates;
supervisor clean_seconds root fixes scheduler/worker delegates.
Remaining crash faces (score/amount/confidence families) are
recorded for later batches, not claimed fixed here.
"""
from __future__ import annotations

import pytest

from src.common import (
    agent_value, alert_value, browser_value, callback_value,
    console_value, desktop_value, download_value, drift_value,
    evidence_value, factory_value, fallback_value, gauge_value,
    hub_value, inbox_value, integration_value, journal_value,
    launch_value, lease_value, lock_value, ops_value, org_value,
    probation_value, reliability_value, reminder_value,
    renewal_value, research_value, resilience_value, retry_value,
    rotation_value, router_value, scheduler_value, selfmod_value,
    shell_value, step_value, stop_value, supervisor_value,
    throttle_value, upgrade_value, web_value, worker_value,
)

_HUGE = 10 ** 400


def test_astronomical_int_reads_garbage_not_crash():
    for value in (_HUGE, -_HUGE):
        assert agent_value.timeout_or_default(value, 9.0) == 9.0
        assert alert_value.alert_number_or_none(value) is None
        assert alert_value.alert_epoch_or_none(value) is None
        assert browser_value.run_timeout_or_none(value) is None
        assert callback_value.backoff_or_default(value) == 0.5
        assert callback_value.retry_after_or_none(value) is None
        assert console_value.takeover_at_or_none(value) is None
        assert desktop_value.judged_stop_at(value) is None
        assert download_value.judged_timeout(value) is None
        assert drift_value.judged_duration(value) == 0.0
        assert evidence_value.timeout_or_default(value) == 12.0
        assert factory_value.timeout_seconds_or_none(value) is None
        assert gauge_value.start_time_or_none(value) is None
        assert hub_value.expires_at_or_none(value) is None
        assert inbox_value.inbox_created_or_none(value) is None
        assert integration_value.status_seconds(value) == 0.0
        assert integration_value.status_moment_or_none(value) is None
        assert integration_value.probe_value_ok(value) is False
        assert integration_value.state_ttl_seconds(value) == 600.0
        assert journal_value.older_than_or_none(value) is None
        assert launch_value.judged_elapsed(value) == 0.0
        assert lease_value.heartbeat_interval_seconds(value) == 300.0
        assert lock_value.timeout_ms_or_none(value) is None
        assert lock_value.timeout_seconds_or_none(value) is None
        assert ops_value.judged_timeout_or_none(value) is None
        assert org_value.org_epoch(value) == 0.0
        assert probation_value.timestamp_or_none(value) is None
        assert reliability_value.clock_or_none(value) is None
        assert reminder_value.judged_reminder_lateness(value) is None
        assert renewal_value.stale_window_or_none(value) is None
        assert research_value.timeout_or_default(value) == 8.0
        assert resilience_value.duration(value) == 0.0
        assert retry_value.retry_after_seconds_or_default(value) == 60
        assert rotation_value.stamp_or_none(value) is None
        assert scheduler_value.tick_interval(value) == 5.0
        assert scheduler_value.stop_timeout(value) == 5.0
        assert selfmod_value.duration_ms_or_zero(value) == 0
        assert shell_value.max_seconds_or_none(value) is None
        assert shell_value.timeout_or_none(value) is None
        assert step_value.step_epoch_or_none(value) is None
        assert stop_value.stop_timeout(value) == 10.0
        assert supervisor_value.clean_seconds(value) is None
        assert supervisor_value.clean_multiplier(value) is None
        assert supervisor_value.judged_seconds_or_none(value) is None
        assert upgrade_value.judged_interval(value) is None
        assert upgrade_value.judged_delay(value) is None
        assert web_value.idle_seconds_or_none(value) is None
        assert web_value.check_timeout_or_default(value) == 3.0
        assert web_value.last_access_or_zero(value) == 0.0
        assert worker_value.clean_poll_interval(value) is None
        with pytest.raises(ValueError, match="out of range"):
            resilience_value.timeout_or_none(value)
        with pytest.raises(ValueError, match="out of range"):
            fallback_value.timeout(value)
        with pytest.raises(ValueError, match="out of range"):
            router_value.ttl_or_none(value)
        with pytest.raises(ValueError, match="out of range"):
            router_value.epoch_or_none(value)
    assert agent_value.epoch_judged(_HUGE) > 0  # falls back to now
    assert callback_value.backoff_or_default(5, _HUGE) == 5.0
    assert lease_value.heartbeat_interval_seconds("x", _HUGE) == 300.0
    assert throttle_value.retry_after_seconds(_HUGE) == 86400
    assert throttle_value.retry_after_seconds(-_HUGE) == 1


def test_benign_and_garbage_shapes_unchanged():
    assert agent_value.timeout_or_default(None, 9.0) is None
    assert agent_value.timeout_or_default(30, 9.0) == 30.0
    assert agent_value.epoch_judged(1700000000) == 1700000000.0
    assert browser_value.run_timeout_or_none(30) == 30.0
    assert browser_value.run_timeout_or_none(9999) == 300.0
    assert callback_value.retry_after_or_none("30") == 30.0
    assert callback_value.backoff_or_default(5) == 5.0
    assert evidence_value.timeout_or_default(30) == 30.0
    assert evidence_value.timeout_or_default(float("inf")) == 12.0
    assert inbox_value.inbox_created_or_none(1700000000) == 1700000000.0
    assert integration_value.probe_value_ok(1) is True
    assert lease_value.heartbeat_interval_seconds(30) == 30.0
    assert ops_value.judged_timeout_or_none(None) == 10.0
    assert ops_value.judged_timeout_or_none(0) == 10.0
    assert probation_value.timestamp_or_none(1700000000) == 1700000000
    assert isinstance(probation_value.timestamp_or_none(1700000000), int)
    assert research_value.timeout_or_default(30) == 30.0
    assert resilience_value.number(5, "x", lo=0.0, hi=10.0) == 5.0
    assert resilience_value.clamped_number(99, "x", lo=0.0, hi=10.0) == 10.0
    assert resilience_value.clamped_or_default(
        float("inf"), "x", lo=0.0, hi=10.0, default=3.0) == 3.0
    assert supervisor_value.clean_seconds(5) == 5.0
    assert throttle_value.retry_after_seconds(9999999999) == 86400
    assert upgrade_value.judged_interval("3600") == 3600.0
    assert web_value.idle_seconds_or_none(30) == 30.0
    assert stop_value.stop_timeout(0) == 0.0
