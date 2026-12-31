"""Duration sweep 2026-12-26: durations must fail closed, never lie/crash.

Root trap: max(low, min(high, nan)) and friends -- NaN comparisons are
all False, so clamps silently pick an endpoint (often the dangerous
one: longest TTL, shortest retention, busiest poll).
"""
import math

import pytest

NAN = float("nan")
INF = float("inf")


def test_duration_authority():
    from src.common.duration_value import (
        bounded_duration,
        clamped_duration,
        duration_or_default,
    )

    assert bounded_duration(60, low=1, high=3600) == 60.0
    assert bounded_duration("60", low=1, high=3600) == 60.0
    for bad in (NAN, INF, -INF, -1, 0, 3601, True, False, "bad", None):
        assert bounded_duration(bad, low=1, high=3600) is None
    assert duration_or_default(NAN, 30, low=1, high=3600) == 30.0
    assert clamped_duration(99999, default=30, low=1, high=3600) == 3600.0
    assert clamped_duration(-5, default=30, low=1, high=3600) == 1.0
    # Old max(1.0, min(900.0, nan)) == 900.0: longest confirmation TTL.
    assert clamped_duration(NAN, default=30, low=1, high=900) == 30.0
    assert clamped_duration(INF, default=30, low=1, high=900) == 30.0
    assert clamped_duration(True, default=30, low=1, high=900) == 30.0


def test_env_duration_authority_nonfinite(monkeypatch):
    from src.common.env_parse import (
        env_clamped_float,
        env_float,
        env_int,
        env_interval_seconds,
        env_positive_float,
    )

    for raw in ("nan", "inf", "-inf"):
        monkeypatch.setenv("JARVIS_TEST_DUR", raw)
        assert env_float("JARVIS_TEST_DUR", 42.0) == 42.0
        assert env_positive_float("JARVIS_TEST_DUR", 42.0) == 42.0
        assert env_clamped_float("JARVIS_TEST_DUR", 42.0, 1.0) == 42.0
        with pytest.raises(ValueError):
            env_interval_seconds("JARVIS_TEST_DUR", 42.0, 1.0)
    monkeypatch.setenv("JARVIS_TEST_DUR", "inf")
    assert env_int("JARVIS_TEST_DUR", 7, parse_float=True) == 7
    monkeypatch.setenv("JARVIS_TEST_DUR", "nan")
    assert env_int("JARVIS_TEST_DUR", 7, parse_float=True) == 7


def test_claim_sweeper_env_retention_nonfinite(monkeypatch):
    from src.permission_center import claim_sweeper as cs
    from src.permission_center.store import (
        DEFAULT_AUDIT_RETENTION_DAYS,
        DEFAULT_CLAIM_RETENTION_DAYS,
    )

    for raw in ("nan", "inf", "-inf"):
        monkeypatch.setenv(cs.ENV_RETENTION_DAYS, raw)
        monkeypatch.setenv(cs.ENV_AUDIT_RETENTION_DAYS, raw)
        monkeypatch.setenv(cs.ENV_INTERVAL, raw)
        # NaN used to become the floor (1d/30d): evidence purged early.
        assert cs.retention_days() == DEFAULT_CLAIM_RETENTION_DAYS
        assert cs.audit_retention_days() == DEFAULT_AUDIT_RETENTION_DAYS
        assert cs.sweep_interval_seconds() == 30.0
    monkeypatch.setenv(cs.ENV_RETENTION_DAYS, "0")
    assert cs.retention_days() == 1.0  # documented floor still applies


def test_permission_store_purge_invalid_retention_deletes_nothing(tmp_path):
    from src.permission_center.store import PermissionCenterStore

    store = PermissionCenterStore(str(tmp_path / "p.db"))
    for bad in (NAN, INF, -1.0, True, "bad"):
        with pytest.raises(ValueError):
            store.purge_terminal_claims(retention_days=bad)
        with pytest.raises(ValueError):
            store.purge_audit_events(retention_days=bad)


def test_permission_lease_and_timeout_bounded(tmp_path):
    from src.permission_center.service import PermissionCenterService

    from src.permission_center.store import PermissionCenterStore
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "p.db")),
        agent_exists=lambda _a: True)
    req = svc.create_approval_request(
        "bot1", "t", timeout_seconds=10**12)
    # Approval must not live effectively forever / crash timedelta.
    from datetime import datetime, timezone
    exp = datetime.fromisoformat(req["expires_at"])
    delta = (exp - datetime.now(timezone.utc)).total_seconds()
    assert 0 < delta <= 31 * 86400


def test_confirm_ttl_nan_not_longest(tmp_path):
    from src.automation.confirm import (
        MAX_CONFIRMATION_TTL_SECONDS,
        SqliteConfirmationBroker,
    )

    q = SqliteConfirmationBroker(str(tmp_path / "c.db"), clock=lambda: 1000.0)
    ticket = q.issue(principal="hughes", principal_kind="human",
                     session_id="s", step_no=1, action_fingerprint="f",
                     preview="p", ttl_seconds=NAN)
    assert ticket.expires_at - 1000.0 < MAX_CONFIRMATION_TTL_SECONDS
    ticket = q.issue(principal="hughes", principal_kind="human",
                     session_id="s", step_no=2, action_fingerprint="f",
                     preview="p", ttl_seconds="bad")
    assert ticket.expires_at > 1000.0


def test_host_approval_ttl_validated():
    from src.ai.host_command.approval import ApprovalInterface

    for bad in (NAN, INF, -1, 0, True, "bad"):
        with pytest.raises(ValueError):
            ApprovalInterface(ttl_seconds=bad)


