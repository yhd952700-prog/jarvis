"""影子 principal 存量迁移工具负测.

前片 (b51b7d568) 归一了入口/查找拼写, 但存量行仍是影子拼写
("human:alice" / " alice "): membership 查找按规范名查不到影子行,
身份行与规范行并存时索引只认其一. 本工具把存量行迁到规范名:
dry-run 默认只报计划; --apply 前备份; 身份行先验 HMAC 旧标签再
重签 (验不过/无钥匙带标签/有钥匙无标签一律跳过, 绝不给未认证行
补签); 身份规范+影子并存冲突跳过人工合并; membership 并存合并
取最高角色; role:/空规范名绝不迁 (不给保留名洗白).
"""
import json
import sqlite3

import pytest

from src.kernels.identity import _persistence as P
from src.kernels.identity.shadow_migrate import migrate_shadow_principals

KEY = "9f2c7a41b8e05d63c1f4a9276b3e58d0a4c6f19e2b7d3058a9c4e6f1b2d8073a"  # strong fixture (ci35)


@pytest.fixture
def key_env(monkeypatch):
    monkeypatch.setenv(P.HUMAN_IDENTITIES_INTEGRITY_KEY_ENV, KEY)


def _company_db(path):
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE companies(company_id TEXT PRIMARY KEY, name TEXT,
            owner TEXT, created_at REAL);
        CREATE TABLE company_spaces(space_id TEXT PRIMARY KEY,
            company_id TEXT, name TEXT, created_at REAL);
        CREATE TABLE space_memberships(space_id TEXT, principal_id TEXT,
            role TEXT, created_at REAL,
            PRIMARY KEY(space_id, principal_id));
        CREATE TABLE file_space_map(owner TEXT, space_id TEXT, area TEXT,
            legacy_rel TEXT, new_rel TEXT, manifest TEXT, migrated_at REAL,
            PRIMARY KEY(owner, space_id, area));
        """)
    conn.execute("INSERT INTO companies VALUES('co1','A',' human:alice',1)")
    conn.execute("INSERT INTO company_spaces VALUES('sp1','co1','A',1)")
    # 影子 owner + 规范 viewer 并存 -> 合并取 owner, 最早 created_at
    conn.execute("INSERT INTO space_memberships VALUES('sp1','human:alice','owner',2)")
    conn.execute("INSERT INTO space_memberships VALUES('sp1','alice','viewer',5)")
    # 纯影子成员 -> 改名
    conn.execute("INSERT INTO space_memberships VALUES('sp1',' human:bob ','member',3)")
    # 保留名影子 -> 绝不迁
    conn.execute("INSERT INTO space_memberships VALUES('sp1','human:role:admin','viewer',4)")
    conn.execute("INSERT INTO file_space_map VALUES('human:alice','sp1','private','a','b','[]',1)")
    conn.execute("INSERT INTO file_space_map VALUES('human:carol','sp1','private','a','b','[]',1)")
    conn.execute("INSERT INTO file_space_map VALUES('carol','sp1','private','x','y','[]',1)")
    conn.commit()
    conn.close()


def _legacy_db(path):
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE spaces(space_id TEXT PRIMARY KEY, name TEXT, intro TEXT,
            owner TEXT, created_at REAL, updated_at REAL);
        CREATE TABLE space_members(space_id TEXT, principal TEXT, role TEXT,
            joined_at REAL, PRIMARY KEY(space_id, principal));
        CREATE TABLE space_tasks(item_id TEXT PRIMARY KEY, space_id TEXT,
            title TEXT, status TEXT, assignee TEXT, created_by TEXT,
            created_at REAL, updated_at REAL);
        """)
    conn.execute("INSERT INTO spaces VALUES('s1','A','','human:alice',1,1)")
    conn.execute("INSERT INTO space_members VALUES('s1','human:alice','admin',2)")
    conn.execute("INSERT INTO space_members VALUES('s1','alice','member',6)")
    conn.execute("INSERT INTO space_tasks VALUES('t1','s1','x','todo','human:bob','human:alice',1,1)")
    conn.commit()
    conn.close()


