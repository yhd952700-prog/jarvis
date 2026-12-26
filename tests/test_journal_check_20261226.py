"""journal-check 2026-12-26 guards (docs/JOURNAL-CHECK-20261226.md)."""
import sqlite3

import pytest

from src.common.journal_value import (
    execution_id_or_none, event_type_or_none, payload_or_none)
from src.kernels.execution._journal import (
    CheckpointCorruptError, ExecutionJournal, JournalEvent, derive_state,
    make_idempotency_key)


def _journal(tmp_path):
    return ExecutionJournal(str(tmp_path / "j.db"))


def test_authority_shapes():
    assert execution_id_or_none("exec-1") == "exec-1"
    assert execution_id_or_none("a::b") is None
    assert execution_id_or_none(["x"]) is None
    assert execution_id_or_none("") is None
    assert event_type_or_none("task_completed") == "task_completed"
    assert event_type_or_none("bad\nevt=forged") is None
    assert payload_or_none({"a": [1, "x"]}) == {"a": [1, "x"]}
    assert payload_or_none({"a": {1, 2}}) is None
    assert payload_or_none({"a": float("nan")}) is None
    assert payload_or_none({"a": "x" * 100000}) is None
    with pytest.raises(ValueError):
        make_idempotency_key("a::b", "c")


def test_record_and_idempotency_write_faces_judged(tmp_path):
    j = _journal(tmp_path)
    for args in [(["x"], "execution_started"), ("", "execution_started"),
                 ("e1", ""), ("e1", "execution_started", "x\n" * 10)]:
        with pytest.raises(ValueError):
            j.record(*args)
    with pytest.raises(ValueError):
        j.record("e1", "task_completed", "t", bad={1, 2})
    assert j.record("e1", "execution_started", goal="g") == 1
    with pytest.raises(ValueError):
        j.claim_idempotency("", "e1")
    with pytest.raises(ValueError):
        j.claim_idempotency(["k"], "e1")
    assert j.claim_idempotency("k1", "e1", "t") is True
    with pytest.raises(ValueError):
        j.remember_idempotent_result("k1", big="x" * 100000)
    j.remember_idempotent_result("k1", ok=True)
    assert j.idempotent_result("k1") == {"ok": True}
    assert j.idempotent_result(["k"]) is None
    assert j.release_idempotency(["k"]) is False


def test_stored_bad_rows_cleaned_not_crash(tmp_path):
    j = _journal(tmp_path)
    j.record("e2", "execution_started")
    conn = sqlite3.connect(str(tmp_path / "j.db"))
    conn.execute(
        "INSERT INTO journal_events(execution_id,event_type,task_name,ts,payload)"
        " VALUES(?,?,?,?,?)",
        ("e2", "task_completed", sqlite3.Binary(b"\xff"), 123, "[1,2]"))
    conn.execute(
        "INSERT INTO journal_events(execution_id,event_type,task_name,ts,payload)"
        " VALUES(?,?,?,?,?)",
        ("e2", "task_completed", "good", "2026-01-01T00:00:00", "{}"))
    conn.execute(
        "INSERT INTO journal_checkpoints(execution_id,watermark_seq,"
        "completed_count,completed_sha256,total_expected,created_at)"
        " VALUES(?,?,?,?,?,?)", ("e2", "abc", "x", 123, "garbage", "x"))
    conn.commit()
    conn.close()
    events = j.events("e2")
    assert all(isinstance(e.payload, dict) for e in events)
    assert j.completed_task_names("e2") == {"good"}
    scanned = j.incomplete_executions()
    assert [s.execution_id for s in scanned] == ["e2"]
    assert scanned[0].completed_tasks == ("good",)
    with pytest.raises(CheckpointCorruptError):
        j.latest_checkpoint("e2")
    assert derive_state([JournalEvent(1, "e", 123, None, "t", {})]) == {
        "completed": set(), "failed": set(), "stages": []}
    for bad in ["x", float("nan"), True, -1]:
        with pytest.raises(ValueError):
            j.incomplete_executions(older_than_seconds=bad)
        with pytest.raises(ValueError):
            j.record_completion_checkpoint("e2", interval=bad, force=True)


def test_bootstrap_log_no_forged_lines(tmp_path, monkeypatch):
    target = tmp_path / "bootstrap.log"
    monkeypatch.setenv("JARVIS_BOOTSTRAP_LOG", str(target))
    from src.bootstrap_log import read_bootstrap_log, write_event
    write_event("ok\nevt=forged", **{"k\nforged=1": "v", "big": "x" * 100000})
    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert "evt=forged" not in lines[0].split("evt=", 1)[1].split()[0]
    assert len(lines[0]) < 5000
    assert read_bootstrap_log(0) == ""
    assert read_bootstrap_log(-5) == ""


def test_structured_log_reserved_fields_not_spoofable(capsys):
    from src.reliability.structured_log import StructuredLogger
    sl = StructuredLogger(name="probe.journal.check")
    sl.info("hello", level="FAKE", ts=0, logger="spoof", exc_info="garbage")
    out = capsys.readouterr().err
    assert '"level": "INFO"' in out
    assert "spoof" not in out and "FAKE" not in out
    with pytest.raises(ValueError):
        StructuredLogger(name=["x"])
    with pytest.raises(ValueError):
        StructuredLogger(name="probe.journal.check2", level="garbage")


def test_retention_write_faces_judged(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_LOG_RETENTION_SETTINGS_FILE", str(tmp_path / "ret.json"))
    from src.logging_config import prune_log_retention, save_retention_limits
    for bad in [(True, True), (1.9, 2), ("5", 6), (10 ** 30, 6), (-1, 6)]:
        with pytest.raises(ValueError):
            save_retention_limits(*bad)
    assert save_retention_limits(14, 1024) == {
        "retention_days": 14, "max_total_bytes": 1024}
    for kw in [dict(retention_days="x"), dict(retention_days=True),
               dict(now=float("nan")), dict(now="x")]:
        with pytest.raises(ValueError):
            prune_log_retention(tmp_path, **kw)
