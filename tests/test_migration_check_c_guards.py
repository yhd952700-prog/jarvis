"""Migration-check-c guards: shadow principal migration shapes."""
from __future__ import annotations

import json
import sqlite3

from src.kernels.identity.shadow_migrate import (
    _identity_sqlite_load, migrate_shadow_principals)


def _company(tmp_path, rows=(("human:alice",),)):
    p = tmp_path / "company.db"
    conn = sqlite3.connect(p)
    conn.execute("CREATE TABLE companies (owner TEXT)")
    conn.executemany("INSERT INTO companies VALUES (?)", rows)
    conn.commit()
    conn.close()
    return str(p)


def _owners(path):
    conn = sqlite3.connect(path)
    try:
        return [r[0] for r in conn.execute("SELECT owner FROM companies")]
    finally:
        conn.close()


def test_false_apply_never_writes_and_garbage_backup_still_backs_up(tmp_path):
    p = _company(tmp_path)
    report = migrate_shadow_principals(company_db=p, apply="false")
    assert report["apply"] is False
    assert _owners(p) == ["human:alice"]
    report = migrate_shadow_principals(company_db=p, apply=1)
    assert _owners(p) == ["human:alice"]
    # Only an exact False may skip the pre-write backup.
    report = migrate_shadow_principals(company_db=p, apply=True, backup="")
    assert _owners(p) == ["alice"]
    assert report["company"]["backup"]
    assert list(tmp_path.glob("*.bak"))


def test_container_paths_and_garbage_backend_never_crash_or_guess(tmp_path):
    report = migrate_shadow_principals(
        company_db={"api_key": "SECRET"}, legacy_db=["x"],
        identity_location={"x": 1})
    assert "SECRET" not in json.dumps(report)
    assert report["company"]["planned"] == 0
    ident = tmp_path / "id.json"
    ident.write_text(json.dumps({"humans": [{"principal": "human:alice"}]}))
    report = migrate_shadow_principals(
        identity_location=str(ident), identity_backend="banana", apply=True)
    assert report["identity"]["planned"] == 0
    assert report["identity"]["conflicts"]
    assert json.loads(ident.read_text())["humans"][0]["principal"] \
        == "human:alice"
    # sqlite backend pointed at a JSON file / a directory: conflict, no crash.
    report = migrate_shadow_principals(
        identity_location=str(ident), identity_backend="sqlite")
    assert report["identity"]["conflicts"]
    report = migrate_shadow_principals(company_db=str(tmp_path))
    assert report["company"]["conflicts"]


def test_membership_garbage_time_and_space_never_crash_or_merge(tmp_path):
    p = tmp_path / "company.db"
    conn = sqlite3.connect(p)
    conn.execute(
        "CREATE TABLE space_memberships "
        "(space_id, principal_id, role, created_at)")
    conn.executemany(
        "INSERT INTO space_memberships VALUES (?,?,?,?)",
        [("s1", "human:alice", "member", "abc"),
         ("s1", "alice", "member", 123),
         (1, "human:bob", "member", 1),
         ("s2", "human:carol", "member", None),
         ("s2", "carol", "member", None)])
    conn.commit()
    conn.close()
    report = migrate_shadow_principals(company_db=str(p), apply=True)
    conn = sqlite3.connect(p)
    rows = conn.execute(
        "SELECT space_id, principal_id FROM space_memberships "
        "ORDER BY space_id, principal_id").fetchall()
    conn.close()
    # Garbage-time group untouched (no merge/delete); null-time group merges.
    assert ("s1", "human:alice") in rows and ("s1", "alice") in rows
    assert report["company"]["conflicts"]


def test_identity_json_shape_garbage_is_torn_not_silent_zero(tmp_path):
    ident = tmp_path / "id.json"
    for payload in ('{"humans": {"principal": "human:alice"}}',
                    '{"humans": [], "accounts": [1]}',
                    '{"humans": [{"principal": "human:alice"}], "humans": []}',
                    '{"humans": [{"principal": "human:alice", "x": NaN}]}'):
        ident.write_text(payload)
        report = migrate_shadow_principals(
            identity_location=str(ident), apply=True)
        assert report["identity"]["planned"] == 0, payload
        assert report["identity"]["conflicts"], payload
        assert ident.read_text() == payload


def test_superior_key_text_false_never_loads_true(tmp_path):
    p = tmp_path / "id.db"
    conn = sqlite3.connect(p)
    conn.execute(
        "CREATE TABLE account_tree (principal TEXT, parent_id TEXT, "
        "depth INT, root_id TEXT, permissions TEXT, "
        "allow_superior_key_use INTEGER, key_auth_source TEXT, status TEXT, "
        "security_epoch INT, activation_hash TEXT, "
        "activation_expires_at REAL, activation_attempts INT, "
        "recovery_hash TEXT, created_at REAL, updated_at REAL, "
        "source TEXT, integrity TEXT)")
    conn.execute(
        "INSERT INTO account_tree (principal, parent_id, root_id, "
        "allow_superior_key_use) VALUES "
        "('human:alice', 'human:alice', 'human:alice', 'false')")
    conn.execute(
        "INSERT INTO account_tree (principal, parent_id, root_id, "
        "allow_superior_key_use) VALUES ('bob', 'bob', 'bob', 1)")
    conn.commit()
    conn.close()
    _humans, accounts = _identity_sqlite_load(str(p))
    assert accounts["human:alice"]["allow_superior_key_use"] is False
    assert accounts["bob"]["allow_superior_key_use"] is True


def test_question_mark_in_db_path_is_a_path_not_uri(tmp_path):
    p = tmp_path / "x.db?mode=rwc"
    conn = sqlite3.connect(tmp_path / "real.db")
    conn.execute("CREATE TABLE companies (owner TEXT)")
    conn.execute("INSERT INTO companies VALUES ('human:alice')")
    conn.commit()
    conn.close()
    (tmp_path / "real.db").rename(p)
    report = migrate_shadow_principals(company_db=str(p))
    assert report["company"]["planned"] == 1
    assert sorted(f.name for f in tmp_path.iterdir()) == ["x.db?mode=rwc"]
