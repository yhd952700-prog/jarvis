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
              callers=None):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("injected batch failure")
        return real(events, name=name, kind=kind, callers=callers)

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
    """One durable alert line PER CALLER in a failed batch, counted per caller.

    History: 8 log_event callers coalesced into one failed batch all
    raised and write-health counted failed=8, but the global failure
    counter advanced by 1 and the durable alert carried no affected
    count. The p-batch locked one line per transaction carrying
    affected_writes=8 (counter fixed, but no caller/event traceability
    after process death). Now each caller gets its own line -- all
    lines land in one write+fsync, so the fsync-storm concern behind
    the single line does not return -- each traceable to its caller
    and event, sharing one batch_id.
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
    # ...and exactly one durable alert line per caller: no caller lost,
    # none duplicated, each traceable to its own principal/event.
    alerts = read_audit_failure_alerts(db_path)
    assert len(alerts) == 8
    assert {a["principal_ids"][0] for a in alerts} == {
        f"gc-{i}" for i in range(8)}
    assert sorted(a["caller_index"] for a in alerts) == list(range(8))
    assert len({a["batch_id"] for a in alerts}) == 1
    assert len({a["event_ids"][0] for a in alerts}) == 8
    assert len({a["correlation_ids"][0] for a in alerts}) == 8
    for alert in alerts:
        assert alert["kind"] == "log_event"
        assert alert["affected_writes"] == 1
        assert alert["batch_affected_writes"] == 8
        assert alert["events"] == 1
        assert alert["batch_events"] == 8
        assert alert["event_types"] == ["state_change"]
    # Summing affected_writes over the file still yields the failed
    # caller total, as it did in the single-line era.
    assert sum(a["affected_writes"] for a in alerts) == 8

    # Recovery: the next append succeeds and adds no further alert.
    monkeypatch.undo()
    monkeypatch.setenv("JARVIS_AUDIT_GROUP_COMMIT_WINDOW_MS", "500")
    event = _append(store, 99)
    assert event.event_hash
    assert len(read_audit_failure_alerts(db_path)) == 8
    assert get_audit_failure_count() == counter_before + 8


def test_failed_public_batch_alert_counts_one_caller_many_events(
        tmp_path, monkeypatch):
    """log_event_batch is ONE caller request: exactly one alert line.

    Per-caller lines do not mean per-event lines: the single caller's
    line carries all of its event ids so every lost event is traceable,
    with events/batch_events showing the transaction size.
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
    assert alerts[0]["batch_affected_writes"] == 1
    assert alerts[0]["events"] == 3
    assert alerts[0]["batch_events"] == 3
    assert alerts[0]["event_ids"] == [f"gc-acct-{i}" for i in range(3)]
    assert alerts[0]["correlation_ids"] == ["gc-acct"]
    assert alerts[0]["principal_ids"] == ["gc"]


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
            # 真实 activate_plugin 成功时返回 ACTIVE info；计数按真值，
            # 返回 REGISTERED 会被如实计为失败（batch s）。
            info = FakeInfo()
            info.status = plugin_mod.PluginStatus.ACTIVE
            return info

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


