"""psutil 主机/进程指标唯一权威等价/负测（全球扩展第二十批分片B）。

旧面五处手写回退与 psutil 并存：resource_steward loadavg+/proc/meminfo
（缺一维编造 0.0）、system_health /proc/stat+meminfo、memory_watchdog
/proc/self/status+getrusage（Windows 无 /proc 且无 resource 模块时
ImportError 逃逸、macOS ru_maxrss 单位为字节却按 KB 乘 1024）、
observability metrics sysconf/meminfo/getrusage/os.times（峰值冒充现值、
进程 CPU 冒充主机 CPU）、cli health getrusage。新面单出口
src/common/system_metrics 全委托 psutil（已直接声明、锁在册），
非法读数 fail-closed，调用方按既有契约报不可用、绝不编数。
"""
from __future__ import annotations

import math
import sys
import types
from pathlib import Path

import pytest

from src.common.system_metrics import (
    SystemMetricsUnavailable,
    cpu_memory_percent,
    cpu_percent,
    process_memory_percent,
    process_rss_bytes,
)

ROOT = Path(__file__).resolve().parents[1]


def _fake_psutil(monkeypatch, *, cpu=42.5, mem_pct=61.25, rss=123456789,
                 total=9876543210):
    fake = types.ModuleType("psutil")
    fake.cpu_percent = lambda interval=None: cpu
    fake.virtual_memory = lambda: types.SimpleNamespace(
        percent=mem_pct, total=total)
    fake.Process = lambda pid=None: types.SimpleNamespace(
        memory_info=lambda: types.SimpleNamespace(rss=rss))
    monkeypatch.setitem(sys.modules, "psutil", fake)
    return fake


def test_real_readings_in_range():
    cpu, mem = cpu_memory_percent(interval=0.05)
    assert 0.0 <= cpu <= 100.0
    assert 0.0 < mem <= 100.0
    assert process_rss_bytes() > 0
    assert 0.0 < process_memory_percent() <= 100.0
    assert 0.0 <= cpu_percent(interval=0.05) <= 100.0


def test_fake_psutil_exact_values(monkeypatch):
    _fake_psutil(monkeypatch)
    assert cpu_memory_percent(interval=0.1) == (42.5, 61.25)
    assert cpu_percent() == 42.5
    assert process_rss_bytes() == 123456789
    assert process_rss_bytes(4321) == 123456789
    assert process_memory_percent() == pytest.approx(
        123456789 / 9876543210 * 100.0)


def test_percent_over_100_clamped_to_contract(monkeypatch):
    _fake_psutil(monkeypatch, cpu=137.0, mem_pct=100.4)
    assert cpu_memory_percent() == (100.0, 100.0)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0, "42", None, True])
def test_bad_cpu_percent_fail_closed(monkeypatch, bad):
    _fake_psutil(monkeypatch, cpu=bad)
    with pytest.raises(SystemMetricsUnavailable):
        cpu_percent()


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -0.1, "61", None])
def test_bad_memory_percent_fail_closed(monkeypatch, bad):
    _fake_psutil(monkeypatch, mem_pct=bad)
    with pytest.raises(SystemMetricsUnavailable):
        cpu_memory_percent()


@pytest.mark.parametrize("bad_rss", [-1, 1.5, "123", None, True, float("nan")])
def test_bad_rss_fail_closed(monkeypatch, bad_rss):
    _fake_psutil(monkeypatch, rss=bad_rss)
    with pytest.raises(SystemMetricsUnavailable):
        process_rss_bytes()


@pytest.mark.parametrize("bad_total", [0, -5, float("nan"), "9", None])
def test_bad_total_fail_closed(monkeypatch, bad_total):
    _fake_psutil(monkeypatch, total=bad_total)
    with pytest.raises(SystemMetricsUnavailable):
        process_memory_percent()


@pytest.mark.parametrize("bad_pid", [0, -1, 1.5, "123", True])
def test_bad_pid_rejected(bad_pid):
    with pytest.raises(ValueError):
        process_rss_bytes(bad_pid)


@pytest.mark.parametrize("bad_interval", [-0.1, float("nan"), float("inf"), "0.1", True, 3600])
def test_bad_interval_rejected(bad_interval):
    with pytest.raises(ValueError):
        cpu_percent(interval=bad_interval)
    with pytest.raises(ValueError):
        cpu_memory_percent(interval=bad_interval)


def test_missing_psutil_import_error_not_handwritten_fallback(monkeypatch):
    monkeypatch.setitem(sys.modules, "psutil", None)
    with pytest.raises(ImportError):
        cpu_memory_percent()


def test_psutil_error_wrapped_unavailable(monkeypatch):
    fake = _fake_psutil(monkeypatch)

    def _boom(interval=None):
        raise RuntimeError("psutil exploded")

    fake.cpu_percent = _boom
    with pytest.raises(SystemMetricsUnavailable):
        cpu_percent()


def test_watchdog_rss_survives_no_proc(monkeypatch):
    """Windows 形状：无 /proc 时 RSS 仍真读（旧面 ImportError 逃逸）。"""
    import builtins

    from src.gateway.memory_watchdog import read_rss_bytes

    real_open = builtins.open

    def fake_open(path, *args, **kwargs):
        if str(path).startswith("/proc"):
            raise OSError("no proc")
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", fake_open)
    monkeypatch.setitem(sys.modules, "resource", None)
    # psutil 本身在 Linux 读 /proc，故注入假 psutil 证委托单出口：
    # 旧面在此形状下 ImportError 逃逸，新面返回 psutil 读数。
    _fake_psutil(monkeypatch, rss=424242)
    assert read_rss_bytes() == 424242


def test_caller_contracts_preserved():
    from src.cli.health_commands import CliHealthStatus, _probe_process
    from src.gateway.system_health import _cpu_memory
    from src.observability.metrics import MetricCollector

    cpu, mem = _cpu_memory()
    assert 0.0 <= cpu <= 100.0
    assert 0.0 < mem <= 100.0
    snap = MetricCollector().collect_snapshot()
    assert 0.0 <= snap["cpu_usage_percent"] <= 100.0
    assert 0.0 < snap["memory_usage_percent"] <= 100.0
    probe = _probe_process()
    assert probe.status is CliHealthStatus.HEALTHY
    assert "RSS" in probe.message


_SURFACES = [
    "src/ai/resource_steward.py",
    "src/gateway/system_health.py",
    "src/gateway/memory_watchdog.py",
    "src/observability/metrics.py",
    "src/cli/health_commands.py",
]


@pytest.mark.parametrize("rel", _SURFACES)
def test_surfaces_delegate_single_exit_no_handwritten_sampling(rel):
    text = (ROOT / rel).read_text(encoding="utf-8")
    assert "system_metrics" in text, rel
    for banned in ("/proc/meminfo", "/proc/stat", "/proc/self/status",
                   "getloadavg", "getrusage", "os.times", "sysconf",
                   "_sample_stdlib", "_cpu_via_proc", "_memory_via_proc",
                   "_system_memory_total_bytes"):
        assert banned not in text, (rel, banned)
