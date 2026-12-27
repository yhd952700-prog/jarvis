"""watch-check guard: watchdog/monitor garbage shapes fail-closed."""
import math

import pytest

from src.common import disk_pressure as dp
from src.common.disk_pressure import DiskPressureMonitor, probe_write
from src.gateway.memory_watchdog import MemoryWatchdog


def test_disk_constructor_garbage_judged(tmp_path):
    m = DiskPressureMonitor(probe_dir={"token": "x"}, interval_s=float("nan"),
                            confirm_failures="3", confirm_successes=True,
                            min_free_bytes="x", probe_fn="x",
                            on_degraded="x", on_recovered=[])
    assert isinstance(m.probe_dir, dp.Path)
    assert math.isfinite(m.interval_s) and m.interval_s > 0
    assert m.confirm_failures >= 1 and m.confirm_successes >= 1
    assert m.min_free_bytes == 0
    assert m.status()["status"] == "healthy"


def test_disk_tampered_state_no_crash_no_fake_degraded():
    m = DiskPressureMonitor(probe_fn=lambda: None)
    m._degraded = "false"
    assert m.degraded is False
    assert m.status()["status"] == "healthy"
    m.last_probe_error = {"token": "s"}
    m.min_free_bytes = "x"
    m.interval_s = "30"
    st = m.status()
    assert st["last_probe_error"] is None
    assert st["min_free_mb"] == 0.0
    assert math.isfinite(st["interval_s"])


def test_disk_tampered_streaks_and_transitions():
    def fail():
        raise OSError("full")
    m = DiskPressureMonitor(probe_fn=fail, confirm_failures=1)
    m._fail_streak = "x"
    m.degraded_transitions = {"token": "s"}
    assert m.check_once() == "degraded"
    assert m.degraded is True
    assert m.degraded_transitions == 1


def test_probe_write_garbage():
    with pytest.raises((ValueError, TypeError)):
        probe_write({"token": "x"})
    # garbage min_free reads 0, real probe still runs
    probe_write("/tmp", min_free_bytes="x")


def test_set_disk_monitor_garbage_ignored():
    dp._monitor = None
    try:
        dp.set_disk_monitor("garbage")
        assert dp._monitor is None
        assert dp.disk_status()["status"] in ("healthy", "degraded")
    finally:
        dp._monitor = None


def test_memory_tampered_restarted_false_string():
    calls = []
    w = MemoryWatchdog(rss_fn=lambda: 10**10,
                       on_restart=lambda r: calls.append(r),
                       on_flush=lambda r: None)
    w._restarted = "false"
    assert w.check_once() == "restart-confirming"
    assert w.check_once() == "restart"
    assert calls


def test_memory_tampered_counters_no_crash():
    w = MemoryWatchdog(rss_fn=lambda: 10**10,
                       on_restart=lambda r: None, on_flush=lambda r: None)
    w._restart_samples = "x"
    assert w.check_once() in ("restart-confirming", "restart")
    w2 = MemoryWatchdog(rss_fn=lambda: 2 * 1024**3,
                        on_flush=lambda r: None,
                        flush_bytes=1024**3, restart_bytes=10 * 1024**3)
    w2._last_flush_at = "x"
    assert w2.check_once() == "flush"


def test_memory_status_tampered_no_crash_no_ride():
    w = MemoryWatchdog(rss_fn=lambda: 0)
    w.warn_bytes = "x"
    w.flush_bytes = {"token": "s"}
    w.last_action = {"token": "s"}
    w.last_rss_bytes = "x"
    w.interval_s = float("nan")
    st = w.status()
    assert st["warn_mb"] > 0 and st["flush_mb"] > 0
    assert st["last_action"] == "ok"
    assert st["last_rss_mb"] == 0.0
    assert math.isfinite(st["interval_s"])
    assert st["restarted"] is False
