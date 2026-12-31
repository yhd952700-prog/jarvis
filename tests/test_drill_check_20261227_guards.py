"""drill-check 20261227 guards: backup/restore drill surfaces.

Probe-proven (temp dirs only): evidence ok="false"/garbage checks/
duplicate keys read last_drill_ok=True; evidence/backup/db symlinks
counted outside data; tampered drill cache crashed or fabricated
counts; verify/success="false" still reported restore drill ok=True
with container backup_id riding and key error echoed verbatim;
a2a drills ledger crashed on tampered non-list and grew unbounded.
"""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.common import backend_suggest_a as bsa


def _status(tmp_path, payload=None):
    if payload is not None:
        (tmp_path / "backup-drill-evidence.json").write_text(
            payload if isinstance(payload, str) else json.dumps(payload),
            encoding="utf-8")
    bsa._DRILL_CACHE.clear()
    return bsa.backup_drill_status(tmp_path)


def test_evidence_fake_ok_never_reads_true(tmp_path):
    assert _status(tmp_path, {"checks": {"a": {"ok": True}}})[
        "last_drill_ok"] is True
    for payload in (
        {"checks": {"a": {"ok": "false"}}},
        {"checks": {"a": {"ok": 1}}},
        {"checks": {"a": "garbage", "b": {"ok": True}}},
        {"checks": {"a": None, "b": {"ok": True}}},
        {"checks": {}},
        '{"checks":{"a":{"ok":false},"a":{"ok":true}}}',
        [1, 2],
        {"checks": [{"ok": True}]},
    ):
        assert _status(tmp_path, payload)["last_drill_ok"] is False, payload
    (tmp_path / "backup-drill-evidence.json").unlink()
    assert _status(tmp_path)["last_drill_ok"] is None


def test_drill_status_symlinks_and_uri_and_garbage_dir(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "evidence.json").write_text(
        json.dumps({"checks": {"a": {"ok": True}}}), encoding="utf-8")
    (outside / "f1").write_text("x")
    data = tmp_path / "data"
    data.mkdir()
    (data / "backup-drill-evidence.json").symlink_to(outside / "evidence.json")
    (data / "backups").symlink_to(outside, target_is_directory=True)
    db_out = outside / "real.db"
    conn = sqlite3.connect(db_out)
    conn.execute("CREATE TABLE t (v TEXT)")
    conn.commit()
    conn.close()
    (data / "link.db").symlink_to(db_out)
    st = _status(data)
    assert st == {"backup_files": 0, "databases": 0,
                  "integrity_ok": 0, "last_drill_ok": False}
    # A real db whose filename contains URI metacharacters still checks.
    db = data / "x?mode=rwc.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE t (v TEXT)")
    conn.commit()
    conn.close()
    st = _status(data)
    assert st["databases"] == 1 and st["integrity_ok"] == 1
    for bad in (None, {"api_key": "SECRET123"}, ["x"], 123, ""):
        bsa._DRILL_CACHE.clear()
        with pytest.raises(ValueError) as exc:
            bsa.backup_drill_status(bad)
        assert "SECRET123" not in str(exc.value)


def test_drill_cache_tamper_recomputes(tmp_path):
    assert _status(tmp_path)["last_drill_ok"] is None
    key = next(iter(bsa._DRILL_CACHE))
    for tamper in (
        "garbage",
        (time.monotonic(), {"backup_files": 999, "databases": 9,
                            "integrity_ok": 99, "last_drill_ok": True}),
        (time.monotonic(), {"x": 1}),
        (float("inf"), {"backup_files": 0, "databases": 0,
                        "integrity_ok": 0, "last_drill_ok": True}),
        (time.monotonic() + 10**9, {"backup_files": 0, "databases": 0,
                                     "integrity_ok": 0,
                                     "last_drill_ok": True}),
    ):
        bsa._DRILL_CACHE[key] = tamper
        st = bsa.backup_drill_status(tmp_path)
        assert st == {"backup_files": 0, "databases": 0,
                      "integrity_ok": 0, "last_drill_ok": None}, tamper


def _fake_drill(monkeypatch, tmp_path, *, verify="false", success="false",
                backup_id="b1", encrypted=False, key_error=None,
                counts=(1, 5)):
    from src.backup import auto_backup as ab
    from src.backup.backup_manager import BackupStatus

    class FakeManager:
        def __init__(self, *a, **k):
            pass

        def list_backups(self):
            return [SimpleNamespace(
                status=BackupStatus.COMPLETED, encrypted=encrypted,
                backup_id=backup_id, metadata={})]

        def verify_backup(self, bid):
            return verify

        def restore_backup(self, bid, target_dir=None):
            (Path(target_dir) / "f.txt").write_text("hello")
            return SimpleNamespace(
                success=success, total_files_restored=counts[0],
                total_bytes_restored=counts[1],
                error_message="SECRET123 /home/x")

    monkeypatch.setattr(ab, "BackupManager", FakeManager)
    if key_error is not None:
        def boom(_d):
            raise ValueError(key_error)
        monkeypatch.setattr(ab, "load_backup_key", boom)
    return ab.run_temp_restore_drill(tmp_path)


def test_restore_drill_fake_success_never_ok(monkeypatch, tmp_path):
    out = _fake_drill(monkeypatch, tmp_path)
    assert out["ok"] is False and "SECRET123" not in json.dumps(out)
    out = _fake_drill(monkeypatch, tmp_path, verify=True, success=True,
                      backup_id={"api_key": "SECRET123"})
    assert out["ok"] is False and "SECRET123" not in json.dumps(out)
    out = _fake_drill(monkeypatch, tmp_path, verify=True, success=True,
                      counts=(True, 5))
    assert out["ok"] is False
    out = _fake_drill(monkeypatch, tmp_path, verify=True, success=True,
                      encrypted=True, key_error="SECRET123 key /home/x")
    assert out["ok"] is False and "SECRET123" not in json.dumps(out)
    out = _fake_drill(monkeypatch, tmp_path, verify=True, success=True)
    assert out["ok"] is True and out["backup_id"] == "b1"


def test_a2a_drills_ledger_tamper_and_cap(monkeypatch, tmp_path):
    from src.gateway import a2a

    saved = {}
    state = {"drills": "garbage"}
    monkeypatch.setattr(a2a, "_data_dir", lambda: tmp_path)
    monkeypatch.setattr(a2a, "load_state", lambda: state)
    monkeypatch.setattr(a2a, "save_state", lambda s: saved.update(s))
    import src.backup.auto_backup as ab
    monkeypatch.setattr(ab, "run_temp_restore_drill", lambda d: {
        "ok": "false", "backup_id": {"api_key": "SECRET123"},
        "message": "done"})
    record = a2a.run_restore_drill()
    assert record["ok"] is False
    assert "SECRET123" not in json.dumps(saved)
    assert saved["drills"] == [record]
    # Unbounded/garbage history is cleaned and capped, newest kept.
    state["drills"] = [{"at": "2026-01-01", "ok": True,
                        "backup_id": "b%d" % i, "message": "m"}
                       for i in range(300)] + ["garbage", {"ok": "false"}]
    a2a.run_restore_drill()
    assert len(saved["drills"]) <= 100
    assert saved["drills"][-1]["ok"] is False
    assert all(isinstance(r, dict) for r in saved["drills"])
