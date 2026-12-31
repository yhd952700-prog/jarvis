"""alembic-check guards: database migration residual new shapes.

Probe-verified 2026-12-28 (temp dirs only): a corrupt or directory
main DB read as ``fresh_install`` and startup proceeded wounded;
a garbage/multi-row/empty ``alembic_version`` table read as
unversioned legacy data and would be stamped 006; an external
DATABASE_URL database crashed backup on ``relative_to`` (and
rollback could never restore it); ``?mode=ro`` was silently
discarded so a read-only URL would be written; the alembic write
URL was unquoted so ``?``/``#``/``%`` in the data path migrated a
different file than the one revision-checked; the static chain
parser accepted duplicate ``revision`` assignments and ignored
``depends_on``/``branch_labels``; shadow revision spellings
(fullwidth/padded) rode as identities.
"""
import sqlite3

import pytest

from src.common import migration_value as mv
from src.upgrade import startup_migration as sm


def _db(path, rows=None, extra=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    if extra:
        con.execute("CREATE TABLE t(x)")
    if rows is not None:
        con.execute(
            "CREATE TABLE alembic_version(version_num VARCHAR(32))")
        for r in rows:
            con.execute("INSERT INTO alembic_version VALUES(?)", (r,))
    con.commit()
    con.close()
    return path


def test_corrupt_or_directory_db_never_fresh_install(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    data = tmp_path / "data"
    data.mkdir()
    (data / "jarvis_ai_os.db").write_bytes(b"not a database" * 100)
    with pytest.raises(sm.StartupMigrationBlocked):
        sm.ensure_data_migrated(data)
    data2 = tmp_path / "data2"
    (data2 / "jarvis_ai_os.db").mkdir(parents=True)
    with pytest.raises(sm.StartupMigrationBlocked):
        sm.ensure_data_migrated(data2)
    # A truly empty (0-byte) file is still a fresh install.
    data3 = tmp_path / "data3"
    data3.mkdir()
    (data3 / "jarvis_ai_os.db").write_bytes(b"")
    assert sm.ensure_data_migrated(data3).action == "fresh_install"


def test_garbage_version_table_never_stamped_baseline(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    for name, rows in [
        ("garbage", ["../../etc"]),
        ("multi", ["006", "008"]),
        ("empty", []),
        ("null", [None]),
        ("shadow", ["００８"]),
        ("padded", [" 008 "]),
    ]:
        data = tmp_path / name
        _db(data / "jarvis_ai_os.db", rows)
        with pytest.raises(sm.StartupMigrationBlocked):
            sm.ensure_data_migrated(data)
    # A view posing as the version table is not a version table.
    data = tmp_path / "view"
    data.mkdir()
    con = sqlite3.connect(data / "jarvis_ai_os.db")
    con.execute("CREATE TABLE t(x)")
    con.execute(
        "CREATE VIEW alembic_version AS SELECT '006' AS version_num")
    con.commit()
    con.close()
    with pytest.raises(sm.StartupMigrationBlocked):
        sm.ensure_data_migrated(data)


def test_revision_shape_exact_ascii_id():
    assert mv.revision_or_none("008") == "008"
    assert mv.revision_or_none("a1b2_c-3") == "a1b2_c-3"
    for bad in (" 008 ", "００８", "008;rm", "(008)", ".008", "008.",
                "a/b", "x" * 100, 8, True, None, ""):
        assert mv.revision_or_none(bad) is None, bad


def test_database_url_query_and_malformed_sqlite_refused(
        tmp_path, monkeypatch):
    for url in ("sqlite:////tmp/x.db?mode=ro",
                "sqlite:////tmp/x.db?uri=true&mode=memory",
                "sqlite://host/tmp/x.db",
                "sqlite:/tmp/x.db",
                "sqlite://",
                "sqlite:///:memory:"):
        monkeypatch.setenv("DATABASE_URL", url)
        assert sm.resolve_main_db_path(tmp_path) is None, url
        assert mv.sqlite_url_refused(url) is True, url
    # A well-formed non-sqlite URL is out of scope, not refused-sqlite.
    assert mv.sqlite_url_refused("postgresql://db.example/jarvis") is False
    monkeypatch.setenv("DATABASE_URL", "sqlite:////tmp/x.db")
    assert str(sm.resolve_main_db_path(tmp_path)) == "/tmp/x.db"
    assert mv.sqlite_url_refused("sqlite:////tmp/x.db") is False
    # Malformed sqlite URL blocks startup instead of skipping wounded.
    monkeypatch.setenv("DATABASE_URL", "sqlite:////tmp/x.db?mode=ro")
    with pytest.raises(sm.StartupMigrationBlocked):
        sm.ensure_data_migrated(tmp_path)


def test_external_db_migration_blocked_not_backup_crash(
        tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    ext = _db(tmp_path / "elsewhere" / "ext.db", ["006"])
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{ext}")
    with pytest.raises(sm.StartupMigrationBlocked):
        sm.ensure_data_migrated(data)


def test_write_url_quotes_path_identity():
    url = mv.sqlite_url_for_path("/tmp/a?b#c%d e/jarvis_ai_os.db")
    assert url == "sqlite:////tmp/a%3Fb%23c%25d%20e/jarvis_ai_os.db"
    assert mv.sqlite_url_for_path("/tmp/plain.db") == \
        "sqlite:////tmp/plain.db"
    assert mv.sqlite_url_for_path({"x": 1}) is None
    assert mv.sqlite_url_for_path("") is None


def test_static_chain_duplicate_and_depends_refused(tmp_path):
    vd = tmp_path / "versions"
    vd.mkdir()
    (vd / "001.py").write_text("revision='001'\ndown_revision=None\n")
    (vd / "002.py").write_text(
        "revision='002'\nrevision='003'\ndown_revision='001'\n")
    assert sm._static_head_and_chain(vd) is None
    (vd / "002.py").write_text(
        "revision='002'\ndown_revision='001'\ndepends_on='999'\n")
    assert sm._static_head_and_chain(vd) is None
    (vd / "002.py").write_text(
        "revision='002'\ndown_revision='001'\nbranch_labels=('x',)\n")
    assert sm._static_head_and_chain(vd) is None
    (vd / "002.py").write_text(
        "revision='002'\ndown_revision='001'\n"
        "branch_labels=None\ndepends_on=None\n")
    assert sm._static_head_and_chain(vd) == ("002", ["002", "001"])
    (vd / "002.py").write_text(
        "revision='００２'\ndown_revision='001'\n")
    assert sm._static_head_and_chain(vd) is None