def _identity_sqlite(path, humans, accounts):
    store = P.SqliteHumanIdentityStore(str(path))
    for entry in humans:
        assert store.upsert(entry)
    for record in accounts:
        assert store.upsert_account(record)
    # Legacy shadow rows predate write-surface canonicalization:
    # upsert_account now stores canonical principals, so restore
    # the shadow spelling raw (integrity tag stays valid: it is
    # computed over the normalized/canonical record).
    conn = sqlite3.connect(path)
    spellings = [r["principal"] for r in accounts]
    for record in accounts:
        canonical = record["principal"].removeprefix("human:")
        if canonical in spellings and record["principal"] != canonical:
            # Canonical + shadow coexist: duplicate the stored row
            # under the shadow spelling instead of renaming it.
            conn.execute(
                "INSERT INTO account_tree SELECT ?, parent_id, depth,"
                " ?, permissions, allow_superior_key_use,"
                " key_auth_source, status, security_epoch,"
                " activation_hash, activation_expires_at,"
                " activation_attempts, recovery_hash, created_at,"
                " updated_at, source, integrity FROM account_tree"
                " WHERE principal=?",
                (record["principal"], record["root_id"], canonical))
            continue
        conn.execute(
            "UPDATE account_tree SET principal=?, parent_id=?,"
            " root_id=? WHERE principal=?",
            (record["principal"], record["parent_id"],
             record["root_id"], canonical))
    conn.commit()
    conn.close()
    return store


def _human(principal, permissions=("read",), scope="L1"):
    return {"principal": principal, "display_name": principal,
            "permissions": list(permissions), "scope": scope,
            "registered_at": "2026-01-01T00:00:00+00:00", "source": "test"}


def _account(principal, parent=None, root=None):
    return {"principal": principal, "parent_id": parent, "depth": 0,
            "root_id": root or principal, "permissions": [],
            "status": "active", "source": "test"}


def test_dry_run_reports_without_writing(tmp_path):
    company, legacy = tmp_path / "cs.db", tmp_path / "spaces.db"
    _company_db(company)
    _legacy_db(legacy)
    report = migrate_shadow_principals(
        company_db=str(company), legacy_db=str(legacy), apply=False)
    assert report["apply"] is False
    assert report["company"]["planned"] >= 3
    assert report["legacy"]["planned"] >= 2
    conn = sqlite3.connect(company)
    rows = conn.execute(
        "SELECT principal_id FROM space_memberships ORDER BY principal_id"
    ).fetchall()
    assert ("human:alice",) in rows  # 未写
    assert not list(tmp_path.glob("*.bak"))


def test_missing_dbs_not_created(tmp_path):
    report = migrate_shadow_principals(
        identity_location=str(tmp_path / "humans.json"),
        identity_backend="file",
        company_db=str(tmp_path / "cs.db"),
        legacy_db=str(tmp_path / "spaces.db"), apply=True)
    assert report["company"]["scanned"] == 0
    assert not (tmp_path / "cs.db").exists()
    assert not (tmp_path / "spaces.db").exists()
    assert not (tmp_path / "humans.json").exists()


