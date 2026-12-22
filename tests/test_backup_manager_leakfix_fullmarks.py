"""FULLMARKS 泄漏修复 Phase 1：BackupManager 流式创建 + 真增量。

钉住四点：
1. 流式创建峰值：40MB 归档峰值增量 <30MB（旧路约 +250MB）。
2. 增量正确：full → 改一个文件/加一个文件 → incremental 只含变过的文件，
   且 full + incremental 链式恢复 == 源态；无变化时增量包文件数为 0。
3. 旧格式归档仍可恢复（indent=2 的整份 json.dumps 旧包）。
4. 流式加密与旧 encrypt_backup_bytes 字节格式互通。
"""

from __future__ import annotations

import gc
import gzip
import hashlib
import io
import json
import os
import resource
import sqlite3
from pathlib import Path

from src.backup.backup_manager import (
    BackupManager,
    BackupSource,
    BackupStatus,
    BackupType,
    decrypt_backup_bytes,
    encrypt_backup_bytes,
    encrypt_backup_stream,
)


def _manager(tmp_path, source_dir, **kwargs):
    backup_dir = tmp_path / "backups"
    return BackupManager(
        backup_dir=backup_dir,
        source_paths={BackupSource.CONFIG: source_dir},
        **kwargs,
    )


def _seed_source(source_dir: Path, files: dict):
    source_dir.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        p = source_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8")


def _peak_rss_mb(fn):
    gc.collect()
    before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    fn()
    gc.collect()
    after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    return after - before


def _read_archive(meta, key=None):
    """读回一个归档的 JSON（解密 + 解压），返回解析后的 dict。"""
    raw = Path(meta.file_path).read_bytes()
    if meta.encrypted:
        assert key is not None
        raw = decrypt_backup_bytes(raw, key)
    if meta.compressed:
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


# ----------------------------------------------------------------------
# 1. 流式创建峰值
# ----------------------------------------------------------------------


def test_streaming_create_peak_bounded(tmp_path):
    """20MB 随机数据归档：峰值增量 <30MB（旧路约 6 倍 ≈ 120MB）。
    夹具刻意 ≤20MB：/tmp 为 512M tmpfs，40MB 夹具在测试进程内
    多份同持时会先把 /tmp 写满（与被测代码无关）。"""
    source = tmp_path / "source"
    _seed_source(source, {
        "big.bin": os.urandom(10 * 1024 * 1024),
        "big2.bin": os.urandom(10 * 1024 * 1024),
        "small.txt": "hello",
    })
    manager = _manager(tmp_path, source)

    def _run():
        meta = manager.create_backup(
            backup_type=BackupType.FULL, compress=True, description="peak"
        )
        assert meta.status == BackupStatus.COMPLETED
        assert meta.size_bytes > 20 * 1024 * 1024  # 随机数据压不动

    delta = _peak_rss_mb(_run)
    assert delta < 30.0, f"streaming create peak delta {delta:.1f}MB >= 30MB"


def test_streaming_create_encrypted_peak_bounded(tmp_path):
    """加密 + 压缩 20MB 归档：峰值增量 <30MB（旧路约 6 倍 ≈ 120MB）。"""
    source = tmp_path / "source"
    _seed_source(source, {
        "big.bin": os.urandom(20 * 1024 * 1024),
    })
    key = os.urandom(32)
    manager = _manager(
        tmp_path, source, encryption_enabled=True, encryption_key=key
    )

    holder = {}

    def _run():
        meta = manager.create_backup(
            backup_type=BackupType.FULL, compress=True, description="peak-enc"
        )
        assert meta.status == BackupStatus.COMPLETED
        holder["meta"] = meta

    delta = _peak_rss_mb(_run)
    # verify_backup 是整份读回校验（已知遗留，不在本轮创建路径内），
    # 不计入创建峰值，单独在测量外跑。
    assert manager.verify_backup(holder["meta"].backup_id) is True
    assert delta < 30.0, f"encrypted streaming peak {delta:.1f}MB >= 30MB"


# ----------------------------------------------------------------------
# 2. 增量正确性
# ----------------------------------------------------------------------


