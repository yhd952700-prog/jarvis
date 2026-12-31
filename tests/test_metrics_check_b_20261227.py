"""metrics-check-b 20261227 guards: system_metrics error echo +
audit_metrics astronomical counts (residual faces)."""
from __future__ import annotations

import sys
import types

import pytest

import src.common.system_metrics as sm

SECRET = {"token": "SECRET123"}


def _judge_action(monkeypatch, action):
    monkeypatch.setattr(sm, "_judge", lambda p, e: {"action": action})


def test_interval_pid_container_secret_not_echoed(monkeypatch):
    _judge_action(monkeypatch, "raise_interval_type")
    with pytest.raises(ValueError) as exc:
        sm._check_interval(SECRET)
    assert "SECRET123" not in str(exc.value)
    _judge_action(monkeypatch, "raise_pid_type")
    with pytest.raises(ValueError) as exc:
        sm._check_pid(SECRET)
    assert "SECRET123" not in str(exc.value)
    _judge_action(monkeypatch, "raise_interval_range")
    with pytest.raises(ValueError) as exc:
        sm._check_interval("x" * 100000)
    assert len(str(exc.value)) < 200


def test_percent_sample_unexpected_secret_not_echoed(monkeypatch):
    _judge_action(monkeypatch, "raise_not_numeric")
    with pytest.raises(sm.SystemMetricsUnavailable) as exc:
        sm._percent(SECRET, "cpu_percent")
    assert "SECRET123" not in str(exc.value)
    _judge_action(monkeypatch, "raise_sample")
    with pytest.raises(sm.SystemMetricsUnavailable) as exc:
        sm._sample_verdict("cpu_percent", RuntimeError("boom SECRET123"))
    assert "SECRET123" not in str(exc.value)
    assert "RuntimeError" in str(exc.value)
    err = sm._unexpected("interval", {"action": SECRET})
    assert "SECRET123" not in str(err)


def _fake_psutil(monkeypatch, rss, total):
    fake = types.ModuleType("psutil")
    fake.Process = lambda pid=None: types.SimpleNamespace(
        memory_info=lambda: types.SimpleNamespace(rss=rss))
    fake.virtual_memory = lambda: types.SimpleNamespace(total=total)
    monkeypatch.setitem(sys.modules, "psutil", fake)


def test_rss_pair_secret_not_echoed(monkeypatch):
    _fake_psutil(monkeypatch, SECRET, SECRET)
    actions = {"pid": "none", "sample": "continue",
               "rss": "raise_rss_invalid",
               "rss_total": "raise_pair_not_integer"}
    monkeypatch.setattr(
        sm, "_judge", lambda p, e: {"action": actions[p["phase"]]})
    with pytest.raises(sm.SystemMetricsUnavailable) as exc:
        sm.process_rss_bytes()
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(sm.SystemMetricsUnavailable) as exc:
        sm.process_memory_percent()
    assert "SECRET123" not in str(exc.value)


def test_audit_astronomical_counts_garbage_not_overflow(monkeypatch):
    fake = types.ModuleType("src.kernels.audit")
    fake.audit_failure_count = lambda: 10 ** 400
    fake.audit_stats = lambda: {"total_events": 10 ** 400}
    fake.verify_audit_integrity = lambda: (True, 1)
    monkeypatch.setitem(sys.modules, "src.kernels.audit", fake)
    from src.reliability.audit_metrics import refresh_audit_metrics

    status = refresh_audit_metrics(with_integrity_check=True)
    assert status["store_reachable"] is False
    assert status["error"] == "store_error:ValueError"
    assert status["failures"] == 0
