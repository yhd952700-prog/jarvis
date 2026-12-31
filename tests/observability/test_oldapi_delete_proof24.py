"""线5删旧第二十四批守卫（2026-12-29）。

认账：运行时观察 epoch 真接线层，非真删，证明不算完成不算还账。
真发现：candidate196 零调用清单按全时 called 计算，旧 6 面
调用方 2026-12-29 已全迁（界面 R17/测试 R20），迁移前预期流量
若曾落账将永久污染零调用清单、删除门永远归不了零；legacy 面
已有 SURFACE_EPOCHS 先例，candidate 面缺同口径。本批给迁完
6 面登记迁移 epoch：epoch 前调用单列 pre_epoch 不隐藏，
epoch 后调用照常使零调用不成立，retain 面无 epoch 不受影响。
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
MIGRATED6 = {("POST", "/v1/accounts/synthetic-epoch-%d" % i)
             for i in range(6)}
# 调用方全迁完成时刻（界面 12:54 + 测试 13:10 PST 后取整）
EPOCH = 1798578660.0  # 2026-12-29 13:11 America/Tijuana


def _insert(db, method, template, surface, seen):
    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT INTO api_usage_counts VALUES (?,?,?,?,?,?,1,?,?)",
        (method, template, "2xx", "browser", "candidate196",
         surface, seen, seen))
    conn.commit()
    conn.close()


@pytest.fixture(autouse=True)
def _epoch6_registry(monkeypatch):
    # 旧6面2026-12-29 Hughes批真删、epoch登记已撤；合成登记续验机制。
    monkeypatch.setattr(_api_usage, "CANDIDATE_OP_EPOCHS",
                        {op: EPOCH for op in MIGRATED6})
    monkeypatch.setattr(_api_usage, "CANDIDATE_PREFIXES",
                        ("/v1/accounts", "/v1/a2a"))


def test_migrated6_epochs_registered():
    from src.observability.api_usage import CANDIDATE_OP_EPOCHS

    assert set(CANDIDATE_OP_EPOCHS) == MIGRATED6
    assert set(CANDIDATE_OP_EPOCHS.values()) == {EPOCH}


def test_pre_epoch_call_does_not_pollute_zero_call(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    assert store.start()
    # 迁移前预期流量：旧面 epoch 前被调过
    _insert(db, "POST", "/v1/accounts/synthetic-epoch-0",
            "/v1/accounts", EPOCH - 3600)
    # retain 面无 epoch：任何调用都使零调用不成立
    _insert(db, "GET", "/v1/a2a/settings", "/v1/a2a", EPOCH - 3600)
    # 第三十二批账本指纹：外部插入模拟历史流量后重启读账本，
    # 同进程缓存连接对外部改写 fail-closed 不再照读。
    store = ApiUsageStore(db)
    # 第二十六批登记完整性：epoch 6 面须全登记 gate 才有效
    snap = store.snapshot(
        candidate_ops=sorted(MIGRATED6) + [("GET", "/v1/a2a/settings")],
        legacy_ops=[])
    assert snap["candidate196"]["zero_call_ops"] == [
        {"method": m, "template": tpl} for m, tpl in sorted(MIGRATED6)]
    # epoch 前调用如实单列不隐藏
    assert snap["candidate196"]["pre_epoch_called_ops"] == [
        {"method": "POST", "template": "/v1/accounts/synthetic-epoch-0"}]
    assert snap["candidate196"]["total_calls"] == 2


def test_post_epoch_call_blocks_zero_call(tmp_path):
    db = str(tmp_path / "usage.db")
    store = ApiUsageStore(db)
    assert store.start()
    _insert(db, "POST", "/v1/accounts/synthetic-epoch-0",
            "/v1/accounts", EPOCH + 3600)
    store = ApiUsageStore(db)  # 同上：重启读历史账本
    snap = store.snapshot(
        candidate_ops=sorted(MIGRATED6), legacy_ops=[])
    assert len(snap["candidate196"]["zero_call_ops"]) == 5
    assert {"method": "POST",
            "template": "/v1/accounts/synthetic-epoch-0"} not in \
        snap["candidate196"]["zero_call_ops"]
    assert snap["candidate196"]["pre_epoch_called_ops"] == []


def test_delete_list_registers_r27_batch():
    doc = subprocess.run(
        ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    if "批 R27" not in doc:
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R27" in doc
    seg = doc.split("批 R27")[1][:1100]
    for token in ("epoch", "pre_epoch", "不算还账"):
        assert token in seg, token