def test_incremental_contains_only_changed_files(tmp_path):
    """full 后改 1 个文件、加 1 个文件：增量包只含这 2 个文件。"""
    source = tmp_path / "source"
    _seed_source(source, {"a.txt": "aaa", "b.txt": "bbb", "c.txt": "ccc"})
    manager = _manager(tmp_path, source)
    full = manager.create_backup(backup_type=BackupType.FULL, compress=False)
    assert full.status == BackupStatus.COMPLETED

    (source / "b.txt").write_text("bbb-changed", encoding="utf-8")
    (source / "d.txt").write_text("ddd-new", encoding="utf-8")
    inc = manager.create_backup(
        backup_type=BackupType.INCREMENTAL,
        parent_backup_id=full.backup_id,
        compress=False,
    )
    assert inc.status == BackupStatus.COMPLETED
    assert inc.parent_backup_id == full.backup_id
    data = _read_archive(inc)
    files = data["data"]["config"]["files"]
    assert sorted(files) == ["b.txt", "d.txt"]
    assert data["data"]["config"]["file_count"] == 2


def test_incremental_no_changes_is_empty(tmp_path):
    """无变化时增量包文件数为 0，且仍可恢复。"""
    source = tmp_path / "source"
    _seed_source(source, {"a.txt": "aaa"})
    manager = _manager(tmp_path, source)
    full = manager.create_backup(backup_type=BackupType.FULL, compress=False)
    inc = manager.create_backup(
        backup_type=BackupType.INCREMENTAL,
        parent_backup_id=full.backup_id,
        compress=False,
    )
    data = _read_archive(inc)
    assert data["data"]["config"]["file_count"] == 0
    assert data["data"]["config"]["files"] == {}


def test_full_plus_incremental_chain_restores_source_state(tmp_path):
    """full + incremental 链式恢复 == 源端最终态。"""
    source = tmp_path / "source"
    _seed_source(source, {"a.txt": "aaa", "b.txt": "bbb"})
    manager = _manager(tmp_path, source)
    full = manager.create_backup(backup_type=BackupType.FULL, compress=False)
    (source / "b.txt").write_text("bbb-v2", encoding="utf-8")
    (source / "c.txt").write_text("ccc", encoding="utf-8")
    inc = manager.create_backup(
        backup_type=BackupType.INCREMENTAL,
        parent_backup_id=full.backup_id,
        compress=False,
    )

    target = tmp_path / "restored"
    target_manager = BackupManager(
        backup_dir=tmp_path / "backups",
        source_paths={BackupSource.CONFIG: target},
    )
    result = target_manager.restore_backup(inc.backup_id)
    assert result.success is True
    assert (target / "a.txt").read_text() == "aaa"
    assert (target / "b.txt").read_text() == "bbb-v2"
    assert (target / "c.txt").read_text() == "ccc"


def test_incremental_without_parent_falls_back_to_full(tmp_path):
    """没有父备份时增量请求回落全量，并如实记 incremental_fallback。"""
    source = tmp_path / "source"
    _seed_source(source, {"a.txt": "aaa"})
    manager = _manager(tmp_path, source)
    inc = manager.create_backup(
        backup_type=BackupType.INCREMENTAL, compress=False
    )
    assert inc.status == BackupStatus.COMPLETED
    assert inc.metadata.get("incremental_fallback") == "full_no_parent_manifest"
    data = _read_archive(inc)
    assert sorted(data["data"]["config"]["files"]) == ["a.txt"]


def test_differential_uses_latest_full(tmp_path):
    """DIFFERENTIAL 取最近 FULL 作父：full → inc → 改文件 → diff 含
    自 full 以来全部变化（含 inc 已带走的改动）。"""
    source = tmp_path / "source"
    _seed_source(source, {"a.txt": "aaa", "b.txt": "bbb"})
    manager = _manager(tmp_path, source)
    full = manager.create_backup(backup_type=BackupType.FULL, compress=False)
    (source / "a.txt").write_text("aaa-v2", encoding="utf-8")
    manager.create_backup(
        backup_type=BackupType.INCREMENTAL,
        parent_backup_id=full.backup_id,
        compress=False,
    )
    (source / "b.txt").write_text("bbb-v2", encoding="utf-8")
    diff = manager.create_backup(
        backup_type=BackupType.DIFFERENTIAL, compress=False
    )
    assert diff.parent_backup_id is None  # 自动取父，不写死 parent
    data = _read_archive(diff)
    assert sorted(data["data"]["config"]["files"]) == ["a.txt", "b.txt"]


