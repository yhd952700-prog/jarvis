"""线5删旧第三十批守卫（2026-12-29）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：第二十九批把 dropped 落账本，但只在 _note_dropped 当下
尝试落盘。账本当时不可建（目录被文件占/盘未就绪）时落盘失败，
之后账本恢复、start 成功也不补落；网关再重启 dropped 归零，
candidate/legacy gate 重新有效、零调用清单照列——丢写证据
跨重启被洗白。连接前发生的丢写（队列满/分类异常）同理。
本批：_connect 成功后若内存 dropped 高于账本持久值即补落
meta，重启读回 gate 仍无效、清单清空；干净重启照常有效。
安全批直接删无；须 Hughes 一次批 6 面，export/recovery 待
FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
"""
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
    assert snap["dropped_writes"] >= 1
    assert gate["zero_call_evidence_valid"] is False
    assert "dropped_writes" in gate["reasons"]
    assert snap["candidate196"]["zero_call_ops"] == []
    assert snap["candidate196"]["pre_epoch_called_ops"] == []
    legacy_gate = snap["legacy_surfaces"]["/v1/spaces"]["observation_gate"]
    assert legacy_gate["zero_call_evidence_valid"] is False
    assert "dropped_writes" in legacy_gate["reasons"]
    assert snap["legacy_zero_call_ops"] == []


def test_dropped_before_ledger_ready_survives_recovery_and_restart(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("x")
    db = str(blocker / "usage.db")
    store = ApiUsageStore(db)
    assert store.start() is False
    blocker.unlink()
    blocker.mkdir()
    assert store.start() is True
    _assert_gate_invalid(store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))
    restarted = ApiUsageStore(db)
    _assert_gate_invalid(
        restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))


def test_dropped_before_first_connect_persisted_on_connect(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    store._note_dropped()
    store._note_dropped()
    store._note_dropped()
    assert store.start() is True
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["dropped_writes"] >= 1  # 跨重启为下限，gate 无效为准
    _assert_gate_invalid(snap)


def test_dropped_before_snapshot_connect_survives_restart(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    store._note_dropped()
    _assert_gate_invalid(store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))
    restarted = ApiUsageStore(db)
    _assert_gate_invalid(
        restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY))


def test_clean_recovery_restart_still_valid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    assert store.start() is True
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["dropped_writes"] == 0
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
    assert len(snap["candidate196"]["zero_call_ops"]) == 6
    assert snap["legacy_zero_call_ops"] == [
        {"method": "GET", "template": "/v1/spaces"}]
