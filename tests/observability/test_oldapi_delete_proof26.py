"""线5删旧第二十六批守卫（2026-12-29）。

认账：删除门证据完整性真接线层，非真删，证明不算完成不算还账。
真发现：candidate196 gate 只查登记非空——迁完 epoch 6 面缺席
（如 lazy 路由未补齐时 registered_ops 只枚举到子集）gate 照样
有效、零调用清单照列，与模块 docstring「登记不全时 gate 无效、
零调用清单清空」不符；legacy 面 gate 无 pending_writes 口径，
且 legacy_zero_call_ops 只在账本不可读时清空，dropped>0 时
gate 已无效零调用清单却照列旧面，批删证据可被误读。
本批：候选面 epoch 6 面须全在登记内否则 registered_ops_incomplete
且零调用/pre_epoch 同清空；legacy gate 补 pending_writes，
legacy 零调用清单在账本不可读/观察未启动/丢写/待写时清空
（calls_observed 不清其它面零调用，调用面本身已被排除）。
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
                        ("/v1/accounts", "/v1/a2a"))


def test_candidate_gate_invalid_when_epoch_ops_unregistered(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    # 只登记一个 retain 面，迁完 6 面全缺席：登记不全不得有效
    snap = store.snapshot(
        candidate_ops=[("GET", "/v1/a2a/settings")], legacy_ops=[])
    gate = snap["candidate196"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "registered_ops_incomplete" in gate["reasons"]
    assert snap["candidate196"]["zero_call_ops"] == []
    assert snap["candidate196"]["pre_epoch_called_ops"] == []


def test_candidate_gate_valid_when_epoch_ops_registered(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    snap = store.snapshot(candidate_ops=EPOCH6, legacy_ops=[])
    gate = snap["candidate196"]["observation_gate"]
    assert gate == {"zero_call_evidence_valid": True, "reasons": []}
    assert len(snap["candidate196"]["zero_call_ops"]) == 6


def test_legacy_zero_call_cleared_on_dropped_writes(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    store._dropped = 3
    snap = store.snapshot(
        candidate_ops=EPOCH6, legacy_ops=[("GET", "/v1/spaces")])
    gate = snap["legacy_surfaces"]["/v1/spaces"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "dropped_writes" in gate["reasons"]
    # fail-closed：gate 无效时零调用清单清空，不把丢写读成零调用
    assert snap["legacy_zero_call_ops"] == []


def test_legacy_gate_reports_pending_writes(tmp_path):
    store = ApiUsageStore(str(tmp_path / "usage.db"))
    assert store.start()
    # 模拟队列有未落盘待写（snapshot flush 有界排不空的实态）；
    # 真队列会被写者线程消费竞态，改桩队列钉死 unfinished=1。
    class _PendingQueue:
        unfinished_tasks = 1

    store._queue = _PendingQueue()  # type: ignore[assignment]
    snap = store.snapshot(
        candidate_ops=EPOCH6, legacy_ops=[("GET", "/v1/spaces")])
    gate = snap["legacy_surfaces"]["/v1/spaces"]["observation_gate"]
    assert "pending_writes" in gate["reasons"]
    assert snap["legacy_zero_call_ops"] == []


def test_delete_list_registers_r29_batch():
    doc = subprocess.run(
        ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    if "批 R29" not in doc:
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R29" in doc
    seg = doc.split("批 R29")[1][:1100]
    for token in ("registered_ops_incomplete", "pending_writes", "不算还账"):
        assert token in seg, token
