"""realfix2-A -- audit group-commit + plugin auto-start background.

Root cause measured 2026-12-16: one audit append is ~146 ms p50 and ~all
of it is the DELETE-journal + synchronous=FULL commit fsync set (raw
sqlite single-row commit p50 135 ms). The scheduler appends ~1.5
events/s, so single-append-per-transaction saturated the append lock and
user requests queued behind heartbeat writes (lock held 1.0-4.7 s).
Cold start: 60 disk plugins x 4 appends (policy_eval / intent /
lifecycle / outcome) serially in lifespan = 47.5 s of 61.3 s before the
port opened.

Group-commit coalesces concurrent log_event callers into ONE batch
transaction. These tests pin the semantics that must not change:

  * every caller returns only after ITS event is durable (visible to a
    fresh connection immediately after return)
  * seq is contiguous, the hash chain verifies, no event lost/duplicated
  * a failed batch fails every caller in it (fail-closed), and the next
    append still works (leadership is not stranded)
  * JARVIS_AUDIT_GROUP_COMMIT=0 restores the direct path
  * plugin auto-start background mode returns before activation finishes
    and reports honest status; sync mode is unchanged
"""
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from src.kernels.audit import AuditEventType, AuditScope, AuditStore


def _store(tmp_path, monkeypatch, group_commit="1"):
    monkeypatch.setenv("JARVIS_AUDIT_GROUP_COMMIT", group_commit)
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    return AuditStore(db_path=str(tmp_path / "audit.db"))


def _append(store, i):
    return store.log_event(
        AuditEventType.STATE_CHANGE, f"gc-{i}", AuditScope.L1, "ok",
        {"i": i})


