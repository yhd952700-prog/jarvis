"""Dual-engine 243A: system-metrics judgement TS sole authority."""
from __future__ import annotations

import sys
import types

import pytest

from src.common import system_metrics as sm
from src.dual_engine.system_metrics_judgement import build_request


def _fake_psutil(monkeypatch, **attrs):
    module = types.ModuleType("psutil")
    for name, value in attrs.items():
        setattr(module, name, value)
    monkeypatch.setitem(sys.modules, "psutil", module)
    return module


def test_contract_shape():
    request = build_request("system_metrics", "global_legacy",
                            {"phase": "interval"})
    assert request["method"] == "system_metrics"
    assert request["space_id"] == "global_legacy"


def test_interval_and_percent_clamp(monkeypatch):
    seen = []

    def cpu_percent(interval=None):
        seen.append(interval)
        return 250.0

    _fake_psutil(monkeypatch, cpu_percent=cpu_percent)
    assert sm.cpu_percent() == 100.0
    assert sm.cpu_percent(0) == 100.0
    assert seen == [None, 0.0]
    for bad in (True, "1", -0.1, 60.1, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="interval"):
            sm.cpu_percent(bad)
    assert seen == [None, 0.0]  # refused before sampling


def test_sampling_failure_and_invalid_readings(monkeypatch):
    def boom(interval=None):
        raise RuntimeError("no counter")

    _fake_psutil(monkeypatch, cpu_percent=boom)
    with pytest.raises(sm.SystemMetricsUnavailable,
                       match="cpu_percent failed: no counter"):
        sm.cpu_percent()

    _fake_psutil(monkeypatch, cpu_percent=lambda interval=None: -1.0)
    with pytest.raises(sm.SystemMetricsUnavailable,
                       match=r"cpu_percent invalid: -1\.0"):
        sm.cpu_percent()

    _fake_psutil(monkeypatch, cpu_percent=lambda interval=None: "x")
    with pytest.raises(sm.SystemMetricsUnavailable,
                       match="cpu_percent not numeric"):
        sm.cpu_percent()


def test_rss_and_process_percent(monkeypatch):
    class _Proc:
        def __init__(self, pid):
            assert pid is None or pid == 7

        def memory_info(self):
            return types.SimpleNamespace(rss=250)

    _fake_psutil(
        monkeypatch, Process=_Proc,
        virtual_memory=lambda: types.SimpleNamespace(
            percent=40.0, total=1000))
    assert sm.process_rss_bytes() == 250
    assert sm.process_rss_bytes(7) == 250
    assert sm.process_memory_percent() == 25.0
    for bad_pid in (True, 0, -3, 1.5, "7"):
        with pytest.raises(ValueError, match="pid"):
            sm.process_rss_bytes(bad_pid)
