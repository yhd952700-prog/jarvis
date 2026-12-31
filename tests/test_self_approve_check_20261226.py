"""自批核查 2026-12-26: ApprovalWorkflow 不得自批/空 approver 决定。

host_command 面已有 no-self-approval (test_p0 F2); ai_gate 面
(probation/trial/gate-approvals 三路汇入 ApprovalWorkflow) 此前
_decide 不查 approver==requester, 空 approver 也放行。
登记: docs/SELF-APPROVE-CHECK-20261226.md
"""
from __future__ import annotations

from src.ai.approval import ApprovalWorkflow


class _AuditStub:
    def __init__(self):
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


def _wf():
    return ApprovalWorkflow(audit_store=_AuditStub())


def test_self_approve_refused_stays_pending():
    wf = _wf()
    req = wf.submit(subject="s", action="a", requester="bot-1")
    assert wf.approve(req.id, "bot-1") is None
    assert wf.status(req.id) == "pending"
    # human: 前缀/空白拼写同一主体, 不得绕过
    assert wf.approve(req.id, " human: bot-1 ") is None
    assert wf.status(req.id) == "pending"
    # 他人 (机主) 照常可批
    decided = wf.approve(req.id, "hughes")
    assert decided is not None and decided.status.value == "approved"


def test_self_reject_refused_stays_pending():
    wf = _wf()
    req = wf.submit(subject="s", action="a", requester="bot-1")
    assert wf.reject(req.id, "bot-1") is None
    assert wf.status(req.id) == "pending"
    decided = wf.reject(req.id, "owner")
    assert decided is not None and decided.status.value == "rejected"


def test_empty_approver_refused():
    wf = _wf()
    req = wf.submit(subject="s", action="a", requester="bot-1")
    assert wf.approve(req.id, "") is None
    assert wf.approve(req.id, "   ") is None
    assert wf.reject(req.id, "") is None
    assert wf.status(req.id) == "pending"


def test_human_principal_same_name_as_bot_still_decides():
    # 与 host_command 先例一致: bot 恰叫 owner/hughes 时机主本人
    # 仍可决 (approver 来源是 viewer principal, 不是 bot 自称)。
    wf = _wf()
    req = wf.submit(subject="s", action="a", requester="owner")
    decided = wf.approve(req.id, "owner")
    assert decided is not None and decided.status.value == "approved"
