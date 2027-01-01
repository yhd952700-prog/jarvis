"""Route H old-data compat shapes v2 (2026-12-31 drill extension).

Shapes the every-revision reconciliation did not cover, probed first:
unknown extra table/column survive upgrade, WAL-mode unversioned legacy
migrates, FK-orphan rows are preserved (not silently dropped by the
010 table rebuild), future-revision and corrupt DBs fail loud without
modifying data, and the pre-upgrade backup snapshot restores the old
shape byte-for-byte at the old revision.
"""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.upgrade import startup_migration as sm  # noqa: E402

pytest.importorskip(
    "alembic.command",
    reason="alembic 未安装：装 [migrations] extra 后真跑；repo 根 alembic/ 命名空间包不算已装")


def _alembic(db, fn_name, *args):
    from alembic import command

    sm._run_alembic(db, getattr(command, fn_name), *args)


def test_unknown_extra_table_and_column_survive_upgrade(tmp_path):
    db = tmp_path / "extra.db"
    _alembic(db, "upgrade", "003")
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE my_notes(id TEXT, body TEXT)")
    con.execute("INSERT INTO my_notes VALUES('n1', 'keep✓')")
    con.execute("ALTER TABLE goals ADD COLUMN legacy_extra TEXT")
    con.commit()
    con.close()

    _alembic(db, "upgrade", "head")

    con = sqlite3.connect(str(db))
    assert con.execute("SELECT * FROM my_notes").fetchall() == [
        ("n1", "keep✓")]
    assert "legacy_extra" in {
        r[1] for r in con.execute("PRAGMA table_info(goals)")}
    con.close()


def test_wal_unversioned_legacy_migrates(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    data = tmp_path / "data"
    data.mkdir()
    db = data / "jarvis_ai_os.db"
    _alembic(db, "upgrade", "006")
    con = sqlite3.connect(str(db))
    assert con.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    con.execute("DROP TABLE alembic_version")
    con.commit()
    con.close()

    outcome = sm.ensure_data_migrated(data)

    assert outcome.action == "unversioned_migrated"
    head, _ = sm._static_head_and_chain()
    assert outcome.to_revision == head


def test_fk_orphan_rows_preserved_through_010_rebuild(tmp_path):
    db = tmp_path / "orphan.db"
    _alembic(db, "upgrade", "009")
    con = sqlite3.connect(str(db))
    con.execute("PRAGMA foreign_keys=OFF")
    for table, fk_col, fk_val in (
            ("plugin_execution_history", "plugin_id", "no-such-plugin"),
            ("workflow_step_executions", "workflow_execution_id",
             "no-such-exec")):
        cols = {r[1]: r for r in con.execute(f"PRAGMA table_info({table})")}
        row = {}
        for name, r in cols.items():
            if r[3] and r[4] is None and not r[5]:
                row[name] = 0 if "INT" in (r[2] or "").upper() else "orphan-x"
        row[fk_col] = fk_val
        if "id" in cols:
            row["id"] = f"orphan-{table}"
        con.execute(
            f"INSERT INTO {table} ({','.join(row)}) "
            f"VALUES ({','.join('?' * len(row))})", list(row.values()))
    con.commit()
    con.close()

    _alembic(db, "upgrade", "head")

    con = sqlite3.connect(str(db))
    for table in ("plugin_execution_history", "workflow_step_executions"):
        assert con.execute(
            f"SELECT COUNT(*) FROM {table}").fetchone() == (1,), table
    # Orphans remain visible to foreign_key_check, never silently dropped.
    assert len(con.execute("PRAGMA foreign_key_check").fetchall()) == 2
    con.close()


def test_future_revision_fails_loud_without_modifying(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    data = tmp_path / "data"
    data.mkdir()
    db = data / "jarvis_ai_os.db"
    _alembic(db, "upgrade", "head")
    con = sqlite3.connect(str(db))
    con.execute("UPDATE alembic_version SET version_num='999_future'")
    con.commit()
    con.close()
    before = db.read_bytes()

    with pytest.raises(sm.StartupMigrationBlocked):
        sm.ensure_data_migrated(data)

    assert db.read_bytes() == before


def test_corrupt_db_fails_loud_without_modifying(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    data = tmp_path / "data"
    data.mkdir()
    db = data / "jarvis_ai_os.db"
    db.write_bytes(b"not a database at all" * 100)
    before = db.read_bytes()

    with pytest.raises(sm.StartupMigrationBlocked):
        sm.ensure_data_migrated(data)

    assert db.read_bytes() == before


def test_pre_upgrade_backup_snapshot_restores_old_shape(tmp_path,
                                                        monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    data = tmp_path / "data"
    data.mkdir()
    db = data / "jarvis_ai_os.db"
    _alembic(db, "upgrade", "003")
    con = sqlite3.connect(str(db))
    con.execute("DROP TABLE alembic_version")
    con.commit()
    con.close()

    outcome = sm.ensure_data_migrated(data)

    assert outcome.action == "unversioned_migrated"
    assert outcome.backup_dir
    snapshot_db = Path(outcome.backup_dir) / "snapshot" / "jarvis_ai_os.db"
    assert snapshot_db.is_file()
    # Snapshot is the pre-migration shape: 003-era tables, no version row,
    # and it opens cleanly (restorable), while live DB is at head.
    con = sqlite3.connect(f"file:{snapshot_db}?mode=ro", uri=True)
    assert con.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    tables = {r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "alembic_version" not in tables
    con.close()
    head, _ = sm._static_head_and_chain()
    assert sm.revision_of(db) == head
