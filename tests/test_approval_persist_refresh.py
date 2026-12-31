"""ApprovalWorkflow 跨进程 refresh: DB 为真相, 读前重读台账。"""
from __future__ import annotations

import sqlite3

from src.ai.approval import ApprovalStatus, ApprovalWorkflow


class _Audit:
    def log_event(self, **kw):
        pass


def _wf(path):
    return ApprovalWorkflow(audit_store=_Audit(), persist_path=str(path))


def test_other_instance_submit_visible_and_decidable(tmp_path):
    db = tmp_path / "ledger.db"
    a, b = _wf(db), _wf(db)
    req = a.submit("s", "act", "bot-1")
    assert [r.id for r in b.pending()] == [req.id]
    assert b.approve(req.id, "owner") is not None
    assert a.status(req.id) == ApprovalStatus.APPROVED.value
    assert a.pending() == []
    assert a.approve(req.id, "owner") is None  # 已决不重复批


def test_deleted_row_disappears_on_refresh(tmp_path):
    db = tmp_path / "ledger.db"
    a, b = _wf(db), _wf(db)
    req = a.submit("s", "act", "bot-1")
    assert b.get_request(req.id) is not None
    with sqlite3.connect(str(db)) as conn:
        conn.execute("DELETE FROM workflow_approvals WHERE approval_id=?", (req.id,))
        conn.commit()
    assert b.get_request(req.id) is None
    assert b.pending() == []


def test_in_memory_instance_unaffected(tmp_path):
    wf = ApprovalWorkflow(audit_store=_Audit())
    req = wf.submit("s", "act", "bot-1")
    assert [r.id for r in wf.pending()] == [req.id]
