"""线5删旧第三十一批守卫（2026-12-29）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：账本连接缓存后，账本文件被删/被换成空文件/被换成另一份
账本，snapshot 仍读缓存连接的旧 inode，candidate/legacy gate
照样有效、零调用清单照列 6 面（observation_persisted=False 也
不拦），磁盘上证据已不存在/已不是同一份却读成零调用成立。
本批：_connect 捕获账本文件身份（dev+ino），缓存连接每次使用
前核验文件仍是同一份；缺失/被换 fail-closed，gate 无效、
零调用/pre_epoch/legacy 清单清空；干净同文件重启照常有效。
安全批直接删无；须 Hughes 一次批 6 面，export/recovery 待
FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
"""
import os
import shutil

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


def test_ledger_deleted_after_connect_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    os.unlink(db)
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["observation_persisted"] is False
    _assert_gate_invalid(snap)


def test_ledger_replaced_empty_after_connect_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    os.unlink(db)
    (tmp_path / "usage.db").write_bytes(b"")
    _assert_gate_invalid(store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))


def test_ledger_swapped_with_other_ledger_gate_invalid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = _started_store(db)
    other = str(tmp_path / "other.db")
    _started_store(other)
    os.unlink(db)
    shutil.copyfile(other, db)
    _assert_gate_invalid(store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))


def test_clean_same_file_restart_still_valid(tmp_path):
    db = str(tmp_path / "usage.db")
    _started_store(db)
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
    assert len(snap["candidate196"]["zero_call_ops"]) == 6
    assert snap["legacy_zero_call_ops"] == [
        {"method": "GET", "template": "/v1/spaces"}]
