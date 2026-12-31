"""drill-check-b 20261227 guards: drill IO residual surfaces.

Probe-proven (temp dirs only): chaos scenario detail/evidence
container secret repr + unbounded blob rode into the report as
passed; restore drill evil-eq status impersonated a usable
backup; disk reconciliation walked unbounded restored trees;
child spawn readiness readline had no timeout.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_chaos_scenario_garbage_evidence_never_passes(tmp_path):
    from src.reliability import chaos_drill as cd

    def fn(_work):
        return {"detail": {"api_key": "SECRET1"},
                "api_key": "SECRET2", "blob": "x" * 100000}

    out = cd._scenario("process_kill", "x", fn, tmp_path)
    assert out["status"] == "failed"
    assert "SECRET" not in json.dumps(out)
    assert len(json.dumps(out)) < 2000

    def boom(_work):
        raise RuntimeError("api_key=SECRET3 " + "x" * 500)

    out = cd._scenario("process_kill", "x", boom, tmp_path)
    assert out["status"] == "failed"
    assert "SECRET3" not in json.dumps(out)
    # drill-check-d: simulation-d strengthened chaos error
    # redaction to whole-text; the stale 300-char truncation
    # expectation is replaced by the exact redacted shape.
    assert out["evidence"]["error"] == "Error: [redacted]"

    def nondict(_work):
        return ["SECRET4"]

    out = cd._scenario("process_kill", "x", nondict, tmp_path)
    assert out["status"] == "failed"
    assert "SECRET4" not in json.dumps(out)


def test_chaos_spawn_readiness_bounded(tmp_path, monkeypatch):
    """A child that never signals ready must not hang the drill."""
    import subprocess
    import time

    from src.reliability import chaos_drill as cd

    real_popen = subprocess.Popen

    def fake_popen(*args, **kwargs):
        return real_popen(
            [__import__("sys").executable, "-c",
             "import time; time.sleep(30)"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True)

    monkeypatch.setattr(cd.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(cd, "_SPAWN_READY_TIMEOUT_S", 0.5)
    started = time.monotonic()
    with pytest.raises(Exception):
        cd._drill_process_kill(tmp_path / "work")
    assert time.monotonic() - started < 10


def _fake_restore(monkeypatch, tmp_path, *, status, files=1):
    from src.backup import auto_backup as ab

    class FakeManager:
        def __init__(self, *a, **k):
            pass

        def list_backups(self):
            return [SimpleNamespace(
                status=status, encrypted=False,
                backup_id="b1", metadata={})]

        def verify_backup(self, bid):
            return True

        def restore_backup(self, bid, target_dir=None):
            for i in range(files):
                (Path(target_dir) / f"f{i}.txt").write_text("hello")
            return SimpleNamespace(
                success=True, total_files_restored=1,
                total_bytes_restored=5)

    monkeypatch.setattr(ab, "BackupManager", FakeManager)
    return ab.run_temp_restore_drill(tmp_path)


def test_restore_drill_evil_status_not_usable(monkeypatch, tmp_path):
    class Evil:
        def __eq__(self, other):
            return True

        __hash__ = object.__hash__

    out = _fake_restore(monkeypatch, tmp_path, status=Evil())
    assert out["ok"] is False
    assert out["backup_id"] is None


def test_restore_drill_disk_walk_capped(monkeypatch, tmp_path):
    from src.backup.backup_manager import BackupStatus

    out = _fake_restore(
        monkeypatch, tmp_path, status=BackupStatus.COMPLETED, files=50)
    assert out["ok"] is False
    # Walk stops once disk counts exceed the reported totals.
    assert out["disk_files"] is not None and out["disk_files"] <= 2


def test_run_and_record_garbage_report_neutral(monkeypatch):
    from src.ai import ops_console as ops
    import src.reliability.chaos_drill as cd

    monkeypatch.setattr(cd, "run_chaos_drill", lambda: {
        "tier": "ready", "drill_id": {"api_key": "SECRET9"},
        "counts": {"passed": "x", "failed": 0}})

    class Store:
        def record_chaos_drill(self, report):
            raise AssertionError("garbage must not reach the ledger")

    with pytest.raises(ValueError) as exc:
        ops.run_and_record_chaos_drill(store=Store())
    assert "SECRET9" not in str(exc.value)
