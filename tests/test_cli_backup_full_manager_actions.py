"""CLI backup full-manager path: Actions verification drill.

database-75fd6ae7577c: closes the NOT_VERIFIED left by
database-164e1338ac8c -- the full ``BackupCommandManager`` path
(create -> seal -> fresh-instance list/info/verify -> restore)
hashes archives through the Go engine (``src.common.file_hash``
sole authority, fail-closed, no Python fallback), and the Go
binary is built in CI, not on the 1.5-core local host.

Honesty contract:
- Locally without the binary these drills skip (named, not faked).
- The dual-engine-contract workflow's dedicated step sets
  ``JARVIS_REQUIRE_GO_ENGINE=1``; then a missing binary FAILS
  instead of skipping, so an Actions run can never go green on
  a silent skip. The step runs with ``-s`` so the evidence line
  (row counts + canonical hashes + archive sha256) is in the log.
- ci.yml also builds the Go engine, so the full suite runs the
  same drills there.

Evidence is counts + hashes, not "restore returned success":
seeded SQLite tables (bots 7 / approvals 5 / vectors 4) and a
binary file must come back byte/hash-equal in a pristine target,
a wrong password must leave the target untouched, and the
archive checksum reported by a fresh manager instance must equal
both the Go-engine hash and an independent hashlib digest.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from pathlib import Path

import pytest

from src.cli.backup_commands import BackupCommandManager
from src.common.file_hash import sha256_file
from src.common.go_engine import status

ROOT = Path(__file__).resolve().parents[1]
PASSWORD = "actions-drill-pass-123"


def _require_go_engine() -> None:
    available = bool(status()["available"])
    if os.environ.get("JARVIS_REQUIRE_GO_ENGINE") == "1":
        assert available, (
            "JARVIS_REQUIRE_GO_ENGINE=1 but Go engine binary missing; "
            "Actions verification must fail, never skip")
    if not available:
        pytest.skip("go engine binary not built in this env "
                    "(Actions builds it; see dual-engine-contract)")


def _seed_db(path: Path, tables: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        for table, rows in tables.items():
            conn.execute(
                f"CREATE TABLE {table} (id TEXT PRIMARY KEY, val TEXT)")
            conn.executemany(f"INSERT INTO {table} VALUES (?,?)", rows)
        conn.commit()
    finally:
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


def _seed_layout(data: Path) -> dict:
    """Real data-dir shape: config/, memory_store.db, data/, workspace/."""
    (data / "config").mkdir(parents=True)
    (data / "config" / "settings.json").write_text(
        json.dumps({"lang": "zh", "marker": "cli-full-manager"}),
        encoding="utf-8")
    _seed_db(data / "memory_store.db", {
        "bots": [(f"bot-{i}", f"员工{i}") for i in range(7)],
        "approvals": [(f"appr-{i}", "approved" if i % 2 else "rejected")
                      for i in range(5)],
    })
    _seed_db(data / "data" / "knowledge_vectors.sqlite3", {
        "vectors": [(f"vec-{i}", f"dim-{i * 3}") for i in range(4)],
    })
    (data / "workspace").mkdir()
    blob = bytes(range(256)) * 5
    (data / "workspace" / "note.bin").write_bytes(blob)
    (data / "notes.txt").write_text("real payload", encoding="utf-8")
    return {
        "memory": _counts_hashes(data / "memory_store.db"),
        "knowledge": _counts_hashes(
            data / "data" / "knowledge_vectors.sqlite3"),
        "blob_sha256": hashlib.sha256(blob).hexdigest(),
    }


def test_cli_full_manager_encrypted_roundtrip_counts_hash(tmp_path):
    _require_go_engine()
    data = tmp_path / "data"
    data.mkdir()
    before = _seed_layout(data)
    assert before["memory"]["bots"]["count"] == 7
    assert before["memory"]["approvals"]["count"] == 5
    assert before["knowledge"]["vectors"]["count"] == 4

    manager = BackupCommandManager(
        backup_dir=str(tmp_path / "backups"), data_dir=str(data))
    created = manager.create_backup(
        encrypted=True, password=PASSWORD,
        description="cli full-manager actions drill")
    archive = Path(created["file_path"])
    assert created["encrypted"] is True
    assert created["sealed"] is True
    assert archive.suffix == ".lhbak"
    assert archive.is_file()
    assert created["size_bytes"] == archive.stat().st_size
    # Go-engine hash == independent hashlib == reported checksum.
    assert created["checksum"] == sha256_file(archive)
    assert created["checksum"] == hashlib.sha256(
        archive.read_bytes()).hexdigest()
    # Sealed: no plaintext payload markers on disk.
    raw = archive.read_bytes()
    assert "cli-full-manager".encode() not in raw
    assert "员工".encode() not in raw

    # Fresh instance (new process view): list/info/verify re-hash
    # the archive through the Go engine via _metadata_from_archive.
    fresh = BackupCommandManager(
        backup_dir=str(tmp_path / "backups"), data_dir=str(data))
    listing = fresh.list_backups()
    assert listing["total"] == 1
    assert listing["items"][0]["backup_id"] == created["backup_id"]
    info = fresh.get_backup_info(created["backup_id"])
    assert info["checksum"] == created["checksum"]
    assert info["size_bytes"] == created["size_bytes"]
    verified = fresh.verify_backup(created["backup_id"], password=PASSWORD)
    assert verified["verified"] is True
    assert verified["checksum_match"] is True
    assert verified["size_match"] is True
    assert verified["decrypted"] is True
    wrong = fresh.verify_backup(created["backup_id"], password="wrong-pass")
    assert wrong["verified"] is False

    # Wrong password: refused before any write, target untouched.
    target = tmp_path / "new-machine"
    with pytest.raises(ValueError, match="口令错误"):
        fresh.restore_backup(
            created["backup_id"], target=str(target), password="wrong-pass")
    assert not target.exists()

    # Disaster + recovery into a pristine target, real layout.
    restored = fresh.restore_backup(
        created["backup_id"], target=str(target), password=PASSWORD)
    assert restored["status"] == "restored"
    assert restored["files_restored"] == 5, restored
    assert _counts_hashes(target / "memory_store.db") == before["memory"]
    assert _counts_hashes(
        target / "data" / "knowledge_vectors.sqlite3") \
        == before["knowledge"]
    assert hashlib.sha256(
        (target / "workspace" / "note.bin").read_bytes()).hexdigest() \
        == before["blob_sha256"]
    assert json.loads(
        (target / "config" / "settings.json").read_text(
            encoding="utf-8"))["marker"] == "cli-full-manager"
    assert (target / "notes.txt").read_text(
        encoding="utf-8") == "real payload"
    assert not (target / "user_data").exists()
    assert not (target / "memory_data").exists()

    print(
        "CLI_BACKUP_FULL_MANAGER_EVIDENCE "
        f"bots={before['memory']['bots']['count']} "
        f"approvals={before['memory']['approvals']['count']} "
        f"vectors={before['knowledge']['vectors']['count']} "
        f"files_restored={restored['files_restored']} "
        f"archive_sha256={created['checksum']} "
        f"memory_bots_sha256={before['memory']['bots']['sha256']} "
        f"blob_sha256={before['blob_sha256']}")


def test_cli_full_manager_plaintext_fresh_verify_restore(tmp_path):
    _require_go_engine()
    data = tmp_path / "data"
    data.mkdir()
    before = _seed_layout(data)

    manager = BackupCommandManager(
        backup_dir=str(tmp_path / "backups"), data_dir=str(data))
    created = manager.create_backup(description="plaintext drill")
    archive = Path(created["file_path"])
    assert created["encrypted"] is False
    assert archive.is_file()

    fresh = BackupCommandManager(
        backup_dir=str(tmp_path / "backups"), data_dir=str(data))
    assert fresh.list_backups()["total"] == 1
    info = fresh.get_backup_info(created["backup_id"])
    # Fresh metadata checksum comes from the Go engine; it must
    # match an independent hashlib digest of the archive bytes.
    assert info["checksum"] == sha256_file(archive)
    assert info["checksum"] == hashlib.sha256(
        archive.read_bytes()).hexdigest()
    assert fresh.verify_backup(created["backup_id"])["verified"] is True

    target = tmp_path / "plain-target"
    restored = fresh.restore_backup(
        created["backup_id"], target=str(target))
    assert restored["status"] == "restored"
    assert _counts_hashes(target / "memory_store.db") == before["memory"]
    assert hashlib.sha256(
        (target / "workspace" / "note.bin").read_bytes()).hexdigest() \
        == before["blob_sha256"]
    print(
        "CLI_BACKUP_PLAINTEXT_EVIDENCE "
        f"files_restored={restored['files_restored']} "
        f"archive_sha256={info['checksum']}")


def test_actions_workflow_wires_full_manager_drill_no_silent_skip():
    """The Actions step must exist, require the engine, print evidence.

    Runs everywhere (no Go needed): if someone deletes the step or
    the trigger paths, this fails locally before CI silently stops
    covering the full-manager path again.
    """
    workflow = (ROOT / ".github" / "workflows"
                / "dual-engine-contract.yml").read_text(encoding="utf-8")
    # Trigger paths: push + pull_request lists both name the drill
    # and the CLI backup surface it exercises.
    assert workflow.count(
        '"tests/test_cli_backup_full_manager_actions.py"') == 2
    assert workflow.count('"src/cli/backup_commands.py"') == 2
    assert workflow.count('"src/common/file_hash.py"') == 2
    # Dedicated step: binary asserted, require-flag set (no skip),
    # -s so the counts/hash evidence line lands in the run log.
    assert "CLI backup full-manager path (Go hash engine)" in workflow
    assert "test -x go-engine/bin/jarvis-go-engine" in workflow
    assert 'JARVIS_REQUIRE_GO_ENGINE: "1"' in workflow
    assert ("pytest -q -s -p no:cacheprovider "
            "tests/test_cli_backup_full_manager_actions.py") in workflow
