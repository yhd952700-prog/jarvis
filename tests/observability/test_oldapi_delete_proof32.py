"""线5删旧第三十二批守卫（2026-12-29）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：第三十一批只验账本文件身份 (dev, ino)。同一 inode 原地
外部改写——删掉计数行、回拨 observation_started_at——snapshot
照样 gate 有效、零调用照列 6 面、观察天数虚增，证据被同文件
改写洗白。
本批：账本指纹扩为 (dev, ino, size, mtime_ns)，自家每次 commit
后在锁内刷新指纹；缓存连接每次使用前及 snapshot 读后核验，
外部改写 fail-closed，gate 无效、清单清空；自家正常写后
照常有效不误杀。
安全批直接删无；须 Hughes 一次批 6 面，export/recovery 待
FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
"""
import sqlite3
import time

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


def test_external_row_delete_same_inode_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    assert store.record("POST", {"route": _Route()}, 200, {}) is True
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert len(snap["candidate196"]["zero_call_ops"]) == 5
    conn = sqlite3.connect(db)
    conn.execute("DELETE FROM api_usage_counts")
    conn.commit()
    conn.close()
    _assert_gate_invalid(store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))


def test_external_backdate_started_same_inode_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    conn = sqlite3.connect(db)
    conn.execute(
        "UPDATE api_usage_meta SET value = ?"
        " WHERE key = 'observation_started_at'",
        (repr(time.time() - 90 * 86400),))
    conn.commit()
    conn.close()
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    _assert_gate_invalid(snap)
    assert snap["observation_days"] == 0.0


def test_external_meta_insert_same_inode_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT OR REPLACE INTO api_usage_meta(key, value)"
        " VALUES ('dropped_writes', '0')")
    conn.commit()
    conn.close()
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
    # 干净同文件重启照常有效
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
