"""FULLMARKS Phase 2 磁盘线：磁盘压力下优雅降级。

钉住四点（验收原文）：
1. 写盘失败（ENOSPC/EDQUOT/SQLITE_FULL）时：关键路径（审计追加）按
   Phase 1 审计 fail-closed 口径显性失败（AuditDiskFullError、零状态
   变更）；非关键写盘（自动备份、备份归档）暂停并告警/降级，不拖垮网关。
2. 磁盘压力探针可配阈值（写探针 + 可选最小空闲字节），降级态可见
   （日志 + ``disk_status()`` + /v1/ready 的 ``disk`` 检查项），压力
   解除后可恢复。
3. 模拟写盘失败（注入为主；小 tmpfs 挂载需特权，本机以 root 跑但挂载
   命名空间未必允许，失败时跳过并注明；只读目录对 root 无效，不作注入
   手段）→ 网关不死、关键写显性失败、非关键写暂停告警。
4. 恢复后自动/手动恢复正常。

注意：本文件用 autouse fixture 在每个用例前后重置进程单例监视器，
避免用例间通过全局降级态互相污染。
"""
from __future__ import annotations

import errno
import os
import sqlite3
from pathlib import Path

import pytest

from src.backup.auto_backup import AutoBackupDeferred, run_daily_auto_backup
from src.backup.backup_manager import (
    BackupManager,
    BackupSource,
    BackupStatus,
)
from src.common import disk_pressure as dp
from src.common.disk_pressure import (
    DiskPressureMonitor,
    is_disk_full_error,
    probe_write,
)
from src.kernels.audit import (
    AuditDiskFullError,
    AuditEventType,
    AuditScope,
    AuditStore,
)


@pytest.fixture(autouse=True)
def _fresh_monitor():
    dp.reset_disk_monitor()
    yield
    dp.reset_disk_monitor()


# ---------------------------------------------------------------- 分类器 --


def _sqlite_error(message: str, code: int) -> sqlite3.OperationalError:
    exc = sqlite3.OperationalError(message)
    exc.sqlite_errorcode = code  # type: ignore[attr-defined]
    return exc


def test_classifier_os_errnos():
    assert is_disk_full_error(OSError(errno.ENOSPC, "No space left on device"))
    if hasattr(errno, "EDQUOT"):
        assert is_disk_full_error(
            OSError(errno.EDQUOT, "Disk quota exceeded")  # noqa: SLF001
        )
    assert not is_disk_full_error(OSError(errno.EACCES, "Permission denied"))
    assert not is_disk_full_error(OSError(errno.EIO, "Input/output error"))
    assert not is_disk_full_error(None)


def test_classifier_sqlite_codes():
    assert is_disk_full_error(
        _sqlite_error("database or disk is full", 13)  # SQLITE_FULL
    )
    # IOERR 只有带磁盘满文本时才算磁盘满；裸 "disk I/O error" 不算。
    assert is_disk_full_error(
        _sqlite_error("disk I/O error: database or disk is full", 10)
    )
    assert not is_disk_full_error(_sqlite_error("disk I/O error", 10))
    assert not is_disk_full_error(_sqlite_error("database is locked", 5))
    assert not is_disk_full_error(_sqlite_error("database is locked", 6))
    assert not is_disk_full_error(
        _sqlite_error("attempt to write a readonly database", 8)
    )


def test_classifier_audit_disk_full_error():
    assert is_disk_full_error(AuditDiskFullError("the database is full"))
    assert is_disk_full_error(
        ValueError("disk quota exceeded while writing snapshot")
    )


# ---------------------------------------------------------------- 探针 --


def test_probe_write_ok_and_min_free_threshold(tmp_path):
    probe_write(tmp_path)
    # 探针文件不残留。
    assert list(tmp_path.iterdir()) == []
    # 余量阈值高于整盘空闲即报 ENOSPC（文件系统层面的附加阈值）。
    with pytest.raises(OSError) as excinfo:
        probe_write(tmp_path, min_free_bytes=10**18)
    assert excinfo.value.errno == errno.ENOSPC
    assert list(tmp_path.iterdir()) == []