def test_company_and_legacy_apply_merge(tmp_path):
    company, legacy = tmp_path / "cs.db", tmp_path / "spaces.db"
    _company_db(company)
    _legacy_db(legacy)
    report = migrate_shadow_principals(
        company_db=str(company), legacy_db=str(legacy), apply=True)
    conn = sqlite3.connect(company)
    assert conn.execute("SELECT owner FROM companies").fetchone()[0] == "alice"
    members = dict(conn.execute(
        "SELECT principal_id, role FROM space_memberships").fetchall())
    assert members == {"alice": "owner", "bob": "member",
                       "human:role:admin": "viewer"}  # 保留名未迁
    created = conn.execute(
        "SELECT created_at FROM space_memberships WHERE principal_id='alice'"
    ).fetchone()[0]
    assert created == 2  # 最早
    owners = sorted(r[0] for r in conn.execute(
        "SELECT owner FROM file_space_map").fetchall())
    # alice 改名; carol 规范行已存在 -> 影子行冲突保留不删
    assert owners == ["alice", "carol", "human:carol"]
    assert any(c["reason"] == "file_map_conflict"
               for c in report["company"]["conflicts"])
    assert any(c["reason"] == "reserved_role"
               for c in report["company"]["conflicts"])
    assert list(tmp_path.glob("cs.db.pre-shadow-migrate-*.bak"))
    conn2 = sqlite3.connect(legacy)
    assert conn2.execute("SELECT owner FROM spaces").fetchone()[0] == "alice"
    assert conn2.execute(
        "SELECT principal, role FROM space_members").fetchall() == [
        ("alice", "admin")]
    task = conn2.execute(
        "SELECT assignee, created_by FROM space_tasks").fetchone()
    assert task == ("bob", "human:alice")  # assignee 迁, 历史 created_by 不改
    # 幂等: 第二遍除冲突外零计划
    again = migrate_shadow_principals(
        company_db=str(company), legacy_db=str(legacy), apply=True)
    assert again["company"]["renamed"] == 0
    assert again["company"]["merged"] == 0
    assert again["legacy"]["planned"] == 0


def test_identity_sqlite_rename_resigns_and_refs(tmp_path, key_env):
    path = tmp_path / "humans.db"
    _identity_sqlite(path, [_human("human:alice")],
                     [_account("human:alice"),
                      _account("kid", parent="human:alice",
                               root="human:alice")])
    report = migrate_shadow_principals(
        identity_location=str(path), identity_backend="sqlite", apply=True)
    assert report["identity"]["renamed"] >= 2
    store = P.SqliteHumanIdentityStore(str(path))
    humans = store.load_all()
    assert [h["principal"] for h in humans] == ["alice"]
    accounts = {a["principal"]: a for a in store.load_accounts()}
    assert set(accounts) == {"alice", "kid"}
    assert accounts["kid"]["parent_id"] == "alice"
    assert accounts["kid"]["root_id"] == "alice"
    assert accounts["alice"]["root_id"] == "alice"


def test_identity_both_exist_conflict_skipped(tmp_path, key_env):
    path = tmp_path / "humans.db"
    _identity_sqlite(path, [_human("alice"), _human("human:alice")],
                     [_account("alice"), _account("human:alice")])
    report = migrate_shadow_principals(
        identity_location=str(path), identity_backend="sqlite", apply=True)
    assert report["identity"]["renamed"] == 0
    assert any(c["reason"] == "identity_conflict"
               for c in report["identity"]["conflicts"])
    store = P.SqliteHumanIdentityStore(str(path))
    assert sorted(h["principal"] for h in store.load_all()) == [
        "alice", "human:alice"]


def test_identity_unverifiable_or_unsigned_skipped(tmp_path, key_env):
    path = tmp_path / "humans.db"
    store = _identity_sqlite(path, [_human("human:alice")], [])
    # 篡改标签 -> 验不过跳过
    conn = sqlite3.connect(path)
    conn.execute("UPDATE human_identities SET integrity='hmac-sha256:00'")
    # 无标签行 + 有钥匙 -> 绝不补签
    conn.execute(
        "INSERT INTO human_identities VALUES('human:bob','bob','[]','L0',"
        "'','test',NULL,NULL)")
    conn.commit()
    conn.close()
    report = migrate_shadow_principals(
        identity_location=str(path), identity_backend="sqlite", apply=True)
    assert report["identity"]["renamed"] == 0
    reasons = {c["reason"] for c in report["identity"]["conflicts"]}
    assert "integrity_unverifiable" in reasons
    assert store.load_all() == []


