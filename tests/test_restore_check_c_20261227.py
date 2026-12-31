"""restore-check-c guard 20261227: archive-inner restore shapes fail-closed.

归档是恢复的输入面：exists/deleted/from_parent/sqlite 假值串绝不
真值读（deleted="false" 会删真文件）、容器 content 绝不 repr 落盘、
父链环绝不递归崩、未知 type 绝不假成功、重复 JSON 键绝不后者胜。
探针只临时目录。
"""
from __future__ import annotations

import base64
import json

from src.backup.backup_manager import (
    BackupManager,
    BackupMetadata,
    BackupSource,
    BackupStatus,
    BackupType,
)


def _entry(content=b"hello", **kw):
    e = {"content_b64": base64.b64encode(content).decode(),
         "size_bytes": len(content)}
    e.update(kw)
    return e


def _manager(tmp_path, data_obj=None, raw=None, **meta_kw):
    bdir = tmp_path / "backups"
    bdir.mkdir(parents=True, exist_ok=True)
    mgr = BackupManager(
        backup_dir=bdir,
        source_paths={BackupSource.MEMORY_DATA: tmp_path / "mem",
                      BackupSource.CONFIG: tmp_path / "cfg"})
    payload = raw if raw is not None else json.dumps(data_obj).encode()
    archive = bdir / "b1.bak"
    archive.write_bytes(payload)
    kw = dict(backup_id="b1", backup_type=BackupType.FULL,
              sources=[BackupSource.MEMORY_DATA, BackupSource.CONFIG],
              timestamp=1700000000.0, status=BackupStatus.COMPLETED,
              file_path=str(archive))
    kw.update(meta_kw)
    meta = BackupMetadata(**kw)
    mgr.backups["b1"] = meta
    return mgr, meta


def test_deleted_false_string_never_deletes(tmp_path):
    tgt = tmp_path / "out"
    (tgt / "config").mkdir(parents=True)
    victim = tgt / "config" / "keep.txt"
    victim.write_text("keep")
    data = {"data": {"config": {"exists": True, "type": "directory",
             "files": {"keep.txt": _entry(deleted="false")}}}}
    mgr, _ = _manager(tmp_path, data)
    result = mgr.restore_backup("b1", target_dir=tgt)
    assert result.success is False
    assert victim.read_text() == "keep"


def test_exists_and_from_parent_false_strings_refused(tmp_path):
    tgt = tmp_path / "out"
    data = {"data": {"memory_data": {"exists": "false", "type": "file",
                                     **_entry(b"pwned")}}}
    mgr, _ = _manager(tmp_path, data)
    result = mgr.restore_backup("b1", target_dir=tgt)
    assert result.success is False
    assert not (tgt / "memory_data").exists()

    data = {"data": {"memory_data": {"exists": True, "type": "file",
                                     "from_parent": "false", **_entry()}}}
    mgr, _ = _manager(tmp_path, data)
    result = mgr.restore_backup("b1", target_dir=tgt)
    assert result.success is False
    assert not (tgt / "memory_data").exists()


def test_unknown_type_and_nondict_shapes_refused_neutral(tmp_path):
    for obj in (
        {"data": {"memory_data": {"exists": True, "type": "banana"}}},
        {"data": [1, 2]},
        [1, 2],
        {"data": {"config": {"exists": True, "type": "directory",
                             "files": [1]}}},
        {"nope": {}},
    ):
        mgr, _ = _manager(tmp_path, obj)
        result = mgr.restore_backup("b1", target_dir=tmp_path / "out")
        assert result.success is False, obj
        assert "object has no attribute" not in (result.error_message or "")


def test_container_content_never_written(tmp_path):
    tgt = tmp_path / "out"
    data = {"data": {"memory_data": {"exists": True, "type": "file",
             "content": {"api_key": "SECRET123"}}}}
    mgr, _ = _manager(tmp_path, data)
    result = mgr.restore_backup("b1", target_dir=tgt)
    assert result.success is False
    assert not (tgt / "memory_data").exists()
    assert "SECRET123" not in (result.error_message or "")


def test_parent_cycle_refused_not_crash(tmp_path):
    mgr, _ = _manager(tmp_path, {"data": {}},
                      backup_type=BackupType.INCREMENTAL,
                      parent_backup_id="b1")
    result = mgr.restore_backup("b1", target_dir=tmp_path / "out")
    assert result.success is False


def test_sqlite_false_string_keeps_sidecar(tmp_path):
    tgt = tmp_path / "out"
    tgt.mkdir(parents=True)
    wal = tgt / "memory_data-wal"
    wal.write_text("wal")
    data = {"data": {"memory_data": {"exists": True, "type": "file",
                                     "sqlite": "false", **_entry()}}}
    mgr, _ = _manager(tmp_path, data)
    result = mgr.restore_backup("b1", target_dir=tgt)
    assert result.success is False
    assert wal.read_text() == "wal"


def test_size_bool_and_dup_keys_refused(tmp_path):
    data = {"data": {"memory_data": {"exists": True, "type": "file",
             "content_b64": base64.b64encode(b"x").decode(),
             "size_bytes": True}}}
    mgr, _ = _manager(tmp_path, data)
    assert mgr.restore_backup(
        "b1", target_dir=tmp_path / "out").success is False

    raw = (b'{"data":{"memory_data":{"exists":true,"type":"file",'
           b'"content":"first"}},"data":{"memory_data":{"exists":true,'
           b'"type":"file","content":"second"}}}')
    mgr, _ = _manager(tmp_path, raw=raw)
    result = mgr.restore_backup("b1", target_dir=tmp_path / "out")
    assert result.success is False
    assert not (tmp_path / "out" / "memory_data").exists()


def test_tampered_meta_judged_not_crash(tmp_path):
    mgr, meta = _manager(tmp_path, {"data": {}})
    meta.file_path = {"api_key": "SECRET123"}
    result = mgr.restore_backup("b1", target_dir=tmp_path / "out")
    assert result.success is False
    assert "SECRET123" not in (result.error_message or "")

    mgr, meta = _manager(tmp_path, {"data": {}})
    meta.sources = "memory_data"
    result = mgr.restore_backup("b1", target_dir=tmp_path / "out")
    assert result.success is False
    assert "object has no attribute" not in (result.error_message or "")

    # compressed="false" 只有真 True 才解压：明文归档照常恢复
    data = {"data": {"memory_data": {"exists": True, "type": "file",
                                     **_entry(b"plain")}}}
    mgr, meta = _manager(tmp_path, data)
    meta.compressed = "false"
    result = mgr.restore_backup("b1", target_dir=tmp_path / "out")
    assert result.success is True, result.error_message
    assert (tmp_path / "out" / "memory_data").read_bytes() == b"plain"


def test_legit_archive_still_restores(tmp_path):
    tgt = tmp_path / "out"
    (tgt / "config").mkdir(parents=True)
    stale = tgt / "config" / "stale.txt"
    stale.write_text("stale")
    data = {"data": {
        "memory_data": {"exists": True, "type": "file", **_entry(b"mem")},
        "config": {"exists": True, "type": "directory", "files": {
            "a.txt": _entry(b"aaa"),
            "stale.txt": {"deleted": True},
            "kept.txt": {"from_parent": True, "content_b64": None},
        }},
    }}
    mgr, _ = _manager(tmp_path, data)
    result = mgr.restore_backup("b1", target_dir=tgt)
    assert result.success is True, result.error_message
    assert (tgt / "memory_data").read_bytes() == b"mem"
    assert (tgt / "config" / "a.txt").read_bytes() == b"aaa"
    assert not stale.exists()
    assert result.total_files_restored == 2