def test_inbox_dedupe_corrupt_ttl_fail_closed():
    from src.gateway.inbox_store import _entry_live

    now = 10000.0
    # Corrupt stored ttl/seen_at must not crash nor allow replay.
    assert _entry_live({"seen_at": now, "ttl": "bad",
                        "state": "committed"}, now) is True
    assert _entry_live({"seen_at": "bad", "ttl": 60,
                        "state": "committed"}, now) is True
    assert _entry_live({"seen_at": now, "ttl": NAN,
                        "state": "committed"}, now) is True
    # Inf ttl must not pin dedupe forever: falls back to default window.
    assert _entry_live({"seen_at": 0, "ttl": INF,
                        "state": "committed"}, now + 10**7) is False


def test_oauth_expires_in_nonfinite_no_crash():
    # Exercise the exact boundary via a fake transport is heavy; the
    # helper must exist and classify upstream values.
    from src.model_hub.oauth import _expires_in_seconds

    assert _expires_in_seconds(3600) == 3600
    for bad in (NAN, INF, -INF, -1, 0, True, "3600", None, 10**30):
        assert _expires_in_seconds(bad) is None


def test_jwt_ttl_nonfinite_not_max_or_crash():
    from src.security.jwt_handler import JWTHandler, TokenType

    handler = JWTHandler(algorithm="HS256",
                         secret_key="test-secret-32-bytes-long-string123")
    handler.access_ttl = 900
    handler.refresh_ttl = 86400
    for bad in (NAN, INF, True, "bad"):
        _, payload = handler.create_token(
            "user1", TokenType.ACCESS, ttl=bad)
        assert payload.exp - payload.iat == 900


def test_resident_pump_poll_interval_no_busy_loop():
    from src.ai.resident_pump import ResidentPump

    pump = ResidentPump("bot1", queue=object(), ledger=None,
                        executor=None, poll_interval=0,
                        approval_poll_interval=NAN)
    assert pump.poll_interval >= 0.05
    assert math.isfinite(pump.approval_poll_interval)
    assert pump.approval_poll_interval >= 0.05


def test_avatar_ttl_retention_finite(tmp_path):
    from src.avatar_state.engine import AvatarStateEngine
    from src.avatar_state.persistence import AvatarStateStore

    for bad in (NAN, INF, True):
        with pytest.raises(ValueError):
            AvatarStateEngine(completed_ttl_seconds=bad)
        with pytest.raises(ValueError):
            AvatarStateEngine(event_ttl_seconds=bad)
        with pytest.raises(ValueError):
            AvatarStateStore(str(tmp_path / "a.db"),
                             retention_seconds=bad)


def test_checkpointer_interval_finite_positive():
    from src.reliability.checkpointer import BackgroundVerifier

    for bad in (NAN, INF, -1, 0, True):
        with pytest.raises(ValueError):
            BackgroundVerifier(lambda: None, incremental_interval_sec=bad)


def test_local_scheduler_durations_validated(tmp_path):
    from src.tasks.local_scheduler import LocalScheduler

    for kwargs in ({"lease_seconds": NAN}, {"lease_seconds": -1},
                   {"host_lease_seconds": INF},
                   {"job_timeout_seconds": NAN}):
        with pytest.raises(ValueError):
            LocalScheduler(str(tmp_path / "s.db"), **kwargs)
    sched = LocalScheduler(str(tmp_path / "s2.db"))
    for bad in (NAN, INF, -1, True, 10**12):
        with pytest.raises(ValueError):
            sched.enqueue("job", payload={}, delay_seconds=bad)
        with pytest.raises(ValueError):
            sched.redrive_dead_letter(1, delay_seconds=bad)


def test_paperclip_lease_clamped():
    from src.integrations.paperclip.task_dispatch import _lease_seconds

    assert _lease_seconds(120) == 120.0
    assert _lease_seconds(NAN) >= 1.0
    assert _lease_seconds(INF) <= 86400.0
    assert _lease_seconds(10**12) <= 86400.0
    assert _lease_seconds(True) >= 1.0


def test_rate_limiter_idle_ttl_finite():
    from src.gateway.rate_limiter import RateLimiter

    for bad in (NAN, INF, True):
        limiter = RateLimiter(idle_ttl_seconds=bad)
        assert math.isfinite(limiter._idle_ttl)
        assert limiter._idle_ttl >= 60.0


def test_provider_cooldown_finite():
    from src.ai.providers import ProviderHealthRegistry

    tracker = ProviderHealthRegistry(
        base_cooldown_seconds=NAN, max_cooldown_seconds=INF)
    assert math.isfinite(tracker._base_cooldown)
    assert tracker._base_cooldown > 0
    assert math.isfinite(tracker._max_cooldown)


def test_context_store_explicit_ttl_clamped(tmp_path):
    from src.ai.context_compression import SpaceOriginalStore

    store = SpaceOriginalStore(base=tmp_path, ttl_seconds=INF)
    assert 60 <= store._ttl <= 30 * 24 * 3600
    store = SpaceOriginalStore(base=tmp_path, ttl_seconds=-5)
    assert store._ttl >= 60


def test_alert_rule_stored_durations_sanitized():
    from src.observability.alerts.models import AlertRule

    rule = AlertRule.from_dict({
        "id": "r1", "name": "n", "metric_name": "cpu",
        "threshold": {"duration": NAN, "timeout": INF},
        "evaluation_interval": -5,
    })
    assert math.isfinite(rule.threshold.duration)
    assert rule.threshold.duration >= 0
    assert math.isfinite(rule.threshold.timeout)
    assert rule.evaluation_interval >= 1.0