def test_identity_no_key_no_tag_renames(tmp_path, monkeypatch):
    monkeypatch.delenv(P.HUMAN_IDENTITIES_INTEGRITY_KEY_ENV, raising=False)
    path = tmp_path / "humans.db"
    _identity_sqlite(path, [_human("human:alice")], [_account("human:alice")])
    report = migrate_shadow_principals(
        identity_location=str(path), identity_backend="sqlite", apply=True)
    assert report["identity"]["renamed"] >= 2
    conn = sqlite3.connect(path)
    assert conn.execute(
        "SELECT principal, integrity FROM human_identities").fetchall() == [
        ("alice", None)]


def test_identity_json_rename(tmp_path, key_env):
    path = tmp_path / "humans.json"
    store = P.JsonFileStore(str(path))
    assert store.upsert(_human("human:alice"))
    assert store.upsert_account(_account("human:alice"))
    assert store.upsert_account(
        _account("kid", parent="human:alice", root="human:alice"))
    # Restore legacy shadow spelling raw (see _identity_sqlite).
    document = json.loads(path.read_text(encoding="utf-8"))
    accounts = document["accounts"]
    accounts["human:alice"] = accounts.pop("alice")
    accounts["human:alice"]["principal"] = "human:alice"
    accounts["human:alice"]["root_id"] = "human:alice"
    accounts["kid"]["parent_id"] = "human:alice"
    accounts["kid"]["root_id"] = "human:alice"
    path.write_text(json.dumps(document), encoding="utf-8")
    report = migrate_shadow_principals(
        identity_location=str(path), identity_backend="file", apply=True)
    assert report["identity"]["renamed"] >= 2
    fresh = P.JsonFileStore(str(path))
    assert [h["principal"] for h in fresh.load_all()] == ["alice"]
    accounts = {a["principal"]: a for a in fresh.load_accounts()}
    assert accounts["kid"]["parent_id"] == "alice"
    assert list(tmp_path.glob("humans.json.pre-shadow-migrate-*.bak"))


def test_cli_dry_run_json(tmp_path, capsys):
    from scripts.migrate_shadow_principals import main
    company = tmp_path / "cs.db"
    _company_db(company)
    rc = main(["--company-db", str(company), "--legacy-db",
               str(tmp_path / "none.db"), "--identity-location",
               str(tmp_path / "none.json"), "--identity-backend", "file"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["apply"] is False
    assert out["company"]["planned"] >= 3


def test_blocked_account_rename_rolls_back_child_refs(tmp_path, key_env):
    path = tmp_path / "humans.db"
    _identity_sqlite(path, [], [_account("human:alice"),
                                _account("kid", parent="human:alice",
                                         root="human:alice")])
    conn = sqlite3.connect(path)
    conn.execute("UPDATE account_tree SET integrity='hmac-sha256:00' "
                 "WHERE principal='human:alice'")
    conn.commit()
    conn.close()
    report = migrate_shadow_principals(
        identity_location=str(path), identity_backend="sqlite", apply=True)
    assert report["identity"]["planned"] == 0
    conn = sqlite3.connect(path)
    rows = dict(conn.execute(
        "SELECT principal, parent_id FROM account_tree").fetchall())
    assert rows == {"human:alice": None, "kid": "human:alice"}


def test_backup_path_reported_and_empty_canonical(tmp_path):
    company = tmp_path / "cs.db"
    _company_db(company)
    conn = sqlite3.connect(company)
    conn.execute(
        "INSERT INTO space_memberships VALUES('sp1','human:','viewer',9)")
    conn.commit()
    conn.close()
    report = migrate_shadow_principals(company_db=str(company), apply=True)
    assert report["company"]["backup"]
    assert any(c["reason"] == "empty_canonical"
               for c in report["company"]["conflicts"])
    conn = sqlite3.connect(company)
    assert ("human:",) in conn.execute(
        "SELECT principal_id FROM space_memberships").fetchall()