def test_monitor_needs_two_failures_then_recovers():
    calls = {"degraded": [], "recovered": []}
    state = {"fail": False}

    def probe():
        if state["fail"]:
            raise OSError(errno.ENOSPC, "No space left on device")

    monitor = DiskPressureMonitor(
        probe_fn=probe,
        on_degraded=lambda reason: calls["degraded"].append(reason),
        on_recovered=lambda: calls["recovered"].append(True),
    )
    assert monitor.check_once() == "ok"
    assert monitor.degraded is False

    state["fail"] = True
    assert monitor.check_once() == "degraded-confirming"
    assert monitor.degraded is False  # 单次失败不翻转
    assert monitor.check_once() == "degraded"
    assert monitor.degraded is True
    assert len(calls["degraded"]) == 1
    assert monitor.check_once() == "degraded"  # 降级中继续失败不重复回调
    assert len(calls["degraded"]) == 1

    state["fail"] = False
    assert monitor.check_once() == "recovering"
    assert monitor.degraded is True  # 单次成功不恢复
    assert monitor.check_once() == "recovered"
    assert monitor.degraded is False
    assert len(calls["recovered"]) == 1
    status = monitor.status()
    assert status["degraded"] is False
    assert status["degraded_transitions"] == 1
    assert status["recovered_transitions"] == 1


def test_monitor_real_write_failure_fast_path():
    monitor = dp.get_disk_monitor()
    assert monitor.degraded is False
    # 非磁盘错不翻转。
    assert monitor.note_disk_full_error(ValueError("boom")) is False
    assert monitor.degraded is False
    # 真实磁盘满错误立即置降级（不等探针确认），重复命中只记一次。
    assert monitor.note_disk_full_error(
        OSError(errno.ENOSPC, "No space left on device")
    ) is True
    assert monitor.degraded is True
    assert monitor.note_disk_full_error(
        OSError(errno.EDQUOT, "Disk quota exceeded")
    ) is False
    assert dp.disk_degraded() is True
    status = dp.disk_status()
    assert status["status"] == "degraded"
    assert "磁盘压力降级" in status["display_status"]


def test_monitor_recovery_only_via_probe():
    # 快通道置降级后，一次侥幸的真实写成功不清降级；恢复只走探针。
    monitor = DiskPressureMonitor(probe_fn=lambda: None)
    monitor.note_disk_full_error(OSError(errno.ENOSPC, "x"))
    assert monitor.degraded is True
    assert monitor.check_once() == "recovering"
    assert monitor.check_once() == "recovered"
    assert monitor.degraded is False


# ------------------------------------------------------- 非关键写盘降级 --


def _seed_source(source_dir: Path, files: dict):
    source_dir.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        p = source_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


def test_backup_manager_disk_full_removes_partial_and_marks_degraded(
    tmp_path, monkeypatch
):
    """写盘中途磁盘满：显性抛错、半成品归档已删、监视器已降级。"""
    source_dir = tmp_path / "src"
    _seed_source(source_dir, {"a.txt": "hello"})
    backup_dir = tmp_path / "backups"
    manager = BackupManager(
        backup_dir=backup_dir,
        source_paths={BackupSource.CONFIG: source_dir},
        encryption_enabled=True,
        encryption_key=b"k" * 32,
    )

    def _boom(*args, **kwargs):
        dest = args[2]
        dest.write(b"partial-archive-bytes")
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(
        "src.backup.backup_manager.encrypt_backup_stream", _boom
    )
    with pytest.raises(OSError) as excinfo:
        manager.create_backup(description="disk-full injection")
    assert excinfo.value.errno == errno.ENOSPC
    # 半成品归档已被清理：备份目录为空（无 .enc、无 sidecar）。
    assert list(backup_dir.iterdir()) == []
    # 监视器已置降级：后续非关键写盘会暂停。
    assert dp.disk_degraded() is True


def test_backup_manager_normal_create_still_works(tmp_path):
    source_dir = tmp_path / "src"
    _seed_source(source_dir, {"a.txt": "hello"})
    manager = BackupManager(
        backup_dir=tmp_path / "backups",
        source_paths={BackupSource.CONFIG: source_dir},
    )
    meta = manager.create_backup(description="sanity")
    assert meta.status == BackupStatus.COMPLETED
    assert Path(meta.file_path).exists()
    assert dp.disk_degraded() is False


