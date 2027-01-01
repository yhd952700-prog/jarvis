"""Lease-check-b guards: residual lease shapes fail closed (20261227)."""

import pytest

from src.computer.terminal.vault_provider import VaultSecretLease
from src.dual_engine.computer import (
    ComputerContractError, ComputerRecoveryClient, SidecarUnavailableError)
from src.gateway.tasks_api import _DispatchLeaseRenewer, _heartbeat_interval_seconds
from src.tasks.local_scheduler import LocalScheduler


def _scheduler(tmp_path, **kw):
    return LocalScheduler(db_path=str(tmp_path / "s.db"), **kw)


def test_scheduler_force_false_string_never_steals_live_lease(tmp_path):
    from datetime import datetime, timedelta, timezone

    s = _scheduler(tmp_path, owner="host-a")
    # Live lease: sane near-future ISO stamps (a year-2999/no-T row
    # is garbage stock and dead-letters before lease judgement).
    future = (datetime.now(timezone.utc)
              + timedelta(days=1)).isoformat()
    s._conn.execute(
        "INSERT INTO local_jobs (job_key,job_name,payload,status,run_at,"
        "attempts,max_attempts,reentrant,lease_expires_at,lease_token,"
        "created_at,updated_at) VALUES ('k','j','{}','running',"
        "?,0,3,1,?,'tok','2026-01-01','2026-01-01')",
        (future, future))
    s._conn.commit()
    for bad in ("false", 1, ["x"], None):
        assert s.recover_expired_leases(force=bad) == 0
    assert s._conn.execute(
        "SELECT status FROM local_jobs").fetchone()[0] == "running"
    # fence clause: container token matches nothing, never binds/crashes
    assert s._complete(1, {}, lease_token={"token": "SECRET"}) is False
    assert s._conn.execute(
        "SELECT status FROM local_jobs").fetchone()[0] == "running"


def test_scheduler_owner_judged_and_status_honest(tmp_path):
    for bad in ({"token": "SECRET"}, "a\nb", "x" * 300, 123):
        with pytest.raises(ValueError):
            _scheduler(tmp_path, owner=bad)
    from datetime import datetime, timedelta, timezone

    s = _scheduler(tmp_path, owner="host-a")
    future = (datetime.now(timezone.utc)
              + timedelta(days=1)).isoformat()
    s._conn.execute(
        "INSERT INTO local_scheduler_host_lease"
        " (id,owner,token,heartbeat_at,expires_at)"
        " VALUES (1,'other','othertok','2026-01-01',?)", (future,))
    s._conn.commit()
    s._host_lease_token = "mytok"
    status = s.host_lease_status()
    assert status["held_by_self"] is False
    s._host_lease_token = "othertok"
    assert s.host_lease_status()["held_by_self"] is True
    # expired row held by self token reads not held
    s._conn.execute(
        "UPDATE local_scheduler_host_lease SET expires_at='2000-01-01'")
    s._conn.commit()
    assert s.host_lease_status()["held_by_self"] is False


def test_dispatch_renewer_interval_and_identity_judged(monkeypatch):
    monkeypatch.setenv("JARVIS_DISPATCH_HEARTBEAT_SECONDS", "nan")
    assert _heartbeat_interval_seconds() == 300.0
    monkeypatch.setenv("JARVIS_DISPATCH_HEARTBEAT_SECONDS", "inf")
    assert _heartbeat_interval_seconds() == 300.0
    for bad in ("x", float("nan"), float("inf"), -5, 0, {"a": 1}, True):
        r = _DispatchLeaseRenewer("run1", "sp", interval=bad)
        assert 0.01 <= r._interval <= 600.0
    r = _DispatchLeaseRenewer({"token": "SECRET"}, "sp", interval=0.01)
    assert not r._run_id
    r.start()
    assert r._thread is None


def _client(result):
    c = ComputerRecoveryClient.__new__(ComputerRecoveryClient)
    c._transport = lambda req: {"ok": True, "result": result}
    return c


def test_dual_lease_wrapper_garbage_fail_closed():
    c = _client({"allowed": True})
    with pytest.raises(ComputerContractError):
        c.lease_decide({"x": 1}, "sp", {})
    c = _client({"nope": {"token": "SECRET"}})
    with pytest.raises(SidecarUnavailableError) as exc:
        c.lease_decide("lease_acquire", "sp", {})
    assert "SECRET" not in str(exc.value)
    for bad in ({"expiresAtMs": "123"}, {"expiresAtMs": True},
                {"expiresAtMs": 1.9}, {"expiresAtMs": float("nan")},
                {"expiresAtMs": -5}, "garbage", {}):
        with pytest.raises(SidecarUnavailableError):
            _client(bad).lease_renew("sp", {}, 1000)
    assert _client({"expiresAtMs": 123}).lease_renew("sp", {}, 1000) == 123
    assert _client({"expiresAtMs": None}).lease_renew("sp", {}, 1000) is None
    for bad_leases in ("abc", [{"a": 1}, "x"], None, 123):
        with pytest.raises(ComputerContractError):
            _client({}).lease_check("sp", bad_leases, "cid", "bot", 1000)
    with pytest.raises(SidecarUnavailableError):
        _client({"lease": "garbage"}).lease_release("sp", {}, 1000)


def test_desktop_assert_lease_garbage_denied_not_crash():
    from src.ai.desktop_control.service import (
        DesktopSessionService, SpaceDesktopDisabledError)
    svc = DesktopSessionService.__new__(DesktopSessionService)
    svc._computer_registry = None
    for sess in ({}, "x", None, {"computer_id": "c"},
                 {"computer_id": {"t": "SECRET"}, "space_id": "s",
                  "bot_key": "b"},
                 {"computer_id": "c", "space_id": "s",
                  "bot_key": "b", "lease_fence": "false"}):
        with pytest.raises(SpaceDesktopDisabledError):
            svc._assert_lease(sess)


def test_vault_lease_agent_and_close_retry(monkeypatch):
    with pytest.raises(ValueError):
        VaultSecretLease({"A": "s"}, ["claim1"], {"token": "SECRET"})
    v = VaultSecretLease({"A": "s"}, ["claim1", "claim1"], "bot1")
    assert v._claim_ids == ["claim1"]
    calls = []

    def boom(ids, agent_id=""):
        calls.append(list(ids))
        raise RuntimeError("boom")

    monkeypatch.setattr(
        "src.ai.vault_runtime.complete_vault_claims", boom)
    with pytest.raises(RuntimeError):
        v.close()
    assert v.env == {}
    # retryable: second close tries complete again, not stuck closed
    with pytest.raises(RuntimeError):
        v.close()
    assert len(calls) == 2
    monkeypatch.setattr(
        "src.ai.vault_runtime.complete_vault_claims",
        lambda ids, agent_id="": calls.append(list(ids)))
    v.close()
    assert v._claim_ids == []