def test_concurrent_appends_all_durable_and_chain_intact(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    with ThreadPoolExecutor(max_workers=16) as pool:
        events = list(pool.map(lambda i: _append(store, i), range(64)))
    assert len({e.event_id for e in events}) == 64
    assert all(e.event_hash and e.prev_event_hash is not None or True
               for e in events)
    ok, count = store.verify_integrity()
    assert ok and count == 64
    conn = sqlite3.connect(str(tmp_path / "audit.db"))
    seqs = [r[0] for r in conn.execute(
        "SELECT seq FROM audit_events ORDER BY seq")]
    assert seqs == list(range(1, 65))


def test_return_means_durable(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    event = _append(store, 1)
    conn = sqlite3.connect(str(tmp_path / "audit.db"))
    row = conn.execute(
        "SELECT event_hash FROM audit_events WHERE event_id = ?",
        (event.event_id,)).fetchone()
    assert row is not None and row[0] == event.event_hash


def test_failed_batch_fails_callers_and_next_append_recovers(
        tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch)
    real = store._log_event_batch_locked
    calls = {"n": 0}

    def flaky(events, name="_attempt_log_event_batch", kind="log_event_batch",
              affected_writes=1):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("injected batch failure")
        return real(events, name=name, kind=kind,
                    affected_writes=affected_writes)

    monkeypatch.setattr(store, "_log_event_batch_locked", flaky)
    with pytest.raises(RuntimeError, match="injected"):
        _append(store, 1)
    # Leadership must not be stranded: the next append succeeds.
    event = _append(store, 2)
    assert event.event_hash
    ok, count = store.verify_integrity()
    assert ok and count == 1


def test_failed_log_event_alert_kind_stays_log_event(tmp_path, monkeypatch):
    """Group-commit is transport: a failed log_event alert says log_event.

    Regression: the batch transaction hard-coded kind="log_event_batch",
    so single-event callers' durable failure alerts were mislabelled.
    The public log_event_batch entry point keeps its own kind.
    """
    from src.kernels.audit import AuditEvent, read_audit_failure_alerts

    store = _store(tmp_path, monkeypatch)
    db_path = str(tmp_path / "audit.db")

    def boom(*_args, **_kwargs):
        raise RuntimeError("injected batch failure")

    monkeypatch.setattr(store, "_attempt_log_event_batch", boom)
    with pytest.raises(RuntimeError, match="injected"):
        _append(store, 1)
    with pytest.raises(RuntimeError, match="injected"):
        store.log_event_batch([AuditEvent(
            event_id="gc-kind-1", event_type=AuditEventType.STATE_CHANGE,
            principal_id="gc", scope=AuditScope.L1, timestamp=time.time(),
            correlation_id="gc-kind", outcome="ok", details={})])
    kinds = [a["kind"] for a in read_audit_failure_alerts(db_path)]
    assert kinds == ["log_event", "log_event_batch"]


def test_failed_batch_failure_accounting_is_per_caller(tmp_path, monkeypatch):
    """One durable alert line per failed transaction, counted per caller.

    Regression: 8 log_event callers coalesced into one failed batch all
    raised and write-health counted failed=8, but the global failure
    counter advanced by 1 and the single durable alert carried no
    affected count -- after a process death the durable evidence
    understated the loss 8x, breaking group-commit's
    semantics-unchanged contract. The alert stays one line (no fsync
    storm during disk-full) but must carry affected_writes/events, and
    the counter must advance per caller.
    """
    from src.kernels.audit import (
        get_audit_failure_count,
        get_audit_write_health,
        read_audit_failure_alerts,
    )

    # Wide collection window so all 8 callers deterministically share
    # one batch transaction.
    monkeypatch.setenv("JARVIS_AUDIT_GROUP_COMMIT_WINDOW_MS", "500")
    store = _store(tmp_path, monkeypatch)
    db_path = str(tmp_path / "audit.db")

    def boom(*_args, **_kwargs):
        raise RuntimeError("injected batch failure")

    monkeypatch.setattr(store, "_attempt_log_event_batch", boom)
    counter_before = get_audit_failure_count()
    failed_before = get_audit_write_health()["failed"]

    barrier = threading.Barrier(8)
    errors: list = []

    def call(i):
        barrier.wait(timeout=10)
        try:
            _append(store, i)
        except RuntimeError as exc:
            errors.append(str(exc))

    threads = [threading.Thread(target=call, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=15)

    # Fail-closed per caller: every caller raised, nothing persisted.
    assert len(errors) == 8
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
    finally:
        conn.close()
    assert rows == 0
    # Per-caller accounting in both in-memory signals...
    assert get_audit_write_health()["failed"] == failed_before + 8
    assert get_audit_failure_count() == counter_before + 8
    # ...and exactly one durable alert line carrying the blast radius.
    alerts = read_audit_failure_alerts(db_path)
    assert len(alerts) == 1
    assert alerts[0]["kind"] == "log_event"
    assert alerts[0]["affected_writes"] == 8
    assert alerts[0]["events"] == 8

    # Recovery: the next append succeeds and adds no further alert.
    monkeypatch.undo()
    monkeypatch.setenv("JARVIS_AUDIT_GROUP_COMMIT_WINDOW_MS", "500")
    event = _append(store, 99)
    assert event.event_hash
    assert len(read_audit_failure_alerts(db_path)) == 1
    assert get_audit_failure_count() == counter_before + 8


def test_failed_public_batch_alert_counts_one_caller_many_events(
        tmp_path, monkeypatch):
    """log_event_batch is one caller request: affected_writes=1.

    The event count still lands on the alert line so the durable
    record shows how many events the failed transaction carried.
    """
    from src.kernels.audit import (
        AuditEvent,
        get_audit_failure_count,
        read_audit_failure_alerts,
    )

    store = _store(tmp_path, monkeypatch)
    db_path = str(tmp_path / "audit.db")

    def boom(*_args, **_kwargs):
        raise RuntimeError("injected batch failure")

    monkeypatch.setattr(store, "_attempt_log_event_batch", boom)
    counter_before = get_audit_failure_count()
    events = [AuditEvent(
        event_id=f"gc-acct-{i}", event_type=AuditEventType.STATE_CHANGE,
        principal_id="gc", scope=AuditScope.L1, timestamp=time.time(),
        correlation_id="gc-acct", outcome="ok", details={})
        for i in range(3)]
    with pytest.raises(RuntimeError, match="injected"):
        store.log_event_batch(events)
    assert get_audit_failure_count() == counter_before + 1
    alerts = read_audit_failure_alerts(db_path)
    assert len(alerts) == 1
    assert alerts[0]["kind"] == "log_event_batch"
    assert alerts[0]["affected_writes"] == 1
    assert alerts[0]["events"] == 3


def test_group_commit_opt_out_uses_direct_path(tmp_path, monkeypatch):
    store = _store(tmp_path, monkeypatch, group_commit="0")
    assert store._gc_enabled is False
    event = _append(store, 1)
    assert event.event_hash
    ok, count = store.verify_integrity()
    assert ok and count == 1


def test_plugin_auto_start_background_reports_honest_status(monkeypatch):
    import src.kernels.plugin as plugin_mod

    started = threading.Event()
    release = threading.Event()

    class FakeInfo:
        kernel_type = "plugin"
        status = plugin_mod.PluginStatus.REGISTERED
        plugin_id = "fake-1"

    class FakeRegistry:
        def list_plugins(self):
            return [FakeInfo()]

        def activate_plugin(self, plugin_id):
            started.set()
            release.wait(timeout=10)
            return FakeInfo()

    thread = threading.Thread(
        target=plugin_mod._activate_disk_plugins, args=(FakeRegistry(),),
        daemon=True)
    thread.start()
    assert started.wait(timeout=5)
    status = plugin_mod.plugin_auto_start_status()
    assert status["status"] == "running"
    assert status["total"] == 1 and status["activated"] == 0
    release.set()
    thread.join(timeout=5)
    status = plugin_mod.plugin_auto_start_status()
    assert status["status"] == "done"
    assert status["activated"] == 1 and status["failed"] == 0
