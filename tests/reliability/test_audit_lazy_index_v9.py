"""J v9: large legacy DB defers stats-index build off the startup path.

v8 measured inline build 1.5s @200k / 11.5s @500k rows of startup
stall. Now: missing index + large file -> background build, startup
returns immediately, get_stats reports stats_index building->ready;
small/fresh DBs and JARVIS_AUDIT_LAZY_INDEX=0 still build inline.
"""
from __future__ import annotations

import sqlite3
import time

import pytest

from src.kernels.audit import AuditEventType, AuditScope, AuditStore
from tests.reliability.test_audit_index_build_v8 import _legacy_db


@pytest.fixture(autouse=True)
def _no_retention_or_backup(monkeypatch):
    monkeypatch.setenv("JARVIS_AUDIT_RETENTION_ENABLED", "0")
    monkeypatch.setenv("JARVIS_AUDIT_BACKUP_ENABLED", "0")


def _index_names(path):
    conn = sqlite3.connect(path)
    try:
        return {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index'")}
    finally:
        conn.close()


def test_large_legacy_defers_build_startup_fast(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_AUDIT_LAZY_INDEX_MIN_BYTES", "1")
    path = _legacy_db(tmp_path, n=60_000)
    assert "idx_event_type_outcome" not in _index_names(path)
    t0 = time.time()
    st = AuditStore(path)
    init_elapsed = time.time() - t0
    # Startup must not pay the build; state is honest, not fake-ready
    # unless the background thread already finished.
    assert init_elapsed < 2.0, f"init took {init_elapsed:.2f}s"
    assert st.get_stats()["stats_index"] in ("building", "ready")
    assert st._wait_stats_index(60.0) == "ready"
    assert "idx_event_type_outcome" in _index_names(path)
    stats = st.get_stats()
    assert stats["stats_index"] == "ready"
    assert stats["total_events"] == 60_000
    assert sum(stats["breakdown"].values()) == 60_000
    # Appends still work after the deferred build.
    st.log_event(event_type=AuditEventType.KERNEL_IMPLEMENTATION,
                 principal_id="p", scope=AuditScope.L0, outcome="allow",
                 details={}, correlation_id="after")
    assert st.get_stats()["total_events"] == 60_001


def test_lazy_disabled_builds_inline(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_AUDIT_LAZY_INDEX", "0")
    monkeypatch.setenv("JARVIS_AUDIT_LAZY_INDEX_MIN_BYTES", "1")
    path = _legacy_db(tmp_path, n=20_000)
    st = AuditStore(path)
    assert st._stats_index_thread is None
    assert st.get_stats()["stats_index"] == "ready"
    assert "idx_event_type_outcome" in _index_names(path)


def test_fresh_db_builds_inline_ready(tmp_path):
    st = AuditStore(str(tmp_path / "fresh.db"))
    assert st._stats_index_thread is None
    assert st.get_stats()["stats_index"] == "ready"
    assert "idx_event_type_outcome" in _index_names(str(tmp_path / "fresh.db"))
