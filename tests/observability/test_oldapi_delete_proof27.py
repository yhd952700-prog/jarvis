"""线5删旧第二十七批守卫（2026-12-29）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：snapshot 登记表不验分组——正式面 /v1/owner/*、
/v1/knowledge/search 与 legacy 面混入 candidate_ops 时 gate
照样有效、zero_call_ops 照列正式面；candidate 面混入
legacy_ops 时 legacy_zero_call_ops 同样照列。生产调用方
registered_ops 虽已分类，但 gate 是删除证据权威，不得信任
调用方分组，混入即证据污染可被误读为旧面零调用成立。
本批：登记表按 classify_template 分组过滤，混入异组面
registered_ops_extraneous 使 gate 无效且零调用清单清空，
registered_ops 只计本组真登记面。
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


def test_candidate_gate_invalid_on_extraneous_ops(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    snap = store.snapshot(
        candidate_ops=EPOCH6 + [
            ("POST", "/v1/owner/backup/export"),
            ("GET", "/v1/knowledge/search"),
            ("GET", "/v1/spaces"),
        ],
        legacy_ops=[])
    gate = snap["candidate196"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "registered_ops_extraneous" in gate["reasons"]
    assert snap["candidate196"]["zero_call_ops"] == []
    assert snap["candidate196"]["pre_epoch_called_ops"] == []
    # registered_ops 只计本组真登记面，不把正式面算进候选登记
    assert snap["candidate196"]["registered_ops"] == 6


def test_legacy_zero_cleared_on_extraneous_ops(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    snap = store.snapshot(
        candidate_ops=EPOCH6,
        legacy_ops=[
            ("GET", "/v1/spaces"),
            ("POST", "/v1/accounts/backup/export"),
            ("GET", "/v1/owner/backup/export"),
        ])
    gate = snap["legacy_surfaces"]["/v1/spaces"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "registered_ops_extraneous" in gate["reasons"]
    assert snap["legacy_zero_call_ops"] == []


def test_clean_registration_still_valid(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    snap = store.snapshot(
        candidate_ops=EPOCH6, legacy_ops=[("GET", "/v1/spaces")])
    assert snap["candidate196"]["observation_gate"] == {
        "zero_call_evidence_valid": True, "reasons": []}
    assert len(snap["candidate196"]["zero_call_ops"]) == 6
    assert snap["legacy_zero_call_ops"] == [
        {"method": "GET", "template": "/v1/spaces"}]


def test_delete_list_registers_r30_batch():
    doc = subprocess.run(
        ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    if "批 R30" not in doc:
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R30" in doc
    seg = doc.split("批 R30")[1][:1100]
    for token in ("registered_ops_extraneous", "不算还账"):
        assert token in seg, token
