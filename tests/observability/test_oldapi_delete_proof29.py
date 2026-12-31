"""线5删旧第二十九批守卫（2026-12-29）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：dropped 丢写计数只在内存（_note_dropped 单漏斗），
网关重启后新 store dropped 归零，snapshot candidate/legacy
gate 重新有效、零调用清单照列 6 面——丢掉的那次调用永久
消失，与模块口径「重启不归零，零调用证据跨重启成立」不符。
本批：dropped 计数落账本 meta 跨重启保留，重启后 gate 仍
无效、零调用/pre_epoch/legacy 清单清空；持久值形态坏掉
fail-closed 账本不可读；无丢写干净重启照常有效不误杀。
安全批直接删无；须 Hughes 一次批 6 面，export/recovery 待
FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
"""
import sqlite3
import subprocess
from pathlib import Path

import pytest

import src.observability.api_usage as _api_usage
from src.observability.api_usage import ApiUsageStore

ROOT = Path(__file__).resolve().parents[2]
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


def test_dropped_writes_survive_restart_candidate_gate(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    assert store.start()
    store._note_dropped()
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["dropped_writes"] == 1
    assert snap["candidate196"]["observation_gate"][
        "zero_call_evidence_valid"] is False
    # 模拟网关重启：同账本新 store，dropped 不得归零读成零调用。
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    gate = snap["candidate196"]["observation_gate"]
    assert snap["dropped_writes"] >= 1
    assert gate["zero_call_evidence_valid"] is False
    assert "dropped_writes" in gate["reasons"]
    assert snap["candidate196"]["zero_call_ops"] == []
    assert snap["candidate196"]["pre_epoch_called_ops"] == []


def test_dropped_writes_survive_restart_legacy_zero_cleared(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    assert store.start()
    store._note_dropped()
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    gate = snap["legacy_surfaces"]["/v1/spaces"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "dropped_writes" in gate["reasons"]
    assert snap["legacy_zero_call_ops"] == []
    assert snap["legacy_space_reads"]["dropped_writes"] >= 1


def test_clean_restart_still_valid(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    assert store.start()
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["dropped_writes"] == 0
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
    assert len(snap["candidate196"]["zero_call_ops"]) == 6
    assert snap["legacy_zero_call_ops"] == [
        {"method": "GET", "template": "/v1/spaces"}]


def test_malformed_persisted_dropped_fail_closed(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    assert store.start()
    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT OR REPLACE INTO api_usage_meta(key, value)"
        " VALUES ('dropped_writes', 'garbage')")
    conn.commit()
    conn.close()
    restarted = ApiUsageStore(db)
    snap = restarted.snapshot(candidate_ops=EPOCH6, legacy_ops=LEGACY)
    assert snap["observation_ledger_error"] is not None
    assert snap["candidate196"]["observation_gate"][
        "zero_call_evidence_valid"] is False
    assert snap["candidate196"]["zero_call_ops"] == []
    assert snap["legacy_zero_call_ops"] == []


def test_delete_list_registers_r32_batch():
    doc = subprocess.run(
        ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    if "批 R32" not in doc:
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R32" in doc
    seg = doc.split("批 R32")[1][:1100]
    for token in ("dropped", "重启", "不算还账"):
        assert token in seg, token
