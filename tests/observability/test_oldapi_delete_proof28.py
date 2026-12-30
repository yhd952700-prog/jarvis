"""线5删旧第二十八批守卫（2026-12-29）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：snapshot 登记表垃圾条目被 ops_or_empty 静默吞掉——
candidate_ops 混入带 query 原始路径/坏方法/None/短元组时
gate 照样有效、zero_call_ops 照列 6 面；legacy_ops 同样。
枚举坏掉的登记表与异组混入同为证据污染，不得读成零调用成立。
本批：登记条目逐条验形，垃圾条目 registered_ops_malformed
使 candidate/legacy gate 无效且零调用/pre_epoch 清单清空；
重复/影子拼写仍按既有口径去重不误杀，干净登记照常有效。
安全批直接删无；须 Hughes 一次批 6 面，export/recovery 待
FILES 裁定 + Boss 重盖章，批前不删、不代盖章。
"""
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
GARBAGE = [
    ("POST", "/v1/accounts/backup/export?token=secret"),
    ("BAD METHOD", "/v1/accounts/x"),
    None,
    ("POST",),
    ("POST", "not-a-path"),
    123,
]


def test_candidate_gate_invalid_on_malformed_ops(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    snap = store.snapshot(
        candidate_ops=EPOCH6 + GARBAGE,
        legacy_ops=[("GET", "/v1/spaces")])
    gate = snap["candidate196"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "registered_ops_malformed" in gate["reasons"]
    assert snap["candidate196"]["zero_call_ops"] == []
    assert snap["candidate196"]["pre_epoch_called_ops"] == []
    assert snap["candidate196"]["registered_ops"] == 6


def test_legacy_zero_cleared_on_malformed_ops(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    snap = store.snapshot(
        candidate_ops=EPOCH6,
        legacy_ops=[("GET", "/v1/spaces")] + GARBAGE)
    gate = snap["legacy_surfaces"]["/v1/spaces"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "registered_ops_malformed" in gate["reasons"]
    assert snap["legacy_zero_call_ops"] == []


def test_clean_and_duplicate_registration_still_valid(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    snap = store.snapshot(
        candidate_ops=EPOCH6 + [EPOCH6[0], ("post", EPOCH6[0][1])],
        legacy_ops=[("GET", "/v1/spaces"), ("GET", "/v1/spaces")])
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
    assert len(snap["candidate196"]["zero_call_ops"]) == 6
    assert snap["legacy_zero_call_ops"] == [
        {"method": "GET", "template": "/v1/spaces"}]


def test_delete_list_registers_r31_batch():
    doc = subprocess.run(
        ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    if "批 R31" not in doc:
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R31" in doc
    seg = doc.split("批 R31")[1][:1100]
    for token in ("registered_ops_malformed", "不算还账"):
        assert token in seg, token
