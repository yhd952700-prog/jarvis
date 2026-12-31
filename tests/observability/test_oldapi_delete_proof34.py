"""线5删旧第三十四批守卫（2026-12-29）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：第三十三批内容哈希只核主文件。探针实证：外部切 WAL、
在 -wal 覆盖层把 observation_started_at 回拨 90 天，再恢复主
文件字节与 mtime_ns，主文件指纹全同，snapshot 照样读到覆盖层
gate 有效、零调用照列 6 面、观察天数虚增 90 天。
本批：本店 DELETE journal 模式永不合法产生 -wal/-shm 侧车；
指纹捕获与核验见侧车即 fail-closed，gate 无效、清单清空；
自家正常写后照常有效不误杀。重启首连的 WAL 迁移 checkpoint
不在本批（与主文件重启采纳同为既有残留，如实登记）。
安全批直接删无；须 Hughes 一次批 6 面，export/recovery 待
FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
"""
import os
import shutil
import sqlite3
import time
from pathlib import Path

import pytest

import src.observability.api_usage as _api_usage
from src.observability.api_usage import ApiUsageStore

# 旧6面2026-12-29 Hughes批真删、epoch登记已撤；本守卫以历史6面
# 合成epoch登记续验删除门机制，monkeypatch还原不污染他测。
EPOCH6 = [("POST", "/v1/accounts/synthetic-epoch-%d" % i) for i in range(6)]


@pytest.fixture(autouse=True)
def _epoch6_registry(monkeypatch):
    monkeypatch.setattr(_api_usage, "CANDIDATE_OP_EPOCHS",
                        {op: 1798578660.0 for op in EPOCH6})
    monkeypatch.setattr(_api_usage, "CANDIDATE_PREFIXES",
                        ("/v1/accounts",))
LEGACY = [("GET", "/v1/spaces")]


def _assert_gate_invalid(snap):
    gate = snap["candidate196"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert snap["candidate196"]["zero_call_ops"] == []
    assert snap["candidate196"]["pre_epoch_called_ops"] == []
    legacy_gate = snap["legacy_surfaces"]["/v1/spaces"]["observation_gate"]
    assert legacy_gate["zero_call_evidence_valid"] is False
    assert snap["legacy_zero_call_ops"] == []
    assert snap["observation_days"] == 0.0


def _started_store(db):
    store = ApiUsageStore(db)
    assert store.start() is True
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
    assert len(snap["candidate196"]["zero_call_ops"]) == 6
    return store


class _Route:
    path = "/v1/accounts/synthetic-epoch-0"


def _wal_overlay_backdate(db, tmp_path):
    """外部 WAL 覆盖层回拨起点，主文件字节/mtime 恢复原样。"""
    stat = Path(db).stat()
    backup = str(tmp_path / "main.bak")
    shutil.copyfile(db, backup)
    conn = sqlite3.connect(db)
    assert conn.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
    conn.execute(
        "UPDATE api_usage_meta SET value = ?"
        " WHERE key = 'observation_started_at'",
        (repr(time.time() - 90 * 86400),))
    conn.commit()
    shutil.copyfile(backup, db)
    os.utime(db, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert Path(db + "-wal").exists()
    return conn


def test_wal_overlay_backdate_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    conn = _wal_overlay_backdate(db, tmp_path)
    try:
        _assert_gate_invalid(
            store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))
    finally:
        conn.close()


def test_wal_overlay_write_not_adopted(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    conn = _wal_overlay_backdate(db, tmp_path)
    try:
        # 写路径核验先行：不得把覆盖层采纳为自家指纹后照常有效
        assert store.record("POST", {"route": _Route()}, 200, {}) is False
        _assert_gate_invalid(
            store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))
    finally:
        conn.close()


def test_wal_sidecar_alone_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    Path(db + "-shm").write_bytes(b"")
    _assert_gate_invalid(store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))


def test_own_writes_still_valid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    assert store.record("POST", {"route": _Route()}, 200, {}) is True
    assert store.record_legacy_space_read("list_legacy") is True
    assert store.enqueue("POST", {"route": _Route()}, 200, {}) is True
    assert store.flush(timeout=5.0) is True
    assert not Path(db + "-wal").exists()
    assert not Path(db + "-shm").exists()
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
    assert len(snap["candidate196"]["zero_call_ops"]) == 5
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
