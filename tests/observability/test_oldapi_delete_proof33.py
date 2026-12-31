"""线5删旧第三十三批守卫（2026-12-29）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：第三十二批指纹 (dev, ino, size, mtime_ns) 自认残留——
同 size 同 mtime_ns 外部改写漏检。探针实证：外部把
observation_started_at 等长回拨 90 天并恢复 mtime_ns，snapshot
照样 gate 有效、零调用照列 6 面、观察天数虚增 90 天。
本批：指纹扩内容哈希（sha256 全文件），自家每次 commit 后在
锁内刷新；缓存连接每次使用前及 snapshot 读后核验，外部改写
fail-closed，gate 无效、清单清空；自家正常写后照常有效不误杀。
安全批直接删无；须 Hughes 一次批 6 面，export/recovery 待
FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
"""
import os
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


def _restore_stat(db, stat):
    os.utime(db, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    after = Path(db).stat()
    assert after.st_size == stat.st_size
    assert after.st_mtime_ns == stat.st_mtime_ns


def test_same_size_same_mtime_backdate_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    stat = Path(db).stat()
    conn = sqlite3.connect(db)
    row = conn.execute(
        "SELECT value FROM api_usage_meta"
        " WHERE key = 'observation_started_at'").fetchone()[0]
    backdated = repr(float(row) - 90 * 86400)
    backdated = backdated.ljust(len(row), "0")[:len(row)]
    assert len(backdated) == len(row)
    conn.execute(
        "UPDATE api_usage_meta SET value = ?"
        " WHERE key = 'observation_started_at'", (backdated,))
    conn.commit()
    conn.close()
    _restore_stat(db, stat)
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    _assert_gate_invalid(snap)
    assert snap["observation_days"] == 0.0


def test_same_size_same_mtime_row_delete_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    assert store.record("POST", {"route": _Route()}, 200, {}) is True
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert len(snap["candidate196"]["zero_call_ops"]) == 5
    stat = Path(db).stat()
    conn = sqlite3.connect(db)
    conn.execute("DELETE FROM api_usage_counts")
    conn.commit()
    conn.close()
    _restore_stat(db, stat)
    _assert_gate_invalid(store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))


def test_same_size_same_mtime_count_tamper_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    assert store.record("POST", {"route": _Route()}, 200, {}) is True
    stat = Path(db).stat()
    conn = sqlite3.connect(db)
    # count 1 -> 9 同页等长改写，恢复 mtime 后指纹 stat 全同
    conn.execute("UPDATE api_usage_counts SET count = 9")
    conn.commit()
    conn.close()
    _restore_stat(db, stat)
    _assert_gate_invalid(store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))


def test_own_writes_still_valid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    assert store.record("POST", {"route": _Route()}, 200, {}) is True
    assert store.record_legacy_space_read("list_legacy") is True
    assert store.enqueue("POST", {"route": _Route()}, 200, {}) is True
    assert store.flush(timeout=5.0) is True
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
    assert len(snap["candidate196"]["zero_call_ops"]) == 5
    assert snap["legacy_space_reads"]["total"] == 1
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
    assert time.time() > 0
