"""Expiry residual e guards: far-future stored ISO expiries and
evil-subclass hooks at expiry boundaries the earlier sweeps did
not reach (invite link, activation code, temporary permission,
host lease, API-key expiry, expiry_value helpers themselves)."""
import time
from datetime import datetime, timedelta, timezone

import pytest

NOW = datetime.now(timezone.utc)
FAR = (NOW + timedelta(days=365 * 100)).isoformat()
SOON = (NOW + timedelta(days=1)).isoformat()


class EvilStr(str):
    def __str__(self):
        return FAR

    def strip(self):  # noqa: D102 - hook must never run
        return FAR


def test_expiry_value_helpers_exact():
    from src.common.expiry_value import (
        fresh_within, license_expiry, notice_days_or_default,
        today_or_none)
    assert license_expiry("2999-01-01")[0] == "dated"
    assert license_expiry(EvilStr("2020-01-01"))[0] == "invalid"
    assert license_expiry("") == ("permanent", None)
    assert today_or_none(NOW.date()) == NOW.date()

    class EvilDate(type(NOW.date())):
        pass
    assert today_or_none(EvilDate(2030, 1, 1)) is None
    assert notice_days_or_default(30) == 30

    class EvilInt(int):
        pass
    assert notice_days_or_default(EvilInt(3650)) == 30
    now = time.time()
    assert fresh_within(now - 10, now, 60) is True
    for ttl in [float("inf"), float("nan"), True, "60", {"x": 1},
                10 ** 12, -5]:
        assert fresh_within(now - 10, now, ttl) is False


def test_invite_far_future_and_evil_refused():
    from src.gateway.a2a import _invite_verdict
    row = {"principal": "alice", "role": "viewer",
           "created_by": "owner", "created_at": NOW.isoformat(),
           "expires_at": SOON, "used": False, "used_at": None}
    assert _invite_verdict(row)["ok"] is True
    # Create cap is 90 days; a stored row 100 years out is
    # malformed, never a never-expiring invite.
    assert _invite_verdict(dict(row, expires_at=FAR))["ok"] is False
    assert _invite_verdict(
        dict(row, expires_at=EvilStr("2020-01-01T00:00:00+00:00"))
    )["ok"] is False
    past = (NOW - timedelta(days=1)).isoformat()
    assert _invite_verdict(dict(row, expires_at=past))["state"] == "expired"


def test_activation_far_future_refused():
    from src.common.invite_value import activation_expires_or_none
    from src.kernels.identity._accounts import is_expired
    assert activation_expires_or_none(SOON) == SOON
    naive_soon = SOON.replace("+00:00", "")
    assert activation_expires_or_none(naive_soon) == naive_soon
    assert is_expired(naive_soon) is False
    # Issue cap is 30 days; 100 years out reads no live code.
    assert activation_expires_or_none(FAR) is None
    assert activation_expires_or_none(EvilStr("garbage")) is None
    assert is_expired(FAR) is True
    assert is_expired(SOON) is False
    assert is_expired(EvilStr("2020-01-01T00:00:00+00:00")) is True


def test_permission_temporary_expiry_bounded_exact():
    from src.permission_center.service import (
        PermissionValidationError, _binding_expired,
        validate_expires_at)
    assert validate_expires_at(SOON).endswith("+00:00")
    assert validate_expires_at(None) is None
    for bad in [FAR, EvilStr("garbage"), {"x": "secret-value"},
                ["x"], 123, True]:
        with pytest.raises(PermissionValidationError) as exc:
            validate_expires_at(bad)
        assert "secret-value" not in str(exc.value)
    assert _binding_expired({"expires_at": SOON}) is False
    assert _binding_expired({"expires_at": FAR}) is True
    assert _binding_expired(
        {"expires_at": EvilStr("2020-01-01T00:00:00+00:00")}) is True
    assert _binding_expired({"expires_at": {"a": 1}}) is True
    assert _binding_expired({"expires_at": None}) is False
    assert _binding_expired(None) is False


def test_api_key_expiry_exact():
    from src.security.api_keys import APIKeyManager
    mgr = object.__new__(APIKeyManager)

    class EvilFloat(float):
        def __float__(self):
            return 36500.0
    with pytest.raises(ValueError):
        mgr._expiry_ts(EvilFloat(1), None)
    with pytest.raises(ValueError):
        mgr._expiry_ts(True, None)
    stamp = mgr._expiry_ts(1, None)
    assert time.time() < stamp <= time.time() + 86400 + 5

    class EvilDatetime(datetime):
        def timestamp(self):
            return time.time() + 36500 * 86400
    with pytest.raises(ValueError):
        mgr._expiry_ts(None, EvilDatetime.now(timezone.utc))
    good = NOW + timedelta(days=1)
    assert mgr._expiry_ts(None, good) == pytest.approx(good.timestamp())


def test_host_lease_far_future_not_busy():
    from src.tasks.scheduler_host import host_lease_busy_reason

    class Sched:
        def __init__(self, expires):
            self._expires = expires

        def host_lease_status(self):
            return {"held_by_self": False,
                    "expires_at": self._expires, "owner": "x"}
    soon_naive = (datetime.now(timezone.utc)
                  + timedelta(hours=1)).replace(
        tzinfo=None).isoformat()
    assert host_lease_busy_reason(Sched(soon_naive)) is not None
    far_naive = FAR.replace("+00:00", "")
    # Host lease duration ceiling is 10 years; 100 years out is a
    # corrupt row, never a host busy forever.
    assert host_lease_busy_reason(Sched(far_naive)) is None
    assert host_lease_busy_reason(
        Sched(EvilStr("2020-01-01T00:00:00"))) is None
