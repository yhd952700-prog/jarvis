"""理由核查 2026-12-26: ApprovalWorkflow 决定理由须归一.

此前 _decide 对 reason 零校验: 非字符串 (list/None/int) 原样进
审计 details 与台账 comment (sqlite 绑定 list 直接崩/回滚),
超长理由无界进审计链与台账 (网关面已 cap 1000, 内部面
probation/trial 直调无 cap), 纯空白理由原样存。
登记: docs/REASON-CHECK-20261226.md
"""
from __future__ import annotations

from src.ai.approval import ApprovalWorkflow


class _AuditStub:
    def __init__(self):
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


def _wf():
    audit = _AuditStub()
    return ApprovalWorkflow(audit_store=audit), audit


def test_non_string_reason_refused_stays_pending():
    for bad in (None, 123, ["x"], {"r": 1}, True):
        wf, audit = _wf()
        req = wf.submit(subject="s", action="a", requester="bot-1")
        assert wf.approve(req.id, "hughes", bad) is None
        assert wf.status(req.id) == "pending"
        assert audit.events == []


def test_overlong_reason_refused_stays_pending():
    wf, audit = _wf()
    req = wf.submit(subject="s", action="a", requester="bot-1")
    assert wf.reject(req.id, "hughes", "x" * 1001) is None
    assert wf.status(req.id) == "pending"
    assert audit.events == []
    # 网关口径内 (1000) 照常可决
    decided = wf.reject(req.id, "hughes", "x" * 1000)
    assert decided is not None and decided.reason == "x" * 1000


def test_reason_trimmed_and_audit_matches_stored():
    wf, audit = _wf()
    req = wf.submit(subject="s", action="a", requester="bot-1")
    decided = wf.approve(req.id, "hughes", "  看过证据  ")
    assert decided is not None and decided.reason == "看过证据"
    assert audit.events[-1]["details"]["reason"] == "看过证据"


def test_whitespace_reason_stored_empty():
    wf, audit = _wf()
    req = wf.submit(subject="s", action="a", requester="bot-1")
    decided = wf.reject(req.id, "hughes", "   \n\t ")
    assert decided is not None and decided.reason == ""
    assert audit.events[-1]["details"]["reason"] == ""