def test_daily_auto_backup_defers_while_degraded(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    dp.note_disk_full_error(OSError(errno.EDQUOT, "Disk quota exceeded"))
    assert dp.disk_degraded() is True
    with pytest.raises(AutoBackupDeferred):
        run_daily_auto_backup(data_dir)
    # 降级态下不写任何归档。
    assert not (data_dir / "backups").exists()


def test_daily_auto_backup_runs_after_recovery(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    # 先降级再恢复（真实探针两次成功），证明恢复后自动备份照常跑。
    monitor = dp.get_disk_monitor()
    monitor.note_disk_full_error(OSError(errno.ENOSPC, "x"))
    assert dp.disk_degraded() is True
    assert monitor.check_once() in ("recovering", "recovered")
    assert monitor.check_once() == "recovered"
    assert dp.disk_degraded() is False
    # 资源管家在测试机上应放行；钉死为 run，避免环境负载抖动误伤本用例
    #（磁盘降级分支在 _resource_throttle_decision 内部、管家之前，不受影响）。
    monkeypatch.setattr(
        "src.ai.resource_steward.throttle_decision", lambda weight: "run"
    )
    meta = run_daily_auto_backup(data_dir)
    assert meta.status == BackupStatus.COMPLETED
    assert Path(meta.file_path).exists()


# ------------------------------------------------------- 关键路径真 FULL --


def _event_count(db_path: Path) -> int:
    conn = sqlite3.connect(str(db_path))
    try:
        return int(
            conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        )
    finally:
        conn.close()


def test_audit_append_on_real_disk_full_fails_closed(tmp_path):
    """真实 SQLITE_FULL（非 mock）：审计追加显性失败、零状态变更。

    做法：正常建库 + 落一笔种子事件后，把 ``max_page_count`` 锁到当前
    页数，再追加一个 200KB 的大事件迫使库增长——SQLite 报 SQLITE_FULL，
    store 有界重试后抛 ``AuditDiskFullError``。网关进程本身不死（本
    用例跑完即证：同一进程内继续断言）。
    """
    db_path = tmp_path / "audit_store.db"
    store = AuditStore(db_path=str(db_path))
    store.log_event(
        AuditEventType.ACCESS_CHECK,
        "test-principal",
        AuditScope.L0,
        "success",
        {"note": "seed"},
    )
    assert _event_count(db_path) == 1

    page_count = store._conn.execute("PRAGMA page_count").fetchone()[0]
    assert page_count > 0
    store._conn.execute(f"PRAGMA max_page_count={page_count}")
    assert (
        store._conn.execute("PRAGMA max_page_count").fetchone()[0]
        == page_count
    )

    with pytest.raises(AuditDiskFullError):
        store.log_event(
            AuditEventType.ACCESS_CHECK,
            "test-principal",
            AuditScope.L0,
            "success",
            # 注意：细节必须是大量短词而非单个 2MB token——``_redact_details``
            # 对大文本是线性但昂贵的（redact_text 约 50 条正则全扫：1.8MB
            # 约 8 秒/次，审计重试 8 次即逾分钟；实测 45 秒未返回。与磁盘
            # 满无关，不属本线修复范围）。约 100KB（~25 页）已足够迫使
            # 17 页的库增长，同样触发真实 SQLITE_FULL，重试总耗时约 12 秒。
            {"blob": "abcdefgh " * 11_000},
        )
    # 零状态变更：失败的追加没有留下任何事件。
    assert _event_count(db_path) == 1
    # 失败被分类为磁盘满（健康面可观测）。
    from src.kernels.audit import get_audit_write_health

    health = get_audit_write_health()
    assert health.get("last_failure_kind") == "disk_full"
    assert health.get("failed", 0) >= 1


# ------------------------------------------------------------- 健康面 --


def test_disk_status_shape_healthy():
    status = dp.disk_status()
    assert status["degraded"] is False
    assert status["status"] == "healthy"
    assert status["enabled"] is True
    assert status["fail_streak"] == 0
    assert isinstance(status["probe_dir"], str)
