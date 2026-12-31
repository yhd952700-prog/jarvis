"""health-check-b guards: persistence counters + system-health shapes."""
import asyncio
import math
import threading

from src.gateway import system_health as sh
from src.security.persistence_health import (
    PersistenceHealth, PersistenceHealthMixin,
    resolve_persistence_health as resolve, unaccounted_loss as loss)


def test_persistence_garbage_counters_alert_never_crash_or_fake_healthy():
    for bad in (None, "7", True, 1.5, float("nan"), float("inf"),
                {"s": "SECRET"}, [1]):
        assert resolve(bad, 0, 1) is PersistenceHealth.TRUNCATED
        assert resolve(10, bad, 5) is PersistenceHealth.TRUNCATED
        assert resolve(10, 0, bad) is PersistenceHealth.TRUNCATED
        assert loss(bad, 0, 1) == 0
    # documented rollback clamp preserved
    assert resolve(-1, -1, -1) is PersistenceHealth.IDLE
    assert resolve(10, 0, 9) is PersistenceHealth.TRUNCATED
    assert resolve(5, 0, 5) is PersistenceHealth.EXPECTED_EVICTION


def test_unaccounted_loss_clamps_negative_components():
    assert loss(10, -5, 3) == 7
    assert loss(10, 0, -3) == 10
    assert loss(10, 0, 9) == 1


def test_mixin_tampered_buffer_or_lock_alerts_never_crashes():
    class M(PersistenceHealthMixin):
        _persistence_buffer_attr = "_events"

    m = M()
    m._lock = threading.Lock()
    m._entries_ever_written = 3
    m._dropped_count = 0
    m._hwm_at_epoch_start = 0
    for buf in ("abc", b"ab", {"a": 1}, 5, None):
        m._events = buf
        assert m.persistence_health() is PersistenceHealth.TRUNCATED
    m._events = [1, 2, 3]
    assert m.persistence_health() is PersistenceHealth.EXPECTED_EVICTION
    m._lock = object()
    assert m.persistence_health() is PersistenceHealth.TRUNCATED


def test_cpu_memory_garbage_reads_unavailable(monkeypatch):
    import src.common.system_metrics as sm
    for pair in ((float("nan"), 250.0), ("ab"), (True, 50.0), None, (50.0,)):
        monkeypatch.setattr(sm, "cpu_memory_percent",
                            lambda interval=None, p=pair: p)
        cpu, mem = sh._cpu_memory()
        assert cpu == -1.0 or 0.0 <= cpu <= 100.0
        assert mem == -1.0 or 0.0 <= mem <= 100.0
        assert math.isfinite(cpu) and math.isfinite(mem)
    monkeypatch.setattr(sm, "cpu_memory_percent",
                        lambda interval=None: (12.34, 56.78))
    assert sh._cpu_memory() == (12.3, 56.8)


def test_disk_garbage_reads_unavailable(monkeypatch):
    class U:
        def __init__(s, t, u, f): s.total, s.used, s.free = t, u, f
    for usage in (U(100, 250, -5), U("x", 1, 1), U(0, 0, 0),
                  U(100, float("nan"), 1), U(True, 1, 1), None):
        monkeypatch.setattr(sh.shutil, "disk_usage", lambda p, u=usage: u)
        assert sh._disk() == (-1.0, -1.0)
    monkeypatch.setattr(sh.shutil, "disk_usage",
                        lambda p: U(200 * 1024 ** 3, 50 * 1024 ** 3, 150 * 1024 ** 3))
    assert sh._disk() == (25.0, 150.0)


def test_readiness_cache_tamper_never_crashes_or_echoes(monkeypatch):
    key = sh._readiness_wiring_key(sh._readiness_kwargs(None))
    saved = dict(sh._readiness_cache)
    try:
        sh._readiness_cache.update(
            at={"s": "SECRET"}, status={"s": "SECRET"},
            key=key, seq={"x": 1})
        out = asyncio.run(sh._readiness_overall(None))
        assert out in ("ok", "degraded")
        assert "SECRET" not in out
        import time
        sh._readiness_cache.update(
            at=time.monotonic(), status={"s": "SECRET"}, key=key, seq=0)
        assert asyncio.run(sh._readiness_overall(None)) == "degraded"
    finally:
        sh._readiness_cache.clear()
        sh._readiness_cache.update(saved)


def test_gateway_port_ascii_bounded_and_data_dir_failure_falls_back(
        monkeypatch, tmp_path):
    (tmp_path / "gateway.port").write_text("٨٠٨٠", encoding="utf-8")
    monkeypatch.setattr(sh, "_data_dir", lambda: tmp_path)
    monkeypatch.setenv("PORT", "9090")
    assert sh._gateway_port() == 9090
    (tmp_path / "gateway.port").write_text("9" * 100000, encoding="utf-8")
    assert sh._gateway_port() == 9090
    (tmp_path / "gateway.port").write_text("1234\n", encoding="utf-8")
    assert sh._gateway_port() == 1234

    def boom():
        raise RuntimeError("SECRET path")
    monkeypatch.setattr(sh, "_data_dir", boom)
    assert sh._gateway_port() == 9090
    assert sh._disk() == (-1.0, -1.0)