def test_sqlite_source_streams_and_restores(tmp_path):
    """SQLite 源仍走 VACUUM INTO 快照：流式写出后恢复的库可打开。"""
    source = tmp_path / "source"
    source.mkdir(parents=True)
    db_path = source / "app.sqlite3"
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    conn.executemany("INSERT INTO t VALUES (?, ?)", [(i, f"v{i}") for i in range(100)])
    conn.commit()
    conn.close()
    manager = _manager(tmp_path, source)
    full = manager.create_backup(backup_type=BackupType.FULL, compress=False)
    assert full.status == BackupStatus.COMPLETED
    data = _read_archive(full)
    entry = data["data"]["config"]["files"]["app.sqlite3"]
    assert entry["sqlite"] is True

    target = tmp_path / "restored"
    target_manager = BackupManager(
        backup_dir=tmp_path / "backups",
        source_paths={BackupSource.CONFIG: target},
    )
    result = target_manager.restore_backup(full.backup_id)
    assert result.success is True
    conn = sqlite3.connect(target / "app.sqlite3")
    assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 100
    conn.close()


# ----------------------------------------------------------------------
# 3. 旧格式归档仍可恢复
# ----------------------------------------------------------------------


def test_old_format_archive_still_restores(tmp_path):
    """旧路格式（indent=2 整份 json.dumps、无 manifest sidecar）的归档
    仍可被新 restore 恢复。"""
    source = tmp_path / "source"
    _seed_source(source, {"a.txt": "aaa", "b.txt": "bbb"})
    # 手工造一个旧格式归档 + meta sidecar（模拟旧版写盘）。
    import base64 as _b64

    backup_data = {
        "backup_id": "oldfmt-1",
        "backup_type": "full",
        "sources": ["config"],
        "timestamp": 1700000000.0,
        "description": "old format",
        "parent_backup_id": None,
        "data": {
            "config": {
                "exists": True,
                "type": "directory",
                "path": str(source),
                "files": {
                    "a.txt": {
                        "encoding": "base64",
                        "content_b64": _b64.b64encode(b"aaa").decode("ascii"),
                        "size_bytes": 3,
                        "modified": 1700000000.0,
                        "sqlite": False,
                    },
                    "b.txt": {
                        "encoding": "base64",
                        "content_b64": _b64.b64encode(b"bbb").decode("ascii"),
                        "size_bytes": 3,
                        "modified": 1700000000.0,
                        "sqlite": False,
                    },
                },
                "file_count": 2,
                "size_bytes": 6,
            }
        },
    }
    payload = gzip.compress(
        json.dumps(backup_data, indent=2, default=str).encode("utf-8")
    )
    backup_path = tmp_path / "backups" / "oldfmt-1.tar.gz"
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    backup_path.write_bytes(payload)
    meta = {
        "backup_id": "oldfmt-1",
        "backup_type": "full",
        "sources": ["config"],
        "timestamp": 1700000000.0,
        "size_bytes": len(payload),
        "checksum": hashlib.sha256(payload).hexdigest(),
        "compressed": True,
        "encrypted": False,
        "status": "completed",
        "file_path": str(backup_path),
        "parent_backup_id": None,
        "description": "old format",
        "metadata": {},
    }
    (tmp_path / "backups" / "oldfmt-1.meta.json").write_text(
        json.dumps(meta), encoding="utf-8"
    )
    fresh = BackupManager(
        backup_dir=tmp_path / "backups",
        source_paths={BackupSource.CONFIG: tmp_path / "restored"},
    )
    assert fresh.get_backup("oldfmt-1") is not None
    result = fresh.restore_backup("oldfmt-1")
    assert result.success is True
    assert (tmp_path / "restored" / "a.txt").read_text() == "aaa"
    assert (tmp_path / "restored" / "b.txt").read_text() == "bbb"


# ----------------------------------------------------------------------
# 4. 流式加密与旧格式互通
# ----------------------------------------------------------------------


def test_streaming_encryption_matches_legacy_format():
    """流式加密输出可被 decrypt_backup_bytes 解密，且与一发加密同为
    age 新格式 LHAGE1（旧 LHBAK1/2 只读、永不新写）。"""
    key = os.urandom(32)
    plaintext = os.urandom(1024 * 1024 + 123)
    buf = io.BytesIO()
    n = encrypt_backup_stream(io.BytesIO(plaintext), key, buf)
    blob = buf.getvalue()
    assert n == len(blob)
    assert blob[:6] == b"LHAGE1"
    assert decrypt_backup_bytes(blob, key) == plaintext
    legacy = encrypt_backup_bytes(plaintext, key)
    assert legacy[:6] == b"LHAGE1"
    # age 头部 stanza 为 base64 文本，长度随随机文件钥匙的编码
    # 填充而变，两次加密不保证等长；只钉开销有界且互通解密。
    assert len(plaintext) < len(blob) < len(plaintext) + 4096
    assert len(plaintext) < len(legacy) < len(plaintext) + 4096
    assert abs(len(legacy) - len(blob)) < 1024
    assert decrypt_backup_bytes(legacy, key) == plaintext
