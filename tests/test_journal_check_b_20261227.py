"""journal-check-b guards (docs/JOURNAL-CHECK-B-20261227.md)."""
import sqlite3

import pytest

from src._time import utc_now
from src.common.journal_value import log_field_text, payload_or_none
from src.kernels.execution._journal import (
    CheckpointCorruptError, ExecutionJournal, completed_sha256, derive_state)
from src.tasks.journal import _get


def _journal(tmp_path):
    return ExecutionJournal(str(tmp_path / "j.db"))


def test_ctor_garbage_and_empty_temp_refused(tmp_path):
    for bad in ("", "   ", None, 123, ["x"], {"api_key": "s"}, str(tmp_path)):
        with pytest.raises(ValueError):
            ExecutionJournal(bad)
    assert ExecutionJournal(":memory:").record("e1", "execution_started") == 1


def test_garbage_execution_id_reads_neutral(tmp_path):
    j = _journal(tmp_path)
    j.record("e1", "task_completed", "t1")
    for bad in (["x"], {"api_key": "s"}, "", None, 123):
        assert j.completed_task_names(bad) == set()
        assert j.failed_task_names(bad) == set()
        assert j.completed_task_artifacts(bad) == {}
        assert j.latest_checkpoint(bad) is None
        with pytest.raises(ValueError):
            j.verify_checkpoint(bad)
        with pytest.raises(ValueError):
            j.record_completion_checkpoint(bad)
    with pytest.raises(ValueError) as exc:
        j.record_completion_checkpoint("e1", interval={"api_key": "SECRET"})
    assert "SECRET" not in str(exc.value)


def test_verify_checkpoint_object_and_owner_judged(tmp_path):
    j = _journal(tmp_path)
    j.record("e1", "execution_started")
    j.record("e1", "task_completed", "t1")
    cp = j.rebuild_checkpoint("e1")
    j.record("e2", "execution_started")
    j.record("e2", "task_completed", "t1")  # same replay shape as e1
    with pytest.raises(CheckpointCorruptError):
        j.verify_checkpoint("e2", cp)  # checkpoint belongs to e1
    for bad in ("bogus", {"api_key": "s"}, 123, ["x"]):
        with pytest.raises(CheckpointCorruptError):
            j.verify_checkpoint("e1", bad)
    from dataclasses import replace
    with pytest.raises(CheckpointCorruptError):
        j.verify_checkpoint("e1", replace(cp, watermark_seq=999999))


def test_completed_sha256_shapes():
    assert completed_sha256({"b", "a"}) == completed_sha256(["a", "b", "a"])
    for bad in (None, "ab", {"a\nb"}, [["x"]], [123], {"x" * 5000}):
        with pytest.raises(ValueError):
            completed_sha256(bad)


def test_payload_secret_keys_dropped_and_exact_types():
    clean = payload_or_none({"ok": 1, "api_key": "SECRET",
                             "nested": {"password": "hunter2", "keep": 2},
                             "items": [{"token": "t", "keep": 3}]})
    assert clean == {"ok": 1, "nested": {"keep": 2}, "items": [{"keep": 3}]}

    class EvilStr(str):
        pass
    assert payload_or_none({"x": EvilStr("v")}) is None
    assert payload_or_none({EvilStr("x"): 1}) is None


def test_stored_duplicate_keys_and_artifact_judged(tmp_path):
    j = _journal(tmp_path)
    conn = sqlite3.connect(str(tmp_path / "j.db"))
    conn.execute(
        "INSERT INTO journal_events(execution_id,event_type,task_name,ts,payload)"
        " VALUES('e1','task_completed','dup','2026-01-01',?)",
        ('{"artifact_path":"/first","artifact_path":"/second"}',))
    conn.execute(
        "INSERT INTO journal_events(execution_id,event_type,task_name,ts,payload)"
        " VALUES('e1','task_completed','long','2026-01-01',?)",
        ('{"artifact_path":"/' + "A" * 5000 + '"}',))
    conn.execute(
        "INSERT INTO journal_events(execution_id,event_type,task_name,ts,payload)"
        " VALUES('e1','task_completed','nl','2026-01-01',?)",
        ('{"artifact_path":"a\\nb","api_key":"SECRET"}',))
    conn.execute(
        "INSERT INTO journal_idempotency VALUES('k1','e1','t','2026-01-01',?)",
        ('{"a":1,"a":2,"api_key":"SECRET"}',))
    conn.commit(); conn.close()
    assert j.completed_task_artifacts("e1") == {}
    assert j.idempotent_result("k1") == {}
    assert all("api_key" not in e.payload for e in j.events("e1"))


def test_incomplete_age_anchored_to_latest_start(tmp_path):
    j = _journal(tmp_path)
    conn = sqlite3.connect(str(tmp_path / "j.db"))
    conn.execute("INSERT INTO journal_events(execution_id,event_type,task_name,ts,payload)"
                 " VALUES('r1','execution_started',NULL,'2020-01-01T00:00:00','{}')")
    conn.execute("INSERT INTO journal_events(execution_id,event_type,task_name,ts,payload)"
                 " VALUES('r1','execution_completed',NULL,'2020-01-01T01:00:00','{}')")
    conn.execute("INSERT INTO journal_events(execution_id,event_type,task_name,ts,payload)"
                 " VALUES('r1','execution_started',NULL,?,'{}')",
                 (utc_now().isoformat(),))
    conn.commit(); conn.close()
    assert j.incomplete_executions(older_than_seconds=3600) == []
    inc = j.incomplete_executions()
    assert len(inc) == 1 and inc[0].age_seconds is not None
    assert inc[0].age_seconds < 3600


def test_singleton_garbage_and_closed_reuse(tmp_path):
    for bad in (["x"], "", None, 123):
        with pytest.raises(ValueError):
            _get(bad)
    path = str(tmp_path / "singleton.db")
    first = _get(path)
    first.record("e1", "execution_started")
    first.close()
    second = _get(path)
    assert second is not first
    assert second.record("e1", "task_completed", "t1") == 2
    second.close()


def test_log_field_and_derive_state_garbage():
    class Evil:
        def __str__(self):
            raise RuntimeError("boom SECRET")
    assert log_field_text(Evil()) == ""
    assert "SECRET123456" not in log_field_text("api_key=SECRET123456")
    assert log_field_text(123) == "123"
    assert derive_state(None) == {"completed": set(), "failed": set(), "stages": []}
    assert derive_state("abc")["stages"] == []
