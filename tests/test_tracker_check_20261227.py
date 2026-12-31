"""Tracker check 2026-12-27: LoginAttemptTracker shapes fail-closed.

Probe-proven before fix: success="false" read SUCCESS and never
locked out, container user/ip crashed unhashable, container
reason/method rode verbatim (secret repr), inf/NaN/negative
thresholds disabled lockout, tampered attempt/lockout rows
crashed checks and cleanup, inf lockout was permanent.
"""
import math
import time

import pytest

from src.security.authentication import (
    AuthMethod, AuthStatus, LoginAttempt, LoginAttemptTracker)


def test_false_string_success_is_failure_and_locks_out():
    t = LoginAttemptTracker(max_attempts=2)
    for _ in range(2):
        r = t.record_attempt(success="false", user_id="alice",
                             ip_address="1.2.3.4")
        assert r.success is False
    assert t.is_locked_out("alice", "1.2.3.4") is True
    assert t.get_remaining_attempts("alice") == 0


def test_container_identity_reason_method_never_ride_or_crash():
    t = LoginAttemptTracker()
    r = t.record_attempt(False, user_id={"api_key": "SECRET"},
                         ip_address=["SECRET"],
                         method={"x": "SECRET"},
                         reason={"api_key": "SECRET"})
    assert r.success is False
    assert r.user_id is None
    assert r.method is AuthMethod.PASSWORD
    assert "SECRET" not in (r.message or "")
    assert t.is_locked_out(user_id=["x"], ip_address={"x": 1}) is False
    t.reset_attempts(user_id=["x"], ip_address={"x": 1})


@pytest.mark.parametrize("kwargs", [
    {"max_attempts": math.inf}, {"max_attempts": math.nan},
    {"max_attempts": 0}, {"max_attempts": -1},
    {"max_attempts": "false"}, {"max_attempts": True},
    {"lockout_duration": -5}, {"lockout_duration": math.inf},
    {"lockout_duration": math.nan}, {"window_seconds": math.nan},
    {"window_seconds": -1}, {"window_seconds": math.inf},
])
def test_garbage_config_refused(kwargs):
    with pytest.raises(ValueError):
        LoginAttemptTracker(**kwargs)


def test_tampered_rows_do_not_crash_or_fake():
    t = LoginAttemptTracker(max_attempts=2)
    now = time.time()
    fake = LoginAttempt("u", "1.1.1.1", False, now, AuthMethod.PASSWORD)
    fake.success = "false"
    nan_row = LoginAttempt("u", "1.1.1.1", False, now, AuthMethod.PASSWORD)
    nan_row.timestamp = math.nan
    dict_row = LoginAttempt("u", "1.1.1.1", False, now, AuthMethod.PASSWORD)
    dict_row.timestamp = {"s": "SECRET"}
    real = LoginAttempt("u", "1.1.1.1", False, now, AuthMethod.PASSWORD)
    t._user_attempts["u"] = [fake, nan_row, dict_row, "garbage-row", real]
    # Only the real failure with a real timestamp counts.
    assert t.get_remaining_attempts("u") == 1
    t.cleanup_old()
    t._user_lockouts["u"] = math.inf
    assert t.is_locked_out("u") is False
    t._user_lockouts["u"] = {"s": "SECRET"}
    assert t.is_locked_out("u") is False
    t._user_lockouts["u"] = now + 600
    assert t.is_locked_out("u") is True


def test_login_attempt_construction_judged():
    with pytest.raises(ValueError):
        LoginAttempt({"x": 1}, "1.1.1.1", False, time.time(),
                     AuthMethod.PASSWORD)
    with pytest.raises(ValueError):
        LoginAttempt("u", "1.1.1.1", "false", time.time(),
                     AuthMethod.PASSWORD)
    with pytest.raises(ValueError):
        LoginAttempt("u", "1.1.1.1", False, math.inf,
                     AuthMethod.PASSWORD)
    ok = LoginAttempt("u", "1.1.1.1", False, time.time(),
                      AuthMethod.PASSWORD, reason="bad password")
    assert ok.success is False


def test_normal_lockout_still_works():
    t = LoginAttemptTracker(max_attempts=3, lockout_duration=60)
    r = t.record_attempt(True, user_id="user1", ip_address="1.2.3.4")
    assert r.success is True and r.status is AuthStatus.SUCCESS
    for _ in range(3):
        t.record_attempt(False, user_id="user1", ip_address="1.2.3.4")
    assert t.is_locked_out(user_id="user1") is True
    t.reset_attempts(user_id="user1", ip_address="1.2.3.4")
    assert t.is_locked_out(user_id="user1") is False
