"""补丁重叠复核 B 片：0de32a090..ab96c32a5 新增重叠/真缺陷守卫。

1. approval_store（6dab9891b 新增）自写 portalocker 锁+原子写，
   与 common.atomic_write 唯一权威（e414f2af1 exclusive_file_lock/
   atomic_write_bytes）重叠——须复用，不自写第二份。
2. retention_anchor（3c6e9c238 新增）read-check-append 无跨进程锁：
   两进程交错可 append 回退记录，之后每次 read 都 corrupt。
   须经 append_anchor_guarded 在文件锁内完成。
3. security6 状态（8e9185179 新增）_load 吞一切异常回空状态，
   下一次 save 整份覆盖损坏文件（会话/硬件/隐私/审计链静默清零）；
   且只有 threading.Lock，另一进程的更新会被本进程陈旧内存覆盖。
   须损坏 fail-closed + txn 内文件锁+重读。
"""
from __future__ import annotations

import json
import pathlib
import threading

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_approval_store_reuses_common_lock_and_atomic_write():
    src = (ROOT / "src/ai/desktop_control/approval_store.py").read_text(
        encoding="utf-8")
    assert "portalocker" not in src
    assert "exclusive_file_lock" in src
    assert "atomic_write_bytes" in src


def test_retention_anchor_guarded_append_never_regresses(tmp_path):
    from src.kernels.audit.retention_anchor import (
        append_anchor_guarded, read_anchors, anchor_path_for)

    db = str(tmp_path / "audit.db")

    def rec(tail):
        return {"kind": "checkpoint", "pruned_through_seq": 0,
                "pruned_through_hash": None,
                "pruned_through_link_hash": None,
                "tail_seq": tail, "tail_hash": f"h{tail}"}

    assert append_anchor_guarded(db, rec(10)) == "appended"
    assert append_anchor_guarded(db, rec(10)) == "duplicate"
    assert append_anchor_guarded(db, rec(9)) == "regressing"
    # 并发交错：回退者必须被锁内复查挡下，文件永不 corrupt
    errors = []

    def worker(tail):
        try:
            append_anchor_guarded(db, rec(tail))
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(t,))
               for t in (12, 11, 14, 13, 16, 15)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    records = read_anchors(anchor_path_for(db))  # 不抛 corrupt
    tails = [r["tail_seq"] for r in records]
    assert tails == sorted(tails)
    assert tails[-1] == 16


def test_security6_corrupt_state_fails_closed(tmp_path):
    from src.gateway.security_cluster import _Security6State

    path = tmp_path / "security-cluster-state.json"
    path.write_text("{corrupt", encoding="utf-8")
    with pytest.raises(RuntimeError):
        _Security6State(path)
    # 原文件保留待恢复，未被清零覆盖
    assert path.read_text(encoding="utf-8") == "{corrupt"


def test_security6_txn_reloads_other_process_updates(tmp_path):
    from src.gateway.security_cluster import _Security6State

    path = tmp_path / "security-cluster-state.json"
    a = _Security6State(path)
    b = _Security6State(path)  # B 先建（陈旧内存），模拟另一进程
    with a.txn():
        a.audit_chains["sp-a"] = [{"seq": 1}]
    with b.txn():
        b.audit_chains["sp-b"] = [{"seq": 1}]
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert set(saved["audit_chains"]) == {"sp-a", "sp-b"}