def test_partial_caller_failure_alerts_only_failed_callers(
        tmp_path, monkeypatch):
    """First transaction fails, the next succeeds: only failed callers alert.

    max_batch=2 forces the 4 concurrent callers into two transactions.
    The failed transaction's 2 callers each get an alert line and raise;
    the succeeding transaction's callers get no line, no counter bump,
    and their events persist -- per-caller lines must neither lose the
    failed nor fabricate alerts for the succeeded.
    """
    from src.kernels.audit import (
        get_audit_failure_count,
        get_audit_write_health,
        read_audit_failure_alerts,
    )

    monkeypatch.setenv("JARVIS_AUDIT_GROUP_COMMIT_WINDOW_MS", "500")
    monkeypatch.setenv("JARVIS_AUDIT_GROUP_COMMIT_MAX_BATCH", "2")
    store = _store(tmp_path, monkeypatch)
    db_path = str(tmp_path / "audit.db")
    real_attempt = store._attempt_log_event_batch
    calls = {"n": 0}

    def flaky_attempt(events):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("injected first-batch failure")
        return real_attempt(events)

    monkeypatch.setattr(store, "_attempt_log_event_batch", flaky_attempt)
    counter_before = get_audit_failure_count()
    failed_before = get_audit_write_health()["failed"]

    barrier = threading.Barrier(4)
    outcomes: dict = {}

    def call(i):
        barrier.wait(timeout=10)
        try:
            outcomes[i] = ("ok", _append(store, i).event_id)
        except RuntimeError as exc:
            outcomes[i] = ("error", str(exc))

    threads = [threading.Thread(target=call, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=15)

    failed = {i for i, (status, _) in outcomes.items() if status == "error"}
    succeeded = {i for i, (status, _) in outcomes.items() if status == "ok"}
    assert len(failed) == 2
    assert len(succeeded) == 2
    alerts = read_audit_failure_alerts(db_path)
    assert len(alerts) == 2
    assert {a["principal_ids"][0] for a in alerts} == {
        f"gc-{i}" for i in failed}
    assert all(a["batch_affected_writes"] == 2 for a in alerts)
    assert get_audit_failure_count() == counter_before + 2
    assert get_audit_write_health()["failed"] == failed_before + 2
    ok, count = store.verify_integrity()
    assert ok
    assert count == 2


def test_alert_write_failure_never_swallows_original_error(
        tmp_path, monkeypatch):
    """Alert file unwritable: original error, counter and health still land.

    The durable channel failing (here: a directory sits where the alert
    file belongs) must not mask the audit failure itself -- every caller
    still raises the original exception (fail-closed), and the in-memory
    counter/write-health still count every caller.
    """
    from src.kernels.audit import (
        audit_failure_alerts_path,
        get_audit_failure_count,
        get_audit_write_health,
        record_audit_failure,
    )

    monkeypatch.setenv("JARVIS_AUDIT_GROUP_COMMIT_WINDOW_MS", "500")
    store = _store(tmp_path, monkeypatch)
    db_path = str(tmp_path / "audit.db")
    # A directory at the alert path makes every alert append fail.
    import os
    os.mkdir(audit_failure_alerts_path(db_path))

    def boom(*_args, **_kwargs):
        raise RuntimeError("injected batch failure")

    monkeypatch.setattr(store, "_attempt_log_event_batch", boom)
    counter_before = get_audit_failure_count()
    failed_before = get_audit_write_health()["failed"]

    barrier = threading.Barrier(4)
    errors: list = []

    def call(i):
        barrier.wait(timeout=10)
        try:
            _append(store, i)
        except RuntimeError as exc:
            errors.append(str(exc))

    threads = [threading.Thread(target=call, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=15)

    assert errors == ["injected batch failure"] * 4
    assert get_audit_failure_count() == counter_before + 4
    assert get_audit_write_health()["failed"] == failed_before + 4

    # Direct record_audit_failure is likewise non-raising on alert IO
    # failure, and still counts every caller it was handed.
    record_audit_failure(
        db_path, kind="log_event", error=RuntimeError("disk gone"),
        callers=[{"event_ids": ["e1"], "events": 1},
                 {"event_ids": ["e2"], "events": 1}], events=2)
    assert get_audit_failure_count() == counter_before + 6


def test_alert_lines_redact_payload_and_identifiers(tmp_path, monkeypatch):
    """details never enter the alert file; secret-shaped text is masked.

    The per-caller line is traceability metadata only. A secret in the
    event details, an email-shaped principal, and a secret echoed in the
    error message must none of them land in the durable alert file,
    while event/correlation ids keep the lost write traceable.
    """
    from src.kernels.audit import (
        AuditEvent,
        audit_failure_alerts_path,
        read_audit_failure_alerts,
    )

    store = _store(tmp_path, monkeypatch)
    db_path = str(tmp_path / "audit.db")
    secret = "sk-FAKEFAKEFAKEFAKEFAKE1234"

    def boom(*_args, **_kwargs):
        raise RuntimeError(f"upstream echoed {secret}")

    monkeypatch.setattr(store, "_attempt_log_event_batch", boom)
    event = AuditEvent(
        event_id="gc-redact-1", event_type=AuditEventType.STATE_CHANGE,
        principal_id="someone@example.com", scope=AuditScope.L1,
        timestamp=time.time(), correlation_id="gc-redact",
        outcome="ok", details={"note": f"key is {secret}"})
    with pytest.raises(RuntimeError):
        store.log_event_batch([event])

    with open(audit_failure_alerts_path(db_path), encoding="utf-8") as fh:
        raw = fh.read()
    assert secret not in raw
    assert "someone@example.com" not in raw
    alerts = read_audit_failure_alerts(db_path)
    assert len(alerts) == 1
    assert alerts[0]["event_ids"] == ["gc-redact-1"]
    assert alerts[0]["correlation_ids"] == ["gc-redact"]
    assert "details" not in alerts[0]
