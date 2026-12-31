"""migration-check-d guards: residual new shapes.

Probe-verified 2026-12-28 (temp dirs only): giant/far join times
crashed or rode, evil containers ran hooks, edge/entity Space
spellings posed as second identities, shadow-blank/uppercase
DATABASE_URL bypassed or misread migration, ``?``/``#`` DB
filenames opened the wrong file, and shadow role/space spellings
merged an owner away while secret principals rode the report.
"""
import os
import sqlite3

from src.common import migration_value as mv
from src.kernels.identity.shadow_migrate import migrate_shadow_principals
from src.upgrade import startup_migration as sm


class _EvilList(list):
    def __len__(self):
        raise RuntimeError("hook")


class _EvilDict(dict):
    def items(self):
        raise RuntimeError("hook")


def test_judged_time_bounded():
    assert mv.judged_time(10 ** 400) == (False, None)
    assert mv.judged_time(1e308) == (False, None)
    assert mv.judged_time(-1e308) == (False, None)
    assert mv.judged_time(-0.0) == (True, 0.0)
    assert mv.judged_time(123) == (True, 123.0)
    assert mv.judged_time(None) == (True, None)


def test_exact_containers_and_bounded_scan():
    assert mv.presence(_EvilList([1])) is False
    assert mv.presence([1]) is True
    assert mv.presence("false") is False
    assert mv.params_or_none(_EvilDict(a=1)) is None
    assert mv.params_or_none({"a": 1}) == {"a": 1}
    verdict = {"status": "migratable", "reason_kind": "migratable",
               "needs_network": False, "notes": _EvilList()}
    assert mv.verdict_or_none(verdict) is None
    checks = {f"g{i}\n": 1 for i in range(20000)}
    checks["real"] = True
    out = mv.outcome_checks(checks)
    assert out.get("real") is True and len(out) <= 10000
    roots = mv.roots_or_empty([None] * 20000 + ["/tmp/real"])
    assert roots == ["/tmp/real"]


def test_space_and_path_identity_shapes():
    for bad in ("(alice)", ".alice", "../alice", "&#97;lice",
                "alice:ads.txt", "conin$", "alice,"):
        assert mv.space_or_none(bad) is None, bad
    assert mv.space_or_none("alice") == "alice"
    assert mv.path_or_none("\u00a0/tmp/x") is None
    assert mv.path_or_none("/tmp/\u202eevil") is None

    class _EvilPath(os.PathLike):
        def __fspath__(self):
            return {"a": 1}

    assert mv.path_or_none(_EvilPath()) is None
    assert mv.path_or_none("/tmp/x.db") == "/tmp/x.db"


def test_database_url_shadow_spellings(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "\u00a0sqlite:////tmp/x.db")
    assert sm.resolve_main_db_path(tmp_path) is None
    monkeypatch.setenv("DATABASE_URL", "SQLITE:////tmp/x.db")
    assert str(sm.resolve_main_db_path(tmp_path)) == "/tmp/x.db"
    monkeypatch.setenv("DATABASE_URL", "sqlite:////tmp/x.db#frag")
    assert sm.resolve_main_db_path(tmp_path) is None
    monkeypatch.setenv("DATABASE_URL", " sqlite:////tmp/x.db ")
    assert str(sm.resolve_main_db_path(tmp_path)) == "/tmp/x.db"


def test_sqlite_uri_filename_not_wrong_file(tmp_path):
    db = tmp_path / "a?b.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE alembic_version(version_num TEXT)")
    con.execute("INSERT INTO alembic_version VALUES('006')")
    con.commit()
    con.close()
    assert sm.revision_of(db) == "006"
    assert "alembic_version" in sm.tables_of(db)
    assert not (tmp_path / "a").exists()


def _company_db(tmp_path, rows):
    db = tmp_path / "c.db"
    con = sqlite3.connect(db)
    con.execute(
        "CREATE TABLE space_memberships(space_id TEXT, "
        "principal_id TEXT, role TEXT, created_at REAL)")
    con.executemany("INSERT INTO space_memberships VALUES(?,?,?,?)", rows)
    con.commit()
    con.close()
    return str(db)


def test_shadow_role_space_and_secret_report(tmp_path):
    db = _company_db(tmp_path, [
        ("s1", "ａｌｉｃｅ", "ｏｗｎｅｒ", 1.0),
        ("s1", "alice", "member", 2.0),
    ])
    migrate_shadow_principals(company_db=db, apply=True, backup=False)
    con = sqlite3.connect(db)
    rows = con.execute(
        "SELECT space_id, principal_id, role FROM space_memberships"
    ).fetchall()
    con.close()
    assert rows == [("s1", "alice", "owner")]

    p = tmp_path / "c2.db"
    con = sqlite3.connect(p)
    con.execute(
        "CREATE TABLE space_memberships(space_id TEXT, "
        "principal_id TEXT, role TEXT, created_at REAL)")
    con.executemany("INSERT INTO space_memberships VALUES(?,?,?,?)", [
        ("ｓ１", "ａｌｉｃｅ", "owner", 1.0),
        ("s1", "alice", "member", 2.0),
    ])
    con.execute("CREATE TABLE companies(owner TEXT)")
    con.execute("INSERT INTO companies VALUES('ｓｋ-1234567890abcdef')")
    con.commit()
    con.close()
    report = migrate_shadow_principals(
        company_db=str(p), apply=True, backup=False)
    con = sqlite3.connect(p)
    rows = con.execute(
        "SELECT space_id, principal_id, role FROM space_memberships"
    ).fetchall()
    con.close()
    assert rows == [("s1", "alice", "owner")]
    assert "1234567890abcdef" not in repr(report)
