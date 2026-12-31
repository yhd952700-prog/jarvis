"""Migration-check-b guards: startup migration + p08 stamp shapes."""
from __future__ import annotations

import importlib.util
import json
import os
import sqlite3

import pytest

from src.upgrade import startup_migration as sm

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _p08():
    spec = importlib.util.spec_from_file_location(
        "p08b", os.path.join(_ROOT, "scripts", "migrate_p08_hash_alg.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_p08_false_flag_and_garbage_alg_never_write_or_ride(tmp_path):
    mig = _p08()
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"hash_chain": []}))
    assert "WOULD-STAMP" in mig.migrate_file(str(f), "false")
    assert "hash_alg" not in json.loads(f.read_text())
    g = tmp_path / "g.json"
    g.write_text(json.dumps(
        {"hash_chain": [], "hash_alg": {"api_key": "SECRET"}}))
    out = mig.migrate_file(str(g), True)
    assert "SECRET" not in out and "ALREADY" not in out
    assert json.loads(g.read_text())["hash_alg"] == "sha256"
    h = tmp_path / "h.json"
    h.write_text(json.dumps({"hash_chain": [], "hash_alg": "banana"}))
    assert "ALREADY" not in mig.migrate_file(str(h), False)
    assert "SKIP" in mig.migrate_file({"x": "SECRET"}, False)
    assert list(mig._iter_candidate_files(str(tmp_path))) == []


def test_revision_judged_single_text_row(tmp_path):
    db = tmp_path / "x.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE alembic_version (version_num)")
    con.execute("INSERT INTO alembic_version VALUES (123)")
    con.commit(); con.close()
    assert sm.revision_of(db) is None
    con = sqlite3.connect(db)
    con.execute("INSERT INTO alembic_version VALUES ('006')")
    con.commit(); con.close()
    assert sm.revision_of(db) is None  # multi-row ambiguous, fail closed
    assert sm.revision_of({"x": 1}) is None


def test_manifest_judged_no_symlink_escape(tmp_path):
    assert sm.manifest(tmp_path / "nope") == {}
    with pytest.raises((ValueError, TypeError)):
        sm.manifest({"a": "SECRET"})
    outside = tmp_path / "outside.txt"
    outside.write_text("SECRET-OUTSIDE")
    root = tmp_path / "data"; root.mkdir()
    (root / "link.txt").symlink_to(outside)
    (root / "real.txt").write_text("real")
    man = sm.manifest(root)
    assert "link.txt" not in man and "real.txt" in man


def test_ensure_and_outcome_garbage_fail_closed(tmp_path):
    with pytest.raises(sm.StartupMigrationBlocked):
        sm.ensure_data_migrated({"a": "SECRET"})
    out = sm.MigrationOutcome(action={"x": 1}, checks={"a": "false"})
    assert out.action == "unknown" and out.checks == {"a": False}
    out2 = sm.MigrationOutcome(action="migrated", from_revision="../evil",
                               checks="false")
    assert out2.from_revision is None and out2.checks == {}


def test_static_chain_and_database_url_judged(tmp_path, monkeypatch):
    vd = tmp_path / "versions"; vd.mkdir()
    (vd / "a.py").write_text("revision='../evil'\ndown_revision=None\n")
    assert sm._static_head_and_chain(vd) is None
    # alembic-check: ?mode=ro was silently discarded and the
    # read-only URL would be written; query URLs are refused.
    monkeypatch.setenv("DATABASE_URL", "sqlite:////tmp/x.db?mode=ro")
    assert sm.resolve_main_db_path(tmp_path) is None
    monkeypatch.setenv("DATABASE_URL", "sqlite:///%2e%2e/evil.db")
    assert sm.resolve_main_db_path(tmp_path) is None or \
        ".." not in str(sm.resolve_main_db_path(tmp_path))


def test_rollback_missing_snapshot_keeps_data(tmp_path):
    data = tmp_path / "data"; data.mkdir()
    (data / "keep.txt").write_text("keep")
    backup = tmp_path / "backup"; backup.mkdir()
    assert sm._rollback(data, backup, {}, []) is False
    assert (data / "keep.txt").read_text() == "keep"
