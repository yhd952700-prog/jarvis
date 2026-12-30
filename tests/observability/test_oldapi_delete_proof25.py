"""线5删旧第二十五批守卫（2026-12-29 接续）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：candidate196 snapshot 无 observation_gate，dropped>0 时
zero_call_ops 照样列旧面，与模块 docstring fail-closed 口径
（账本损坏/有 dropped/登记不全时零调用清单清空）不符；legacy
面有 gate、候选面没有，批删证据可被误读为零调用成立。本批给
候选面补同口径 gate：账本不可读/观察未启动/丢写/待写未落盘/
无登记 ops 任一成立，gate 无效且零调用清单清空不冒充。
安全批直接删无；须 Hughes 一次批 6 面，export/recovery 待
FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
"""
import subprocess
from pathlib import Path

import pytest

import src.observability.api_usage as _api_usage
from src.observability.api_usage import ApiUsageStore

ROOT = Path(__file__).resolve().parents[2]
# 第二十六批登记完整性：epoch 6 面全登记 gate 才有效
# 旧6面2026-12-29 Hughes批真删、epoch登记已撤；本守卫以历史6面
# 合成epoch登记续验删除门机制，monkeypatch还原不污染他测。
EPOCH6 = [("POST", "/v1/accounts/synthetic-epoch-%d" % i) for i in range(6)]


@pytest.fixture(autouse=True)
def _epoch6_registry(monkeypatch):
    monkeypatch.setattr(_api_usage, "CANDIDATE_OP_EPOCHS",
                        {op: 1798578660.0 for op in EPOCH6})
    monkeypatch.setattr(_api_usage, "CANDIDATE_PREFIXES",
                        ("/v1/accounts",))


def test_candidate_gate_valid_when_clean(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=[])
    gate = snap["candidate196"]["observation_gate"]
    assert gate == {"zero_call_evidence_valid": True, "reasons": []}
    assert snap["candidate196"]["zero_call_ops"] == [
        {"method": m, "template": tpl} for m, tpl in EPOCH6]


def test_dropped_writes_invalidate_candidate_zero_call(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    store._dropped = 3
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=[])
    gate = snap["candidate196"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "dropped_writes" in gate["reasons"]
    # fail-closed：丢写时零调用清单清空，不把未落盘读成零调用
    assert snap["candidate196"]["zero_call_ops"] == []
    assert snap["candidate196"]["pre_epoch_called_ops"] == []


def test_no_registered_ops_invalidates_candidate_gate(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    snap = store.snapshot(candidate_ops=[], legacy_ops=[])
    gate = snap["candidate196"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "no_registered_ops" in gate["reasons"]
    assert snap["candidate196"]["zero_call_ops"] == []


def test_delete_list_registers_r28_batch():
    doc = subprocess.run(
        ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    if "批 R28" not in doc:
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R28" in doc
    seg = doc.split("批 R28")[1][:1100]
    for token in ("observation_gate", "dropped", "不算还账"):
        assert token in seg, token
