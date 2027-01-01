"""Encrypted backup/restore + bad-version recovery regression drill.

database-164e1338ac8c: the round-trip and the bad-version path must
lose no rows. Proven with per-table row counts + canonical row hashes,
not "restore returned success":

1. Seed a real SQLite DB (2 tables) + binary file, encrypted backup
   (age LHAGE1), record counts/hashes.
2. Bad-version archives (LHAGE2/LHAGE9/LHBAK0/LHBAK9) and a wrong key
   are each refused against a sentinel target that already holds live
   rows: the sentinel counts/hashes must be byte-identical after every
   refusal, and a bad version must say "unsupported backup format
   version", never the misleading "encryption_key missing or wrong"
   (the defect this drill caught).
3. Destroy the source, restore the good archive, counts/hashes equal.
4. CLI sealed archive with a future format version
   (jarvis.cli-backup.encrypted/2) is refused as version-unsupported
   with the target untouched; the original then restores equal.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from pathlib import Path

import pytest

from src.backup.backup_manager import (
    BackupManager,
    BackupSource,
    UnsupportedBackupVersionError,
    decrypt_backup_bytes,
    encrypt_backup_bytes,
)

KEY = bytes(range(32))


def _seed_db(path: Path) -> None:
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE bots (id TEXT PRIMARY KEY, space_id TEXT, name TEXT)")
    conn.execute(
        "CREATE TABLE approvals (id TEXT PRIMARY KEY, bot_id TEXT, status TEXT)")
    for i in range(7):
        conn.execute("INSERT INTO bots VALUES (?,?,?)",
                     (f"bot-{i}", f"space-{i % 2}", f"员工{i}"))
    for i in range(5):
        conn.execute("INSERT INTO approvals VALUES (?,?,?)",
                     (f"appr-{i}", f"bot-{i}",
                      "approved" if i % 2 else "rejected"))
    conn.commit()
    conn.close()


def _counts_hashes(db: Path) -> dict:
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        out = {}
        for (table,) in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"):
            rows = conn.execute(
                f'SELECT * FROM "{table}" ORDER BY 1, 2').fetchall()
            out[table] = {
                "count": len(rows),
                "sha256": hashlib.sha256(json.dumps(
                    rows, ensure_ascii=False).encode()).hexdigest(),
            }
        return out
    finally:
        conn.close()


@pytest.mark.parametrize("magic", [b"LHAGE2", b"LHAGE9", b"LHBAK0", b"LHBAK9"])
def test_decrypt_bad_version_is_version_error_not_wrong_key(magic):
    blob = magic + encrypt_backup_bytes(b"payload", KEY)[6:]
    with pytest.raises(UnsupportedBackupVersionError,
                       match="unsupported backup format version"):
        decrypt_backup_bytes(blob, KEY)
    # Still a ValueError: existing except-ValueError callers unchanged.
    with pytest.raises(ValueError):
        decrypt_backup_bytes(blob, KEY)


def test_encrypted_roundtrip_and_bad_version_recovery_lose_no_rows(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    _seed_db(data / "app.db")
    blob = bytes(range(256)) * 3
    (data / "note.bin").write_bytes(blob)
    before = _counts_hashes(data / "app.db")
    assert before["bots"]["count"] == 7
    assert before["approvals"]["count"] == 5

    manager = BackupManager(
        backup_dir=tmp_path / "backups",
        source_paths={BackupSource.USER_DATA: data},
        encryption_enabled=True, encryption_key=KEY)
    meta = manager.create_backup()
    archive = Path(meta.file_path)
    original = archive.read_bytes()
    assert original.startswith(b"LHAGE1")
    assert "员工".encode() not in original
    assert manager.verify_backup(meta.backup_id) is True

    # Sentinel target holding live rows a refused restore must not touch.
    sentinel = tmp_path / "sentinel"
    (sentinel / "user_data").mkdir(parents=True)
    shutil.copy(data / "app.db", sentinel / "user_data" / "app.db")
    conn = sqlite3.connect(sentinel / "user_data" / "app.db")
    conn.execute("INSERT INTO bots VALUES ('sentinel','s','哨兵')")
    conn.commit()
    conn.close()
    sentinel_before = _counts_hashes(sentinel / "user_data" / "app.db")
    assert sentinel_before["bots"]["count"] == 8

    for magic in (b"LHAGE2", b"LHAGE9", b"LHBAK0", b"LHBAK9"):
        archive.write_bytes(magic + original[6:])
        result = manager.restore_backup(meta.backup_id, target_dir=sentinel)
        assert result.success is False
        assert "unsupported backup format version" in result.error_message
        assert "encryption_key" not in result.error_message
        assert manager.verify_backup(meta.backup_id) is False
        assert _counts_hashes(sentinel / "user_data" / "app.db") == sentinel_before
    archive.write_bytes(original)

    # Wrong key keeps the key wording (contrast with bad version).
    wrong = BackupManager(
        backup_dir=tmp_path / "backups",
        source_paths={BackupSource.USER_DATA: data},
        encryption_enabled=True, encryption_key=b"z" * 32)
    result = wrong.restore_backup(meta.backup_id, target_dir=sentinel)
    assert result.success is False
    assert "encryption_key" in result.error_message
    assert _counts_hashes(sentinel / "user_data" / "app.db") == sentinel_before

    # Disaster + recovery with the good archive: no rows lost.
    shutil.rmtree(data)
    restored = tmp_path / "restored"
    result = manager.restore_backup(meta.backup_id, target_dir=restored)
    assert result.success is True, result.error_message
    assert result.total_files_restored == 2
    assert _counts_hashes(restored / "user_data" / "app.db") == before
    assert hashlib.sha256(
        (restored / "user_data" / "note.bin").read_bytes()).hexdigest() \
        == hashlib.sha256(blob).hexdigest()


def test_cli_future_format_version_refused_then_original_opens(tmp_path):
    # _seal_archive/_open_archive are the CLI encrypted-archive authority;
    # the full BackupCommandManager path additionally needs the Go hash
    # engine (built in CI, absent locally), so this drill pins the
    # version gate at the authority both paths share.
    from src.cli.backup_commands import _open_archive, _seal_archive

    data = tmp_path / "data"
    data.mkdir()
    _seed_db(data / "app.db")
    before = _counts_hashes(data / "app.db")
    payload = (data / "app.db").read_bytes()

    archive = tmp_path / "backup.lhbak"
    archive.write_bytes(_seal_archive(
        payload, password="drill-pass-123", header={"backup_id": "drill"}))
    document = json.loads(archive.read_text(encoding="utf-8"))
    assert document["format"] == "jarvis.cli-backup.encrypted/1"

    document["format"] = "jarvis.cli-backup.encrypted/2"
    archive.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match="备份格式版本不受支持"):
        _open_archive(archive, password="drill-pass-123")

    document["format"] = "jarvis.cli-backup.encrypted/1"
    archive.write_text(json.dumps(document), encoding="utf-8")
    opened = _open_archive(archive, password="drill-pass-123")
    assert hashlib.sha256(opened).hexdigest() == hashlib.sha256(payload).hexdigest()
    recovered = tmp_path / "recovered.db"
    recovered.write_bytes(opened)
    assert _counts_hashes(recovered) == before
