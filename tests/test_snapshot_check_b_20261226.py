"""snapshot-check-b: upgrade snapshot export/list/resolve shapes fail closed."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest

from src.upgrade.backups import export_data_snapshot
from src.upgrade.errors import RollbackError, SnapshotError
from src.upgrade.manager import UpgradeManager, _BACKUP_SCHEMA

SHA = hashlib.sha256(b"hi").hexdigest()


def _backup(root: Path, manifest, files=None) -> Path:
    backup = root / "backup"
    (backup / "data").mkdir(parents=True)
    for rel, content in ({"a.txt": b"hi"} if files is None else files).items():
        path = backup / "data" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    (backup / "data-backup.json").write_text(
        json.dumps(manifest), encoding="utf-8")
    return backup


def _manifest(**entry_kw):
    entry = {"kind": "data", "relpath": "a.txt", "sha256": SHA,
             "sqlite": False}
    entry.update(entry_kw)
    return {"schema": "jarvis.data-backup/1", "entries": [entry]}


def test_export_rejects_garbage_manifest_shapes(tmp_path):
    for manifest in (["x"], {"schema": "jarvis.data-backup/1",
                              "entries": "a.txt"},
                     {"schema": "jarvis.data-backup/1",
                      "entries": ["a.txt"]}):
        backup = _backup(tmp_path / str(abs(hash(json.dumps(manifest)))),
                         manifest)
        with pytest.raises(SnapshotError):
            export_data_snapshot(backup, backup.parent / "dest")
        assert not (backup.parent / "dest").exists()


def test_export_requires_true_sha_and_flag(tmp_path):
    for kw in ({"sha256": ""}, {"sha256": "zz"}, {"sha256": {"t": 1}}):
        backup = _backup(tmp_path / f"b{len(kw['sha256'])}", _manifest(**kw))
        with pytest.raises(SnapshotError):
            export_data_snapshot(backup, backup.parent / "dest")
    backup = _backup(tmp_path / "flag", _manifest(sqlite="false"))
    out = export_data_snapshot(backup, tmp_path / "flag-dest")
    assert out.sqlite_count == 0


def test_export_container_fields_do_not_ride(tmp_path):
    for kw in ({"kind": {"token": "SECRET"}},
               {"relpath": {"token": "SECRET"}}):
        backup = _backup(tmp_path / list(kw)[0], _manifest(**kw))
        with pytest.raises(SnapshotError) as exc:
            export_data_snapshot(backup, backup.parent / "dest")
        assert "SECRET" not in str(exc.value)
    backup = _backup(tmp_path / "meta", _manifest())
    out = export_data_snapshot(
        backup, tmp_path / "meta-dest",
        backup_meta={"backup_id": {"token": "SECRET"},
                     "from_version": {"x": 1}})
    snap = json.loads(Path(out.manifest_path).read_text(encoding="utf-8"))
    assert out.backup_id == "backup"
    assert snap["from_version"] == ""
    assert "SECRET" not in json.dumps(snap)
    backup2 = _backup(tmp_path / "meta2", _manifest())
    out2 = export_data_snapshot(backup2, tmp_path / "meta2-dest",
                                backup_meta=["x"])  # type: ignore[arg-type]
    assert out2.backup_id == "backup"


def test_export_rejects_dup_symlink_and_nested_dest(tmp_path):
    entry = {"kind": "data", "relpath": "a.txt", "sha256": SHA}
    backup = _backup(tmp_path / "dup", {"schema": "jarvis.data-backup/1",
                                        "entries": [entry, dict(entry)]})
    with pytest.raises(SnapshotError):
        export_data_snapshot(backup, tmp_path / "dup-dest")

    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"hi")
    backup = _backup(tmp_path / "link", _manifest(), files={})
    os.symlink(outside, backup / "data" / "a.txt")
    with pytest.raises(SnapshotError):
        export_data_snapshot(backup, tmp_path / "link-dest")

    backup = _backup(tmp_path / "nest", _manifest())
    with pytest.raises(SnapshotError):
        export_data_snapshot(backup, backup / "export")


def _manager(root: Path) -> UpgradeManager:
    manager = object.__new__(UpgradeManager)

    class _Config:
        backup_root = root

    manager.config = _Config()  # type: ignore[attr-defined]
    return manager


def test_list_backups_cleans_garbage_meta_and_limit(tmp_path):
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "backup.json").write_text(json.dumps(["x"]), encoding="utf-8")
    good = tmp_path / "b1"
    good.mkdir()
    (good / "backup.json").write_text(json.dumps({
        "schema": _BACKUP_SCHEMA,
        "backup_id": {"token": "SECRET"},
        "created_at": {"x": 1},
        "code_file_count": {"x": 1},
        "data_file_count": -5,
        "data_sqlite_count": True,
        "data_total_bytes": "12",
        "key_tables": {"app.db": ["t", {"token": "SECRET"}], "x": "no"},
    }), encoding="utf-8")
    rows = _manager(tmp_path).list_backups(limit={"x": 1})  # type: ignore[arg-type]
    assert len(rows) == 1
    row = rows[0]
    assert row["backup_id"] == "b1"
    assert row["created_at"] == ""
    assert row["code_file_count"] == row["data_file_count"] == 0
    assert row["data_sqlite_count"] == row["data_total_bytes"] == 0
    assert row["key_tables"] == {"app.db": ["t"]}
    assert "SECRET" not in json.dumps(rows)
    assert _manager(tmp_path).list_backups(limit=float("nan")) == rows
    assert len(_manager(tmp_path).list_backups(limit=-3)) == 1


def test_resolve_and_read_backup_reject_traversal(tmp_path):
    manager = _manager(tmp_path)
    for bid in ("../outside", "a/b", "..", {"token": "SECRET"}):
        with pytest.raises(RollbackError) as exc:
            manager._resolve_backup_id(bid)  # type: ignore[arg-type]
        assert "SECRET" not in str(exc.value)
    assert manager._resolve_backup_id("b1") == "b1"
    bad = tmp_path / "b1"
    bad.mkdir()
    (bad / "backup.json").write_text(json.dumps(["x"]), encoding="utf-8")
    with pytest.raises(RollbackError):
        manager._read_backup("b1")
    with pytest.raises(RollbackError):
        manager._read_backup("../outside")
