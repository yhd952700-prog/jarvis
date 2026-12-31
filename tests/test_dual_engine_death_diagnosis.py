"""Dual-engine 113A: death diagnosis TS sole authority."""
from __future__ import annotations

import signal

import pytest


def test_diagnose_branches():
    from src.observability.death_report import diagnose

    diag = diagnose(death_kind="signal", signal_number=signal.SIGKILL)
    assert diag["located"] is True
    assert diag["confidence"] == "certain"
    assert "unknown sender" in diag["cause"]
    assert any("dmesg" in f for f in diag["follow_up"])

    diag = diagnose(
        death_kind="vanished", rss_peak_kb=1250000, rss_limit_kb=1258291)
    assert diag["located"] is True
    assert diag["confidence"] == "probable"
    assert "OOM" in diag["cause"]

    diag = diagnose(death_kind="exit_nonzero", exit_code=3,
                    log_tail=["starting", "ok"])
    assert diag["located"] is False
    assert diag["confidence"] == "unknown"


def test_diagnose_text_stays_local_and_refills():
    from src.observability.death_report import diagnose

    diag = diagnose(
        death_kind="spawn_failed", spawn_error="[Errno 2] No such file")
    assert diag["cause"] == "spawn failed: [Errno 2] No such file"
    assert "spawn error: [Errno 2] No such file" in diag["evidence"]


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.death_diagnosis as contract
    from src.observability.death_report import diagnose

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        diagnose(death_kind="vanished")
