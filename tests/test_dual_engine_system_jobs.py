"""system job slot judgement sole authority is the TS core (172A)."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from src.dual_engine import system_jobs_judgement as contract
from src.tasks import system_jobs


def test_slot_and_keys_judged_by_ts_core():
    t0 = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
    slot = system_jobs.recovery_slot(t0, 300)
    assert system_jobs.recovery_slot_start(slot, 300) <= t0
    assert system_jobs.recovery_job_key(slot) == (
        f"jarvis.system.recovery_scan:{slot}")
    assert system_jobs.next_audit_reconciliation_run(
        datetime(2026, 12, 17, 3, 30)) == datetime(
        2026, 12, 18, 3, 30, tzinfo=UTC)
    assert system_jobs.next_redteam_selfcheck_run(
        datetime(2026, 12, 17, 4, 9)) == datetime(
        2026, 12, 17, 4, 10, tzinfo=UTC)
    assert system_jobs.audit_reconciliation_job_key(
        datetime(2026, 12, 18, 3, 30, tzinfo=UTC)) == (
        "jarvis.system.audit_reconciliation:2026-12-18")
    assert system_jobs.redteam_selfcheck_job_key(
        datetime(2026, 12, 18, 4, 10)) == (
        "jarvis.system.redteam_selfcheck:2026-12-18")
    aware = datetime(2026, 12, 17, 12, 0,
                     tzinfo=timezone(timedelta(hours=8)))
    assert system_jobs._as_utc(aware) == datetime(
        2026, 12, 17, 4, 0, tzinfo=UTC)
    assert system_jobs._as_utc(datetime(2026, 12, 17, 4, 0)) == datetime(
        2026, 12, 17, 4, 0, tzinfo=UTC)


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    now = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
    with pytest.raises(contract.SidecarUnavailableError):
        system_jobs.recovery_slot(now, 300)
    with pytest.raises(contract.SidecarUnavailableError):
        system_jobs.recovery_job_key(1)
    with pytest.raises(contract.SidecarUnavailableError):
        system_jobs.recovery_slot_start(1, 300)
    with pytest.raises(contract.SidecarUnavailableError):
        system_jobs.next_audit_reconciliation_run(now)
    with pytest.raises(contract.SidecarUnavailableError):
        system_jobs.audit_reconciliation_job_key(now)
