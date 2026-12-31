"""DR-readiness judgement sole authority is the TS
core (dual210 A): src/backup/dr_readiness.py judges
through sidecar/src/dr-readiness-judgement.ts via
the resident test transport injected in conftest;
only typed facts (kind, probe outcomes, exact
numeric facts) cross IPC -- the status payload
itself never does -- and a core outage fails
closed.
"""
from __future__ import annotations

import pytest

import src.dual_engine.dr_readiness_judgement as contract
from src.backup.dr_readiness import assess_dr_readiness


def test_ready_only_when_local_and_offsite():
    result = assess_dr_readiness(
        {"latest": {"timestamp": 3600.0, "encrypted": True}},
        now=7200.0, restore_drill_ok=True,
        offsite_configured=True)
    assert result["local_ready"] is True
    assert result["ready"] is True
    assert result["findings"] == []
    assert result["offsite"]["action"] == "none"
    assert result["offsite"]["uploaded"] is False


def test_no_backup_and_unverified_and_offsite():
    result = assess_dr_readiness({}, now=0.0)
    assert result["local_ready"] is False
    assert result["ready"] is False
    assert [f["kind"] for f in result["findings"]] == [
        "no_local_backup",
        "restore_drill_unverified",
        "offsite_not_configured",
    ]
    assert result["offsite"]["action"] == (
        "hughes_approval_required")


def test_stale_and_unencrypted_are_high():
    result = assess_dr_readiness(
        {"latest": {"timestamp": 0, "encrypted": False}},
        now=3600.0 * 100, restore_drill_ok=True,
        offsite_configured=True)
    assert [f["kind"] for f in result["findings"]] == [
        "stale_backup", "unencrypted_backup"]
    assert result["findings"][0]["detail"] == (
        "最近备份已 100.0 小时（上限 48.0 小时）")
    assert result["local_ready"] is False
    assert result["ready"] is False


def test_status_must_be_dict():
    with pytest.raises(
            ValueError,
            match="dr readiness needs a status dict"):
        assess_dr_readiness([], now=0.0)  # type: ignore[arg-type]


def test_core_outage_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.SidecarUnavailableError):
        assess_dr_readiness({}, now=0.0)
